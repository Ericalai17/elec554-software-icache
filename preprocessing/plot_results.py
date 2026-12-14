#!/usr/bin/env python3
"""Generate report-ready plots from immutable sweep CSV (never edit raw files)."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

METRICS = {
    'modeled_cycles': 'Modeled total cycles (not hardware)',
    'misses': 'Modeled SRAM block misses',
    'link_hits': 'Direct chain hits (lookup bypasses)',
    'invalidation_cycles': 'Modeled FIFO unchaining cycles',
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('summary', type=Path)
    p.add_argument('--figures', type=Path, default=Path('results/figures'))
    p.add_argument('--dram-cost', type=int, default=20)
    args = p.parse_args()
    with args.summary.open(newline='') as f:
        rows = list(csv.DictReader(f))
    rows = [r for r in rows if int(r['dram_cost']) == args.dram_cost]
    benchmarks = sorted({r['benchmark'] for r in rows})
    capacities = sorted({int(r['capacity_blocks']) for r in rows})
    args.figures.mkdir(parents=True, exist_ok=True)
    for metric, ylabel in METRICS.items():
        fig, axes = plt.subplots(2, 2, figsize=(9.1, 6.3), constrained_layout=True)
        for ax, bench in zip(axes.flat, benchmarks):
            for policy, color in (('fifo', '#196a94'), ('flush', '#b35422')):
                for chain, style in (('false', '--o'), ('true', '-s')):
                    vals = []
                    for cap in capacities:
                        match = [r for r in rows if r['benchmark'] == bench and
                            r['policy'] == policy and str(r['chain']).lower() == chain and
                            int(r['capacity_blocks']) == cap]
                        if len(match) != 1:
                            raise ValueError(f'Expected one {bench}/{policy}/{chain}/{cap}, got {len(match)}')
                        vals.append(int(match[0][metric]))
                    ax.plot(capacities, vals, style, color=color,
                            label=f'{policy}, {"chain" if chain == "true" else "no chain"}')
            ax.set_title(bench)
            ax.set_xticks(capacities)
            ax.set_xlabel('Resident capacity (32-byte blocks)')
            ax.set_ylabel(ylabel)
            ax.grid(alpha=.2)
        handles, labels = axes.flat[0].get_legend_handles_labels()
        fig.legend(handles, labels, loc='lower center', ncol=4, bbox_to_anchor=(.5, -.05))
        fig.suptitle(f'{ylabel} (DRAM cost = {args.dram_cost} assumed cycles/block)')
        path = args.figures / metric
        fig.savefig(path.with_suffix('.pdf'), bbox_inches='tight')
        fig.savefig(path.with_suffix('.png'), dpi=170, bbox_inches='tight')
        plt.close(fig)
        print(path.with_suffix('.pdf'))


if __name__ == '__main__':
    main()
