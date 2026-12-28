// =================================================================================================
//  block_regs
//
//  The bank of registers of a block. A model to copy and to adapt: it has one register of each
//  usual kind.
// =================================================================================================
//  Use        Behind apb_slave, axil_slave or ahbl_slave. ctrl is written by software. status is
//             read straight from the block. A bit of events_set that is high for one cycle sets the
//             same bit of events, and software clears it by writing 1.
//  Not for    A memory or a table: a register per word costs too much.
//  Needs      block_regs_pkg, that has the address, the fields and the reset value of each
//             register.
//
//  Ports      The fields are used by their name only, here and in the block, never by the number of
//             a bit.
//  Latency    None: the access takes place in the cycle of reg_req.
//  Rate       One access per cycle. reg_ready is always high.
//
//  Limits     An unknown address gives an error and changes nothing. A write to status is ignored,
//             without an error. The reserved bits read as 0, whatever software writes. When the
//             block sets an event in the cycle where software clears it, it stays set: no event is
//             lost.
//  Reset      rst_n, asserted at any time and released on an edge of clk. The values are in
//             block_regs_pkg.
//  Timing     Everything here is on the clock of the bus. From or to another clock, cross first.
//
//  Left out   An interrupt line. Make it in the block, from events and ctrl.irq_enable, or use
//             irq_controller.
// =================================================================================================

module block_regs (
  input  logic                                          clk,
  input  logic                                          rst_n,

  // Register port: an access takes place in the cycle where reg_req and reg_ready are both high
  input  logic                                          reg_req,
  input  logic                                          reg_write,
  input  logic [11:0]                                   reg_addr,
  input  logic [block_regs_pkg::RegWidth-1:0]           reg_wdata,
  input  logic [block_regs_pkg::RegWidth/8-1:0]         reg_wstrb,
  output logic                                          reg_ready,
  output logic [block_regs_pkg::RegWidth-1:0]           reg_rdata,
  output logic                                          reg_error,

  // The registers, as the block sees them
  output block_regs_pkg::ctrl_t                         ctrl,
  input  block_regs_pkg::status_t                       status,
  input  block_regs_pkg::events_t                       events_set,
  output block_regs_pkg::events_t                       events
);

  localparam int unsigned Width = block_regs_pkg::RegWidth;

  if ($bits(ctrl) != Width || $bits(status) != Width || $bits(events) != Width) begin : g_check_widths
    $error("Each register of block_regs_pkg must be RegWidth bits wide");
  end

  logic             write_ctrl, write_events;
  logic [Width-1:0] wmask;    // the bits of the bytes that software writes
  logic [Width-1:0] cleared;  // the events that software clears in this cycle

  // ---- Access -----------------------------------------------------------------------------------

  // The registers always answer in the same cycle.
  assign reg_ready = 1'b1;

  assign write_ctrl   = reg_req && reg_write && (reg_addr == block_regs_pkg::CtrlAddr);
  assign write_events = reg_req && reg_write && (reg_addr == block_regs_pkg::EventsAddr);

  always_comb begin
    for (int unsigned i = 0; i < Width; i++) wmask[i] = reg_wstrb[i/8];
  end

  always_comb begin
    reg_rdata = '0;
    reg_error = 1'b0;

    case (reg_addr)
      block_regs_pkg::CtrlAddr:   reg_rdata = ctrl;
      block_regs_pkg::StatusAddr: reg_rdata = status;
      block_regs_pkg::EventsAddr: reg_rdata = events;
      default:                    reg_error = reg_req;
    endcase
  end

  // ---- ctrl: software writes it -----------------------------------------------------------------

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      ctrl            <= '0;
      ctrl.divider    <= block_regs_pkg::CtrlDividerReset;
      ctrl.mode       <= block_regs_pkg::CtrlModeReset;
      ctrl.irq_enable <= block_regs_pkg::CtrlIrqEnableReset;
      ctrl.enable     <= block_regs_pkg::CtrlEnableReset;
    end else if (write_ctrl) begin
      // The bytes that software does not write keep their value.
      ctrl          <= (ctrl & ~wmask) | (reg_wdata & wmask);
      // The reserved bits read as 0, whatever software writes.
      ctrl.reserved <= '0;
    end
  end

  // ---- events: the block sets them, software clears them ----------------------------------------

  assign cleared = write_events ? (reg_wdata & wmask) : '0;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      events <= '0;
    end else begin
      events          <= (events & ~cleared) | events_set;  // events_set comes last, so that it wins
      events.reserved <= '0;
    end
  end

endmodule
