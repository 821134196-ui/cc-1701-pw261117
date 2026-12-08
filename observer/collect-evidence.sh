#!/usr/bin/env bash
# Reproducible evidence collection for diagnostic-03.elf.
# Two independent evidence classes per mode:
#   (A) native runs  -> program's own stdout (the final reading only)
#   (B) GDB observed run -> full propose/commit/revert reconstruction,
#       which also contains the program's own final= line from the SAME process.
# The untrusted ELF is always invoked by absolute path from an empty workdir.
set -u
ELF=/workspace/.task-inputs/diagnostic-03.elf
OUT=/workspace/evidence
mkdir -p "$OUT"
RUN_DIR=$(mktemp -d /tmp/diag03.XXXXXX)

# (A) Native runs: three samples per mode prove stdout keeps only final=.
for mode in normal param1; do
  args=(); [ "$mode" = param1 ] && args=(1)
  : >"$OUT/stdout-${mode}.txt"
  : >"$OUT/exit-${mode}.txt"
  for i in 1 2 3; do
    ( cd "$RUN_DIR" && "$ELF" "${args[@]}" ) \
      >>"$OUT/stdout-${mode}.txt" 2>>"$OUT/stderr-${mode}.txt"
    echo $? >>"$OUT/exit-${mode}.txt"
  done
done

# (B) GDB observed runs: every event tagged with stable OBS-xx ids.
for mode in normal param1; do
  args=(); [ "$mode" = param1 ] && args=(1)
  ( cd "$RUN_DIR" && gdb -batch -nx \
      -ex 'python exec(open("/workspace/observer/observe.py").read())' \
      --args "$ELF" "${args[@]}" ) >"$OUT/trace-${mode}.log" 2>&1
done

# (C) Argument-validation boundary: arg 9 is rejected with exit code 2.
( cd "$RUN_DIR" && "$ELF" 9 ) >"$OUT/stdout-invalid9.txt" 2>&1
echo $? >"$OUT/exit-invalid9.txt"

rm -rf "$RUN_DIR"
echo "evidence written to $OUT"
