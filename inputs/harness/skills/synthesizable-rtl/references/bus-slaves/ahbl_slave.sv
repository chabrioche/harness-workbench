// =================================================================================================
//  ahbl_slave
//
//  AHB-Lite slave: turns the transfers of the bus into accesses on a register port.
// =================================================================================================
//  Use        The registers or a small memory of a block on an AHB-Lite bus. Connect block_regs, a
//             master of bus-masters/ to make a bridge, or your own logic to the register port.
//  Not for    A big-endian bus.
//
//  Ports      reg_req stays high, with the rest stable, until reg_ready. The access takes place in
//             that cycle, and only then: reg_rdata and reg_error are read in it. The addresses are
//             in bytes. reg_addr is the one of the word, and reg_wstrb gives the bytes from hsize.
//             hready is the common ready of the bus, not hreadyout. With one slave alone, connect
//             hreadyout to it.
//  Latency    Without wait, the access takes place in the data phase, with no wait on the bus. An
//             error adds one cycle.
//  Rate       One access per cycle. Bursts are accepted, as each beat brings its own address.
//
//  Limits     reg_error gives an error on hresp. So does an hsize wider than the bus, which never
//             reaches the register port.
//  Reset      hresetn, asserted at any time and released on an edge of hclk. A transfer under way
//             is dropped.
//  Timing     hreadyout, hresp and hrdata follow the register port without a register in between.
//
//  Left out   Hburst, that nothing here needs. hprot and hmastlock: check hprot here if the block
//             has protected registers.
// =================================================================================================

module ahbl_slave #(
  parameter int unsigned AddrWidth = 12,  // 4 or more
  parameter int unsigned DataWidth = 32   // 32 or 64
) (
  input  logic                   hclk,
  input  logic                   hresetn,

  // AHB-Lite
  input  logic                   hsel,
  input  logic                   hready,
  input  logic [1:0]             htrans,
  input  logic                   hwrite,
  input  logic [2:0]             hsize,
  input  logic [AddrWidth-1:0]   haddr,
  input  logic [DataWidth-1:0]   hwdata,
  output logic                   hreadyout,
  output logic                   hresp,
  output logic [DataWidth-1:0]   hrdata,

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

  localparam int unsigned Bytes   = DataWidth / 8;
  localparam int unsigned Lsb     = $clog2(Bytes);  // the bits of the address that are inside a word
  localparam logic [2:0]  MaxSize = 3'(Lsb);
  localparam logic [1:0]  NonSeq  = 2'b10;
  localparam logic [1:0]  Seq     = 2'b11;

  // The data of a transfer come one phase after its address: what the address phase says is kept for the data phase.
  logic                   selected;  // the address phase is a transfer for this slave
  logic [Bytes-1:0]       size_strb;
  logic                   active;    // a transfer is in its data phase
  logic                   write, too_wide;
  logic [Bytes-1:0]       strb;
  logic [AddrWidth-1:Lsb] word;

  // AHB gives an error in two cycles, so that the master can cancel the transfer that it has already announced.
  logic fails;   // first cycle: hresp is high and hreadyout is low
  logic failed;  // second cycle: both are high

  // ---- Address phase ----------------------------------------------------------------------------

  // The two other values of htrans, IDLE and BUSY, transfer nothing.
  assign selected = hsel && (htrans == NonSeq || htrans == Seq);

  // One bit per byte of the transfer, at the bottom of the word.
  always_comb begin
    for (int unsigned i = 0; i < Bytes; i++) size_strb[i] = (i < (32'd1 << hsize));
  end

  // hready, and not hreadyout: the address phase also ends when another slave finishes its transfer.
  always_ff @(posedge hclk or negedge hresetn) begin
    if (!hresetn) begin
      active <= 1'b0;
      failed <= 1'b0;
    end else begin
      failed <= fails;

      if (hready)     active <= selected;
      else if (fails) active <= 1'b0;  // the access is over: its second cycle must not start another one
    end
  end

  // No reset: nobody reads them before active is high.
  always_ff @(posedge hclk) begin
    if (hready && selected) begin
      write    <= hwrite;
      word     <= haddr[AddrWidth-1:Lsb];
      strb     <= size_strb << haddr[Lsb-1:0];
      too_wide <= (hsize > MaxSize);
    end
  end

  // ---- Data phase -------------------------------------------------------------------------------

  assign reg_req   = active && !too_wide;
  assign reg_write = write;
  assign reg_addr  = {word, {Lsb{1'b0}}};
  assign reg_wdata = hwdata;
  assign reg_wstrb = write ? strb : '0;

  assign fails     = active && (too_wide || (reg_ready && reg_error));
  assign hreadyout = !active || (reg_ready && !fails);
  assign hresp     = fails || failed;
  assign hrdata    = reg_rdata;

endmodule
