// =================================================================================================
//  cdc_sync_bit
//
//  Brings one bit from another clock into clk.
// =================================================================================================
//  Use        A level that stays stable for more than one cycle of clk.
//  Not for    A bus, even with one instance per bit, unless it is in Gray code: use cdc_word or
//             cdc_fifo. A pulse: use cdc_pulse.
//  Needs      None. If the project has its own synchronizer cell, or an attribute that keeps the
//             registers together, it goes here.
//
//  Ports      d comes straight from a register of the other clock, with no logic in between.
//  Latency    Stages edges of clk, and one more when d changes close to an edge.
//  Rate       A change of d is seen for sure only if d then stays for more than one cycle of clk.
//
//  Limits     A level that is too short can be lost, without any sign of it.
//  Reset      rst_n, asserted at any time and released on an edge of clk. q is then ResetValue.
//  Timing     The path to d has no relation with clk: declare it as a false path. The registers of
//             chain stay close together.
// =================================================================================================

module cdc_sync_bit #(
  parameter int unsigned Stages     = 2,  // 2 or more
  parameter logic        ResetValue = 1'b0
) (
  input  logic clk,
  input  logic rst_n,
  input  logic d,
  output logic q
);

  if (Stages < 2) begin : g_check_stages
    $error("Stages must be 2 or more");
  end

  // The first register can become metastable when d changes close to an edge. Each other one gives it a cycle to
  // settle.
  logic [Stages-1:0] chain;

  assign q = chain[Stages-1];

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) chain <= {Stages{ResetValue}};
    else        chain <= {chain[Stages-2:0], d};
  end

endmodule
