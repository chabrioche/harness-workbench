#!/bin/bash
# Puts one fault at a time in a copy of the structures, and checks that its bench fails with a message of its own.
# The faults run at the same time.
dir=$1
jobs=()

fault() {  # name, file, sed expression
  local copy=build/faults/$1
  local target=sim-${2%.sv}
  [ "$2" = cdc_fifo.sv ] && target=sim-cdc_fifo-4
  mkdir -p "$copy" && cp "$dir"/*.sv "$copy"
  sed -i -E "$3" "$copy/$2"
  if cmp -s "$dir/$2" "$copy/$2"; then echo "faults: $1 changes nothing"; return 1; fi
  if make -s "$target" DIR="$copy" BUILD="$copy/build" > "$copy/log" 2>&1; then
    echo "faults: $1 is NOT seen"; return 1
  elif grep -q "%Error: tb/tb_" "$copy/log"; then
    echo "faults: $1 is seen: $(grep -m1 -oE 'Assertion failed in .*' "$copy/log" | sed 's/.*[^:]: //')"
  else
    echo "faults: $1 does not build"; tail -5 "$copy/log"; return 1
  fi
}

start() { fault "$@" & jobs+=($!); }

start one-stage-less       cdc_sync_bit.sv   's/assign q = .*/assign q = chain[Stages-2];/'
start reset-value-ignored  cdc_sync_bit.sv   "s/\{Stages\{ResetValue\}\}/'0/"
start synchronous-assert   cdc_reset_sync.sv 's/ or negedge arst_n//'
start release-too-early    cdc_reset_sync.sv 's/assign rst_n = .*/assign rst_n = chain[Stages-2];/'
start pulse-while-busy     cdc_pulse.sv      's/src_pulse && src_ready/src_pulse/'
start word-while-busy      cdc_word.sv       's/if \(src_valid && src_ready\) data/if (src_valid) data/'
start word-ack-too-early   cdc_word.sv       's/dst_valid && dst_ready/dst_valid/'
start binary-pointers      cdc_fifo.sv       's/(_ptr_next) \^ .*/\1;/; s/\(3\) << \(Aw - 1\)/(1) << Aw/'
start wrong-full           cdc_fifo.sv       's/\(3\) << \(Aw - 1\)/(1) << Aw/'
start output-not-held      cdc_fifo.sv       's/ && \(!rd_valid \|\| rd_ready\)//'

status=0
for job in "${jobs[@]}"; do wait "$job" || status=1; done
exit $status
