// =================================================================================================
//  axil_crossbar
//
//  AXI4-Lite crossbar: connects several masters to several slaves, each one chosen by its address.
// =================================================================================================
//  Use        Two or more masters, or two or more slaves, on AXI4-Lite. Different pairs of a master
//             and a slave work at the same time, and the reads of a pair do not wait for its
//             writes.
//  Not for    AXI4: use axi_crossbar. Sides with different clocks or widths: convert them first.
//  Needs      axi_crossbar, crossbar_grant, round_robin_arbiter, axi_crossbar_write,
//             axi_crossbar_read, axi_error_slave.
//
//  Ports      mst_ is the side where the masters are connected, and slv_ the side of the slaves.
//             Each signal has one line per master or per slave, the number 0 at the bottom.
//  Latency    One cycle to give the slave to the master, then none on each channel.
//  Rate       One access at a time for each pair. One cycle is lost between two accesses to the
//             same slave.
//
//  Limits     A master and a slave have one read and one write at a time: the next one waits for
//             the response. The masters that want the same slave take turns. An address that no
//             slave has gets DECERR.
//  Reset      aresetn, asserted at any time and released on an edge of aclk, together with the
//             masters and the slaves.
//  Timing     Each channel crosses from one side to the other without a register. If it is too
//             slow, put a skid_buffer on the channels of one side.
// =================================================================================================

module axil_crossbar #(
  parameter int unsigned                 Masters   = 2,   // 1 or more
  parameter int unsigned                 Slaves    = 2,   // 1 or more
  parameter int unsigned                 AddrWidth = 32,
  parameter int unsigned                 DataWidth = 32,  // 32 or 64

  // Both have AddrWidth bits per slave, the last slave first: {base of 1, base of 0}. A slave has the addresses where
  // (address & mask) == base: 4 KB at 0x4000_1000 are the base 32'h4000_1000 and the mask 32'hFFFF_F000. Always give
  // them: with their default value, several slaves would have the same address, and the build stops.
  parameter logic [Slaves*AddrWidth-1:0] SlaveBase = '0,
  parameter logic [Slaves*AddrWidth-1:0] SlaveMask = '1
) (
  input  logic                                aclk,
  input  logic                                aresetn,

  // ---- Masters ----

  // Address of the writes
  input  logic [Masters-1:0]                  mst_awvalid,
  output logic [Masters-1:0]                  mst_awready,
  input  logic [Masters-1:0][AddrWidth-1:0]   mst_awaddr,
  input  logic [Masters-1:0][2:0]             mst_awprot,

  // Data of the writes
  input  logic [Masters-1:0]                  mst_wvalid,
  output logic [Masters-1:0]                  mst_wready,
  input  logic [Masters-1:0][DataWidth-1:0]   mst_wdata,
  input  logic [Masters-1:0][DataWidth/8-1:0] mst_wstrb,

  // Responses to the writes
  output logic [Masters-1:0]                  mst_bvalid,
  input  logic [Masters-1:0]                  mst_bready,
  output logic [Masters-1:0][1:0]             mst_bresp,

  // Address of the reads
  input  logic [Masters-1:0]                  mst_arvalid,
  output logic [Masters-1:0]                  mst_arready,
  input  logic [Masters-1:0][AddrWidth-1:0]   mst_araddr,
  input  logic [Masters-1:0][2:0]             mst_arprot,

  // Data of the reads
  output logic [Masters-1:0]                  mst_rvalid,
  input  logic [Masters-1:0]                  mst_rready,
  output logic [Masters-1:0][DataWidth-1:0]   mst_rdata,
  output logic [Masters-1:0][1:0]             mst_rresp,

  // ---- Slaves ----

  // Address of the writes
  output logic [Slaves-1:0]                   slv_awvalid,
  input  logic [Slaves-1:0]                   slv_awready,
  output logic [Slaves-1:0][AddrWidth-1:0]    slv_awaddr,
  output logic [Slaves-1:0][2:0]              slv_awprot,

  // Data of the writes
  output logic [Slaves-1:0]                   slv_wvalid,
  input  logic [Slaves-1:0]                   slv_wready,
  output logic [Slaves-1:0][DataWidth-1:0]    slv_wdata,
  output logic [Slaves-1:0][DataWidth/8-1:0]  slv_wstrb,

  // Responses to the writes
  input  logic [Slaves-1:0]                   slv_bvalid,
  output logic [Slaves-1:0]                   slv_bready,
  input  logic [Slaves-1:0][1:0]              slv_bresp,

  // Address of the reads
  output logic [Slaves-1:0]                   slv_arvalid,
  input  logic [Slaves-1:0]                   slv_arready,
  output logic [Slaves-1:0][AddrWidth-1:0]    slv_araddr,
  output logic [Slaves-1:0][2:0]              slv_arprot,

  // Data of the reads
  input  logic [Slaves-1:0]                   slv_rvalid,
  output logic [Slaves-1:0]                   slv_rready,
  input  logic [Slaves-1:0][DataWidth-1:0]    slv_rdata,
  input  logic [Slaves-1:0][1:0]              slv_rresp
);

  if (DataWidth != 32 && DataWidth != 64) begin : g_check_data_width
    $error("DataWidth must be 32 or 64");
  end

  localparam logic [2:0] WordSize = 3'($clog2(DataWidth / 8));
  localparam logic [1:0] Incr     = 2'b01;

  // What AXI4 has more than AXI4-Lite.
  logic [Masters-1:0]     unused_bid, unused_rid, unused_rlast;
  logic [Slaves-1:0]      unused_awid, unused_arid, unused_wlast;
  logic [Slaves-1:0][7:0] unused_awlen, unused_arlen;
  logic [Slaves-1:0][2:0] unused_awsize, unused_arsize;
  logic [Slaves-1:0][1:0] unused_awburst, unused_arburst;
  logic [Slaves-1:0][3:0] unused_awcache, unused_arcache;
  logic [Slaves-1:0][3:0] unused_awqos, unused_arqos;

  // An access of AXI4-Lite is a burst of one word on AXI4. The synthesis removes what never changes.
  axi_crossbar #(
    .Masters   (Masters),
    .Slaves    (Slaves),
    .AddrWidth (AddrWidth),
    .DataWidth (DataWidth),
    .IdWidth   (1),
    .SlaveBase (SlaveBase),
    .SlaveMask (SlaveMask)
  ) u_crossbar (
    .aclk        (aclk),
    .aresetn     (aresetn),

    .mst_awvalid (mst_awvalid),
    .mst_awready (mst_awready),
    .mst_awid    ('0),
    .mst_awaddr  (mst_awaddr),
    .mst_awlen   ('0),
    .mst_awsize  ({Masters{WordSize}}),
    .mst_awburst ({Masters{Incr}}),
    .mst_awcache ('0),
    .mst_awprot  (mst_awprot),
    .mst_awqos   ('0),
    .mst_wvalid  (mst_wvalid),
    .mst_wready  (mst_wready),
    .mst_wdata   (mst_wdata),
    .mst_wstrb   (mst_wstrb),
    .mst_wlast   ('1),
    .mst_bvalid  (mst_bvalid),
    .mst_bready  (mst_bready),
    .mst_bid     (unused_bid),
    .mst_bresp   (mst_bresp),
    .mst_arvalid (mst_arvalid),
    .mst_arready (mst_arready),
    .mst_arid    ('0),
    .mst_araddr  (mst_araddr),
    .mst_arlen   ('0),
    .mst_arsize  ({Masters{WordSize}}),
    .mst_arburst ({Masters{Incr}}),
    .mst_arcache ('0),
    .mst_arprot  (mst_arprot),
    .mst_arqos   ('0),
    .mst_rvalid  (mst_rvalid),
    .mst_rready  (mst_rready),
    .mst_rid     (unused_rid),
    .mst_rdata   (mst_rdata),
    .mst_rresp   (mst_rresp),
    .mst_rlast   (unused_rlast),

    .slv_awvalid (slv_awvalid),
    .slv_awready (slv_awready),
    .slv_awid    (unused_awid),
    .slv_awaddr  (slv_awaddr),
    .slv_awlen   (unused_awlen),
    .slv_awsize  (unused_awsize),
    .slv_awburst (unused_awburst),
    .slv_awcache (unused_awcache),
    .slv_awprot  (slv_awprot),
    .slv_awqos   (unused_awqos),
    .slv_wvalid  (slv_wvalid),
    .slv_wready  (slv_wready),
    .slv_wdata   (slv_wdata),
    .slv_wstrb   (slv_wstrb),
    .slv_wlast   (unused_wlast),
    .slv_bvalid  (slv_bvalid),
    .slv_bready  (slv_bready),
    .slv_bid     ('0),
    .slv_bresp   (slv_bresp),
    .slv_arvalid (slv_arvalid),
    .slv_arready (slv_arready),
    .slv_arid    (unused_arid),
    .slv_araddr  (slv_araddr),
    .slv_arlen   (unused_arlen),
    .slv_arsize  (unused_arsize),
    .slv_arburst (unused_arburst),
    .slv_arcache (unused_arcache),
    .slv_arprot  (slv_arprot),
    .slv_arqos   (unused_arqos),
    .slv_rvalid  (slv_rvalid),
    .slv_rready  (slv_rready),
    .slv_rid     ('0),
    .slv_rdata   (slv_rdata),
    .slv_rresp   (slv_rresp),
    .slv_rlast   ('1)
  );

endmodule
