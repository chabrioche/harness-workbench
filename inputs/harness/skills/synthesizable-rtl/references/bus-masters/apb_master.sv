// =================================================================================================
//  apb_master
//
//  APB master (APB3 and APB4): turns the accesses of a register port into transfers on the bus.
// =================================================================================================
//  Use        Logic that reads and writes the registers of an APB block. Behind apb_slave,
//             axil_slave or ahbl_slave, it makes a bridge from their bus to APB.
//  Not for    Several masters on one APB bus, which APB does not have.
//
//  Ports      Hold reg_req high, with the rest stable, until reg_ready. The access takes place in
//             that cycle, and only then: read reg_rdata and reg_error in it. reg_addr is in bytes,
//             and is the one of a word.
//  Latency    Without wait, the two cycles of APB, and nothing more.
//  Rate       One access every two cycles at best.
//
//  Limits     pslverr gives reg_error. A slave that never raises pready blocks the port for ever.
//  Reset      presetn, asserted at any time and released on an edge of pclk. Hold reg_req low
//             during it.
//  Timing     The bus follows the register port, and the register port follows the bus, without a
//             register in between.
//
//  Left out   Pprot, to tie to 3'b000. The choice of psel between several slaves, to decode from
//             paddr.
// =================================================================================================

module apb_master #(
  parameter int unsigned AddrWidth = 12,  // from 3 to 32
  parameter int unsigned DataWidth = 32   // 8, 16 or 32
) (
  input  logic                   pclk,
  input  logic                   presetn,

  // Register port: an access takes place in the cycle where reg_req and reg_ready are both high
  input  logic                   reg_req,
  input  logic                   reg_write,
  input  logic [AddrWidth-1:0]   reg_addr,
  input  logic [DataWidth-1:0]   reg_wdata,
  input  logic [DataWidth/8-1:0] reg_wstrb,
  output logic                   reg_ready,
  output logic [DataWidth-1:0]   reg_rdata,
  output logic                   reg_error,

  // APB
  output logic                   psel,
  output logic                   penable,
  output logic                   pwrite,
  output logic [AddrWidth-1:0]   paddr,
  output logic [DataWidth-1:0]   pwdata,
  output logic [DataWidth/8-1:0] pstrb,
  input  logic                   pready,
  input  logic [DataWidth-1:0]   prdata,
  input  logic                   pslverr
);

  if (DataWidth != 8 && DataWidth != 16 && DataWidth != 32) begin : g_check_data_width
    $error("DataWidth must be 8, 16 or 32");
  end

  if (AddrWidth < 3 || AddrWidth > 32) begin : g_check_addr_width
    $error("AddrWidth must be from 3 to 32");
  end

  // The first cycle of a transfer has penable low, and the next ones have it high until pready.
  always_ff @(posedge pclk or negedge presetn) begin
    if (!presetn) penable <= 1'b0;
    else          penable <= reg_req && !reg_ready;
  end

  assign psel   = reg_req;
  assign pwrite = reg_write;
  assign paddr  = reg_addr;
  assign pwdata = reg_wdata;
  assign pstrb  = reg_write ? reg_wstrb : '0;  // APB asks for 0 in a read

  // pready means nothing in the first phase of a transfer.
  assign reg_ready = penable && pready;
  assign reg_rdata = prdata;
  assign reg_error = pslverr;

endmodule
