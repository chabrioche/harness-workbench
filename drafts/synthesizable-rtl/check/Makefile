# Checks the reference structures: make lint, make synth, make refuse, make sim, make faults.
# To use all the cores: make -j all. Needs Verilator 5 or later, and Yosys.

SHELL     := /bin/bash
VERILATOR ?= verilator
YOSYS     ?= yosys
BUILD     := build
DIR       ?= ../references/clock-crossings
NAMES     := cdc_sync_bit cdc_reset_sync cdc_pulse cdc_word cdc_fifo
RTL       := $(NAMES:%=$(DIR)/%.sv)

# Half periods in ps: the same, close, and far apart in both directions.
CLOCKS := 5000:5000 5000:5100 1300:10700 10700:1300 3700:4900
DEPTHS := 2 4 8 16
SIMS   := cdc_sync_bit cdc_reset_sync cdc_pulse cdc_word $(DEPTHS:%=cdc_fifo-%)

SIM := $(VERILATOR) --binary --timing --assert -Wno-fatal -Wno-lint -Wno-style -Wno-TIMESCALEMOD -j 1 -CFLAGS -O0

.PHONY: all lint synth refuse sim faults
all: lint synth refuse sim faults

lint:
	@for m in $(NAMES); do $(VERILATOR) --lint-only -Wall --top-module $$m -y $(DIR) $(DIR)/$$m.sv || exit 1; done
	@$(VERILATOR) --lint-only -Wall --top-module cdc_fifo -GDepth=2 -GWidth=1 -y $(DIR) $(DIR)/cdc_fifo.sv
	@echo "lint: ok"

synth:
	@mkdir -p $(BUILD)
	@for m in $(NAMES); do $(YOSYS) -q -l $(BUILD)/$$m.log -p "read_verilog -sv $(RTL); synth -top $$m; check -assert; \
	  select -assert-none t:*DLATCH*; tee -o $(BUILD)/$$m.txt stat" || exit 1; done
	@$(YOSYS) -q -p "read_verilog -sv $(RTL); chparam -set Depth 1024 -set Width 16 cdc_fifo; \
	  synth_ecp5 -top cdc_fifo; select -assert-min 1 t:DP16KD"
	@echo "synth: ok, and a cdc_fifo of 1024 words is in block RAM"

# A parameter that is not supported stops the lint and the synthesis, with the message of the module.
refuse:
	@mkdir -p $(BUILD)
	@for c in cdc_sync_bit:Stages:1 cdc_reset_sync:Stages:1 cdc_pulse:Stages:1 cdc_word:Width:0 cdc_word:Stages:0 \
	  cdc_fifo:Depth:0 cdc_fifo:Depth:1 cdc_fifo:Depth:6 cdc_fifo:Width:0 cdc_fifo:Stages:1; do \
	  IFS=: read m p v <<< $$c; log=$(BUILD)/refuse.log; \
	  if $(VERILATOR) --lint-only --top-module $$m -G$$p=$$v -y $(DIR) $(DIR)/$$m.sv > $$log 2>&1; \
	    then echo "lint accepts $$c"; exit 1; fi; \
	  grep -q "$$p must be" $$log || { echo "lint, $$c: no message"; cat $$log; exit 1; }; \
	  if $(YOSYS) -q -p "read_verilog -sv $(RTL); chparam -set $$p $$v $$m; hierarchy -top $$m" > $$log 2>&1; \
	    then echo "synthesis accepts $$c"; exit 1; fi; \
	  grep -q "$$p must be" $$log || { echo "synthesis, $$c: no message"; cat $$log; exit 1; }; \
	done; echo "refuse: ok"

# The synchronizer of the benches is the one with a random delay, except in its own bench.
sim: $(SIMS:%=sim-%)

sim-%:
	@mkdir -p $(BUILD)/$*
	@m=$(firstword $(subst -, ,$*)); d=$(word 2,$(subst -, ,$*)); f="$(DIR)/$$m.sv tb/tb_$$m.sv"; \
	case $$m in cdc_sync_bit|cdc_reset_sync) clocks=5000:5000;; \
	  *) clocks="$(CLOCKS)"; f="tb/cdc_sync_bit_jitter.sv $(DIR)/cdc_reset_sync.sv $$f";; esac; \
	$(SIM) --Mdir $(BUILD)/$* --top-module tb_$$m $${d:+-GDepth=$$d} -o sim $$f > $(BUILD)/$*/build.log 2>&1 \
	  || { cat $(BUILD)/$*/build.log; exit 1; }; \
	for c in $$clocks; do $(BUILD)/$*/sim +src=$${c%:*} +dst=$${c#*:} > $(BUILD)/$*/run.log 2>&1 \
	  || { cat $(BUILD)/$*/run.log; exit 1; }; grep -v 'Verilog .finish' $(BUILD)/$*/run.log; done

# Each known fault, put in a copy, must make its bench fail.
faults:
	@./faults.sh $(DIR)
