// =================================================================================================
//  block_regs_pkg
//
//  The registers of a block: the address of each one, the place of each field and its value after a
//  reset.
// =================================================================================================
//  Use        With block_regs, and in every module that reads a field. A model to copy and to
//             adapt.
//  Not for    Constants that have nothing to do with the registers.
//
//  Ports      None. This is the only place that knows where a bit is. To move a field, change its
//             line here: the bank and the block use its name. The first field of a struct is the
//             upper one.
//
//  Limits     Each struct has the width of the bus. The bank refuses the others, so a field that is
//             moved or widened without changing the reserved bits stops the build.
//  Reset      One constant per field, and not one for the whole register: a value stays with its
//             field when the field moves.
// =================================================================================================

package block_regs_pkg;

  localparam int unsigned RegWidth = 32;

  // ---- Addresses, in bytes ----------------------------------------------------------------------

  localparam logic [11:0] CtrlAddr   = 12'h000;
  localparam logic [11:0] StatusAddr = 12'h004;
  localparam logic [11:0] EventsAddr = 12'h008;

  // ---- ctrl: software reads and writes it -------------------------------------------------------

  typedef struct packed {
    logic [23:0] reserved;
    logic [3:0]  divider;
    logic [1:0]  mode;
    logic        irq_enable;
    logic        enable;
  } ctrl_t;

  // Some synthesis tools refuse a pattern with the names of the fields, such as '{divider: 4'd1, default: '0}.
  localparam logic [3:0] CtrlDividerReset   = 4'd1;
  localparam logic [1:0] CtrlModeReset      = 2'd0;
  localparam logic       CtrlIrqEnableReset = 1'b0;
  localparam logic       CtrlEnableReset    = 1'b0;

  // ---- status: software only reads it -----------------------------------------------------------

  typedef struct packed {
    logic [22:0] reserved;
    logic [7:0]  level;
    logic        busy;
  } status_t;

  // ---- events: the block sets a bit, software clears it by writing 1 ----------------------------

  // All are 0 after a reset.
  typedef struct packed {
    logic [29:0] reserved;
    logic        overflow;
    logic        done;
  } events_t;

endpackage
