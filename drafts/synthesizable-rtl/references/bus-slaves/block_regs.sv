// The bank of registers of a block, behind apb_slave, axil_slave or ahbl_slave, on the clock of the bus.
// Needs block_regs_pkg. A model to copy and to adapt: it has one register of each usual kind.
//
// Fields:  used by their name only, here and in the block, never by the number of a bit. See block_regs_pkg.
// Kinds:   ctrl is written by software. status is read straight from the block. A bit of events_set that is high for
//          one cycle sets the same bit of events, and software clears it by writing 1.
// Races:   when the block sets an event in the cycle where software clears it, it stays set: no event is lost.
// Access:  in one cycle, reg_ready is always high. An unknown address gives an error and changes nothing. A write to
//          status is ignored, without an error.
// Reserved bits read as 0.
// Clocks:  everything here is on the clock of the bus. From or to another clock, cross first.
module block_regs (
  input  logic                                          clk,
  input  logic                                          rst_n,

  input  logic                                          reg_req,
  input  logic                                          reg_write,
  input  logic [11:0]                                   reg_addr,
  input  logic [block_regs_pkg::RegWidth-1:0]           reg_wdata,
  input  logic [block_regs_pkg::RegWidth/8-1:0]         reg_wstrb,
  output logic                                          reg_ready,
  output logic [block_regs_pkg::RegWidth-1:0]           reg_rdata,
  output logic                                          reg_error,

  output block_regs_pkg::ctrl_t                         ctrl,
  input  block_regs_pkg::status_t                       status,
  input  block_regs_pkg::events_t                       events_set,
  output block_regs_pkg::events_t                       events
);

  localparam int unsigned Width = block_regs_pkg::RegWidth;

  if ($bits(ctrl) != Width || $bits(status) != Width || $bits(events) != Width) begin : g_check_widths
    $error("Each register of block_regs_pkg must be RegWidth bits wide");
  end

  logic             write;
  logic [Width-1:0] wmask;  // the bits of the bytes that are written

  assign write     = reg_req && reg_write;
  assign reg_ready = 1'b1;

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

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      ctrl            <= '0;
      ctrl.divider    <= block_regs_pkg::CtrlDividerReset;
      ctrl.mode       <= block_regs_pkg::CtrlModeReset;
      ctrl.irq_enable <= block_regs_pkg::CtrlIrqEnableReset;
      ctrl.enable     <= block_regs_pkg::CtrlEnableReset;
    end else if (write && reg_addr == block_regs_pkg::CtrlAddr) begin
      ctrl          <= (ctrl & ~wmask) | (reg_wdata & wmask);
      ctrl.reserved <= '0;
    end
  end

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      events <= '0;
    end else begin
      if (write && reg_addr == block_regs_pkg::EventsAddr) begin
        events <= (events & ~(reg_wdata & wmask)) | events_set;
      end else begin
        events <= events | events_set;
      end
      events.reserved <= '0;
    end
  end

endmodule
