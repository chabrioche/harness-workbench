// =================================================================================================
//  axis_fifo
//
//  FIFO for an AXI-Stream: keeps the words of the packets, with their tkeep and their tlast.
// =================================================================================================
//  Use        Between two blocks on AXI-Stream that do not have the same rhythm.
//  Not for    Two clocks: use cdc_fifo with the same fields. A stream without packets: use
//             sync_fifo.
//  Needs      sync_fifo, ram_dual_port.
//
//  Ports      A word moves on each side when tvalid and tready are both high. level is the number
//             of words inside.
//  Latency    Two cycles from a word in the empty FIFO to out_tvalid.
//  Rate       One word per cycle on each side, at the same time, without a gap.
//
//  Limits     It holds Depth words, and one more in the output register. A packet can be longer
//             than that: its first words leave before its last one comes.
//  Reset      rst_n, asserted at any time and released on an edge of clk. The words inside are
//             dropped, so the packet that was on its way is cut.
//  Timing     No path goes from one side to the other.
//
//  Left out   Tid, tdest, tuser and tstrb: add them next to tkeep if the stream has them. A way to
//             drop a whole packet.
// =================================================================================================

module axis_fifo #(
  parameter int unsigned Width = 32,  // a multiple of 8
  parameter int unsigned Depth = 16,  // 2 or more
  localparam int unsigned KeepWidth  = Width / 8,
  localparam int unsigned LevelWidth = $clog2(Depth + 2)
) (
  input  logic                  clk,
  input  logic                  rst_n,

  // The stream that comes in
  input  logic                  in_tvalid,
  output logic                  in_tready,
  input  logic [Width-1:0]      in_tdata,
  input  logic [KeepWidth-1:0]  in_tkeep,
  input  logic                  in_tlast,

  // The stream that goes out
  output logic                  out_tvalid,
  input  logic                  out_tready,
  output logic [Width-1:0]      out_tdata,
  output logic [KeepWidth-1:0]  out_tkeep,
  output logic                  out_tlast,

  // The number of words inside
  output logic [LevelWidth-1:0] level
);

  if (Width < 8 || (Width % 8) != 0) begin : g_check_width
    $error("Width must be a multiple of 8");
  end

  // The three signals of a word cross the FIFO side by side, as one wider word.
  typedef struct packed {
    logic                 last;
    logic [KeepWidth-1:0] keep;
    logic [Width-1:0]     data;
  } word_t;

  word_t in_word, out_word;

  assign in_word.last = in_tlast;
  assign in_word.keep = in_tkeep;
  assign in_word.data = in_tdata;

  assign out_tlast = out_word.last;
  assign out_tkeep = out_word.keep;
  assign out_tdata = out_word.data;

  sync_fifo #(
    .Width ($bits(in_word)),
    .Depth (Depth)
  ) u_fifo (
    .clk       (clk),
    .rst_n     (rst_n),
    .in_valid  (in_tvalid),
    .in_ready  (in_tready),
    .in_data   (in_word),
    .out_valid (out_tvalid),
    .out_ready (out_tready),
    .out_data  (out_word),
    .level     (level)
  );

endmodule
