// Decides which master talks to which slave: finds the slave of each address, then gives each slave to one master.
//
// Use:       inside axi_crossbar_write and axi_crossbar_read, or in another interconnect.
// Not for:   one slave shared by several masters without addresses: the choice of a turn is enough.
// Needs:     none.
// Ports:     a master holds request high, with addr stable, until its bit is high in one line of grant. This line is
//            the one of its slave. It keeps the slave until finish is high for one cycle on the same line. The line
//            number Slaves is for the addresses that no slave has.
// Latency:   one cycle from request to grant.
// Rate:      one cycle without a master between two transfers of the same slave.
// Limits:    a master has one slave at a time. The masters that want the same slave take turns, so none waits for ever.
// Reset:     rst_n, asserted at any time and released on an edge of clk. No slave has a master after it.
// Timing:    grant comes from registers. The path from addr goes through one comparison per slave, then the choice.
// Left out:  priorities between masters.
module crossbar_grant #(
  parameter int unsigned                 Masters   = 2,   // 1 or more
  parameter int unsigned                 Slaves    = 2,   // 1 or more
  parameter int unsigned                 AddrWidth = 32,
  parameter logic [Slaves*AddrWidth-1:0] SlaveBase = '0,  // the first address of each slave
  parameter logic [Slaves*AddrWidth-1:0] SlaveMask = '1   // the bits of the address that choose it
) (
  input  logic                              clk,
  input  logic                              rst_n,

  input  logic [Masters-1:0]                request,
  input  logic [Masters-1:0][AddrWidth-1:0] addr,

  output logic [Slaves:0][Masters-1:0]      grant,  // one line per slave, with one bit at most
  input  logic [Slaves:0]                   finish
);

  // ---- Slave of each address --------------------------------------------------------------------

  logic [Slaves-1:0][AddrWidth-1:0] base, mask;  // the parameters, one line per slave
  logic [Slaves:0][Masters-1:0]     wants;       // the same shape as grant
  logic [Masters-1:0]               served;      // the masters that already have a slave

  assign base = SlaveBase;
  assign mask = SlaveMask;

  always_comb begin
    served = '0;
    for (int unsigned s = 0; s <= Slaves; s++) served |= grant[s];
  end

  always_comb begin
    wants = '0;

    for (int unsigned m = 0; m < Masters; m++) begin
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
    logic [Masters-1:0] turn;    // the masters after the last one served, which go first
    logic [Masters-1:0] first;   // those that want the slave and go first, or all of them if there is none
    logic [Masters-1:0] chosen;  // the lowest of them

    assign first  = ((wants[s] & turn) != '0) ? (wants[s] & turn) : wants[s];
    assign chosen = first & (~first + Masters'(1));

    always_ff @(posedge clk or negedge rst_n) begin
      if (!rst_n) begin
        grant[s] <= '0;
        turn     <= '0;
      end else if (grant[s] == '0) begin
        grant[s] <= chosen;

        // Every bit above the chosen one. With no request, nothing is chosen and the turn does not move.
        if (chosen != '0) turn <= ~(chosen | (chosen - Masters'(1)));
      end else if (finish[s]) begin
        grant[s] <= '0;
      end
    end
  end

endmodule
