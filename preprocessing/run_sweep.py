#!/usr/bin/env python3
"""Reproducible matched RV32 software-cache experiment; no binary rewriting."""
import argparse
import csv
import datetime as dt
import hashlib
import json
import pathlib
import re
import subprocess
import sys

from elf_fingerprint import fingerprint

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIELDS = ("block_bytes capacity_blocks chain policy lookup_cost dram_cost install_cost "
          "invalidate_cost entries lookups hits misses transfers direct_exits indirect_exits "
          "sequential_entries evictions flushes flushed_blocks link_hits links_installed "
          "invalidations lookup_cycles dram_cycles install_cycles invalidation_cycles "
          "base_cycles modeled_cycles").split()


def command_version(args):
    return subprocess.check_output(args, text=True).splitlines()[0]


def counter(proto, name):
    match = re.search(r'name: "' + re.escape(name) + r'"\s+uint64_value: (\d+)', proto)
    if match is None:
        raise ValueError(f"Missing counter {name}")
    return int(match.group(1))


def run(args):
    manifest = json.loads((ROOT / 'results/raw/baseline/manifest.json').read_text())
    sim = ROOT / 'simulator/mpact-riscv/bazel-bin/riscv/rv32g_sim'
    if not sim.exists():
        raise SystemExit('Build simulator first: see simulator/README.md')
    out = ROOT / args.out
    if out.exists():
        raise SystemExit(f'{out} exists; choose a new --out to preserve raw data')
    pinned = json.loads((ROOT / 'preprocessing/benchmark-load-images.json').read_text())
    if pinned['method'] != 'elec554-rv32-load-image-v1' or set(pinned['benchmarks']) != set(manifest['benchmarks']):
        raise RuntimeError('Benchmark load-image reference is incompatible with baseline manifest')
    binaries = {}
    for bench, expected in manifest['benchmarks'].items():
        elf = ROOT / f'benchmarks/{bench}.elf'
        digest = hashlib.sha256(elf.read_bytes()).hexdigest()
        image_digest = fingerprint(elf)
        if image_digest != pinned['benchmarks'][bench]:
            raise RuntimeError(f'{bench}: ELF load image changed ({image_digest}); baseline is not comparable')
        binaries[bench] = (elf, digest, image_digest)
    out.mkdir(parents=True)
    meta = {
        'timestamp_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'project_commit': command_version(['git', '-C', str(ROOT), 'rev-parse', 'HEAD']),
        'upstream_commit': manifest['upstream_commit'],
        'bazel': manifest['bazel_version'],
        'cross_compiler': manifest['cross_compiler'],
        'load_image_method': pinned['method'],
        'load_image_sha256': pinned['benchmarks'],
        'python': sys.version.split()[0],
        'command': ' '.join(sys.argv),
        'capacities_blocks': args.capacities,
        'dram_costs': args.dram_costs,
        'lookup_cost': args.lookup_cost,
        'install_cost': args.install_cost,
        'invalidate_cost': args.invalidate_cost,
        'native_icache': 'disabled',
        'input_ids': {b: 'constant-array/default' for b in manifest['benchmarks']},
    }
    (out / 'run-manifest.json').write_text(json.dumps(meta, indent=2) + '\n')
    rows = []
    for bench, expected in manifest['benchmarks'].items():
        elf, digest, image_digest = binaries[bench]
        baseline = (ROOT / f'results/raw/baseline/{bench}.proto').read_text()
        assert counter(baseline, 'num_cycles') == expected['cycles']
        assert counter(baseline, 'num_instructions') == expected['instructions']
        for cap in args.capacities:
            for dram in args.dram_costs:
                for policy in ('fifo', 'flush'):
                    for chain in (False, True):
                        id_ = f'{bench}_{cap}blocks_{policy}_{"chain" if chain else "nochain"}_{dram}dram'
                        directory = out / id_
                        directory.mkdir()
                        flags = [f'--swcache_blocks={cap}', f'--swcache_policy={policy}',
                                 f'--swcache_chain={str(chain).lower()}',
                                 f'--swcache_lookup_cycles={args.lookup_cost}',
                                 f'--swcache_dram_cycles={dram}',
                                 f'--swcache_install_cycles={args.install_cost}',
                                 f'--swcache_invalidate_cycles={args.invalidate_cost}',
                                 '--exit_on_tohost', f'--output_dir={directory}', str(elf)]
                        proc = subprocess.run([str(sim), *flags], capture_output=True, text=True,
                                              timeout=args.timeout)
                        record = {'benchmark': bench, 'id': id_, 'argv': [str(sim), *flags],
                                  'elf_sha256': digest, 'load_image_sha256': image_digest,
                                  'expected_checksum': expected['expected'],
                                  'exit_status': proc.returncode, 'stdout': proc.stdout,
                                  'stderr': proc.stderr, 'input_id': 'constant-array/default'}
                        (directory / 'invocation.json').write_text(json.dumps(record, indent=2) + '\n')
                        if proc.returncode or 'PASS' not in proc.stderr:
                            raise RuntimeError(f'{id_}: correctness failure: {proc.stderr}')
                        proto = (directory / f'{bench}.proto').read_text()
                        d = json.loads((directory / f'{bench}.swcache.json').read_text())
                        assert counter(proto, 'num_cycles') == expected['cycles']
                        assert counter(proto, 'num_instructions') == expected['instructions']
                        assert d['entries'] == d['lookups'] + d['link_hits']
                        assert d['lookups'] == d['hits'] + d['misses']
                        assert d['base_cycles'] == expected['cycles']
                        assert d['modeled_cycles'] == sum(d[k] for k in
                            ('base_cycles', 'lookup_cycles', 'dram_cycles',
                             'install_cycles', 'invalidation_cycles'))
                        rows.append({'id': id_, 'benchmark': bench, 'elf_sha256': digest,
                                     'load_image_sha256': image_digest, 'expected_checksum': expected['expected'],
                                     'exit_status': proc.returncode, 'input_id': record['input_id'],
                                     'proto_path': str((directory / f'{bench}.proto').relative_to(ROOT)),
                                     **d})
                        print(id_, d['modeled_cycles'], flush=True)
    with (out / 'summary.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['id', 'benchmark', 'elf_sha256',
            'load_image_sha256', 'expected_checksum', 'exit_status', 'input_id', 'proto_path', *FIELDS])
        writer.writeheader()
        writer.writerows(rows)
    print(f'Completed {len(rows)} configurations. CSV: {out / "summary.csv"}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', default='results/raw/sweep-2026-12-14-1')
    parser.add_argument('--capacities', type=int, nargs='+', default=[2, 8, 32])
    parser.add_argument('--dram-costs', type=int, nargs='+', default=[15, 20])
    parser.add_argument('--lookup-cost', type=int, default=40)
    parser.add_argument('--install-cost', type=int, default=2)
    parser.add_argument('--invalidate-cost', type=int, default=24)
    parser.add_argument('--timeout', type=int, default=30)
    opts = parser.parse_args()
    if any(c < 1 or c > 1024 for c in opts.capacities) or any(c < 0 for c in opts.dram_costs):
        parser.error('capacity must be 1..1024; dram costs nonnegative')
    run(opts)
