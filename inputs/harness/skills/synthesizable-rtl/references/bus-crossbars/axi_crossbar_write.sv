// =================================================================================================
//  axi_crossbar_write
//
//  Write half of axi_crossbar: carries the addresses, the data and the responses of the writes.
// =================================================================================================
//  Use        Inside axi_crossbar.
//  Not for    Use alone: nothing answers on the line number Slaves, where the addresses without a
//             slave go.
//  Needs      crossbar_grant, round_robin_arbiter.
//
//  Ports      mst_ is the side of the masters, and slv_ the side of the slaves, with one line more
//             than there are slaves. aw holds every field of an address, in the order of
//             axi_crossbar. aw_addr repeats the address alone.
//  Latency    One cycle to give the slave to the master, then none on each channel.
//  Rate       One word per cycle inside a burst. One cycle is lost between two bursts of the same
//             slave.
//
//  Limits     A master and a slave have one burst at a time, from the address to the response.
//  Reset      aresetn, asserted at any time and released on an edge of aclk, together with the
//             masters and the slaves.
//  Timing     Each channel crosses from one side to the other without a register.
// =================================================================================================

module axi_crossbar_write #(
  parameter int unsigned                 Masters   = 2,
  parameter int unsigned                 Slaves    = 2,
  parameter int unsigned                 AddrWidth = 32,
  parameter int unsigned                 DataWidth = 32,
  parameter int unsigned                 IdWidth   = 4,
  parameter int unsigned                 AwWidth   = 32,  // of all the fields of an address
  parameter logic [Slaves*AddrWidth-1:0] SlaveBase = '0,
  parameter logic [Slaves*AddrWidth-1:0] SlaveMask = '1
) (
  input  logic                                aclk,
  input  logic                                aresetn,

  // Address of the writes
  input  logic [Masters-1:0]                  mst_awvalid,
  output logic [Masters-1:0]                  mst_awready,
  input  logic [Masters-1:0][AddrWidth-1:0]   mst_aw_addr,
  input  logic [Masters-1:0][AwWidth-1:0]     mst_aw,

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

  // Address of the writes
  output logic [Slaves:0]                     slv_awvalid,
  input  logic [Slaves:0]                     slv_awready,
  output logic [Slaves:0][AwWidth-1:0]        slv_aw,

  // Data of the writes
  output logic [Slaves:0]                     slv_wvalid,
  input  logic [Slaves:0]                     slv_wready,
  output logic [Slaves:0][DataWidth-1:0]      slv_wdata,
  output logic [Slaves:0][DataWidth/8-1:0]    slv_wstrb,
  output logic [Slaves:0]                     slv_wlast,

  // Responses to the writes
  input  logic [Slaves:0]                     slv_bvalid,
  output logic [Slaves:0]                     slv_bready,
  input  logic [Slaves:0][IdWidth-1:0]        slv_bid,
  input  logic [Slaves:0][1:0]                slv_bresp
);

  logic [Slaves:0][Masters-1:0] grant;
  logic [Slaves:0]              finish;

  crossbar_grant #(
    .Masters   (Masters),
    .Slaves    (Slaves),
    .AddrWidth (AddrWidth),
    .SlaveBase (SlaveBase),
    .SlaveMask (SlaveMask)
  ) u_grant (
    .clk     (aclk),
    .rst_n   (aresetn),
    .request (mst_awvalid),
    .addr    (mst_aw_addr),
    .grant   (grant),
    .finish  (finish)
  );

  // ---- Progress of each burst -------------------------------------------------------------------

  // The master can show its next burst before the end of this one. Without these bits, the slave would take it too.
  logic [Slaves:0] aw_done;  // the slave has taken the address
  logic [Slaves:0] w_done;   // the slave has taken the last word

  // The response ends the burst: the slave is free for another master.
  assign finish = slv_bvalid & slv_bready;

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      aw_done <= '0;
      w_done  <= '0;
    end else begin
      aw_done <= (aw_done | (slv_awvalid & slv_awready))            & ~finish;
      w_done  <= (w_done  | (slv_wvalid & slv_wready & slv_wlast)) & ~finish;
    end
  end

  // ---- From the masters to the slaves -----------------------------------------------------------

  // At most one bit is high in a line of grant, so the last assignment of a loop is the only one.
  always_comb begin
    slv_awvalid = '0;
    slv_aw      = '0;
    slv_wvalid  = '0;
    slv_wdata   = '0;
    slv_wstrb   = '0;
    slv_wlast   = '0;
    slv_bready  = '0;

    for (int unsigned s = 0; s <= Slaves; s++) begin
      for (int unsigned m = 0; m < Masters; m++) begin
        if (grant[s][m]) begin
          slv_awvalid[s] = mst_awvalid[m] && !aw_done[s];
          slv_aw[s]      = mst_aw[m];

          slv_wvalid[s] = mst_wvalid[m] && !w_done[s];
          slv_wdata[s]  = mst_wdata[m];
          slv_wstrb[s]  = mst_wstrb[m];
          slv_wlast[s]  = mst_wlast[m];

          slv_bready[s] = mst_bready[m];
        end
      end
    end
  end

  // ---- From the slaves to the masters -----------------------------------------------------------

  always_comb begin
    mst_awready = '0;
    mst_wready  = '0;
    mst_bvalid  = '0;
    mst_bid     = '0;
    mst_bresp   = '0;

    for (int unsigned s = 0; s <= Slaves; s++) begin
      for (int unsigned m = 0; m < Masters; m++) begin
        if (grant[s][m]) begin
          mst_awready[m] = slv_awready[s] && !aw_done[s];
          mst_wready[m]  = slv_wready[s] && !w_done[s];

          mst_bvalid[m] = slv_bvalid[s];
          mst_bid[m]    = slv_bid[s];
          mst_bresp[m]  = slv_bresp[s];
        end
      end
    end
  end

endmodule
