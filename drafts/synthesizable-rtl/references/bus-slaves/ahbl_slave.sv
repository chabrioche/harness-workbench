// AHB-Lite slave: turns the transfers of the bus into accesses on a register port.
//
// Use:     the registers or a small memory of a block on an AHB-Lite bus. Connect block_regs, or your own logic, to the
//          register port.
// Port:    reg_req stays high, with the rest stable, until reg_ready. The access takes place in that cycle, and only
//          then: reg_rdata and reg_error are read in it.
// Latency: without wait, the access takes place in the data phase, with no wait on the bus. An error adds one cycle.
// hready:  the common ready of the bus, not hreadyout. With one slave alone, connect hreadyout to it.
// Bursts:  accepted, as each beat brings its own address. hburst is not needed.
// Address: in bytes, little-endian. reg_addr is the one of the word, and reg_wstrb gives the bytes from hsize.
// Errors:  reg_error, or an hsize wider than the bus, which never reaches the register port.
// Not used: hprot and hmastlock.
module ahbl_slave #(
  parameter int unsigned AddrWidth = 12,  // 4 or more
  parameter int unsigned DataWidth = 32   // 32 or 64
) (
  input  logic                   hclk,
  input  logic                   hresetn,  // released on an edge of hclk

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
  localparam int unsigned Lsb     = $clog2(Bytes);
  localparam logic [2:0]  MaxSize = 3'(Lsb);
  localparam logic [1:0]  NonSeq  = 2'b10;
  localparam logic [1:0]  Seq     = 2'b11;

  // What the address phase gave, for the data phase that follows.
  logic                   selected;  // the address phase is for this slave, and is not IDLE nor BUSY
  logic                   active;    // a transfer is in its data phase
  logic                   write, too_wide;
  logic [Bytes-1:0]       strb, strb_next;
  logic [AddrWidth-1:Lsb] word;

  logic fails;   // first cycle of an error: hresp is high and hreadyout is low
  logic failed;  // second cycle: both are high

  assign selected = hsel && (htrans == NonSeq || htrans == Seq);

  // One bit per byte of the transfer, then moved to its place in the word.
  always_comb begin
    for (int unsigned i = 0; i < Bytes; i++) strb_next[i] = (i < (32'd1 << hsize));
    strb_next = strb_next << haddr[Lsb-1:0];
  end

  assign reg_req   = active && !too_wide;
  assign reg_write = write;
  assign reg_addr  = {word, {Lsb{1'b0}}};
  assign reg_wdata = hwdata;
  assign reg_wstrb = write ? strb : '0;

  assign fails     = active && (too_wide || (reg_ready && reg_error));
  assign hreadyout = !active || (reg_ready && !fails);
  assign hresp     = fails || failed;
  assign hrdata    = reg_rdata;

  always_ff @(posedge hclk or negedge hresetn) begin
    if (!hresetn) begin
      active <= 1'b0;
      failed <= 1'b0;
    end else begin
      failed <= fails;
      if (hready)     active <= selected;
      else if (fails) active <= 1'b0;
    end
  end

  always_ff @(posedge hclk) begin
    if (hready && selected) begin
      write    <= hwrite;
      word     <= haddr[AddrWidth-1:Lsb];
      strb     <= strb_next;
      too_wide <= (hsize > MaxSize);
    end
  end

endmodule
