`timescale 1ns / 1ps
// The real synchronizer: the value of the reset, then a delay of exactly Stages edges.
module tb_cdc_sync_bit;

  logic clk = 0, rst_n = 1, d = 0;
  logic q2, q3;
  logic [2:0] past;

  always #5 clk = !clk;

  cdc_sync_bit #(.Stages(2), .ResetValue(1'b0)) dut2 (.clk, .rst_n, .d, .q(q2));
  cdc_sync_bit #(.Stages(3), .ResetValue(1'b1)) dut3 (.clk, .rst_n, .d, .q(q3));

  always @(posedge clk) past <= {past[1:0], d};

  initial begin
    #1 rst_n = 0;
    #1 if (q2 !== 1'b0 || q3 !== 1'b1) $fatal(1, "wrong value in reset: %b %b", q2, q3);
    @(negedge clk) rst_n = 1;
    for (int i = 0; i < 1000; i++) begin
      @(negedge clk);
      if (i >= 3 && q2 !== past[1]) $fatal(1, "2 stages: wrong delay");
      if (i >= 3 && q3 !== past[2]) $fatal(1, "3 stages: wrong delay");
      d = 1'($urandom);
    end
    $display("tb_cdc_sync_bit: ok");
    $finish;
  end

endmodule
