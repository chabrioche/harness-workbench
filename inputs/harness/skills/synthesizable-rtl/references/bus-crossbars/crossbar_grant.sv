// =================================================================================================
//  crossbar_grant
//
//  Decides which master talks to which slave: finds the slave of each address, then gives each
//  slave to one master.
// =================================================================================================
//  Use        Inside axi_crossbar_write and axi_crossbar_read, or in another interconnect.
//  Not for    One slave shared by several masters without addresses: use round_robin_arbiter.
//  Needs      round_robin_arbiter.
//
//  Ports      A master holds request high, with addr stable, until its bit is high in one line of
//             grant. This line is the one of its slave. It keeps the slave until finish is high for
//             one cycle on the same line. The line number Slaves is for the addresses that no slave
//             has.
//  Latency    One cycle from request to grant.
//  Rate       One cycle without a master between two transfers of the same slave.
//
//  Limits     A master has one slave at a time. The masters that want the same slave take turns, so
//             none waits for ever.
//  Reset      rst_n, asserted at any time and released on an edge of clk. No slave has a master
//             after it.
//  Timing     grant comes from registers. The path from addr goes through one comparison per slave,
//             then the choice.
//
//  Left out   Priorities between masters.
// =================================================================================================

module crossbar_grant #(
  parameter int unsigned                 Masters   = 2,   // 1 or more
  parameter int unsigned                 Slaves    = 2,   // 1 or more
  parameter int unsigned                 AddrWidth = 32,
  parameter logic [Slaves*AddrWidth-1:0] SlaveBase = '0,  // the first address of each slave
  parameter logic [Slaves*AddrWidth-1:0] SlaveMask = '1   // the bits of the address that choose it
) (
  input  logic                              clk,
  input  logic                              rst_n,

  // One line per master: it asks for the slave of this address
  input  logic [Masters-1:0]                request,
  input  logic [Masters-1:0][AddrWidth-1:0] addr,

  // The line number Slaves is for the addresses that no slave has
  output logic [Slaves:0][Masters-1:0]      grant,  // one line per slave, with one bit at most
  input  logic [Slaves:0]                   finish
);

  // ---- Slave of each address --------------------------------------------------------------------

  logic [Slaves-1:0][AddrWidth-1:0] base, mask;  // the parameters, one line per slave
  logic [Slaves:0][Masters-1:0]     wants;       // the same shape as grant
  logic [Masters-1:0]               served;      // the masters that already have a slave

  // As arrays of two dimensions, base[s] is the one of the slave s.
  assign base = SlaveBase;
  assign mask = SlaveMask;

  always_comb begin
    served = '0;
    for (int unsigned s = 0; s <= Slaves; s++) served |= grant[s];
  end

  always_comb begin
    wants = '0;

    for (int unsigned m = 0; m < Masters; m++) begin
      // The line of the unknown addresses, unless a slave has this one.
      wants[Slaves][m] = request[m] && !served[m];

      for (int unsigned s = 0; s < Slaves; s++) begin
        if ((addr[m] & mask[s]) == base[s]) begin
          wants[s][m]      = request[m] && !served[m];
          wants[Slaves][m] = 1'b0;
        end
      end
    end
  end

  // ---- Master of each slave ---------------------------------------------------------------------

  for (genvar s = 0; s <= Slaves; s++) begin : g_slave
    logic [Masters-1:0] chosen;  // the master that comes next
    logic               free;    // the slave has no master

    // The arbiter only sees the requests when the slave is free: a choice made before could let one of them pass twice.
    assign free = (grant[s] == '0);

    round_robin_arbiter #(
      .Requests (Masters)
    ) u_arbiter (
      .clk     (clk),
      .rst_n   (rst_n),
      .request (free ? wants[s] : '0),
      .grant   (chosen),
      .accept  (1'b1)
    );

    always_ff @(posedge clk or negedge rst_n) begin
      // The grant does not move until finish, even if the master stops asking: a burst is never cut.
      if (!rst_n)         grant[s] <= '0;
      else if (free)      grant[s] <= chosen;
      else if (finish[s]) grant[s] <= '0;
    end
  end

endmodule
