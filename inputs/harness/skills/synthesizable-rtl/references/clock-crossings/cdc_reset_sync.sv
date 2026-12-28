// =================================================================================================
//  cdc_reset_sync
//
//  Makes the reset of one clock from an asynchronous reset: asserted at once, released on an edge
//  of clk.
// =================================================================================================
//  Use        Once per clock, all from the same arst_n.
//  Not for    A reset made by logic, which can glitch: put it in a register first.
//  Needs      None. If the project has its own reset synchronizer, it goes here.
//
//  Ports      arst_n and rst_n are both active low.
//  Latency    None to assert, even if clk is stopped. Stages edges of clk to release.
//
//  Limits     Two clocks do not leave their reset in the same instant. A block between them must
//             accept that.
//  Reset      arst_n itself.
//  Timing     The path to arst_n has no relation with clk: declare it as a false path. The
//             registers of chain stay close together.
//
//  Left out   A minimum length for the reset.
// =================================================================================================

module cdc_reset_sync #(
  parameter int unsigned Stages = 2  // 2 or more
) (
  input  logic clk,
  input  logic arst_n,
  output logic rst_n
);

  if (Stages < 2) begin : g_check_stages
    $error("Stages must be 2 or more");
  end

  // The first registers can become metastable when arst_n is released close to an edge. The others give them time to
  // settle.
  logic [Stages-1:0] chain;

  assign rst_n = chain[Stages-1];

  // The reset empties the chain at once, even without a clock. The 1 then needs Stages edges to go through it, so the
  // release always comes from the last register, on an edge of clk.
  always_ff @(posedge clk or negedge arst_n) begin
    if (!arst_n) chain <= '0;
    else         chain <= {chain[Stages-2:0], 1'b1};
  end

endmodule
