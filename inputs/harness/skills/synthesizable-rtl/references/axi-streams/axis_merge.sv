// =================================================================================================
//  axis_merge
//
//  Joins several AXI-Streams into one, a whole packet at a time.
// =================================================================================================
//  Use        Several blocks that send packets to the same one, such as a DMA or a link.
//  Not for    Streams without tlast: the first one would keep the output for ever.
//  Needs      round_robin_arbiter.
//
//  Ports      Each input signal has one line per stream, the number 0 at the bottom. A word moves
//             when tvalid and tready are both high.
//  Latency    None: a word crosses in the cycle where it comes, if its stream has the output.
//  Rate       One word per cycle, without a gap between two packets.
//
//  Limits     The streams that have a packet take turns. A stream that stops in the middle of a
//             packet keeps the output, and the others wait.
//  Reset      rst_n, asserted at any time and released on an edge of clk, together with the
//             senders: the rest of a packet would be taken for a new one.
//  Timing     The output follows the inputs, and the tready follow out_tready, without a register
//             in between. If it is too slow, put a skid_buffer after.
//
//  Left out   The number of the stream that a packet comes from. tid, tdest, tuser and tstrb.
// =================================================================================================

module axis_merge #(
  parameter int unsigned Inputs = 2,   // 1 or more
  parameter int unsigned Width  = 32,  // a multiple of 8
  localparam int unsigned KeepWidth = Width / 8
) (
  input  logic                             clk,
  input  logic                             rst_n,

  // The streams that come in, the number 0 at the bottom
  input  logic [Inputs-1:0]                in_tvalid,
  output logic [Inputs-1:0]                in_tready,
  input  logic [Inputs-1:0][Width-1:0]     in_tdata,
  input  logic [Inputs-1:0][KeepWidth-1:0] in_tkeep,
  input  logic [Inputs-1:0]                in_tlast,

  // The stream that goes out
  output logic                             out_tvalid,
  input  logic                             out_tready,
  output logic [Width-1:0]                 out_tdata,
  output logic [KeepWidth-1:0]             out_tkeep,
  output logic                             out_tlast
);

  if (Inputs < 1) begin : g_check_inputs
    $error("Inputs must be 1 or more");
  end

  if (Width < 8 || (Width % 8) != 0) begin : g_check_width
    $error("Width must be a multiple of 8");
  end

  // ---- Choice of the stream ---------------------------------------------------------------------

  logic              in_packet;  // a packet has started and has not ended
  logic [Inputs-1:0] owner;      // its stream
  logic [Inputs-1:0] request;
  logic [Inputs-1:0] grant;
  logic              move;       // a word leaves in this cycle

  assign move = out_tvalid && out_tready;

  // Inside a packet, only its stream can ask, even in a cycle where it has no word.
  assign request = in_packet ? owner : in_tvalid;

  round_robin_arbiter #(
    .Requests (Inputs)
  ) u_arbiter (
    .clk     (clk),
    .rst_n   (rst_n),
    .request (request),
    .grant   (grant),
    .accept  (move && out_tlast)
  );

  // The owner is known from the first word of a packet, and changes only after the last one.
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      in_packet <= 1'b0;
      owner     <= '0;
    end else if (move) begin
      in_packet <= !out_tlast;
      owner     <= grant;
    end
  end

  // ---- Words ------------------------------------------------------------------------------------

  assign in_tready = out_tready ? grant : '0;

  // At most one bit is high in grant, so the last assignment of the loop is the only one.
  always_comb begin
    out_tvalid = 1'b0;
    out_tdata  = '0;
    out_tkeep  = '0;
    out_tlast  = 1'b0;

    for (int unsigned i = 0; i < Inputs; i++) begin
      if (grant[i]) begin
        out_tvalid = in_tvalid[i];
        out_tdata  = in_tdata[i];
        out_tkeep  = in_tkeep[i];
        out_tlast  = in_tlast[i];
      end
    end
  end

endmodule
