`timescale 1ns / 1ps
// Random words in order, with a sender and a receiver that pause. +src and +dst are the half periods in ps.
module tb_cdc_word;

  localparam int Words = 2000;
  localparam int Width = 24;

  int src_half = 5000, dst_half = 5000;
  logic src_clk = 0, dst_clk = 0, arst_n = 1, src_rst_n, dst_rst_n;
  logic src_valid = 0, src_ready, dst_valid, dst_ready = 0;
  logic [Width-1:0] src_data = 0, dst_data, expected[$], held;
  logic waiting = 0;
  int sent = 0, received = 0;

  initial begin
    void'($value$plusargs("src=%d", src_half));
    void'($value$plusargs("dst=%d", dst_half));
  end
  always #(src_half * 1ps) src_clk = !src_clk;
  always #(dst_half * 1ps) dst_clk = !dst_clk;

  cdc_reset_sync u_src_rst (.clk(src_clk), .arst_n, .rst_n(src_rst_n));
  cdc_reset_sync u_dst_rst (.clk(dst_clk), .arst_n, .rst_n(dst_rst_n));
  cdc_word #(.Width(Width)) dut (.*);

  // Between two words, src_data moves: a word that was not kept is seen.
  always @(negedge src_clk) if (src_rst_n) begin
    src_valid <= (sent < Words) && ($urandom_range(3) != 0);
    src_data  <= Width'($urandom);
  end
  always @(posedge src_clk) if (src_rst_n && src_valid && src_ready) begin
    expected.push_back(src_data);
    sent++;
  end

  always @(negedge dst_clk) dst_ready <= ($urandom_range(2) == 0);
  always @(posedge dst_clk) if (dst_rst_n) begin
    if (waiting && !dst_valid) $fatal(1, "dst_valid fell before dst_ready");
    if (waiting && dst_data != held) $fatal(1, "dst_data moved before dst_ready");
    waiting = dst_valid && !dst_ready;
    held    = dst_data;
    if (dst_valid && dst_ready) begin
      if (expected.size() == 0) $fatal(1, "word %0d was never sent", received);
      if (dst_data != expected[0]) $fatal(1, "word %0d is %h, not %h", received, dst_data, expected[0]);
      void'(expected.pop_front());
      received++;
    end
  end

  initial begin
    #1 arst_n = 0;
    #100 arst_n = 1;
    wait (received == Words);
    repeat (20) @(posedge dst_clk);
    if (received != sent) $fatal(1, "%0d words sent, %0d received", sent, received);
    $display("tb_cdc_word: ok, half periods %0d and %0d ps", src_half, dst_half);
    $finish;
  end

  initial #20ms $fatal(1, "blocked after %0d words", received);

endmodule
