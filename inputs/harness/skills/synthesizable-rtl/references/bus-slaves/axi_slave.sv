// =================================================================================================
//  axi_slave
//
//  AXI4 slave: turns the bursts of the bus into accesses to a memory with one write port and one
//  read port.
// =================================================================================================
//  Use        A memory or a buffer on an AXI4 bus.
//  Not for    The registers of a block: AXI4-Lite is enough, with axil_slave.
//
//  Ports      A word is written when mem_write is high. mem_rdata gives the word of mem_raddr one
//             cycle after mem_read, and keeps it until the next mem_read, as a block RAM with an
//             enable does. The addresses are in bytes, and are the ones of a word.
//  Latency    Without wait, the first word of a read is valid two edges after its address, and the
//             response of a write one edge after its last word.
//  Rate       One word per cycle inside a burst. Between two bursts, one cycle is lost in reads,
//             and two in writes.
//
//  Limits     All the bursts of AXI4 are accepted: fixed, incrementing and wrapping, with words or
//             fewer bytes. The response is always OKAY: an address out of the memory must be
//             refused before this module.
//  Reset      aresetn, asserted at any time and released on an edge of aclk. Bursts under way are
//             dropped.
//  Timing     mem_read follows rready, and mem_write follows wvalid, without a register in between.
//
//  Left out   Awlock and arlock: an exclusive access gets OKAY, which tells the master that it is
//             not supported. The order between reads and writes: as AXI allows, a read can pass a
//             write that has no response yet. awcache, awprot, awqos and the same for reads.
// =================================================================================================

module axi_slave #(
  parameter int unsigned AddrWidth = 16,  // from 12 to 64
  parameter int unsigned DataWidth = 32,  // a power of two, from 8 to 1024
  parameter int unsigned IdWidth   = 4    // 1 or more
) (
  input  logic                   aclk,
  input  logic                   aresetn,

  // Address of the writes
  input  logic                   awvalid,
  output logic                   awready,
  input  logic [IdWidth-1:0]     awid,
  input  logic [AddrWidth-1:0]   awaddr,
  input  logic [7:0]             awlen,
  input  logic [2:0]             awsize,
  input  logic [1:0]             awburst,

  // Data of the writes
  input  logic                   wvalid,
  output logic                   wready,
  input  logic [DataWidth-1:0]   wdata,
  input  logic [DataWidth/8-1:0] wstrb,
  input  logic                   wlast,

  // Responses to the writes
  output logic                   bvalid,
  input  logic                   bready,
  output logic [IdWidth-1:0]     bid,
  output logic [1:0]             bresp,

  // Address of the reads
  input  logic                   arvalid,
  output logic                   arready,
  input  logic [IdWidth-1:0]     arid,
  input  logic [AddrWidth-1:0]   araddr,
  input  logic [7:0]             arlen,
  input  logic [2:0]             arsize,
  input  logic [1:0]             arburst,

  // Data of the reads
  output logic                   rvalid,
  input  logic                   rready,
  output logic [IdWidth-1:0]     rid,
  output logic [DataWidth-1:0]   rdata,
  output logic [1:0]             rresp,
  output logic                   rlast,

  // Write port of the memory
  output logic                   mem_write,
  output logic [AddrWidth-1:0]   mem_waddr,
  output logic [DataWidth-1:0]   mem_wdata,
  output logic [DataWidth/8-1:0] mem_wstrb,

  // Read port of the memory, which answers one cycle later
  output logic                   mem_read,
  output logic [AddrWidth-1:0]   mem_raddr,
  input  logic [DataWidth-1:0]   mem_rdata
);

  if (AddrWidth < 12 || AddrWidth > 64) begin : g_check_addr_width
    $error("AddrWidth must be from 12 to 64");
  end

  if (DataWidth < 8 || DataWidth > 1024 || (DataWidth & (DataWidth - 1)) != 0) begin : g_check_data_width
    $error("DataWidth must be a power of two, from 8 to 1024");
  end

  if (IdWidth < 1) begin : g_check_id_width
    $error("IdWidth must be 1 or more");
  end

  localparam logic [AddrWidth-1:0] ByteMask = AddrWidth'(DataWidth / 8) - AddrWidth'(1);
  localparam logic [1:0]           Okay     = 2'b00;
  localparam logic [1:0]           Fixed    = 2'b00;  // every word of the burst at the same address
  localparam logic [1:0]           Wrap     = 2'b10;  // back to the start of the block at its end

  // The address of the next word of a burst. The first address can be inside a word: the bits that this leaves at the
  // bottom are never used, as the memory gets the address of a word.
  function automatic logic [AddrWidth-1:0] next_addr(
    input logic [AddrWidth-1:0] addr,
    input logic [7:0]           len,
    input logic [2:0]           size,
    input logic [1:0]           burst
  );
    logic [AddrWidth-1:0] step;   // the bytes of one word of the burst
    logic [AddrWidth-1:0] block;  // the bits of the address that move inside a wrapping block
    logic [AddrWidth-1:0] next;

    step  = AddrWidth'(1) << size;
    // For a wrapping burst, AXI only allows 2, 4, 8 or 16 words, so that this is a mask.
    block = ((AddrWidth'(len) + AddrWidth'(1)) << size) - AddrWidth'(1);
    next  = addr + step;

    case (burst)
      Fixed:   next_addr = addr;
      Wrap:    next_addr = (addr & ~block) | (next & block);
      default: next_addr = next;
    endcase
  endfunction

  // ---- Writes -----------------------------------------------------------------------------------

  logic                 w_active;  // a burst has its address, and waits for its words
  logic [AddrWidth-1:0] w_addr;
  logic [7:0]           w_len;
  logic [2:0]           w_size;
  logic [1:0]           w_burst;

  // The identifier of a response stays in place until it is taken, so the next burst waits for that.
  assign awready = !w_active && !bvalid;
  assign wready  = w_active;

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      w_active <= 1'b0;
      bvalid   <= 1'b0;
    end else begin
      if (awvalid && awready)      w_active <= 1'b1;
      else if (mem_write && wlast) w_active <= 1'b0;

      if (mem_write && wlast) bvalid <= 1'b1;
      else if (bready)        bvalid <= 1'b0;
    end
  end

  // No reset: w_active and bvalid say when to read them.
  always_ff @(posedge aclk) begin
    if (awvalid && awready) begin
      bid     <= awid;
      w_addr  <= awaddr;
      w_len   <= awlen;
      w_size  <= awsize;
      w_burst <= awburst;
    end else if (mem_write) begin
      w_addr <= next_addr(w_addr, w_len, w_size, w_burst);
    end
  end

  // A memory accepts every address, so there is no error to give.
  assign bresp = Okay;

  assign mem_write = wvalid && wready;
  assign mem_waddr = w_addr & ~ByteMask;
  assign mem_wdata = wdata;
  assign mem_wstrb = wstrb;

  // ---- Reads ------------------------------------------------------------------------------------

  logic                 r_active;  // words of the burst are still to be read in the memory
  logic [7:0]           r_left;    // their number, minus one
  logic [IdWidth-1:0]   r_id;
  logic [AddrWidth-1:0] r_addr;
  logic [7:0]           r_len;
  logic [2:0]           r_size;
  logic [1:0]           r_burst;

  assign arready = !r_active;

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      r_active <= 1'b0;
      rvalid   <= 1'b0;
    end else begin
      if (arvalid && arready)            r_active <= 1'b1;
      else if (mem_read && r_left == '0) r_active <= 1'b0;

      if (mem_read)    rvalid <= 1'b1;
      else if (rready) rvalid <= 1'b0;
    end
  end

  // No reset: r_active says when to read them.
  always_ff @(posedge aclk) begin
    if (arvalid && arready) begin
      r_left  <= arlen;
      r_id    <= arid;
      r_addr  <= araddr;
      r_len   <= arlen;
      r_size  <= arsize;
      r_burst <= arburst;
    end else if (mem_read) begin
      r_left <= r_left - 8'd1;
      r_addr <= next_addr(r_addr, r_len, r_size, r_burst);
    end
  end

  // What goes with the word in the output register of the memory. The next burst may already have started.
  always_ff @(posedge aclk) begin
    if (mem_read) begin
      rid   <= r_id;
      rlast <= (r_left == '0);
    end
  end

  // The memory holds the word until the master takes it, so no other buffer is needed.
  assign mem_read  = r_active && (!rvalid || rready);
  assign mem_raddr = r_addr & ~ByteMask;

  assign rdata = mem_rdata;
  assign rresp = Okay;

endmodule
