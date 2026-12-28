// =================================================================================================
//  axi_crossbar
//
//  AXI4 crossbar: connects several masters to several slaves, each one chosen by its address.
// =================================================================================================
//  Use        Two or more masters, or two or more slaves, on AXI4. Different pairs of a master and
//             a slave work at the same time, and the reads of a pair do not wait for its writes.
//  Not for    AXI4-Lite: use axil_crossbar. Sides with different clocks or widths: convert them
//             first.
//  Needs      crossbar_grant, round_robin_arbiter, axi_crossbar_write, axi_crossbar_read,
//             axi_error_slave.
//
//  Ports      mst_ is the side where the masters are connected, and slv_ the side of the slaves.
//             Each signal has one line per master or per slave, the number 0 at the bottom.
//  Latency    One cycle to give the slave to the master, then none on each channel.
//  Rate       One word per cycle for each pair inside a burst. One cycle is lost between two bursts
//             of the same slave.
//
//  Limits     A master and a slave have one read burst and one write burst at a time: the next one
//             waits for the end of the response. The masters that want the same slave take turns.
//             An address that no slave has gets DECERR.
//  Reset      aresetn, asserted at any time and released on an edge of aclk, together with the
//             masters and the slaves.
//  Timing     Each channel crosses from one side to the other without a register. If it is too
//             slow, put a skid_buffer on the channels of one side.
//
//  Left out   Exclusive accesses: awlock and arlock do not cross, to tie to 0 on the slaves.
//             awregion, arregion and the user signals.
// =================================================================================================

module axi_crossbar #(
  parameter int unsigned                 Masters   = 2,   // 1 or more
  parameter int unsigned                 Slaves    = 2,   // 1 or more
  parameter int unsigned                 AddrWidth = 32,
  parameter int unsigned                 DataWidth = 32,  // a power of two, from 8 to 1024
  parameter int unsigned                 IdWidth   = 4,   // 1 or more

  // Both have AddrWidth bits per slave, the last slave first: {base of 1, base of 0}. A slave has the addresses where
  // (address & mask) == base: 64 KB at 0x4000_0000 are the base 32'h4000_0000 and the mask 32'hFFFF_0000. Always give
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
  input  logic [Masters-1:0][IdWidth-1:0]     mst_awid,
  input  logic [Masters-1:0][AddrWidth-1:0]   mst_awaddr,
  input  logic [Masters-1:0][7:0]             mst_awlen,
  input  logic [Masters-1:0][2:0]             mst_awsize,
  input  logic [Masters-1:0][1:0]             mst_awburst,
  input  logic [Masters-1:0][3:0]             mst_awcache,
  input  logic [Masters-1:0][2:0]             mst_awprot,
  input  logic [Masters-1:0][3:0]             mst_awqos,

  // Data of the writes
  input  logic [Masters-1:0]                  mst_wvalid,
  output logic [Masters-1:0]                  mst_wready,
  input  logic [Masters-1:0][DataWidth-1:0]   mst_wdata,
  input  logic [Masters-1:0][DataWidth/8-1:0] mst_wstrb,
  input  logic [Masters-1:0]                  mst_wlast,

  // Responses to the writes
  output logic [Masters-1:0]                  mst_bvalid,
  input  logic [Masters-1:0]                  mst_bready,
  output logic [Masters-1:0][IdWidth-1:0]     mst_bid,
  output logic [Masters-1:0][1:0]             mst_bresp,

  // Address of the reads
  input  logic [Masters-1:0]                  mst_arvalid,
  output logic [Masters-1:0]                  mst_arready,
  input  logic [Masters-1:0][IdWidth-1:0]     mst_arid,
  input  logic [Masters-1:0][AddrWidth-1:0]   mst_araddr,
  input  logic [Masters-1:0][7:0]             mst_arlen,
  input  logic [Masters-1:0][2:0]             mst_arsize,
  input  logic [Masters-1:0][1:0]             mst_arburst,
  input  logic [Masters-1:0][3:0]             mst_arcache,
  input  logic [Masters-1:0][2:0]             mst_arprot,
  input  logic [Masters-1:0][3:0]             mst_arqos,

  // Data of the reads
  output logic [Masters-1:0]                  mst_rvalid,
  input  logic [Masters-1:0]                  mst_rready,
  output logic [Masters-1:0][IdWidth-1:0]     mst_rid,
  output logic [Masters-1:0][DataWidth-1:0]   mst_rdata,
  output logic [Masters-1:0][1:0]             mst_rresp,
  output logic [Masters-1:0]                  mst_rlast,

  // ---- Slaves ----

  // Address of the writes
  output logic [Slaves-1:0]                   slv_awvalid,
  input  logic [Slaves-1:0]                   slv_awready,
  output logic [Slaves-1:0][IdWidth-1:0]      slv_awid,
  output logic [Slaves-1:0][AddrWidth-1:0]    slv_awaddr,
  output logic [Slaves-1:0][7:0]              slv_awlen,
  output logic [Slaves-1:0][2:0]              slv_awsize,
  output logic [Slaves-1:0][1:0]              slv_awburst,
  output logic [Slaves-1:0][3:0]              slv_awcache,
  output logic [Slaves-1:0][2:0]              slv_awprot,
  output logic [Slaves-1:0][3:0]              slv_awqos,

  // Data of the writes
  output logic [Slaves-1:0]                   slv_wvalid,
  input  logic [Slaves-1:0]                   slv_wready,
  output logic [Slaves-1:0][DataWidth-1:0]    slv_wdata,
  output logic [Slaves-1:0][DataWidth/8-1:0]  slv_wstrb,
  output logic [Slaves-1:0]                   slv_wlast,

  // Responses to the writes
  input  logic [Slaves-1:0]                   slv_bvalid,
  output logic [Slaves-1:0]                   slv_bready,
  input  logic [Slaves-1:0][IdWidth-1:0]      slv_bid,
  input  logic [Slaves-1:0][1:0]              slv_bresp,

  // Address of the reads
  output logic [Slaves-1:0]                   slv_arvalid,
  input  logic [Slaves-1:0]                   slv_arready,
  output logic [Slaves-1:0][IdWidth-1:0]      slv_arid,
  output logic [Slaves-1:0][AddrWidth-1:0]    slv_araddr,
  output logic [Slaves-1:0][7:0]              slv_arlen,
  output logic [Slaves-1:0][2:0]              slv_arsize,
  output logic [Slaves-1:0][1:0]              slv_arburst,
  output logic [Slaves-1:0][3:0]              slv_arcache,
  output logic [Slaves-1:0][2:0]              slv_arprot,
  output logic [Slaves-1:0][3:0]              slv_arqos,

  // Data of the reads
  input  logic [Slaves-1:0]                   slv_rvalid,
  output logic [Slaves-1:0]                   slv_rready,
  input  logic [Slaves-1:0][IdWidth-1:0]      slv_rid,
  input  logic [Slaves-1:0][DataWidth-1:0]    slv_rdata,
  input  logic [Slaves-1:0][1:0]              slv_rresp,
  input  logic [Slaves-1:0]                   slv_rlast
);

  // ---- Checks of the parameters -----------------------------------------------------------------

  if (Masters < 1 || Slaves < 1 || IdWidth < 1) begin : g_check_counts
    $error("Masters, Slaves and IdWidth must be 1 or more");
  end

  if (DataWidth < 8 || DataWidth > 1024 || (DataWidth & (DataWidth - 1)) != 0) begin : g_check_data_width
    $error("DataWidth must be a power of two, from 8 to 1024");
  end

  for (genvar s = 0; s < Slaves; s++) begin : g_check_map
    localparam logic [AddrWidth-1:0] Base = SlaveBase[s*AddrWidth +: AddrWidth];
    localparam logic [AddrWidth-1:0] Mask = SlaveMask[s*AddrWidth +: AddrWidth];

    if ((Base & ~Mask) != '0) begin : g_check_base
      $error("SlaveBase has a bit that SlaveMask ignores: no address would ever reach this slave");
    end

    for (genvar t = s + 1; t < Slaves; t++) begin : g_check_other
      localparam logic [AddrWidth-1:0] OtherBase = SlaveBase[t*AddrWidth +: AddrWidth];
      localparam logic [AddrWidth-1:0] OtherMask = SlaveMask[t*AddrWidth +: AddrWidth];

      // Two slaves are apart when a bit that both look at has a different value.
      if (((Base ^ OtherBase) & Mask & OtherMask) == '0) begin : g_check_overlap
        $error("Two slaves have an address in common");
      end
    end
  end

  // ---- Fields of an address ---------------------------------------------------------------------

  // The two halves carry them without looking at them, so a new field is added in this file only.
  typedef struct packed {
    logic [IdWidth-1:0]   id;
    logic [AddrWidth-1:0] addr;
    logic [7:0]           len;
    logic [2:0]           size;
    logic [1:0]           burst;
    logic [3:0]           cache;
    logic [2:0]           prot;
    logic [3:0]           qos;
  } addr_t;

  // The addresses of the unknown slave. They also give the width of all the fields to the two halves.
  addr_t err_aw, err_ar;

  localparam int unsigned FieldBits = $bits(err_aw);

  logic [Masters-1:0][FieldBits-1:0] mst_aw, mst_ar;
  logic [Slaves-1:0][FieldBits-1:0]  slv_aw, slv_ar;

  for (genvar m = 0; m < Masters; m++) begin : g_master
    addr_t aw, ar;

    assign aw.id    = mst_awid[m];
    assign aw.addr  = mst_awaddr[m];
    assign aw.len   = mst_awlen[m];
    assign aw.size  = mst_awsize[m];
    assign aw.burst = mst_awburst[m];
    assign aw.cache = mst_awcache[m];
    assign aw.prot  = mst_awprot[m];
    assign aw.qos   = mst_awqos[m];

    assign ar.id    = mst_arid[m];
    assign ar.addr  = mst_araddr[m];
    assign ar.len   = mst_arlen[m];
    assign ar.size  = mst_arsize[m];
    assign ar.burst = mst_arburst[m];
    assign ar.cache = mst_arcache[m];
    assign ar.prot  = mst_arprot[m];
    assign ar.qos   = mst_arqos[m];

    assign mst_aw[m] = aw;
    assign mst_ar[m] = ar;
  end

  for (genvar s = 0; s < Slaves; s++) begin : g_slave
    addr_t aw, ar;

    assign aw = slv_aw[s];
    assign ar = slv_ar[s];

    assign slv_awid[s]    = aw.id;
    assign slv_awaddr[s]  = aw.addr;
    assign slv_awlen[s]   = aw.len;
    assign slv_awsize[s]  = aw.size;
    assign slv_awburst[s] = aw.burst;
    assign slv_awcache[s] = aw.cache;
    assign slv_awprot[s]  = aw.prot;
    assign slv_awqos[s]   = aw.qos;

    assign slv_arid[s]    = ar.id;
    assign slv_araddr[s]  = ar.addr;
    assign slv_arlen[s]   = ar.len;
    assign slv_arsize[s]  = ar.size;
    assign slv_arburst[s] = ar.burst;
    assign slv_arcache[s] = ar.cache;
    assign slv_arprot[s]  = ar.prot;
    assign slv_arqos[s]   = ar.qos;
  end

  // ---- Slave of the unknown addresses -----------------------------------------------------------

  // It takes the line number Slaves, above the real ones.
  logic                 err_awvalid, err_awready;
  logic                 err_wvalid, err_wready, err_wlast;
  logic                 err_bvalid, err_bready;
  logic [IdWidth-1:0]   err_bid;
  logic [1:0]           err_bresp;
  logic                 err_arvalid, err_arready;
  logic                 err_rvalid, err_rready, err_rlast;
  logic [IdWidth-1:0]   err_rid;
  logic [DataWidth-1:0] err_rdata;
  logic [1:0]           err_rresp;

  // It refuses a burst without looking at its data, nor at most of the fields of its address.
  logic [DataWidth-1:0]   err_wdata;
  logic [DataWidth/8-1:0] err_wstrb;
  logic                   unused;

  assign unused = ^{err_aw, err_ar, err_wdata, err_wstrb};

  axi_error_slave #(
    .DataWidth (DataWidth),
    .IdWidth   (IdWidth)
  ) u_error (
    .aclk    (aclk),
    .aresetn (aresetn),
    .awvalid (err_awvalid),
    .awready (err_awready),
    .awid    (err_aw.id),
    .wvalid  (err_wvalid),
    .wready  (err_wready),
    .wlast   (err_wlast),
    .bvalid  (err_bvalid),
    .bready  (err_bready),
    .bid     (err_bid),
    .bresp   (err_bresp),
    .arvalid (err_arvalid),
    .arready (err_arready),
    .arid    (err_ar.id),
    .arlen   (err_ar.len),
    .rvalid  (err_rvalid),
    .rready  (err_rready),
    .rid     (err_rid),
    .rdata   (err_rdata),
    .rresp   (err_rresp),
    .rlast   (err_rlast)
  );

  // ---- The two halves ---------------------------------------------------------------------------

  // They share nothing, so a read never waits for a write.
  axi_crossbar_write #(
    .Masters   (Masters),
    .Slaves    (Slaves),
    .AddrWidth (AddrWidth),
    .DataWidth (DataWidth),
    .IdWidth   (IdWidth),
    .AwWidth   (FieldBits),
    .SlaveBase (SlaveBase),
    .SlaveMask (SlaveMask)
  ) u_write (
    .aclk        (aclk),
    .aresetn     (aresetn),
    .mst_awvalid (mst_awvalid),
    .mst_awready (mst_awready),
    .mst_aw_addr (mst_awaddr),
    .mst_aw      (mst_aw),
    .mst_wvalid  (mst_wvalid),
    .mst_wready  (mst_wready),
    .mst_wdata   (mst_wdata),
    .mst_wstrb   (mst_wstrb),
    .mst_wlast   (mst_wlast),
    .mst_bvalid  (mst_bvalid),
    .mst_bready  (mst_bready),
    .mst_bid     (mst_bid),
    .mst_bresp   (mst_bresp),
    .slv_awvalid ({err_awvalid, slv_awvalid}),
    .slv_awready ({err_awready, slv_awready}),
    .slv_aw      ({err_aw,      slv_aw}),
    .slv_wvalid  ({err_wvalid,  slv_wvalid}),
    .slv_wready  ({err_wready,  slv_wready}),
    .slv_wdata   ({err_wdata,   slv_wdata}),
    .slv_wstrb   ({err_wstrb,   slv_wstrb}),
    .slv_wlast   ({err_wlast,   slv_wlast}),
    .slv_bvalid  ({err_bvalid,  slv_bvalid}),
    .slv_bready  ({err_bready,  slv_bready}),
    .slv_bid     ({err_bid,     slv_bid}),
    .slv_bresp   ({err_bresp,   slv_bresp})
  );

  axi_crossbar_read #(
    .Masters   (Masters),
    .Slaves    (Slaves),
    .AddrWidth (AddrWidth),
    .DataWidth (DataWidth),
    .IdWidth   (IdWidth),
    .ArWidth   (FieldBits),
    .SlaveBase (SlaveBase),
    .SlaveMask (SlaveMask)
  ) u_read (
    .aclk        (aclk),
    .aresetn     (aresetn),
    .mst_arvalid (mst_arvalid),
    .mst_arready (mst_arready),
    .mst_ar_addr (mst_araddr),
    .mst_ar      (mst_ar),
    .mst_rvalid  (mst_rvalid),
    .mst_rready  (mst_rready),
    .mst_rid     (mst_rid),
    .mst_rdata   (mst_rdata),
    .mst_rresp   (mst_rresp),
    .mst_rlast   (mst_rlast),
    .slv_arvalid ({err_arvalid, slv_arvalid}),
    .slv_arready ({err_arready, slv_arready}),
    .slv_ar      ({err_ar,      slv_ar}),
    .slv_rvalid  ({err_rvalid,  slv_rvalid}),
    .slv_rready  ({err_rready,  slv_rready}),
    .slv_rid     ({err_rid,     slv_rid}),
    .slv_rdata   ({err_rdata,   slv_rdata}),
    .slv_rresp   ({err_rresp,   slv_rresp}),
    .slv_rlast   ({err_rlast,   slv_rlast})
  );

endmodule
