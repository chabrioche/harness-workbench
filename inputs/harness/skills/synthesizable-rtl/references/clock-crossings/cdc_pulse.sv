// =================================================================================================
//  cdc_pulse
//
//  Moves an event from src_clk to dst_clk: one accepted pulse gives one pulse of one cycle of
//  dst_clk.
// =================================================================================================
//  Use        Events that are rare enough to wait for src_ready.
//  Not for    An event with data: use cdc_word. Events that come close together: count them, and
//             send the count.
//  Needs      cdc_sync_bit.
//
//  Ports      One event is accepted in each cycle where src_pulse and src_ready are both high.
//  Latency    Stages edges of dst_clk.
//  Rate       src_ready comes back about Stages + 1 edges of dst_clk, then Stages edges of src_clk,
//             after an event.
//
//  Limits     While src_ready is low, src_pulse is ignored: hold it, or the event is lost.
//  Reset      Both sides together, from the same source. With one side alone, an event can appear
//             or be lost.
//  Timing     Only single bits cross, through cdc_sync_bit: see its header.
// =================================================================================================

module cdc_pulse #(
  parameter int unsigned Stages = 2  // 2 or more
) (
  // The clock that sends
  input  logic src_clk,
  input  logic src_rst_n,
  input  logic src_pulse,
  output logic src_ready,

  // The clock that receives
  input  logic dst_clk,
  input  logic dst_rst_n,
  output logic dst_pulse
);

  // An event changes the level of req. ack takes the same level once the event has been given.
  logic req, req_dst;
  logic ack, ack_src;

  // ---- Source side ------------------------------------------------------------------------------

  // The two levels are the same again once the destination has given the event.
  assign src_ready = (req == ack_src);

  always_ff @(posedge src_clk or negedge src_rst_n) begin
    if (!src_rst_n)                  req <= 1'b0;
    else if (src_pulse && src_ready) req <= !req;
  end

  // ---- Destination side -------------------------------------------------------------------------

  // High for one cycle only: ack takes the level of req_dst on the next edge.
  assign dst_pulse = (req_dst != ack);

  always_ff @(posedge dst_clk or negedge dst_rst_n) begin
    if (!dst_rst_n) ack <= 1'b0;
    else            ack <= req_dst;
  end

  // ---- Crossing ---------------------------------------------------------------------------------

  // Only levels cross, and each one waits for the other: a pulse alone could fall between two edges of a slower clock.
  cdc_sync_bit #(.Stages(Stages)) u_req (.clk(dst_clk), .rst_n(dst_rst_n), .d(req), .q(req_dst));
  cdc_sync_bit #(.Stages(Stages)) u_ack (.clk(src_clk), .rst_n(src_rst_n), .d(ack), .q(ack_src));

endmodule
