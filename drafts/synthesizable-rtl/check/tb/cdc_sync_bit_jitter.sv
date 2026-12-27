`timescale 1ns / 1ps
// Takes the place of cdc_sync_bit in the benches. When d has changed less than Window before an edge of clk, the first
// register takes the old or the new value at random, as in the hardware. No clock of the benches is faster than Window.
module cdc_sync_bit #(
  parameter int unsigned Stages     = 2,
  parameter logic        ResetValue = 1'b0
) (
  input  logic clk,
  input  logic rst_n,
  input  logic d,
  output logic q
);

  localparam realtime Window = 2.5ns;

  logic              d_late;
  logic [Stages-1:0] chain;

  assign q = chain[Stages-1];

  initial d_late = ResetValue;
  always @(d) d_late <= #(Window) d;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) chain <= {Stages{ResetValue}};
    else        chain <= {chain[Stages-2:0], ($urandom_range(1) == 1) ? d : d_late};
  end

endmodule
