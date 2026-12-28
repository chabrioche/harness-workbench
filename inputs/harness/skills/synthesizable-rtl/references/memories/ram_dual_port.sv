// =================================================================================================
//  ram_dual_port
//
//  Memory with one port that writes and another that reads, at the same time and on the same clock.
// =================================================================================================
//  Use        The memory behind axi_slave, the content of a FIFO, or a buffer that one block fills
//             and another one reads.
//  Not for    Two clocks: use cdc_fifo. Two ports that both write. A few words that are all read at
//             once: use registers.
//  Needs      None. If the project has its own memory cell, it goes here.
//
//  Ports      write writes a word, and read reads one. The addresses are the numbers of words:
//             behind axi_slave, leave out the bits of the address that are inside a word. wstrb has
//             one bit per lane of LaneWidth bits, and only the lanes at 1 are written.
//  Latency    One cycle from read to rdata, which then keeps its value until the next read.
//  Rate       One write and one read per cycle.
//
//  Limits     The addresses stay below Depth: above, a write can reach another word. Do not read a
//             word in the cycle that writes it: a simulation gives the old one, but some memories
//             give anything.
//  Reset      None: a memory that has one cannot become block RAM. The content is unknown until it
//             is written.
//  Timing     rdata comes from the register of the memory. Nothing else is in between.
//
//  Left out   A content at the start, and any check or correction of errors.
// =================================================================================================

module ram_dual_port #(
  parameter int unsigned Width     = 32,    // a multiple of LaneWidth
  parameter int unsigned Depth     = 1024,  // in words, 2 or more
  parameter int unsigned LaneWidth = 8,     // the bits that one bit of wstrb writes. For whole words only, give Width
  localparam int unsigned Lanes     = (LaneWidth < 1) ? 1 : Width / LaneWidth,
  localparam int unsigned AddrWidth = $clog2(Depth)
) (
  input  logic                 clk,

  // Write port
  input  logic                 write,
  input  logic [AddrWidth-1:0] waddr,
  input  logic [Width-1:0]     wdata,
  input  logic [Lanes-1:0]     wstrb,

  // Read port
  input  logic                 read,
  input  logic [AddrWidth-1:0] raddr,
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
    if (write) begin
      for (int unsigned i = 0; i < Lanes; i++) begin
        if (wstrb[i]) mem[waddr][i*LaneWidth +: LaneWidth] <= wdata[i*LaneWidth +: LaneWidth];
      end
    end
  end

  // The read is registered: without a clock, the memory would become registers.
  always_ff @(posedge clk) begin
    if (read) rdata <= mem[raddr];
  end

endmodule
