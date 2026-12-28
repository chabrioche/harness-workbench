// =================================================================================================
//  glitch_filter
//
//  Ignores the short changes of a line: its output changes only when the input has kept its new
//  level long enough.
// =================================================================================================
//  Use        The bounces of a button or a switch, or a line with short parasites.
//  Not for    A signal whose shortest useful level is shorter than the parasites: no filter can
//             tell them apart.
//
//  Ports      d is already on clk: put cdc_sync_bit before, and never read the pin here.
//  Latency    Cycles edges of clk from a change of d to the same change of q, in both directions.
//  Rate       Two changes of q are at least Cycles cycles apart.
//
//  Limits     A level that lasts less than Cycles cycles is ignored, and one that lasts Cycles
//             cycles or more goes through. A level that comes back too early starts the count
//             again.
//  Reset      rst_n, asserted at any time and released on an edge of clk. q is then ResetValue.
//  Timing     q comes from a register.
//
//  Left out   A length that changes while it works.
// =================================================================================================

module glitch_filter #(
  parameter int unsigned Cycles     = 16,   // 1 or more
  parameter logic        ResetValue = 1'b0  // the level of the line at rest
) (
  input  logic clk,
  input  logic rst_n,

  input  logic d,
  output logic q
);

  if (Cycles < 1) begin : g_check_cycles
    $error("Cycles must be 1 or more");
  end

  localparam int unsigned           CountWidth = (Cycles < 2) ? 1 : $clog2(Cycles);
  localparam logic [CountWidth-1:0] LastCount  = CountWidth'(Cycles - 1);

  logic [CountWidth-1:0] count;  // the cycles for which d has been different from q, before this one

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      count <= '0;
      q     <= ResetValue;
    // One cycle at the old level is enough to start again: the time of several glitches does not add up.
    end else if (d == q) begin
      count <= '0;
    end else if (count == LastCount) begin
      count <= '0;
      q     <= d;
    end else begin
      count <= count + CountWidth'(1);
    end
  end

endmodule
