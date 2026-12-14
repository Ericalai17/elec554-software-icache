# Executable RV32 instruction-cache report

- `main.tex`: current-implementation report, including results tables directly in LaTeX.
- `main.pdf`: compiled five-page IEEE conference-format report.
- `IEEEtran.cls` and `template-conference.tex`: supplied IEEE template resources.

## Compile normally

Use your VS Code LaTeX extension on `main.tex`, or from repository root:

```sh
cd report
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

No Python, generated tables, shell-escape, or experiment rerun is required to
compile. A standard TeX installation with IEEEtran's dependencies is sufficient;
auxiliary LaTeX outputs are ignored.

## Scope and evidence

The report describes the actual post-link transformer, resident FIFO loader,
trap/register handling, instruction coherence and supported workload outcomes.
Tables are checked against `results/reference/runtime/summary.csv`: 12 transformed
cases and four original controls, all PASS. Ratios compare native instruction
counts, not hardware latency or energy. The maximum ratio is 61.55 (fsm, two
slots), and the minimum is 43.56 (fib, eight slots).

It explicitly identifies unsupported features and open validation gates:
chaining, flush replacement, fetch-provenance tracing, automatic resident-counter
export, general interrupts/CSRs and hardware timing. It is an up-to-date report on
the current prototype, not a claim that the full planned optimization study is
complete. It also notes that local updates have not been pushed.

Authors/emails/net IDs, one-paragraph abstract, primary-paper/simulator/ISA
references, project URL and AI-assistance discussion are included. The five-page
PDF was rendered and inspected; author review remains required.
