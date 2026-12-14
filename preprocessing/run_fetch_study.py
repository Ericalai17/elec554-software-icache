#!/usr/bin/env python3
"""Capture actual access counts, then reprice fixed traces over latency assumptions.

Estimated stalls never affect execution or program-visible cycle CSRs. Repricing
is therefore algebra on recorded counts, not additional simulator experiments.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from build_runtime import build
from rewrite_rv32 import rewrite

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / 'simulator/mpact-riscv/bazel-bin/riscv/rv32g_sim'
NAMES = ('fib', 'fsm', 'matmul', 'qsort')
CAPACITIES = (1, 2, 8)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def estimate(timing, first, beat, sram):
    mode, fetches = timing['mode'], timing['fetches']
    if mode == 'uncached':
        return timing['native_cycles'] + fetches * (first - 1)
    if mode == 'hardware':
        return (timing['native_cycles'] + fetches * (sram - 1) +
                timing['hardware_misses'] * (first + 7 * beat))
    return (timing['native_cycles'] + fetches * (sram - 1) +
            timing['backing_bursts'] * (first - 1) +
            (timing['backing_words'] - timing['backing_bursts']) * (beat - 1) +
            timing['slot_word_stores'] * (sram - 1))


def capture(elf, folder, mode, capacity, bounds):
    folder.mkdir(parents=True)
    command = [str(SIM), '--exit_on_tohost', f'--output_dir={folder}',
               f'--fetch_timing={mode}', f'--timing_capacity={capacity}',
               '--timing_first=20', '--timing_beat=1', '--timing_sram=1', '--timing_ways=1',
               f'--timing_text_begin={bounds[0]}', f'--timing_text_end={bounds[1]}', str(elf)]
    run = subprocess.run(command, capture_output=True, text=True, timeout=120)
    (folder / 'stdout.txt').write_text(run.stdout)
    (folder / 'stderr.txt').write_text(run.stderr)
    record = {'command': command, 'exit_status': run.returncode, 'elf_sha256': sha(elf)}
    (folder / 'invocation.json').write_text(json.dumps(record, indent=2) + '\n')
    if run.returncode or 'PASS' not in run.stdout + run.stderr:
        raise RuntimeError(f'failed simulation: {folder}')
    timing = json.loads(next(folder.glob('*.timing.json')).read_text())
    if not timing['valid'] or timing['fetches'] != timing['native_instructions']:
        raise RuntimeError(f'invalid fetch evidence: {folder}')
    if estimate(timing, 20, 1, 1) != timing['estimated_cycles']:
        raise RuntimeError(f'timing identity mismatch: {folder}')
    return timing


def study(out, cc, firsts, beats, srams):
    out.mkdir(parents=True, exist_ok=False)
    version = {'schema': 'rv32-fetch-study-v1', 'captured_utc': datetime.now(timezone.utc).isoformat(),
               'git_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
               'simulator_sha256': sha(SIM), 'compiler': subprocess.check_output([cc, '--version'], text=True).splitlines()[0],
               'source_sha256': {str(p.relative_to(ROOT)): sha(p) for p in
                    [Path(__file__).resolve(), ROOT / 'preprocessing/build_runtime.py',
                     ROOT / 'preprocessing/rewrite_rv32.py', ROOT / 'runtime/entry.S', ROOT / 'runtime/manager.c',
                     ROOT / 'simulator/patches/0005-fetch-timing.patch']},
               'capture_assumptions': {'first': 20, 'beat': 1, 'sram': 1},
               'sweep_kind': 'analytic_reprice_of_fixed_executed_access_counts',
               'sweep': {'first': firsts, 'beat': beats, 'sram': srams}}
    (out / 'versions.json').write_text(json.dumps(version, indent=2) + '\n')
    cases, sweep = [], []
    for name in NAMES:
        original = ROOT / f'benchmarks/{name}.elf'
        manifest, _, _ = rewrite(original)
        bounds = (manifest['text_base'], manifest['text_base'] + manifest['text_size'])
        uncached = capture(original, out / name / 'uncached', 'uncached', 32, bounds)
        cases.append({'benchmark': name, 'comparison': 'uncached', 'slots': 0,
                      'resident_bytes': 0, 'slot_bytes': 0, 'backing_bytes': 0,
                      'hardware_data_bytes': 0, **uncached})
        for slots in CAPACITIES:
            build_dir = out / name / f'build-{slots}'
            elf = build(original, build_dir, slots, cc)
            metadata = json.loads((build_dir / 'build.json').read_text())
            memory = metadata['memory_bytes']
            common = {'benchmark': name, 'slots': slots, 'resident_bytes': memory['resident'],
                      'slot_bytes': memory['slots'], 'backing_bytes': memory['backing_images']}
            software = capture(elf, out / name / f'software-{slots}', 'software', slots * 32, bounds)
            cases.append({**common, 'comparison': 'software', 'hardware_data_bytes': 0, **software})
            # Show both equal evictable data capacity and a power-of-two data
            # cache fitting within the software manager+slot allocation. Tags,
            # circuitry and silicon area are not represented by either budget.
            total_budget = memory['resident'] + memory['slots']
            total_cache = 1 << (total_budget.bit_length() - 1)
            for label, capacity in [('hardware_slots', slots * 32), ('hardware_total', total_cache)]:
                timing = capture(original, out / name / f'{label}-{slots}', 'hardware', capacity, bounds)
                cases.append({**common, 'comparison': label, 'hardware_data_bytes': capacity, **timing})
            print(f'{name} slots={slots}: software + two hardware controls PASS', flush=True)
    for case in cases:
        for first in firsts:
            for beat in beats:
                for sram in srams:
                    row = {k: case[k] for k in ('benchmark', 'comparison', 'slots', 'resident_bytes',
                                                'slot_bytes', 'backing_bytes', 'hardware_data_bytes')}
                    row.update(first=first, beat=beat, sram=sram,
                               native_instructions=case['native_instructions'],
                               estimated_cycles=estimate(case, first, beat, sram))
                    sweep.append(row)
    for filename, rows in [('access-counts.csv', cases), ('sensitivity.csv', sweep)]:
        with (out / filename).open('w', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
    artifacts = []
    for path in sorted(out.glob('*/*/invocation.json')):
        record = json.loads(path.read_text())
        artifacts.append({'case': str(path.parent.relative_to(out)),
                          'elf_sha256': record['elf_sha256'], 'exit_status': record['exit_status']})
    with (out / 'artifact-hashes.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=['case', 'elf_sha256', 'exit_status'], lineterminator='\n')
        writer.writeheader(); writer.writerows(artifacts)
    print(f'{len(cases)} actual runs; {len(sweep)} analytical sensitivity rows: {out}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--cc', default=os.environ.get('RISCV_GCC') or shutil.which('riscv64-unknown-elf-gcc')
                        or str(ROOT / '.tools/usr/bin/riscv64-unknown-elf-gcc'))
    parser.add_argument('--first', type=int, nargs='+', default=[1, 20, 100, 300])
    parser.add_argument('--beat', type=int, nargs='+', default=[1, 4])
    parser.add_argument('--sram', type=int, nargs='+', default=[1, 2])
    args = parser.parse_args()
    if any(value < 1 for value in args.first + args.beat + args.sram):
        parser.error('all total access latencies must be positive')
    study(args.out.resolve(), args.cc, args.first, args.beat, args.sram)


if __name__ == '__main__':
    main()
