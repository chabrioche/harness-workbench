// AXI4-Lite slave: turns the reads and the writes of the bus into accesses on one register port.
//
// Use:     the registers of a block on an AXI4-Lite bus. Connect block_regs, or your own logic, to the register port.
// Not for: AXI4 with bursts or identifiers.
// Port:    reg_req stays high, with the rest stable, until reg_ready. The access takes place in that cycle, and only
//          then: reg_rdata and reg_error are read in it.
// Order:   the address and the data of a write come in any order. When a read and a write wait together, they take
//          turns. As AXI allows, a read can pass a write whose response has not been given.
// Latency: without wait, the response is valid two edges after the address. One write and one read every two cycles at
//          best, on a port that they share.
// Address: in bytes. The bits inside a word are ignored.
// Errors:  reg_error gives SLVERR, and OKAY otherwise.
// Not used: awprot and arprot. Check them here if the block has protected registers.
module axil_slave #(
  parameter int unsigned AddrWidth = 12,  // 4 or more
  parameter int unsigned DataWidth = 32   // 32 or 64
) (
  input  logic                   aclk,
  input  logic                   aresetn,  // released on an edge of aclk

  input  logic                   awvalid,
  output logic                   awready,
  input  logic [AddrWidth-1:0]   awaddr,
  input  logic                   wvalid,
  output logic                   wready,
  input  logic [DataWidth-1:0]   wdata,
  input  logic [DataWidth/8-1:0] wstrb,
  output logic                   bvalid,
  input  logic                   bready,
  output logic [1:0]             bresp,

  input  logic                   arvalid,
  output logic                   arready,
  input  logic [AddrWidth-1:0]   araddr,
  output logic                   rvalid,
  input  logic                   rready,
  output logic [DataWidth-1:0]   rdata,
  output logic [1:0]             rresp,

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

  localparam logic [AddrWidth-1:0] ByteMask = AddrWidth'(DataWidth / 8 - 1);
  localparam logic [1:0]           Okay     = 2'b00;
  localparam logic [1:0]           SlvErr   = 2'b10;

  // One place for each channel, so that no ready depends on a valid, nor on another channel.
  logic                   aw_full, w_full, ar_full;
  logic [AddrWidth-1:0]   aw_addr, ar_addr;
  logic [DataWidth-1:0]   w_data;
  logic [DataWidth/8-1:0] w_strb;

  // An access starts only when the place of its response is free, so that its request never has to be withdrawn.
  logic write_waits, read_waits;
  logic locked;        // the current access waits for reg_ready
  logic locked_write;  // and it is a write
  logic write_done, read_done;

  assign awready = !aw_full;
  assign wready  = !w_full;
  assign arready = !ar_full;

  assign write_waits = aw_full && w_full && !bvalid;
  assign read_waits  = ar_full && !rvalid;

  assign reg_req   = write_waits || read_waits;
  // A write goes first. Its response then takes its place for one cycle at least, so a read that waits comes next.
  assign reg_write = locked ? locked_write : write_waits;
  assign reg_addr  = (reg_write ? aw_addr : ar_addr) & ~ByteMask;
  assign reg_wdata = w_data;
  assign reg_wstrb = reg_write ? w_strb : '0;

  assign write_done = reg_req && reg_ready && reg_write;
  assign read_done  = reg_req && reg_ready && !reg_write;

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      aw_full <= 1'b0;
      w_full  <= 1'b0;
      ar_full <= 1'b0;
      bvalid  <= 1'b0;
      rvalid  <= 1'b0;
      locked  <= 1'b0;
    end else begin
      if (awvalid && awready) aw_full <= 1'b1;
      else if (write_done)    aw_full <= 1'b0;

      if (wvalid && wready)   w_full <= 1'b1;
      else if (write_done)    w_full <= 1'b0;

      if (arvalid && arready) ar_full <= 1'b1;
      else if (read_done)     ar_full <= 1'b0;

      if (write_done)  bvalid <= 1'b1;
      else if (bready) bvalid <= 1'b0;

      if (read_done)   rvalid <= 1'b1;
      else if (rready) rvalid <= 1'b0;

      locked <= reg_req && !reg_ready;
    end
  end

  always_ff @(posedge aclk) begin
    if (awvalid && awready) aw_addr <= awaddr;
    if (arvalid && arready) ar_addr <= araddr;
    if (wvalid && wready) begin
      w_data <= wdata;
      w_strb <= wstrb;
    end
    locked_write <= reg_write;
    if (write_done) bresp <= reg_error ? SlvErr : Okay;
    if (read_done) begin
      rresp <= reg_error ? SlvErr : Okay;
      rdata <= reg_rdata;
    end
  end

endmodule
