// =================================================================================================
//  axil_slave
//
//  AXI4-Lite slave: turns the reads and the writes of the bus into accesses on one register port.
// =================================================================================================
//  Use        The registers of a block on an AXI4-Lite bus. Connect block_regs, an AXI4-Lite,
//             AHB-Lite or APB master to make a bridge, or your own logic to the register port.
//  Not for    AXI4 with bursts or identifiers: use axi_slave.
//
//  Ports      reg_req stays high, with the rest stable, until reg_ready. The access takes place in
//             that cycle, and only then: reg_rdata and reg_error are read in it. The addresses are
//             in bytes, and the bits inside a word are ignored. The address and the data of a write
//             come in any order.
//  Latency    Without wait, the response is valid two edges after the address.
//  Rate       One write and one read every two cycles at best, on a port that they share.
//
//  Limits     reg_error gives SLVERR, and OKAY otherwise. When a read and a write wait together,
//             they take turns. As AXI allows, a read can pass a write whose response has not been
//             given.
//  Reset      aresetn, asserted at any time and released on an edge of aclk. Transfers under way
//             are dropped.
//  Timing     Every output of the bus comes from a register. The register port goes through one
//             choice after them.
//
//  Left out   Awprot and arprot. Check them here if the block has protected registers.
// =================================================================================================

module axil_slave #(
  parameter int unsigned AddrWidth = 12,  // 4 or more
  parameter int unsigned DataWidth = 32   // 32 or 64
) (
  input  logic                   aclk,
  input  logic                   aresetn,

  // Address of the writes
  input  logic                   awvalid,
  output logic                   awready,
  input  logic [AddrWidth-1:0]   awaddr,

  // Data of the writes
  input  logic                   wvalid,
  output logic                   wready,
  input  logic [DataWidth-1:0]   wdata,
  input  logic [DataWidth/8-1:0] wstrb,

  // Responses to the writes
  output logic                   bvalid,
  input  logic                   bready,
  output logic [1:0]             bresp,

  // Address of the reads
  input  logic                   arvalid,
  output logic                   arready,
  input  logic [AddrWidth-1:0]   araddr,

  // Data of the reads
  output logic                   rvalid,
  input  logic                   rready,
  output logic [DataWidth-1:0]   rdata,
  output logic [1:0]             rresp,

  // Register port: an access takes place in the cycle where reg_req and reg_ready are both high
  output logic                   reg_req,
  output logic                   reg_write,
  output logic [AddrWidth-1:0]   reg_addr,
  output logic [DataWidth-1:0]   reg_wdata,
  output logic [DataWidth/8-1:0] reg_wstrb,
  input  logic                   reg_ready,
  input  logic [DataWidth-1:0]   reg_rdata,
  input  logic                   reg_error
);

  if (DataWidth != 32 && DataWidth != 64) begin : g_check_data_width
    $error("DataWidth must be 32 or 64");
  end

  if (AddrWidth < 4) begin : g_check_addr_width
    $error("AddrWidth must be 4 or more");
  end

  localparam logic [AddrWidth-1:0] ByteMask = AddrWidth'(DataWidth / 8) - AddrWidth'(1);
  localparam logic [1:0]           Okay     = 2'b00;
  localparam logic [1:0]           SlvErr   = 2'b10;

  // Each channel has a place for one transfer, which is ready as long as it is empty. No ready depends on a valid or on
  // another channel, so the master can send the address and the data of a write in the order that it wants.
  logic                   aw_full, w_full, ar_full;
  logic [AddrWidth-1:0]   aw_addr, ar_addr;
  logic [DataWidth-1:0]   w_data;
  logic [DataWidth/8-1:0] w_strb;

  // ---- Choice of the access ---------------------------------------------------------------------

  logic       write_waits, read_waits;  // all that the access needs is there
  logic       write_done, read_done;    // the access takes place in this cycle
  logic       locked;                   // the access of the previous cycle still waits for reg_ready
  logic       locked_write;             // and it is a write
  logic [1:0] response;

  // Without a free place for its response, an access does not start: once shown, reg_req can never be withdrawn.
  assign write_waits = aw_full && w_full && !bvalid;
  assign read_waits  = ar_full && !rvalid;

  // A write goes first. Its response then takes the place for one cycle at least, so a read that waits comes next.
  // Without locked, a write that arrives would take the port from a read that waits for reg_ready.
  assign reg_req   = write_waits || read_waits;
  assign reg_write = locked ? locked_write : write_waits;
  assign reg_addr  = (reg_write ? aw_addr : ar_addr) & ~ByteMask;
  assign reg_wdata = w_data;
  assign reg_wstrb = reg_write ? w_strb : '0;

  assign write_done = reg_req && reg_ready && reg_write;
  assign read_done  = reg_req && reg_ready && !reg_write;

  assign response = reg_error ? SlvErr : Okay;

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      locked       <= 1'b0;
      locked_write <= 1'b0;
    end else begin
      locked       <= reg_req && !reg_ready;
      locked_write <= reg_write;
    end
  end

  // The registers of data below have no reset: nobody reads them before the full or the valid that goes with them.

  // ---- Writes -----------------------------------------------------------------------------------

  assign awready = !aw_full;
  assign wready  = !w_full;

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      aw_full <= 1'b0;
      w_full  <= 1'b0;
      bvalid  <= 1'b0;
    end else begin
      if (awvalid && awready) aw_full <= 1'b1;
      else if (write_done)    aw_full <= 1'b0;

      if (wvalid && wready) w_full <= 1'b1;
      else if (write_done)  w_full <= 1'b0;

      if (write_done)  bvalid <= 1'b1;
      else if (bready) bvalid <= 1'b0;
    end
  end

  always_ff @(posedge aclk) begin
    if (awvalid && awready) aw_addr <= awaddr;

    if (wvalid && wready) begin
      w_data <= wdata;
      w_strb <= wstrb;
    end

    if (write_done) bresp <= response;
  end

  // ---- Reads ------------------------------------------------------------------------------------

  assign arready = !ar_full;

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      ar_full <= 1'b0;
      rvalid  <= 1'b0;
    end else begin
      if (arvalid && arready) ar_full <= 1'b1;
      else if (read_done)     ar_full <= 1'b0;

      if (read_done)   rvalid <= 1'b1;
      else if (rready) rvalid <= 1'b0;
    end
  end

  always_ff @(posedge aclk) begin
    if (arvalid && arready) ar_addr <= araddr;

    if (read_done) begin
      rdata <= reg_rdata;
      rresp <= response;
    end
  end

endmodule
