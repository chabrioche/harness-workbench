// =================================================================================================
//  edge_detector
//
//  Gives a pulse of one cycle at each change of a level.
// =================================================================================================
//  Use        An action once per press of a button, or per change of a slow line.
//  Not for    A level that can change and come back between two edges of clk: nobody sees it.
//
//  Ports      level is already on clk: put cdc_sync_bit before if it comes from a pin or from
//             another clock. rise and fall are high for one cycle.
//  Latency    None: the pulse is in the first cycle of the new level.
//  Rate       One change per cycle.
//
//  Limits     If level is not at ResetValue when the reset ends, this counts as a change.
//  Reset      rst_n, asserted at any time and released on an edge of clk. The level before it is
//             taken as ResetValue.
//  Timing     rise and fall follow level through one gate, without a register in between.
// =================================================================================================

module edge_detector #(
  parameter logic ResetValue = 1'b0  // the level of the line at rest
) (
  input  logic clk,
  input  logic rst_n,

  input  logic level,
  output logic rise,
  output logic fall
);

  // The level one cycle ago. After a reset it is ResetValue, so a line at rest gives no edge.
  logic previous;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) previous <= ResetValue;
    else        previous <= level;
  end

  assign rise = level && !previous;
  assign fall = !level && previous;

endmodule
