#!/usr/bin/env bash
# Install the pinned upstream and apply this project's tracked patches.
set -euo pipefail
cd "$(dirname "$0")/.."
checkout="$PWD/simulator/mpact-riscv"
revision=f221ddf1b7b7c9b12cf01a46c47e309efd871ac3
if [ ! -d "$checkout/.git" ]; then
  git clone https://github.com/google/mpact-riscv.git "$checkout"
fi
actual=$(git -C "$checkout" rev-parse HEAD)
if [ "$actual" != "$revision" ]; then
  git -C "$checkout" checkout "$revision"
fi
# Removing a patch file cannot undo an already-patched ignored checkout. Refuse
# legacy observer code instead of silently retaining it or resetting user edits.
if grep -q 'software_icache_observer_' "$checkout/riscv/riscv_top.h"; then
  echo "Legacy Phase I observer checkout detected. Move $checkout aside and rerun bootstrap." >&2
  exit 1
fi
for patch in simulator/patches/*.patch; do
  if git -C "$checkout" apply --reverse --check "$PWD/$patch" 2>/dev/null; then
    echo "Already applied: $patch"
  else
    git -C "$checkout" apply --check "$PWD/$patch"
    git -C "$checkout" apply "$PWD/$patch"
    echo "Applied: $patch"
  fi
done
cp simulator/MODULE.bazel.lock "$checkout/MODULE.bazel.lock"
HOST_CC="${HOST_CC:-/usr/bin/gcc}"
(cd "$checkout" && CC="$HOST_CC" bazel build --repo_env="CC=$HOST_CC" //riscv:rv32g_sim)
echo "Simulator ready at $checkout/bazel-bin/riscv/rv32g_sim"
