"""Integration checks compile actual post-link RV32IM ELFs, not trace fixtures.

Inspect exact emitted words/site addresses: a CFG-only observer could satisfy
block counts but could not pass these byte-level trap/link/branch assertions.
"""
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from preprocessing.rewrite_rv32 import NOP, TRAP, Unsupported, rewrite

ROOT = Path(__file__).resolve().parents[2]
CC = os.environ.get('RISCV_GCC') or shutil.which('riscv64-unknown-elf-gcc') or str(ROOT / '.tools/usr/bin/riscv64-unknown-elf-gcc')


def fixture(asm: str, folder: Path) -> Path:
    source, elf = folder / 'fixture.S', folder / 'fixture.elf'
    source.write_text(asm)
    subprocess.run([CC, '-march=rv32im', '-mabi=ilp32', '-nostdlib', '-Wl,-Ttext=0x80000000',
                    '-Wl,-e,_start', str(source), '-o', str(elf)], check=True, capture_output=True)
    return elf


@unittest.skipUnless(Path(CC).exists(), 'RV32 cross compiler unavailable')
class RewriteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    def build(self, asm):
        return rewrite(fixture('.option norvc\n.text\n.globl _start\n_start:\n' + asm, self.folder))

    def test_branch_two_different_sites_and_splits(self):
        manifest, image, _ = self.build('''
            addi a0,zero,1
            beq a0,zero,taken
            addi a1,zero,2
            j done
        taken: addi a1,zero,3
        done: addi a2,a1,4
            addi a2,a2,1
            addi a2,a2,1
            addi a2,a2,1
            addi a2,a2,1
            addi a2,a2,1
            addi a2,a2,1
            addi a2,a2,1
            j done
        ''')
        self.assertEqual(len(image), 32 * manifest['block_count'])
        self.assertGreater(manifest['stats']['basic_block_splits'], 0)
        block = manifest['blocks'][0]
        # Decode the full B-immediate: condition true lands at word 3,
        # false falls through to word 2, independently keyed by trap mepc.
        branch = block['words'][1]
        offset = (((branch >> 31) & 1) << 12 | ((branch >> 7) & 1) << 11
                  | ((branch >> 25) & 63) << 5 | ((branch >> 8) & 15) << 1)
        self.assertEqual(offset, 8)
        self.assertEqual([e['kind'] for e in block['exits']], ['not_taken', 'taken'])
        self.assertEqual([e['word_index'] for e in block['exits']], [2, 3])
        self.assertEqual([block['words'][e['word_index']] for e in block['exits']], [TRAP, TRAP])
        self.assertNotEqual(block['exits'][0]['virtual_target'], block['exits'][1]['virtual_target'])
        for b in manifest['blocks']:
            self.assertEqual(struct.unpack_from('<8I', image, b['id'] * 32), tuple(b['words']))
            self.assertEqual(len(b['words']), 8)
            self.assertIn(TRAP, b['words'])

    def test_call_return_link_virtual_and_indirect_snapshot(self):
        m, _, _ = self.build('''
            jal ra, function
        again: j again
        function: addi a0,zero,7
            jalr zero,0(ra)
        ''')
        first = m['blocks'][0]
        self.assertEqual(first['words'][-1], NOP)
        self.assertEqual(first['words'][2], TRAP)
        self.assertEqual(first['exits'][0]['kind'], 'direct')
        self.assertEqual(first['words'][0] & 127, 0x37)  # lui ra, virtual return high
        self.assertEqual(first['words'][1] & 127, 0x13)  # addi ra,ra, low
        virtual_link = ((first['words'][0] & 0xfffff000)
                        + ((first['words'][1] >> 20) ^ 0x800) - 0x800) & 0xffffffff
        self.assertEqual(virtual_link, m['text_base'] + 4)
        self.assertEqual(first['exits'][0]['virtual_target'], m['text_base'] + 8)
        indirect = next(e for e in m['destinations'] if e['kind'] == 'indirect')
        self.assertEqual((indirect['rs1'], indirect['imm']), (1, 0))
        self.assertIsNone(indirect['virtual_target'])

    def test_auipc_addi_rebased_into_absolute_address(self):
        m, _, _ = self.build('''
            auipc t0,0
            addi t0,t0,16
            j here
        here: j here
        ''')
        self.assertEqual(m['blocks'][0]['words'][0] & 127, 0x37)
        self.assertEqual(m['blocks'][0]['words'][1] & 127, 0x13)

    def test_reject_unpaired_pc_relative_and_bad_data_pointer(self):
        with self.assertRaisesRegex(Unsupported, 'AUIPC requires'):
            self.build('auipc t0,0\n j _start\n')
        with self.assertRaisesRegex(Unsupported, 'unaligned code pointer'):
            self.build('j _start\n.section .rodata\n.word 0x80000001\n')

    def test_reject_unsupported_system_and_external_branch(self):
        with self.assertRaisesRegex(Unsupported, 'unsupported opcode'):
            self.build('ecall\n j _start\n')
        with self.assertRaisesRegex(Unsupported, 'outside .text'):
            self.build('j _start+8192\n')

    def test_current_initialized_data_benchmarks(self):
        # FSM's eight pointer words must map to actual *block entries*, while
        # qsort's numeric array must be copied intact to its original data VMA.
        for name, section_name in [('fsm', '.rodata'), ('qsort', '.data')]:
            path = ROOT / 'benchmarks' / (name + '.elf')
            if not path.exists():
                self.skipTest('run bash benchmarks/build.sh first')
            m, _, data = rewrite(path)
            self.assertEqual(len(m['initialized_data_sections']), 1)
            section = m['initialized_data_sections'][0]
            self.assertEqual(section['name'], section_name)
            self.assertEqual(len(data), section['size'])
            if name == 'fsm':
                for (target,) in struct.iter_unpack('<I', data):
                    self.assertEqual(m['blocks'][m['source_to_block'][str(target)]]['virtual_entry'], target)
            else:
                self.assertEqual(struct.unpack_from('<I', data)[0], 9)

    def test_cli_emits_exact_images_and_destination_table(self):
        elf = fixture('.option norvc\n.text\n.globl _start\n_start:\n j _start\n', self.folder)
        out = self.folder / 'out'
        subprocess.run(['python3', str(ROOT / 'preprocessing/rewrite_rv32.py'), str(elf),
                        '--out', str(out)], check=True, capture_output=True)
        manifest = json.loads((out / 'manifest.json').read_text())
        self.assertEqual(json.loads((out / 'destinations.json').read_text()), manifest['destinations'])
        self.assertEqual(len((out / 'blocks.bin').read_bytes()), 32 * manifest['block_count'])
        self.assertEqual((out / 'data.bin').read_bytes(), b'')

    def test_current_fib_benchmark(self):
        path = ROOT / 'benchmarks/fib.elf'
        if not path.exists():
            self.skipTest('run bash benchmarks/build.sh first')
        m, image, data = rewrite(path)
        self.assertEqual(data, b'')
        self.assertEqual(len(image), m['block_count'] * 32)
        self.assertGreater(m['stats']['nop_padding_words'], 0)
        self.assertTrue(any(e['kind'] == 'indirect' for e in m['destinations']))
        self.assertTrue(any(e['kind'] == 'taken' for e in m['destinations']))
        self.assertEqual(m['entry_block_id'], m['source_to_block'][str(m['entry_virtual'])])


if __name__ == '__main__':
    unittest.main()
