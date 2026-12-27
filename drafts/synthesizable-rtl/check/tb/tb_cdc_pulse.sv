`timescale 1ns / 1ps
// As many events on dst_clk as accepted ones, never one before it was sent. +src and +dst are the half periods in ps.
module tb_cdc_pulse;

  localparam int Events = 2000;

  int src_half = 5000, dst_half = 5000;
  logic src_clk = 0, dst_clk = 0, arst_n = 1, src_rst_n, dst_rst_n;
  logic src_pulse = 0, src_ready, dst_pulse;
  int sent = 0, received = 0;

  initial begin
    void'($value$plusargs("src=%d", src_half));
    void'($value$plusargs("dst=%d", dst_half));
  end
  always #(src_half * 1ps) src_clk = !src_clk;
  always #(dst_half * 1ps) dst_clk = !dst_clk;

  cdc_reset_sync u_src_rst (.clk(src_clk), .arst_n, .rst_n(src_rst_n));
  cdc_reset_sync u_dst_rst (.clk(dst_clk), .arst_n, .rst_n(dst_rst_n));
  cdc_pulse dut (.*);

  always @(posedge src_clk) if (src_rst_n && src_pulse && src_ready) sent++;
  always @(posedge dst_clk) if (dst_rst_n && dst_pulse) begin
    received++;
    if (received > sent) $fatal(1, "event %0d was never sent", received);
  end

  initial begin
    #1 arst_n = 0;
    #100 arst_n = 1;
    wait (src_rst_n && dst_rst_n);
    while (sent < Events) @(negedge src_clk) src_pulse = ($urandom_range(3) != 0);
    src_pulse = 0;
    repeat (20) @(posedge src_clk);
    repeat (20) @(posedge dst_clk);
    if (received != sent) $fatal(1, "%0d events sent, %0d received", sent, received);
    if (!src_ready) $fatal(1, "src_ready did not come back");
    $display("tb_cdc_pulse: ok, half periods %0d and %0d ps", src_half, dst_half);
    $finish;
  end

  initial #20ms $fatal(1, "blocked after %0d events", received);

endmodule
