// =================================================================================================
//  irq_controller_pkg
//
//  The registers of irq_controller: their addresses.
// =================================================================================================
//  Use        With irq_controller, and in the benches that reach its registers.
//  Not for    The names of the sources: they belong to the project.
//
//  Ports      None. In every register, the bit i is the one of the source i. The bits above the
//             sources read as 0.
//
//  Reset      Every register is 0 after a reset: nothing is enabled.
// =================================================================================================

package irq_controller_pkg;

  localparam int unsigned RegWidth = 32;

  // ---- Addresses, in bytes ----------------------------------------------------------------------

  localparam logic [11:0] PendingAddr = 12'h000;  // the events seen. Writing 1 clears a bit
  localparam logic [11:0] EnableAddr  = 12'h004;  // the events that raise irq. Read and write
  localparam logic [11:0] ActiveAddr  = 12'h008;  // the events that raise irq now. Read only
  localparam logic [11:0] ForceAddr   = 12'h00C;  // writing 1 sets a bit of pending, to test the software. Reads as 0

endpackage
