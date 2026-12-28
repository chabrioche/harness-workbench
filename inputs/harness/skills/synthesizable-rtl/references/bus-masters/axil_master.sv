// =================================================================================================
//  axil_master
//
//  AXI4-Lite master: turns the accesses of a register port into transfers on the bus.
// =================================================================================================
//  Use        Logic that reads and writes registers on an AXI4-Lite bus. Behind apb_slave,
//             axil_slave or ahbl_slave, it makes a bridge from their bus to AXI4-Lite.
//  Not for    Moving blocks of data: use axi_read_master and axi_write_master.
//
//  Ports      Hold reg_req high, with the rest stable, until reg_ready. The access takes place in
//             that cycle, and only then: read reg_rdata and reg_error in it. reg_addr is in bytes,
//             and is the one of a word.
//  Latency    None added. The access ends in the cycle of the response.
//  Rate       One access at a time: the next one starts after the response.
//
//  Limits     SLVERR and DECERR give reg_error. A slave that never answers blocks the port for
//             ever.
//  Reset      aresetn, asserted at any time and released on an edge of aclk. Hold reg_req low
//             during it.
//  Timing     The bus follows the register port, and the register port follows the bus, without a
//             register in between.
//
//  Left out   Awprot and arprot, to tie to 3'b000.
// =================================================================================================

module axil_master #(
  parameter int unsigned AddrWidth = 32,  // 4 or more
  parameter int unsigned DataWidth = 32   // 32 or 64
) (
  input  logic                   aclk,
  input  logic                   aresetn,

  // Register port: an access takes place in the cycle where reg_req and reg_ready are both high
  input  logic                   reg_req,
  input  logic                   reg_write,
  input  logic [AddrWidth-1:0]   reg_addr,
  input  logic [DataWidth-1:0]   reg_wdata,
  input  logic [DataWidth/8-1:0] reg_wstrb,
  output logic                   reg_ready,
  output logic [DataWidth-1:0]   reg_rdata,
  output logic                   reg_error,

  // Address of the writes
  output logic                   awvalid,
  input  logic                   awready,
  output logic [AddrWidth-1:0]   awaddr,

  // Data of the writes
  output logic                   wvalid,
  input  logic                   wready,
  output logic [DataWidth-1:0]   wdata,
  output logic [DataWidth/8-1:0] wstrb,

  // Responses to the writes
  input  logic                   bvalid,
  output logic                   bready,
  input  logic [1:0]             bresp,

  // Address of the reads
  output logic                   arvalid,
  input  logic                   arready,
  output logic [AddrWidth-1:0]   araddr,

  // Data of the reads
  input  logic                   rvalid,
  output logic                   rready,
  input  logic [DataWidth-1:0]   rdata,
  input  logic [1:0]             rresp
);

  if (DataWidth != 32 && DataWidth != 64) begin : g_check_data_width
    $error("DataWidth must be 32 or 64");
  end

  if (AddrWidth < 4) begin : g_check_addr_width
    $error("AddrWidth must be 4 or more");
  end

  // SLVERR and DECERR, the two errors of AXI, have this bit of the response at 1. OKAY has it at 0.
  localparam int unsigned ErrorBit = 1;

  // What the slave has already taken. The address and the data of a write leave together, but the slave takes them in
  // the order that it wants.
  logic aw_done, w_done, ar_done;

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      aw_done <= 1'b0;
      w_done  <= 1'b0;
      ar_done <= 1'b0;
    end else if (reg_ready) begin
      aw_done <= 1'b0;
      w_done  <= 1'b0;
      ar_done <= 1'b0;
    end else begin
      if (awvalid && awready) aw_done <= 1'b1;
      if (wvalid && wready)   w_done  <= 1'b1;
      if (arvalid && arready) ar_done <= 1'b1;
    end
  end

  // ---- Writes -----------------------------------------------------------------------------------

  assign awvalid = reg_req && reg_write && !aw_done;
  assign awaddr  = reg_addr;

  assign wvalid = reg_req && reg_write && !w_done;
  assign wdata  = reg_wdata;
  assign wstrb  = reg_wstrb;

  // One access at a time: nothing else can answer once its request has been taken.
  assign bready = aw_done && w_done;

  // ---- Reads ------------------------------------------------------------------------------------

  assign arvalid = reg_req && !reg_write && !ar_done;
  assign araddr  = reg_addr;

  assign rready = ar_done;

  // ---- Answer -----------------------------------------------------------------------------------

  // The register port keeps the access stable until here, so nothing of it is stored in this module.
  assign reg_ready = (bvalid && bready) || (rvalid && rready);
  assign reg_rdata = rdata;
  assign reg_error = reg_write ? bresp[ErrorBit] : rresp[ErrorBit];

endmodule
