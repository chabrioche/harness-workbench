// Checks the rules of a valid/ready stream, from outside the block. For simulation only.
//
// Use:     one instance per stream, at the ports of the block, in the bench or with bind.
// Checks:  once valid is high, it stays high and data does not move until ready. valid and ready are never X after the reset,
//          nor data while valid is high.
// Counts:  transfers and stalls (cycles with valid and without ready). A bench that ends with 0 of one of them did not test
//          this stream: compare them at the end.
// Not for: a stream that may withdraw its valid. APB, which has its own rules.
module stream_checker #(
  parameter int unsigned Width = 8,
  parameter string       Name  = "stream"
) (
  input logic             clk,
  input logic             rst_n,
  input logic             valid,
  input logic             ready,
  input logic [Width-1:0] data
);

  int unsigned transfers = 0;
  int unsigned stalls    = 0;

  logic             waiting = 1'b0;  // the previous cycle had valid without ready
  logic [Width-1:0] held;

  // === and not ==: with ==, a comparison with X is never true, and the check would pass.
  always @(posedge clk) begin
    if (rst_n !== 1'b1) begin
      waiting <= 1'b0;
    end else begin
      if ($isunknown(valid) || $isunknown(ready)) $fatal(1, "%s: valid is %b and ready is %b", Name, valid, ready);
      if (valid && $isunknown(data))              $fatal(1, "%s: data is %h while valid is high", Name, data);
      if (waiting && !valid)                      $fatal(1, "%s: valid fell before ready", Name);
      if (waiting && data !== held)               $fatal(1, "%s: data moved from %h to %h before ready", Name, held, data);

      waiting <= valid && !ready;
      held    <= data;
      if (valid && ready)  transfers <= transfers + 1;
      if (valid && !ready) stalls    <= stalls + 1;
    end
  end

endmodule
