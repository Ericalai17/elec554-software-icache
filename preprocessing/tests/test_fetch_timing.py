"""Check timing identities without changing native execution or workload outputs."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'preprocessing'))
from build_runtime import build
from rewrite_rv32 import rewrite

CC = os.environ.get('RISCV_GCC') or shutil.which('riscv64-unknown-elf-gcc') or str(ROOT / '.tools/usr/bin/riscv64-unknown-elf-gcc')
SIM = ROOT / 'simulator/mpact-riscv/bazel-bin/riscv/rv32g_sim'


@unittest.skipUnless(Path(CC).is_file() and SIM.is_file() and (ROOT / 'benchmarks/fsm.elf').is_file(),
                     'built simulator, GCC and benchmark ELF required')
class FetchTimingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='fetch-timing-')
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

    def run_sim(self, elf, name, flags=(), expected=0):
        output = self.folder / name
        output.mkdir()
        run = subprocess.run([str(SIM), '--exit_on_tohost', f'--output_dir={output}',
                              *flags, str(elf)], capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, expected, run.stdout + run.stderr)
        if expected == 0:
            self.assertIn('PASS', run.stdout + run.stderr)
        return output

    @staticmethod
    def count(folder, field):
        text = next(folder.glob('*.proto')).read_text()
        return int(re.search(r'name: "' + field + r'"\s+uint64_value: (\d+)', text).group(1))

    def test_uncached_identity_and_hardware_cache(self):
        elf = ROOT / 'benchmarks/fsm.elf'
        manifest, _, _ = rewrite(elf)
        bounds = [f'--timing_text_begin={manifest["text_base"]}',
                  f'--timing_text_end={manifest["text_base"] + manifest["text_size"]}']
        control = self.run_sim(elf, 'control')
        for mode in ('uncached', 'hardware'):
            output = self.run_sim(elf, mode, [f'--fetch_timing={mode}', '--timing_first=20',
                                              '--timing_capacity=32', *bounds])
            timing = json.loads(next(output.glob('*.timing.json')).read_text())
            self.assertTrue(timing['valid'])
            self.assertEqual(timing['native_cycles'], self.count(control, 'num_cycles'))
            self.assertEqual(timing['fetches'], self.count(control, 'num_instructions'))
            if mode == 'uncached':
                self.assertEqual(timing['estimated_cycles'], timing['native_cycles'] + timing['fetches'] * 19)
            else:
                self.assertGreater(timing['hardware_misses'], 0)
                self.assertEqual(timing['hardware_hits'] + timing['hardware_misses'], timing['fetches'])
                self.assertEqual(timing['fetch_stall_cycles'], timing['hardware_misses'] * 27)

    def test_software_regions_transfers_and_unchanged_native_counts(self):
        elf = build(ROOT / 'benchmarks/fsm.elf', self.folder / 'build', 1, CC)
        control = self.run_sim(elf, 'control')
        timed = self.run_sim(elf, 'timed', ['--fetch_timing=software', '--timing_first=100'])
        result = json.loads(next(timed.glob('*.timing.json')).read_text())
        self.assertTrue(result['valid'])
        self.assertEqual(result['native_cycles'], self.count(control, 'num_cycles'))
        self.assertEqual(result['manager_fetches'] + result['slot_fetches'], result['fetches'])
        self.assertGreater(result['backing_bursts'], 1)
        self.assertEqual(result['backing_words'], result['backing_bursts'] * 8)
        self.assertEqual(result['slot_word_stores'], result['backing_words'])
        self.assertEqual(result['transfer_stall_cycles'], result['backing_bursts'] * 99)
        self.assertEqual(result['cache_bytes'], 32)
        # External images occupy a separate linked section, not resident rodata.
        layout = json.loads((self.folder / 'build/build.json').read_text())
        self.assertEqual(layout['memory_regions']['__backing_begin'], 0x83000000)
        self.assertGreater(layout['memory_bytes']['resident'], layout['memory_bytes']['slots'])

    def test_invalid_configuration_and_fetch_region_fail(self):
        elf = ROOT / 'benchmarks/fsm.elf'
        self.run_sim(elf, 'zero-latency', ['--fetch_timing=uncached', '--timing_first=0'], 2)
        self.run_sim(elf, 'missing-symbols', ['--fetch_timing=software'], 2)
        output = self.run_sim(elf, 'wrong-region', ['--fetch_timing=uncached',
                              '--timing_text_begin=0x80000004'], 2)
        result = json.loads(next(output.glob('*.timing.json')).read_text())
        self.assertFalse(result['valid'])
        self.assertGreater(result['violations'], 0)


if __name__ == '__main__':
    unittest.main()
