// =================================================================================================
//  skid_buffer
//
//  Buffer of two words that cuts every combinational path between the two sides of a valid and
//  ready handshake.
// =================================================================================================
//  Use        A handshake too slow for the clock, such as one channel of an AXI bus or a stream
//             between two blocks.
//  Not for    Storage: it holds two words. From one clock to another: use cdc_fifo.
//
//  Ports      A word moves on each side when valid and ready are both high. Once out_valid is high,
//             it stays high and out_data stays stable until out_ready.
//  Latency    One cycle.
//  Rate       One word per cycle, without a gap, even just after a stop.
//
//  Limits     Full, in_ready is low and nothing is lost.
//  Reset      rst_n, asserted at any time and released on an edge of clk. The words inside are
//             dropped.
//  Timing     Every output comes from a register.
// =================================================================================================

module skid_buffer #(
  parameter int unsigned Width = 8  // 1 or more
) (
  input  logic             clk,
  input  logic             rst_n,

  // The words that come in
  input  logic             in_valid,
  output logic             in_ready,
  input  logic [Width-1:0] in_data,

  // The words that go out
  output logic             out_valid,
  input  logic             out_ready,
  output logic [Width-1:0] out_data
);

  if (Width < 1) begin : g_check_width
    $error("Width must be 1 or more");
  end

  // in_ready is a register, so the sender learns one cycle late that the output has stopped. The word that it sends in
  // that cycle goes to the spare place.
  logic             spare_full;
  logic [Width-1:0] spare_data;

  logic take;  // a word comes in
  logic free;  // the output register can change

  assign in_ready = !spare_full;

  assign take = in_valid && in_ready;
  // The output register is empty, or its word leaves in this cycle.
  assign free = !out_valid || out_ready;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      out_valid  <= 1'b0;
      spare_full <= 1'b0;
    end else if (free) begin
      out_valid  <= spare_full || take;
      spare_full <= 1'b0;
    end else if (take) begin
      spare_full <= 1'b1;
    end
  end

  // No reset: out_valid and spare_full say when to read them.
  always_ff @(posedge clk) begin
    if (free) out_data <= spare_full ? spare_data : in_data;

    // Written each time, even when the word also goes to the output: spare_full alone says if it counts.
    if (take) spare_data <= in_data;
  end

endmodule
