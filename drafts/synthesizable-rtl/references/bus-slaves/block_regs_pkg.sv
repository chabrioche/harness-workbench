// The registers of a block: the address of each one, and the place of each field. A model to copy and to adapt.
//
// This is the only place that knows where a bit is. To move a field, change its line here: the bank and the block use
// its name. The first field of a struct is the upper one.
// Each struct has the width of the bus. The bank refuses the others, so a field that is moved or widened without
// changing the reserved bits stops the build.
package block_regs_pkg;

  localparam int unsigned RegWidth = 32;

  // In bytes
  localparam logic [11:0] CtrlAddr   = 12'h000;
  localparam logic [11:0] StatusAddr = 12'h004;
  localparam logic [11:0] EventsAddr = 12'h008;

  // Software reads and writes it.
  typedef struct packed {
    logic [23:0] reserved;
    logic [3:0]  divider;
    logic [1:0]  mode;
    logic        irq_enable;
    logic        enable;
  } ctrl_t;

  // Software only reads it.
  typedef struct packed {
    logic [22:0] reserved;
    logic [7:0]  level;
    logic        busy;
  } status_t;

  // The block sets a bit, software clears it by writing 1.
  typedef struct packed {
    logic [29:0] reserved;
    logic        overflow;
    logic        done;
  } events_t;

endpackage
