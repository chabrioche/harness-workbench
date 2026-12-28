// =================================================================================================
//  apb_slave
//
//  APB slave (APB3 and APB4): turns the transfers of the bus into accesses on a register port.
// =================================================================================================
//  Use        The registers of a block on an APB bus. Connect block_regs, an AXI4-Lite, AHB-Lite or
//             APB master to make a bridge, or your own logic to the register port.
//  Not for    A memory that takes bursts: APB has none.
//
//  Ports      reg_req stays high, with the rest stable, until reg_ready. The access takes place in
//             that cycle, and only then: reg_rdata and reg_error are read in it. The addresses are
//             in bytes, and the bits inside a word are ignored. On APB3, tie pstrb to ones.
//  Latency    None added. An access without wait takes the two cycles of APB.
//  Rate       One access every two cycles at best, as APB allows.
//
//  Limits     reg_error gives pslverr.
//  Reset      None, nor a clock, as there is no register. The register port is on the clock of the
//             bus.
//  Timing     The register port follows the bus, and the bus follows the register port, without a
//             register in between.
//
//  Left out   Pprot. Check it here if the block has protected registers.
// =================================================================================================

module apb_slave #(
  parameter int unsigned AddrWidth = 12,  // up to 32
  parameter int unsigned DataWidth = 32   // 8, 16 or 32
) (
  // APB
  input  logic                   psel,
  input  logic                   penable,
  input  logic                   pwrite,
  input  logic [AddrWidth-1:0]   paddr,
  input  logic [DataWidth-1:0]   pwdata,
  input  logic [DataWidth/8-1:0] pstrb,
  output logic                   pready,
  output logic [DataWidth-1:0]   prdata,
  output logic                   pslverr,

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

  if (DataWidth != 8 && DataWidth != 16 && DataWidth != 32) begin : g_check_data_width
    $error("DataWidth must be 8, 16 or 32");
  end

  if (AddrWidth < 3 || AddrWidth > 32) begin : g_check_addr_width
    $error("AddrWidth must be from 3 to 32");
  end

  localparam logic [AddrWidth-1:0] ByteMask = AddrWidth'(DataWidth / 8 - 1);

  // Only in the second phase: with psel alone, each access would take place twice.
  assign reg_req   = psel && penable;
  assign reg_write = pwrite;
  assign reg_addr  = paddr & ~ByteMask;
  assign reg_wdata = pwdata;
  // A read writes no byte, whatever the master puts on pstrb.
  assign reg_wstrb = pwrite ? pstrb : '0;

  // reg_error can be high without an access, while APB asks for pslverr at 0 outside of a transfer.
  assign pready  = reg_ready;
  assign prdata  = reg_rdata;
  assign pslverr = reg_req && reg_ready && reg_error;

endmodule
