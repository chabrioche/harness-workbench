// =================================================================================================
//  axis_upsizer
//
//  Makes an AXI-Stream wider: puts several narrow words together in one wide word.
// =================================================================================================
//  Use        From a narrow block, such as a serial port, to a wide one, such as the write side of
//             a DMA.
//  Not for    Two widths that are not a multiple of each other.
//
//  Ports      A word moves on each side when tvalid and tready are both high. The first narrow word
//             goes to the lowest bytes of the wide one.
//  Latency    One cycle from the last narrow word of a wide one to out_tvalid.
//  Rate       One narrow word per cycle, without a gap.
//
//  Limits     A packet always starts at the bottom of a wide word. When it ends before the top, the
//             bytes that are missing have their tkeep at 0, and their data has no meaning.
//  Reset      rst_n, asserted at any time and released on an edge of clk. The words inside are
//             dropped.
//  Timing     in_tready follows out_tready without a register in between. If it is too slow, put a
//             skid_buffer after.
//
//  Left out   Tid, tdest, tuser and tstrb.
// =================================================================================================

module axis_upsizer #(
  parameter int unsigned InWidth = 8,  // a multiple of 8
  parameter int unsigned Ratio   = 4,  // the narrow words in a wide one, 2 or more
  localparam int unsigned InKeep   = InWidth / 8,
  localparam int unsigned OutWidth = InWidth * Ratio,
  localparam int unsigned OutKeep  = InKeep * Ratio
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

  if (InWidth < 8 || (InWidth % 8) != 0) begin : g_check_width
    $error("InWidth must be a multiple of 8");
  end

  if (Ratio < 2) begin : g_check_ratio
    $error("Ratio must be 2 or more");
  end

  // At least 1, so that a refused Ratio gives the message above, and not an error on a width.
  localparam int unsigned          LaneWidth = (Ratio < 2) ? 1 : $clog2(Ratio);
  localparam logic [LaneWidth-1:0] LastLane  = LaneWidth'(Ratio - 1);

  logic [LaneWidth-1:0] lane;  // the place of the next narrow word
  logic                 take;  // a narrow word comes in
  logic                 ends;  // it is the last one of the wide word

  // While the wide word waits, there is no place for another one.
  assign in_tready = !out_tvalid || out_tready;

  assign take = in_tvalid && in_tready;
  assign ends = in_tlast || (lane == LastLane);

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      lane       <= '0;
      out_tvalid <= 1'b0;
    end else begin
      if (take) lane <= ends ? '0 : lane + LaneWidth'(1);

      if (take)            out_tvalid <= ends;
      else if (out_tready) out_tvalid <= 1'b0;
    end
  end

  // No reset: out_tvalid says when to read them.
  always_ff @(posedge clk) begin
    if (take) begin
      out_tlast <= in_tlast;

      // The first word also clears the others, in case the packet ends before the top.
      if (lane == '0) out_tkeep <= OutKeep'(in_tkeep);
      else            out_tkeep[lane*InKeep +: InKeep] <= in_tkeep;

      out_tdata[lane*InWidth +: InWidth] <= in_tdata;
    end
  end

endmodule
