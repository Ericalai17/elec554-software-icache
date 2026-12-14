#!/usr/bin/env python3
"""Strict post-link RV32IM ELF -> relocatable eight-word code-cache images.

The output is NOT an ELF: an M-mode trap dispatcher/loader is required (README.md).
No instruction in an emitted image relies on its physical cache-slot PC.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct

NOP = 0x00000013
TRAP = 0x00100073  # ebreak: dispatch by mepc, never execute an original ebreak
LIMIT = 8


class Unsupported(ValueError):
    pass


def fail(message: str, pc: int | None = None) -> None:
    raise Unsupported(f"{pc:#010x}: {message}" if pc is not None else message)


def sx(value: int, bits: int) -> int:
    return (value ^ (1 << (bits - 1))) - (1 << (bits - 1))


def signed12(value: int) -> int:
    return sx(value & 0xfff, 12)


def load_elf(path: Path) -> tuple[int, int, bytes, list[int], list[dict]]:
    data = path.read_bytes()
    if len(data) < 52 or data[:6] != b'\x7fELF\x01\x01':
        fail('expected little-endian ELF32')
    (etype, machine, _, entry, phoff, shoff, flags, ehsize, phentsize,
     phnum, shentsize, shnum, shstrndx) = struct.unpack_from('<HHIIIIIHHHHHH', data, 16)
    if etype != 2 or machine != 243 or flags & 1:
        fail('expected linked RV32 ELF ET_EXEC without RVC')
    if flags & ~0x18:  # RVC or unknown ISA-specific ELF flags
        fail(f'unsupported ELF flags {flags:#x}')
    if shentsize != 40 or shnum == 0 or shoff + shnum * 40 > len(data):
        fail('invalid/missing section headers')
    headers = [struct.unpack_from('<IIIIIIIIII', data, shoff + i * 40) for i in range(shnum)]
    strings = headers[shstrndx]
    names = data[strings[4]:strings[4] + strings[5]]

    def name(h: tuple[int, ...]) -> str:
        start = h[0]
        return names[start:names.find(b'\0', start)].decode('ascii', 'replace')

    texts = [h for h in headers if h[2] & 6 == 6 and h[5]]
    if len(texts) != 1 or name(texts[0]) != '.text':
        fail('exactly one executable .text section required (no .init/.plt/etc)')
    text = texts[0]
    base, offset, size = text[3:6]
    # Copy initialized allocated sections byte-for-byte at their original VMAs;
    # the manager/ELF packager must not move them when .text becomes code storage.
    # A word that is an absolute virtual code pointer forces a CFG entry even
    # when no branch reaches it statically (e.g. FSM's switch jump table).
    initialized = []
    for h in headers:
        if h is text or not (h[2] & 2) or not h[5] or h[1] == 8:
            continue
        if h[1] != 1 or h[4] + h[5] > len(data):
            fail(f'unsupported allocated section {name(h)}')
        initialized.append({'name': name(h), 'virtual_address': h[3],
                            'bytes': data[h[4]:h[4] + h[5]]})
    if (base | size) & 3 or size == 0 or offset + size > len(data):
        fail('unaligned/truncated .text')
    if not base <= entry < base + size or entry & 3:
        fail('ELF entry must be an aligned .text instruction')
    for h in headers:
        if h[1] in (4, 9) and h[5]:
            # ET_EXEC can retain non-SHF_ALLOC .rel[a].text entries. Never
            # ignore a relocation merely because its section is non-alloc.
            fail(f'relocation section {name(h)} cannot be safely rewritten')
    # All known address-taken code symbols must be block entries (not just branch labels).
    leaders = [entry]
    for h in headers:
        if h[1] != 2:  # SHT_SYMTAB
            continue
        if h[9] != 16 or h[4] + h[5] > len(data):
            fail('malformed symbol table')
        for i in range(h[5] // 16):
            _, value, _, info, _, section = struct.unpack_from('<IIIBBH', data, h[4] + i * 16)
            if section == headers.index(text) and (info & 15) in (2, 0) and base <= value < base + size:
                if value & 3:
                    fail('unaligned code symbol', value)
                leaders.append(value)
    # Post-link absolute code pointers are recognizable in an aligned word of
    # preserved data. Their targets must remain block entries for indirect dispatch.
    for section in initialized:
        raw = section['bytes']
        for i in range(0, len(raw) - 3, 4):
            value = struct.unpack_from('<I', raw, i)[0]
            if base <= value < base + size:
                if value & 3:
                    fail(f'unaligned code pointer in {section["name"]}', value)
                leaders.append(value)
    return entry, base, data[offset:offset + size], leaders, initialized


def classify(word: int, pc: int) -> dict:
    op, rd, f3, rs1, rs2, f7 = word & 127, (word >> 7) & 31, (word >> 12) & 7, (word >> 15) & 31, (word >> 20) & 31, word >> 25
    if word & 3 != 3 or word >> 2 & 7 == 7:
        fail('compressed/long or invalid instruction; RV32IM only', pc)
    if op == 0x17:
        return {'kind': 'auipc', 'rd': rd, 'imm': sx(word & 0xfffff000, 32)}
    if op == 0x37:
        return {'kind': 'plain'}
    if op == 0x6f:
        imm = ((word >> 31) << 20) | (((word >> 12) & 255) << 12) | (((word >> 20) & 1) << 11) | (((word >> 21) & 1023) << 1)
        return {'kind': 'jal', 'target': (pc + sx(imm, 21)) & 0xffffffff, 'rd': rd}
    if op == 0x67:
        if f3 != 0:
            fail('invalid jalr', pc)
        return {'kind': 'jalr', 'rd': rd, 'rs1': rs1, 'imm': sx(word >> 20, 12)}
    if op == 0x63:
        if f3 not in (0, 1, 4, 5, 6, 7):
            fail('invalid branch condition', pc)
        imm = ((word >> 31) << 12) | (((word >> 7) & 1) << 11) | (((word >> 25) & 63) << 5) | (((word >> 8) & 15) << 1)
        return {'kind': 'branch', 'target': (pc + sx(imm, 13)) & 0xffffffff}
    if op == 0x03 and f3 in (0, 1, 2, 4, 5):
        return {'kind': 'plain'}
    if op == 0x23 and f3 in (0, 1, 2):
        return {'kind': 'plain'}
    if op == 0x13:
        if f3 in (0, 2, 3, 4, 6, 7) or f3 == 1 and f7 == 0 or f3 == 5 and f7 in (0, 0x20):
            return {'kind': 'addi' if f3 == 0 else 'plain', 'rd': rd, 'rs1': rs1, 'imm': sx(word >> 20, 12)}
    if op == 0x33:
        if f7 == 0 and f3 in range(8) or f7 == 0x20 and f3 in (0, 5) or f7 == 1 and f3 in range(8):
            return {'kind': 'plain'}
    if op == 0x0f and f3 in (0, 1):
        return {'kind': 'plain'}  # fence.i is valid only if runtime enforces coherence
    fail(f'unsupported opcode/encoding {word:#010x}', pc)


def encode_link(rd: int, value: int) -> list[int]:
    value &= 0xffffffff
    upper = ((value + 0x800) >> 12) & 0xfffff
    return [(upper << 12) | (rd << 7) | 0x37,
            ((value & 0xfff) << 20) | (rd << 15) | (rd << 7) | 0x13]


def rewrite(path: Path) -> tuple[dict, bytes, bytes]:
    entry, base, text, symbol_leaders, initialized = load_elf(path)
    end = base + len(text)
    words = {base + i: struct.unpack_from('<I', text, i)[0] for i in range(0, len(text), 4)}
    ins = {pc: classify(word, pc) for pc, word in words.items()}
    leaders = set(symbol_leaders) | {base}
    for pc, item in ins.items():
        kind = item['kind']
        if kind in ('branch', 'jal'):
            target = item['target']
            if target not in words:
                fail(f'control-flow target {target:#010x} outside .text', pc)
            leaders.add(target)
        if kind in ('branch', 'jal', 'jalr') and pc + 4 < end:
            leaders.add(pc + 4)
    # AUIPC is only accepted in the proven address-materialization AUIPC+ADDI form.
    # Convert to absolute LUI+ADDI before moving the pair into arbitrary cache slots.
    for pc, item in ins.items():
        if item['kind'] != 'auipc':
            continue
        next_pc = pc + 4
        following = ins.get(next_pc)
        if (item['rd'] == 0 or not following or following['kind'] != 'addi'
                or following['rd'] != item['rd'] or following['rs1'] != item['rd']
                or next_pc in leaders):
            fail('AUIPC requires adjacent AUIPC rd + ADDI rd,rd pair without entry into ADDI', pc)
        value = (pc + item['imm'] + following['imm']) & 0xffffffff
        if base <= value < end:
            if value & 3:
                fail('unaligned AUIPC-derived code address', pc)
            leaders.add(value)
        new = encode_link(item['rd'], value)
        words[pc], words[next_pc] = new
        ins[pc] = {'kind': 'plain'}
        ins[next_pc] = {'kind': 'plain'}
    # Static direct targets and absolute data-table entries are all entries.
    # Register-indirect targets remain a runtime-checked dynamic possibility.
    sorted_leaders = sorted(leaders)
    ranges = [(p, sorted_leaders[i + 1] if i + 1 < len(sorted_leaders) else end)
              for i, p in enumerate(sorted_leaders)]
    result: list[dict] = []
    source_to_block: dict[str, int] = {}
    destinations: list[dict] = []
    splits = pads = 0
    for start, stop in ranges:
        pc = start
        while pc < stop:
            block_id = len(result)
            # Reserve three words for branch+two traps, or two for link materialization
            # plus a trap. Consecutive chunks of a long basic block receive a synthetic exit.
            segment: list[int] = []
            source: list[int] = []
            while pc < stop:
                item = ins[pc]
                terminal = item['kind'] in ('jal', 'jalr', 'branch')
                required = 3 if item['kind'] == 'branch' else 3 if terminal and item['rd'] else 1
                # Every chunk needs at least one trap slot, even when the
                # original basic block ends exactly on a word boundary.
                if len(segment) + required > LIMIT or not terminal and len(segment) >= LIMIT - 1:
                    break
                if terminal:
                    break
                segment.append(words[pc]); source.append(pc)
                pc += 4
                if len(segment) == LIMIT - 1 and pc < stop:
                    break
            exit_pc = pc
            item = ins.get(pc) if pc < stop else None
            if item and item['kind'] in ('branch', 'jal', 'jalr') and len(segment) + (3 if item['kind'] == 'branch' or item['rd'] else 1) <= LIMIT:
                source.append(pc)
                pc += 4
                if item['kind'] == 'branch':
                    # branch +8 -> taken ebreak; fallthrough -> not-taken ebreak
                    segment += [(words[exit_pc] & ~0xfe000f80) | (4 << 8), TRAP, TRAP]
                    choices = [('not_taken', exit_pc + 4), ('taken', item['target'])]
                    sites = [len(segment) - 2, len(segment) - 1]
                else:
                    if item['rd']:
                        if item['kind'] == 'jalr' and item['rd'] == item['rs1']:
                            fail('jalr rd==rs1 destroys indirect target before trap', exit_pc)
                        segment += encode_link(item['rd'], exit_pc + 4)
                    segment.append(TRAP)
                    sites = [len(segment) - 1]
                    choices = ([('direct', item['target'])] if item['kind'] == 'jal'
                               else [('indirect', None)])
            else:
                if pc == end:
                    fail('fallthrough off end of .text', exit_pc - 4)
                if len(segment) == LIMIT:
                    fail('internal block-size overflow', pc)
                sites = [len(segment)]
                segment.append(TRAP)
                choices = [('fallthrough', pc)]
                if pc < stop:
                    splits += 1
            for site, (kind, target) in zip(sites, choices):
                destinations.append({'block_id': block_id, 'word_index': site,
                                     'kind': kind, 'virtual_target': target,
                                     **({'rs1': item['rs1'], 'imm': item['imm']}
                                        if kind == 'indirect' else {})})
            for address in source:
                if str(address) in source_to_block:
                    fail('source instruction mapped twice', address)
                source_to_block[str(address)] = block_id
            pads += LIMIT - len(segment)
            segment += [NOP] * (LIMIT - len(segment))
            result.append({'id': block_id, 'virtual_entry': source[0],
                           'source_pcs': source, 'words': segment,
                           'exits': [d for d in destinations if d['block_id'] == block_id]})
    if set(map(int, source_to_block)) != set(words):
        fail('unmapped source instruction')
    for d in destinations:
        if d['virtual_target'] is not None and str(d['virtual_target']) not in source_to_block:
            fail('destination missing block', d['virtual_target'])
        if d['virtual_target'] is not None:
            d['target_block_id'] = source_to_block[str(d['virtual_target'])]
    for block in result:
        block['exits'] = [d for d in destinations if d['block_id'] == block['id']]
    image = b''.join(struct.pack('<8I', *b['words']) for b in result)
    data_image = b''.join(section['bytes'] for section in initialized)
    data_sections = [{'name': s['name'], 'virtual_address': s['virtual_address'],
                      'image_offset': sum(len(x['bytes']) for x in initialized[:i]),
                      'size': len(s['bytes'])} for i, s in enumerate(initialized)]
    manifest = {'schema': 'rv32im-trap-blocks-v1', 'input': str(path),
                'input_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'entry_virtual': entry, 'entry_block_id': source_to_block[str(entry)],
                'text_base': base, 'text_size': len(text), 'block_size_bytes': 32,
                'image_sha256': hashlib.sha256(image).hexdigest(), 'block_count': len(result),
                'data_image_sha256': hashlib.sha256(data_image).hexdigest(),
                'initialized_data_sections': data_sections,
                'stats': {'nop_padding_words': pads, 'basic_block_splits': splits},
                'source_to_block': source_to_block, 'destinations': destinations,
                'blocks': result}
    return manifest, image, data_image


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('elf', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    try:
        manifest, image, data_image = rewrite(args.elf)
    except (Unsupported, OSError, struct.error) as exc:
        parser.exit(2, f'unsupported ELF: {exc}\n')
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'blocks.bin').write_bytes(image)
    (args.out / 'data.bin').write_bytes(data_image)
    (args.out / 'destinations.json').write_text(json.dumps(manifest['destinations'], indent=2) + '\n')
    (args.out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f"{manifest['block_count']} blocks -> {args.out} (NOT a standalone ELF)")


if __name__ == '__main__':
    main()
