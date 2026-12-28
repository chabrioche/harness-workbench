// =================================================================================================
//  axi_crossbar_read
//
//  Read half of axi_crossbar: carries the addresses and the data of the reads.
// =================================================================================================
//  Use        Inside axi_crossbar.
//  Not for    Use alone: nothing answers on the line number Slaves, where the addresses without a
//             slave go.
//  Needs      crossbar_grant, round_robin_arbiter.
//
//  Ports      mst_ is the side of the masters, and slv_ the side of the slaves, with one line more
//             than there are slaves. ar holds every field of an address, in the order of
//             axi_crossbar. ar_addr repeats the address alone.
//  Latency    One cycle to give the slave to the master, then none on each channel.
//  Rate       One word per cycle inside a burst. One cycle is lost between two bursts of the same
//             slave.
//
//  Limits     A master and a slave have one burst at a time, from the address to the last word.
//  Reset      aresetn, asserted at any time and released on an edge of aclk, together with the
//             masters and the slaves.
//  Timing     Each channel crosses from one side to the other without a register.
// =================================================================================================

module axi_crossbar_read #(
  parameter int unsigned                 Masters   = 2,
  parameter int unsigned                 Slaves    = 2,
  parameter int unsigned                 AddrWidth = 32,
  parameter int unsigned                 DataWidth = 32,
  parameter int unsigned                 IdWidth   = 4,
  parameter int unsigned                 ArWidth   = 32,  // of all the fields of an address
  parameter logic [Slaves*AddrWidth-1:0] SlaveBase = '0,
  parameter logic [Slaves*AddrWidth-1:0] SlaveMask = '1
) (
  input  logic                              aclk,
  input  logic                              aresetn,

  // Address of the reads
  input  logic [Masters-1:0]                mst_arvalid,
  output logic [Masters-1:0]                mst_arready,
  input  logic [Masters-1:0][AddrWidth-1:0] mst_ar_addr,
  input  logic [Masters-1:0][ArWidth-1:0]   mst_ar,

  // Data of the reads
  output logic [Masters-1:0]                mst_rvalid,
  input  logic [Masters-1:0]                mst_rready,
  output logic [Masters-1:0][IdWidth-1:0]   mst_rid,
  output logic [Masters-1:0][DataWidth-1:0] mst_rdata,
  output logic [Masters-1:0][1:0]           mst_rresp,
  output logic [Masters-1:0]                mst_rlast,

  // Address of the reads
  output logic [Slaves:0]                   slv_arvalid,
  input  logic [Slaves:0]                   slv_arready,
  output logic [Slaves:0][ArWidth-1:0]      slv_ar,

  // Data of the reads
  input  logic [Slaves:0]                   slv_rvalid,
  output logic [Slaves:0]                   slv_rready,
  input  logic [Slaves:0][IdWidth-1:0]      slv_rid,
  input  logic [Slaves:0][DataWidth-1:0]    slv_rdata,
  input  logic [Slaves:0][1:0]              slv_rresp,
  input  logic [Slaves:0]                   slv_rlast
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
    .request (mst_arvalid),
    .addr    (mst_ar_addr),
    .grant   (grant),
    .finish  (finish)
  );

  // ---- Progress of each burst -------------------------------------------------------------------

  // The master can show its next burst before the end of this one. Without this bit, the slave would take it too.
  logic [Slaves:0] ar_done;  // the slave has taken the address

  // The last word ends the burst: the slave is free for another master.
  assign finish = slv_rvalid & slv_rready & slv_rlast;

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) ar_done <= '0;
    else          ar_done <= (ar_done | (slv_arvalid & slv_arready)) & ~finish;
  end

  // ---- From the masters to the slaves -----------------------------------------------------------

  // At most one bit is high in a line of grant, so the last assignment of a loop is the only one.
  always_comb begin
    slv_arvalid = '0;
    slv_ar      = '0;
    slv_rready  = '0;

    for (int unsigned s = 0; s <= Slaves; s++) begin
      for (int unsigned m = 0; m < Masters; m++) begin
        if (grant[s][m]) begin
          slv_arvalid[s] = mst_arvalid[m] && !ar_done[s];
          slv_ar[s]      = mst_ar[m];

          slv_rready[s] = mst_rready[m];
        end
      end
    end
  end

  // ---- From the slaves to the masters -----------------------------------------------------------

  always_comb begin
    mst_arready = '0;
    mst_rvalid  = '0;
    mst_rid     = '0;
    mst_rdata   = '0;
    mst_rresp   = '0;
    mst_rlast   = '0;

    for (int unsigned s = 0; s <= Slaves; s++) begin
      for (int unsigned m = 0; m < Masters; m++) begin
        if (grant[s][m]) begin
          mst_arready[m] = slv_arready[s] && !ar_done[s];

          mst_rvalid[m] = slv_rvalid[s];
          mst_rid[m]    = slv_rid[s];
          mst_rdata[m]  = slv_rdata[s];
          mst_rresp[m]  = slv_rresp[s];
          mst_rlast[m]  = slv_rlast[s];
        end
      end
    end
  end

endmodule
