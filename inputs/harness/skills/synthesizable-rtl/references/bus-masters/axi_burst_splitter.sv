// =================================================================================================
//  axi_burst_splitter
//
//  Cuts one block of memory into bursts that AXI4 allows.
// =================================================================================================
//  Use        Inside axi_read_master and axi_write_master, or in another master that moves blocks
//             on AXI4.
//  Not for    AXI4-Lite, which has no burst.
//
//  Ports      start is taken when burst_valid is low, and starts the block. A burst is given when
//             burst_valid and burst_ready are both high. Until then, it stays stable. start_addr is
//             in bytes, and the bits inside a word are ignored.
//  Latency    One cycle from start to the first burst.
//  Rate       One burst per cycle.
//
//  Limits     A burst has MaxBurst words at most, and never crosses a multiple of 4096 bytes, as
//             AXI asks. A block of 0 word gives no burst. A block that goes past the last address
//             continues at 0.
//  Reset      rst_n, asserted at any time and released on an edge of clk. The rest of the block is
//             dropped.
//  Timing     burst_len goes through two comparisons after a register.
// =================================================================================================

module axi_burst_splitter #(
  parameter int unsigned AddrWidth  = 32,  // 13 or more
  parameter int unsigned DataWidth  = 32,  // a power of two, from 8 to 1024
  parameter int unsigned CountWidth = 16,  // of the number of words in a block, 9 or more
  parameter int unsigned MaxBurst   = 16   // in words, from 1 to 256
) (
  input  logic                  clk,
  input  logic                  rst_n,

  // The block to cut
  input  logic                  start,
  input  logic [AddrWidth-1:0]  start_addr,
  input  logic [CountWidth-1:0] start_beats,

  // Its bursts, one after the other
  output logic                  burst_valid,
  input  logic                  burst_ready,
  output logic [AddrWidth-1:0]  burst_addr,
  output logic [7:0]            burst_len  // the number of words minus one, as the bus wants it
);

  if (AddrWidth < 13) begin : g_check_addr_width
    $error("AddrWidth must be 13 or more");
  end

  if (DataWidth < 8 || DataWidth > 1024 || (DataWidth & (DataWidth - 1)) != 0) begin : g_check_data_width
    $error("DataWidth must be a power of two, from 8 to 1024");
  end

  if (CountWidth < 9) begin : g_check_count_width
    $error("CountWidth must be 9 or more");
  end

  if (MaxBurst < 1 || MaxBurst > 256) begin : g_check_max_burst
    $error("MaxBurst must be from 1 to 256");
  end

  localparam int unsigned          Bytes     = DataWidth / 8;
  localparam int unsigned          Lsb       = $clog2(Bytes);  // the bits of the address that are inside a word
  localparam logic [AddrWidth-1:0] ByteMask  = AddrWidth'(Bytes) - AddrWidth'(1);
  localparam logic [12:0]          PageBeats = 13'(4096 / Bytes);

  logic [AddrWidth-1:0]  addr;  // where the next burst starts
  logic [CountWidth-1:0] left;  // the words that no burst has taken yet

  // ---- Size of the next burst -------------------------------------------------------------------

  logic [12:0] page_left;  // the words before the next multiple of 4096 bytes
  logic [8:0]  allowed;    // what the bus accepts from this address
  logic [8:0]  beats;      // what this burst takes

  // 4096 bytes is the smallest region that AXI gives to one slave: a burst that crosses it could end in another slave.
  assign page_left = PageBeats - (13'(addr[11:0]) >> Lsb);
  assign allowed   = (page_left < 13'(MaxBurst)) ? 9'(page_left) : 9'(MaxBurst);

  assign beats     = (left < CountWidth'(allowed)) ? 9'(left) : allowed;

  assign burst_valid = (left != '0);
  assign burst_addr  = addr;
  // The bus counts from 0: a burst of one word has a length of 0.
  assign burst_len   = 8'(beats - 9'd1);

  // ---- Progress in the block --------------------------------------------------------------------

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n)                          left <= '0;
    else if (start && !burst_valid)      left <= start_beats;
    else if (burst_valid && burst_ready) left <= left - CountWidth'(beats);
  end

  // No reset: burst_valid says when to read it.
  always_ff @(posedge clk) begin
    if (start && !burst_valid)           addr <= start_addr & ~ByteMask;
    else if (burst_valid && burst_ready) addr <= addr + (AddrWidth'(beats) << Lsb);
  end

endmodule
