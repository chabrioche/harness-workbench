`timescale 1ns / 1ps
// Asserts at once, even without a clock. Releases after exactly Stages edges, and only on an edge.
module tb_cdc_reset_sync;

  logic clk = 0, run = 0, arst_n = 1;
  logic rst2_n, rst3_n;
  realtime last_edge = 0;
  int pause;

  always #5 if (run) clk = !clk;
  always @(posedge clk) last_edge = $realtime;

  cdc_reset_sync #(.Stages(2)) dut2 (.clk, .arst_n, .rst_n(rst2_n));
  cdc_reset_sync #(.Stages(3)) dut3 (.clk, .arst_n, .rst_n(rst3_n));

  always @(posedge rst2_n) if ($realtime > 0 && $realtime != last_edge) $fatal(1, "released between two edges");
  always @(posedge rst3_n) if ($realtime > 0 && $realtime != last_edge) $fatal(1, "released between two edges");

  initial begin
    #3 arst_n = 0;
    #1 if (rst2_n !== 0 || rst3_n !== 0) $fatal(1, "not asserted without a clock");
    run = 1;
    for (int i = 0; i < 200; i++) begin
      @(posedge clk) pause = 1 + $urandom_range(7);
      #pause arst_n = 1;
      @(posedge clk) #1 if (rst2_n !== 0 || rst3_n !== 0) $fatal(1, "released after 1 edge");
      @(posedge clk) #1 if (rst2_n !== 1 || rst3_n !== 0) $fatal(1, "wrong after 2 edges");
      @(posedge clk) #1 if (rst2_n !== 1 || rst3_n !== 1) $fatal(1, "wrong after 3 edges");
      pause = $urandom_range(20);
      #pause arst_n = 0;
      #0.1 if (rst2_n !== 0 || rst3_n !== 0) $fatal(1, "not asserted at once");
    end
    $display("tb_cdc_reset_sync: ok");
    $finish;
  end

endmodule
