// Gives a pulse of one cycle at a regular interval, to do something slowly without another clock.
//
// Use:       to look at an input every millisecond, to blink a light, or to count a time in a longer unit.
// Not for:   a clock: tick is an enable, and never goes to the clock of a register.
// Needs:     none.
// Ports:     while enable is high, tick is high for one cycle out of Period. enable low stops it and starts the
//            interval again.
// Latency:   the first tick is in the cycle number Period after enable goes high.
// Rate:      one tick every Period cycles, without any drift.
// Limits:    with a Period of 1, tick is high as long as enable is.
// Reset:     rst_n, asserted at any time and released on an edge of clk. The interval starts again.
// Timing:    tick goes through one comparison after a register. If many registers use it, put it in a register first.
// Left out:  a period that changes while it works.
module tick_generator #(
  parameter int unsigned Period = 1000  // in cycles of clk, 1 or more
) (
  input  logic clk,
  input  logic rst_n,

  input  logic enable,
  output logic tick
);

  if (Period < 1) begin : g_check_period
    $error("Period must be 1 or more");
  end

  localparam int unsigned           CountWidth = (Period < 2) ? 1 : $clog2(Period);
  localparam logic [CountWidth-1:0] LastCount  = CountWidth'(Period - 1);

  logic [CountWidth-1:0] count;  // the cycles of the interval that are over

  assign tick = enable && (count == LastCount);

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n)               count <= '0;
    else if (!enable || tick) count <= '0;
    else                      count <= count + CountWidth'(1);
  end

endmodule
