# Pinned MPACT-RiscV install and reproducible changes

`UPSTREAM_VERSION.md` records Google's exact MPACT-RiscV Git commit. Local checkout lives at `simulator/mpact-riscv/` and is ignored by the outer project. Do not commit a modified nested repository; record every upstream modification as a tracked patch in `simulator/patches/`. The outer project must remain sufficient to recreate the extension from a clean upstream checkout.

Prerequisites: Linux/WSL, Java runtime, Bazelisk (`bazel`), C++ compiler, Python and RV32 bare-metal cross-compiler; details in root `README.md`.

Bootstrap (once prerequisites are present):
```sh
git clone https://github.com/google/mpact-riscv.git simulator/mpact-riscv
git -C simulator/mpact-riscv checkout f221ddf1b7b7c9b12cf01a46c47e309efd871ac3
# Apply tracked patches in lexical order when present:
for p in simulator/patches/*.patch; do [ -f "$p" ] && git -C simulator/mpact-riscv apply "$(realpath "$p")"; done
(cd simulator/mpact-riscv && bazel build //riscv:rv32g_sim && bazel test //riscv:all)
```

Build targets and dependency versions must be verified against the pinned checkout; any changed command should be added here and logged in `docs/project-log.md`. `--icache` enables the upstream cache model and must remain unset for the independent software-cache experiment. Generated simulator counter exports should be saved under `results/raw/`.
