# make lint, make synth, make sim, make sim-fifo for one bench only.
# Needs Verilator 5 or later, and Yosys.

VERILATOR ?= verilator
YOSYS     ?= yosys
BUILD     := build

RTL     := rtl/mmr_pkg.sv $(filter-out rtl/mmr_pkg.sv,$(sort $(wildcard rtl/*.sv)))
BENCHES := $(patsubst tb/tb_%.sv,%,$(sort $(wildcard tb/tb_*.sv)))

.PHONY: all lint synth sim clean $(addprefix sim-,$(BENCHES))

all: lint synth sim

lint:
	$(VERILATOR) --lint-only -Wall --top-module mmr_top $(RTL)

# The size on an ECP5. The whole log is in build/synth.log.
synth:
	@mkdir -p $(BUILD)
	@$(YOSYS) -q -l $(BUILD)/synth.log -p "read_verilog -sv $(RTL); synth_ecp5 -top mmr_top; check -assert; tee -o $(BUILD)/synth.txt stat"
	@cat $(BUILD)/synth.txt

sim: $(addprefix sim-,$(BENCHES))

$(addprefix sim-,$(BENCHES)): sim-%:
	@mkdir -p $(BUILD)
	@$(VERILATOR) --binary --timing --assert -Wno-fatal -Wno-lint -Wno-style -Wno-TIMESCALEMOD \
	  -j 0 -CFLAGS -O0 --Mdir $(BUILD)/$* --top-module tb_$* -o tb_$* $(RTL) tb/tb_$*.sv > $(BUILD)/$*.log 2>&1 \
	  || { cat $(BUILD)/$*.log; exit 1; }
	@$(BUILD)/$*/tb_$*

clean:
	rm -rf $(BUILD)
