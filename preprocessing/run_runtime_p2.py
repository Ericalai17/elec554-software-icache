#!/usr/bin/env python3
"""P2 evidence capture: independent ELF execution, never Phase I observer flags.

Creates one immutable run root; each case has its own ELF, build provenance,
stdout/stderr/exit files and simulator proto. Fails the aggregate on any error.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import shutil
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / 'simulator/mpact-riscv/bazel-bin/riscv/rv32g_sim'
NAMES = ('fib', 'fsm', 'matmul', 'qsort')
CAPACITIES = (1, 2, 8)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(cmd, folder, label, limit):
    # The command includes timeout explicitly so invocation.json is directly
    # re-runnable; status 124 and signals remain distinguishable from PASS.
    try:
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                              timeout=limit + 20)
        code, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        code = 124
        stdout = (exc.stdout or b'').decode('utf-8', 'replace')
        stderr = (exc.stderr or b'').decode('utf-8', 'replace') + '\nPython supervision timeout\n'
    (folder / f'{label}.stdout').write_text(stdout)
    (folder / f'{label}.stderr').write_text(stderr)
    (folder / f'{label}.status').write_text(str(code) + '\n')
    return {'command': cmd, 'exit_status': code,
            'stdout': f'{label}.stdout', 'stderr': f'{label}.stderr',
            'status_file': f'{label}.status'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=ROOT / 'results/raw' /
                   ('runtime-p2-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')))
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    versions = {'python': sys.version, 'simulator_sha256': sha(SIM),
                'simulator_version_stdout': subprocess.run([str(SIM), '--version'],
                    capture_output=True, text=True, cwd=ROOT).stdout.strip(),
                'gcc': subprocess.check_output([str(ROOT / '.tools/usr/bin/riscv64-unknown-elf-gcc'),
                    '--version'], text=True).splitlines()[0],
                'git_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'],
                    cwd=ROOT, text=True).strip(),
                'capture_script_sha256': sha(Path(__file__))}
    (out / 'versions.json').write_text(json.dumps(versions, indent=2) + '\n')
    rows = []
    for name in NAMES:
        original = ROOT / f'benchmarks/{name}.elf'
        for cap in CAPACITIES:
            case = out / f'{name}-capacity-{cap}'
            build = ['python3', 'preprocessing/build_runtime.py', f'benchmarks/{name}.elf',
                     '--out', str(case), '--capacity', str(cap)]
            build_record = execute(build, out, f'build-{name}-{cap}', 120)
            if build_record['exit_status']:
                rows.append({'benchmark': name, 'capacity': cap, 'pass': False,
                             'build_status': build_record['exit_status']})
                (out / f'failed-{name}-{cap}.json').write_text(json.dumps(build_record, indent=2) + '\n')
                print(f'{name} capacity={cap}: BUILD FAILED', flush=True)
                continue
            for suffix in ('stdout', 'stderr', 'status'):
                shutil.move(str(out / f'build-{name}-{cap}.{suffix}'), str(case / f'build.{suffix}'))
            build_record.update(stdout='build.stdout', stderr='build.stderr', status_file='build.status')
            runtime = case / 'runtime.elf'
            sim_cmd = ['timeout', '120', str(SIM), '--exit_on_tohost',
                       f'--output_dir={case}', str(runtime)]
            run = execute(sim_cmd, case, 'sim', 120)
            outcome_text = ((case / 'sim.stdout').read_text() +
                            (case / 'sim.stderr').read_text())
            protos = [str(f.relative_to(case)) for f in sorted(case.rglob('*.proto'))]
            passed = run['exit_status'] == 0 and 'PASS' in outcome_text and bool(protos)
            info = {'benchmark': name, 'capacity': cap, 'original_elf_sha256': sha(original),
                    'runtime_elf_sha256': sha(runtime), 'block_image_sha256': sha(case / 'blocks.bin'),
                    'data_image_sha256': sha(case / 'data.bin'), 'build': build_record,
                    'run': run, 'proto_files': protos, 'pass': passed}
            (case / 'invocation.json').write_text(json.dumps(info, indent=2) + '\n')
            rows.append({'benchmark': name, 'capacity': cap, 'pass': passed,
                         'build_status': 0, 'run_status': run['exit_status'],
                         'original_sha256': sha(original), 'runtime_sha256': sha(runtime),
                         'proto_files': ','.join(protos)})
            print(f'{name} capacity={cap}: {"PASS" if passed else "FAIL"} '
                  f'exit={run["exit_status"]} proto={protos}', flush=True)
    for name in NAMES:
        case = out / 'baseline' / name
        case.mkdir(parents=True)
        original = ROOT / f'benchmarks/{name}.elf'
        cmd = ['timeout', '120', str(SIM), '--exit_on_tohost',
               f'--output_dir={case}', str(original)]
        run = execute(cmd, case, 'sim', 120)
        protos = [str(f.relative_to(case)) for f in case.rglob('*.proto')]
        passed = (run['exit_status'] == 0 and bool(protos) and
                  'PASS' in (case / 'sim.stdout').read_text() + (case / 'sim.stderr').read_text())
        (case / 'invocation.json').write_text(json.dumps({
            'original_elf_sha256': sha(original), 'run': run, 'proto_files': protos,
            'pass': passed}, indent=2) + '\n')
        rows.append({'benchmark': name, 'capacity': 'baseline', 'pass': passed,
                     'run_status': run['exit_status'], 'original_sha256': sha(original),
                     'proto_files': ','.join(protos)})
        print(f'{name} baseline: {"PASS" if passed else "FAIL"}', flush=True)
    keys = ['benchmark', 'capacity', 'pass', 'build_status', 'run_status',
            'original_sha256', 'runtime_sha256', 'proto_files']
    with (out / 'summary.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)
    (out / 'summary.json').write_text(json.dumps(rows, indent=2) + '\n')
    print(f'evidence: {out}', flush=True)
    return 0 if len(rows) == 16 and all(r['pass'] for r in rows) else 1


if __name__ == '__main__':
    sys.exit(main())
