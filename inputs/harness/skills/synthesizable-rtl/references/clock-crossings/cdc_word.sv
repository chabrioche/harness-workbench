// =================================================================================================
//  cdc_word
//
//  Moves one word at a time from src_clk to dst_clk, with all its bits together.
// =================================================================================================
//  Use        A setting, a status or a count, sent now and then.
//  Not for    A stream: use cdc_fifo.
//  Needs      cdc_sync_bit.
//
//  Ports      A word moves on each side when valid and ready are both high. Once dst_valid is high,
//             it stays high and dst_data stays stable until dst_ready.
//  Latency    Stages edges of dst_clk.
//  Rate       The next word waits for about Stages + 1 edges of each clock.
//
//  Limits     While a word is on its way, src_ready is low: the next one waits, and nothing is
//             lost.
//  Reset      Both sides together, from the same source. With one side alone, a word can appear or
//             be lost.
//  Timing     dst_data comes from registers of src_clk that do not move while dst_valid is high.
//             Constrain the delay of this path below Stages periods of dst_clk: a plain false path
//             does not check it.
// =================================================================================================

module cdc_word #(
  parameter int unsigned Width  = 8,  // 1 or more
  parameter int unsigned Stages = 2   // 2 or more
) (
  // The clock that sends
  input  logic             src_clk,
  input  logic             src_rst_n,
  input  logic             src_valid,
  output logic             src_ready,
  input  logic [Width-1:0] src_data,

  // The clock that receives
  input  logic             dst_clk,
  input  logic             dst_rst_n,
  output logic             dst_valid,
  input  logic             dst_ready,
  output logic [Width-1:0] dst_data
);

  if (Width < 1) begin : g_check_width
    $error("Width must be 1 or more");
  end

  // A new word changes the level of req. ack takes the same level once the word has been read.
  logic             req, req_dst;
  logic             ack, ack_src;
  logic [Width-1:0] data;

  // ---- Source side ------------------------------------------------------------------------------

  // The two levels are the same again once the destination has read the word.
  assign src_ready = (req == ack_src);

  always_ff @(posedge src_clk or negedge src_rst_n) begin
    if (!src_rst_n)                  req <= 1'b0;
    else if (src_valid && src_ready) req <= !req;
  end

  // No reset: dst_valid says when to read it.
  always_ff @(posedge src_clk) begin
    if (src_valid && src_ready) data <= src_data;
  end

  // ---- Destination side -------------------------------------------------------------------------

  // req arrives after the synchronizer, so data has been stable for a while when dst_valid goes high.
  assign dst_valid = (req_dst != ack);
  assign dst_data  = data;

  always_ff @(posedge dst_clk or negedge dst_rst_n) begin
    if (!dst_rst_n)                  ack <= 1'b0;
    else if (dst_valid && dst_ready) ack <= req_dst;
  end

  // ---- Crossing ---------------------------------------------------------------------------------

  // data has no synchronizer: it does not move between the two levels, and only req and ack cross.
  cdc_sync_bit #(.Stages(Stages)) u_req (.clk(dst_clk), .rst_n(dst_rst_n), .d(req), .q(req_dst));
  cdc_sync_bit #(.Stages(Stages)) u_ack (.clk(src_clk), .rst_n(src_rst_n), .d(ack), .q(ack_src));

endmodule
