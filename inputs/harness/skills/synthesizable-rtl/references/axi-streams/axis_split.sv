// =================================================================================================
//  axis_split
//
//  Shares one AXI-Stream between several outputs: each packet goes to the one that its tdest
//  chooses.
// =================================================================================================
//  Use        One source of packets for several blocks, such as the channels of a link.
//  Not for    The same packet for several blocks.
//
//  Ports      Each output signal has one line per stream, the number 0 at the bottom. A word moves
//             when tvalid and tready are both high. in_tdest is the number of the output, and stays
//             the same for a whole packet.
//  Latency    None: a word crosses in the cycle where it comes.
//  Rate       One word per cycle.
//
//  Limits     A word whose tdest has no output is taken and dropped, and dropped is high in this
//             cycle. An output that is not ready stops the words that come behind, even for the
//             others.
//  Reset      None, nor a clock, as there is no register.
//  Timing     The outputs follow the input, and in_tready follows the tready of the outputs,
//             without a register in between. If it is too slow, put a skid_buffer before.
//
//  Left out   Tid, tuser and tstrb.
// =================================================================================================

module axis_split #(
  parameter int unsigned Outputs   = 2,   // 1 or more
  parameter int unsigned Width     = 32,  // a multiple of 8
  parameter int unsigned DestWidth = 4,   // enough for Outputs - 1
  localparam int unsigned KeepWidth = Width / 8
) (
  // The stream that comes in, and the number of its output
  input  logic                              in_tvalid,
  output logic                              in_tready,
  input  logic [Width-1:0]                  in_tdata,
  input  logic [KeepWidth-1:0]              in_tkeep,
  input  logic                              in_tlast,
  input  logic [DestWidth-1:0]              in_tdest,
  output logic                              dropped,

  // The streams that go out, the number 0 at the bottom
  output logic [Outputs-1:0]                out_tvalid,
  input  logic [Outputs-1:0]                out_tready,
  output logic [Outputs-1:0][Width-1:0]     out_tdata,
  output logic [Outputs-1:0][KeepWidth-1:0] out_tkeep,
  output logic [Outputs-1:0]                out_tlast
);

  if (Outputs < 1 || DestWidth < 1 || $clog2(Outputs) > DestWidth) begin : g_check_outputs
    $error("Outputs must be 1 or more, and DestWidth must be enough for all of them");
  end

  if (Width < 8 || (Width % 8) != 0) begin : g_check_width
    $error("Width must be a multiple of 8");
  end

  logic [Outputs-1:0] chosen;  // one bit at most

  always_comb begin
    for (int unsigned i = 0; i < Outputs; i++) chosen[i] = (in_tdest == DestWidth'(i));
  end

  assign out_tvalid = in_tvalid ? chosen : '0;
  // Every output has the word. Only tvalid says which one must take it.
  assign out_tdata  = {Outputs{in_tdata}};
  assign out_tkeep  = {Outputs{in_tkeep}};
  assign out_tlast  = {Outputs{in_tlast}};

  // Without an output, waiting for a tready would stop the stream for ever.
  assign in_tready = ((chosen & out_tready) != '0) || (chosen == '0);
  assign dropped   = in_tvalid && (chosen == '0);

endmodule
