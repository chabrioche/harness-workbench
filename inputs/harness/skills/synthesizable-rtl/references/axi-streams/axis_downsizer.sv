// =================================================================================================
//  axis_downsizer
//
//  Makes an AXI-Stream narrower: cuts each wide word into several narrow ones.
// =================================================================================================
//  Use        From a wide block, such as the read side of a DMA, to a narrow one, such as a serial
//             port.
//  Not for    Two widths that are not a multiple of each other.
//
//  Ports      A word moves on each side when tvalid and tready are both high. The lowest bytes of
//             the wide word leave first.
//  Latency    One cycle from a wide word to its first narrow one.
//  Rate       One narrow word per cycle, without a gap between two wide words.
//
//  Limits     The narrow words above the last byte to keep are not sent. A wide word without any
//             byte to keep gives one narrow word without any, so that its tlast is not lost.
//  Reset      rst_n, asserted at any time and released on an edge of clk. The words inside are
//             dropped.
//  Timing     in_tready follows out_tready without a register in between. If it is too slow, put a
//             skid_buffer before.
//
//  Left out   Tid, tdest, tuser and tstrb.
// =================================================================================================

module axis_downsizer #(
  parameter int unsigned OutWidth = 8,  // a multiple of 8
  parameter int unsigned Ratio    = 4,  // the narrow words in a wide one, 2 or more
  localparam int unsigned OutKeep = OutWidth / 8,
  localparam int unsigned InWidth = OutWidth * Ratio,
  localparam int unsigned InKeep  = OutKeep * Ratio
) (
  input  logic                clk,
  input  logic                rst_n,

  // The stream that comes in
  input  logic                in_tvalid,
  output logic                in_tready,
  input  logic [InWidth-1:0]  in_tdata,
  input  logic [InKeep-1:0]   in_tkeep,
  input  logic                in_tlast,

  // The stream that goes out
  output logic                out_tvalid,
  input  logic                out_tready,
  output logic [OutWidth-1:0] out_tdata,
  output logic [OutKeep-1:0]  out_tkeep,
  output logic                out_tlast
);

  if (OutWidth < 8 || (OutWidth % 8) != 0) begin : g_check_width
    $error("OutWidth must be a multiple of 8");
  end

  if (Ratio < 2) begin : g_check_ratio
    $error("Ratio must be 2 or more");
  end

  // The wide word moves down by one narrow word each time, so the next one to send is always at the bottom.
  logic [InWidth-1:0] data;
  logic [InKeep-1:0]  keep;
  logic               last;

  logic ends;  // the narrow word at the bottom is the last one to send
  logic take;  // a wide word comes in

  // Nothing to keep above the bottom: the empty words of the end of a packet are not sent.
  assign ends = ((keep >> OutKeep) == '0);

  // The next wide word comes in the cycle where the last narrow one leaves, so there is no gap.
  assign in_tready = !out_tvalid || (out_tready && ends);
  assign take      = in_tvalid && in_tready;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n)                  out_tvalid <= 1'b0;
    else if (take)               out_tvalid <= 1'b1;
    else if (out_tready && ends) out_tvalid <= 1'b0;
  end

  // No reset: out_tvalid says when to read them.
  always_ff @(posedge clk) begin
    if (take) begin
      data <= in_tdata;
      keep <= in_tkeep;
      last <= in_tlast;
    end else if (out_tready) begin
      data <= data >> OutWidth;
      keep <= keep >> OutKeep;
    end
  end

  assign out_tdata = data[OutWidth-1:0];
  assign out_tkeep = keep[OutKeep-1:0];
  assign out_tlast = last && ends;

endmodule
