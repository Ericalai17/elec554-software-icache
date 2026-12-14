# Executable RV32 instruction-cache report

- `main.tex`: implementation, native counts and explicit fetch-latency estimates.
- `main.pdf`: compiled seven-page IEEE conference-format report.
- `IEEEtran.cls` and `template-conference.tex`: supplied IEEE template resources.

## Compile normally

Use VS Code's LaTeX extension on `main.tex`, or from repository root:

```sh
cd report
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

Tables are directly in LaTeX. No Python, generated table files, shell-escape or
experiment rerun is required to compile. Standard TeX packages include `balance`
for final-page columns and TikZ (`arrows.meta`, `shapes.geometric`) for the build/
runtime flowchart. On Ubuntu these are available through the usual TeX Live
LaTeX-extra/pictures packages. Auxiliary outputs are ignored.

## Evidence and interpretation

Current tables are checked against `results/reference/fetch-timing/`:
- 40 actual executions PASS; 13 Python tests plus standalone C++ tests pass.
- Native instruction expansion is 43.57–67.73x the originals, not a measured
  hardware slowdown. Separate external backing/volatile reads changed generated
  instructions; historical executable reference counts are not mixed into tables.
- 640 latency rows are analytical repricings of fixed actual access counts, not
  640 simulator runs. Equations distinguish total access costs and extra stalls.
- At eight slots, external first word 100 cycles and SRAM/sequential words 1,
  estimated speedups vs uncached fetch range from 1.23x to 2.29x. At 20-cycle
  first words those cases lose. They remain far behind modeled hardware caches.
- A benchmark-comparison subsection contrasts recursion, nested loops, indirect
  state dispatch and data-dependent partitioning. Its new table reports observed
  copies at 1/2/8 slots and copy intensity, explicitly not a miss rate.
- The equation `speedup(L) = L / [E + rho*(L-1)]` (SRAM/burst words one cycle)
  separates native expansion from copy traffic, explaining different break-even
  thresholds without claiming unmeasured working sets or branch-prediction costs.
- Resident allocations of 11,576–14,216 bytes are additional to the 256 slots;
  hardware tag/control area, precise pipeline costs and energy are not modeled.

The report states optimistic sequential external buffering, serialized/no-feedback
accounting and other assumptions. Region checks cover observed fetch intervals,
not general safety or hardware execute protection. Chaining, flush replacement,
full manager diagnostic export and general interrupt support remain incomplete.

Authors/emails/net IDs, one-paragraph abstract, primary/ISA references, project
URL and AI-use limitations are included. The PDF
was rendered and tables/equations/references inspected. Author review remains
required; this is not a claim to reproduce the original paper's performance.
