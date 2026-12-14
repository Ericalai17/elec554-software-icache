#!/usr/bin/env python3
"""Fingerprint the RV32 ELF image that the simulator loads, not linker metadata."""
import hashlib
import pathlib
import struct
import sys


def fingerprint(path):
    data = pathlib.Path(path).read_bytes()
    header = struct.Struct('<16sHHIIIIIHHHHHH')
    program = struct.Struct('<IIIIIIII')
    if len(data) < header.size:
        raise ValueError(f'{path}: truncated ELF header')
    (ident, elf_type, machine, version, entry, phoff, _, flags, ehsize,
     phentsize, phnum, _, _, _) = header.unpack_from(data)
    if (ident[:7] != b'\x7fELF\x01\x01\x01' or elf_type != 2 or machine != 243
            or version != 1 or ehsize != header.size or phentsize != program.size
            or not phnum or phoff + phnum * phentsize > len(data)):
        raise ValueError(f'{path}: expected complete little-endian RV32 executable')
    digest = hashlib.sha256(b'elec554-rv32-load-image-v1\0')
    digest.update(struct.pack('<II', entry, flags))
    count = 0
    for i in range(phnum):
        kind, offset, vaddr, paddr, filesz, memsz, permissions, align = program.unpack_from(
            data, phoff + i * phentsize)
        if kind != 1:  # PT_LOAD; ignore symbols, comments and section names
            continue
        if filesz > memsz or offset + filesz > len(data):
            raise ValueError(f'{path}: invalid load segment')
        digest.update(struct.pack('<IIIIII', vaddr, paddr, filesz, memsz, permissions, align))
        digest.update(data[offset:offset + filesz])
        count += 1
    if not count:
        raise ValueError(f'{path}: no load segments')
    digest.update(struct.pack('<I', count))
    return digest.hexdigest()


if __name__ == '__main__':
    for filename in sys.argv[1:]:
        print(f'{fingerprint(filename)}  {filename} (load image)')
