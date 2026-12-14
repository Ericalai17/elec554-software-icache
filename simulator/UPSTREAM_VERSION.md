# Upstream version lock

- Repository: https://github.com/google/mpact-riscv
- Commit: `f221ddf1b7b7c9b12cf01a46c47e309efd871ac3` (HEAD observed 2026-12-14 UTC; immutable checkout at bootstrap)
- MPACT-Sim: Bazel dependency as locked by that repository; record the resolved dependency and Bazel version after bootstrap.
- Install path: `simulator/mpact-riscv/` (ignored by outer repository).
- Reproduce modifications using tracked `simulator/patches/` and `simulator/README.md`; never rely on a locally modified checkout alone.
