// Asserts the reset at once, and releases it on an edge of clk.
module mmr_rst_sync (
  input  logic clk,
  input  logic arst_n,
  output logic rst_n
);

  logic meta;

  always_ff @(posedge clk or negedge arst_n) begin
    if (!arst_n) begin
      meta  <= 1'b0;
      rst_n <= 1'b0;
    end else begin
      meta  <= 1'b1;
      rst_n <= meta;
    end
  end

endmodule
