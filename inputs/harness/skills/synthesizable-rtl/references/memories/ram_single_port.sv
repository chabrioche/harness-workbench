// =================================================================================================
//  ram_single_port
//
//  Memory with one port, which writes or reads one word per cycle.
// =================================================================================================
//  Use        A table, a buffer or a small program memory that one block uses alone.
//  Not for    A write and a read in the same cycle: use ram_dual_port. A few words that are all
//             read at once: use registers.
//  Needs      None. If the project has its own memory cell, it goes here.
//
//  Ports      enable starts an access, and write says which one. addr is the number of a word, not
//             of a byte. wstrb has one bit per lane of LaneWidth bits, and only the lanes at 1 are
//             written.
//  Latency    One cycle from a read to rdata, which then keeps its value until the next read.
//  Rate       One access per cycle.
//
//  Limits     addr stays below Depth: above, a write can reach another word. A write does not
//             change rdata.
//  Reset      None: a memory that has one cannot become block RAM. The content is unknown until it
//             is written.
//  Timing     rdata comes from the register of the memory. Nothing else is in between.
//
//  Left out   A content at the start, and any check or correction of errors.
// =================================================================================================

module ram_single_port #(
  parameter int unsigned Width     = 32,    // a multiple of LaneWidth
  parameter int unsigned Depth     = 1024,  // in words, 2 or more
  parameter int unsigned LaneWidth = 8,     // the bits that one bit of wstrb writes. For whole words only, give Width
  localparam int unsigned Lanes     = (LaneWidth < 1) ? 1 : Width / LaneWidth,
  localparam int unsigned AddrWidth = $clog2(Depth)
) (
  input  logic                 clk,

  input  logic                 enable,
  input  logic                 write,
  input  logic [AddrWidth-1:0] addr,
  input  logic [Width-1:0]     wdata,
  input  logic [Lanes-1:0]     wstrb,
  output logic [Width-1:0]     rdata
);

  if (LaneWidth < 1 || Width < LaneWidth || (Width % LaneWidth) != 0) begin : g_check_width
    $error("Width must be a multiple of LaneWidth");
  end

  if (Depth < 2) begin : g_check_depth
    $error("Depth must be 2 or more");
  end

  // No reset, neither here nor on rdata: a memory that has one cannot become block RAM.
  logic [Width-1:0] mem [Depth];

  always_ff @(posedge clk) begin
    if (enable && write) begin
      for (int unsigned i = 0; i < Lanes; i++) begin
        if (wstrb[i]) mem[addr][i*LaneWidth +: LaneWidth] <= wdata[i*LaneWidth +: LaneWidth];
      end
    end
  end

  // The read is registered: without a clock, the memory would become registers.
  always_ff @(posedge clk) begin
    if (enable && !write) rdata <= mem[addr];
  end

endmodule
