# IEEE-conference-format final report

`IEEEtran.cls` and `template-conference.tex` were extracted unchanged from the supplied `IEEE Conference LaTex Template.zip`. `main.tex` adapts the template to this RV32 project and embeds the public GitHub link, figures and required author emails/net IDs. No results should be invented or edited by hand; numerical claims refer to `results/raw/sweep-2026-12-14-1/summary.csv` and `docs/methodology.md`.

Build from repository root:
```sh
(cd report && pdflatex -interaction=nonstopmode -halt-on-error main.tex && \
  pdflatex -interaction=nonstopmode -halt-on-error main.tex)
pdfinfo report/main.pdf | grep -E 'Pages:|Page size:'
```

Confirmed locally: IEEEtran conference class, US-letter pages, five rendered pages, no undefined references or overfull boxes (some underfull spacing warnings), and all rubric items in `docs/rubric-checklist.md`. The three author blocks use IEEEtran's `\IEEEauthorblockN`, `\IEEEauthorblockA`, and `\and`, with affiliation lines broken to fit in a single balanced row. Figure 2 is declared before results, so LaTeX places it on page 4 ahead of the references on page 5; `balance` evens the final-page columns. Final PDF must contain a **working** published repository link; validate it after GitHub publication. Before submitting, authors should personally review source, citations and interpretation. Derived plots are in `results/figures/`; raw records and script invocations are in `results/raw/`.
