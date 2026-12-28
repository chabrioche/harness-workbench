// =================================================================================================
//  irq_controller
//
//  Gathers the events of several sources into one interrupt line, with registers to see, enable and
//  clear them.
// =================================================================================================
//  Use        A block or a small system with several events and one interrupt line. Behind
//             apb_slave, axil_slave or ahbl_slave.
//  Not for    A processor that already has a controller with a line per source.
//  Needs      irq_controller_pkg, that has the addresses of the registers.
//
//  Ports      source is on clk, and each bit is high for one cycle or more. For the register port,
//             the access takes place in the cycle where reg_req and reg_ready are both high.
//  Latency    Two cycles from source to irq.
//  Rate       One access per cycle. reg_ready is always high.
//
//  Limits     An event that comes in the cycle where software clears it is not lost. A source that
//             stays high cannot be cleared: remove its cause first. Two events of one source before
//             the clear count as one. An unknown address gives an error and changes nothing. A
//             write to active is ignored, without an error.
//  Reset      rst_n, asserted at any time and released on an edge of clk. Nothing is pending nor
//             enabled.
//  Timing     irq comes from a register, so it has no glitch. From another clock, cross each source
//             with cdc_pulse, or with cdc_sync_bit if it is a level.
//
//  Left out   Priorities, and the number of the first event: software reads active.
// =================================================================================================

module irq_controller #(
  parameter int unsigned Sources = 8  // from 1 to 32
) (
  input  logic                                      clk,
  input  logic                                      rst_n,

  // Register port: an access takes place in the cycle where reg_req and reg_ready are both high
  input  logic                                      reg_req,
  input  logic                                      reg_write,
  input  logic [11:0]                               reg_addr,
  input  logic [irq_controller_pkg::RegWidth-1:0]   reg_wdata,
  input  logic [irq_controller_pkg::RegWidth/8-1:0] reg_wstrb,
  output logic                                      reg_ready,
  output logic [irq_controller_pkg::RegWidth-1:0]   reg_rdata,
  output logic                                      reg_error,

  // The events, and the line that they raise
  input  logic [Sources-1:0]                        source,
  output logic                                      irq
);

  localparam int unsigned Width = irq_controller_pkg::RegWidth;

  if (Sources < 1 || Sources > Width) begin : g_check_sources
    $error("Sources must be from 1 to 32");
  end

  // The registers have the width of the bus. Known has a bit at 1 for each source: synthesis removes the others.
  localparam logic [Width-1:0] Known = {Width{1'b1}} >> (Width - Sources);

  logic [Width-1:0] pending, enable;
  logic [Width-1:0] active;  // the events that raise irq

  assign active = pending & enable;

  // ---- Access -----------------------------------------------------------------------------------

  logic             write;    // software writes in this cycle
  logic [Width-1:0] wmask;    // the bits that it writes: the sources in the bytes of reg_wstrb
  logic [Width-1:0] ones;     // those that it writes at 1
  logic [Width-1:0] cleared;  // the events that it clears
  logic [Width-1:0] forced;   // the events that it sets

  // The registers always answer in the same cycle.
  assign reg_ready = 1'b1;

  assign write = reg_req && reg_write;
  assign ones  = reg_wdata & wmask;

  assign cleared = (write && reg_addr == irq_controller_pkg::PendingAddr) ? ones : '0;
  assign forced  = (write && reg_addr == irq_controller_pkg::ForceAddr)   ? ones : '0;

  always_comb begin
    for (int unsigned i = 0; i < Width; i++) wmask[i] = reg_wstrb[i/8] && Known[i];
  end

  always_comb begin
    reg_rdata = '0;
    reg_error = 1'b0;

    case (reg_addr)
      irq_controller_pkg::PendingAddr: reg_rdata = pending;
      irq_controller_pkg::EnableAddr:  reg_rdata = enable;
      irq_controller_pkg::ActiveAddr:  reg_rdata = active;
      irq_controller_pkg::ForceAddr:   reg_rdata = '0;
      default:                         reg_error = reg_req;
    endcase
  end

  // ---- Events -----------------------------------------------------------------------------------

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      pending <= '0;
      irq     <= 1'b0;
    end else begin
      pending <= (pending & ~cleared) | Width'(source) | forced;  // source comes after cleared, so that it wins
      // From a register: the line that goes to the processor has no glitch.
      irq     <= (active != '0);
    end
  end

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      enable <= '0;
    end else if (write && reg_addr == irq_controller_pkg::EnableAddr) begin
      // The bytes that software does not write keep their value.
      enable <= (enable & ~wmask) | ones;
    end
  end

endmodule
