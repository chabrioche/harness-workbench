// Makes the reset of one clock from an asynchronous reset: asserted at once, released on an edge of clk.
//
// Use:     once per clock, all from the same arst_n.
// Not for: a reset made by logic, which can glitch: put it in a register first.
// Latency: none to assert, even if clk is stopped. Stages edges of clk to release.
// Project: if it has its own reset synchronizer, it goes here.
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

  logic [Stages-1:0] chain;

  assign rst_n = chain[Stages-1];

  always_ff @(posedge clk or negedge arst_n) begin
    if (!arst_n) chain <= '0;
    else         chain <= {chain[Stages-2:0], 1'b1};
  end

endmodule
