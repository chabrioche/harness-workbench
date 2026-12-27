`timescale 1ns / 1ps
// Fills it, empties it, then random streams: words in order, none lost. +src and +dst are the half periods in ps.
module tb_cdc_fifo #(
  parameter int Depth = 16
);

  localparam int Words = 5000;
  localparam int Width = 24;

  int src_half = 5000, dst_half = 5000;
  logic wr_clk = 0, rd_clk = 0, arst_n = 1, wr_rst_n, rd_rst_n;
  logic wr_valid = 0, wr_ready, rd_valid, rd_ready = 0;
  logic [Width-1:0] wr_data = 0, rd_data, expected[$], held;
  logic waiting = 0;
  int wr_rate = 0, rd_rate = 0;  // chances out of 8
  int sent = 0, received = 0, start = 0, cycles = 0;

  initial begin
    void'($value$plusargs("src=%d", src_half));
    void'($value$plusargs("dst=%d", dst_half));
  end
  always #(src_half * 1ps) wr_clk = !wr_clk;
  always #(dst_half * 1ps) rd_clk = !rd_clk;

  cdc_reset_sync u_wr_rst (.clk(wr_clk), .arst_n, .rst_n(wr_rst_n));
  cdc_reset_sync u_rd_rst (.clk(rd_clk), .arst_n, .rst_n(rd_rst_n));
  cdc_fifo #(.Width(Width), .Depth(Depth)) dut (.*);

  always @(negedge wr_clk) if (wr_rst_n) begin
    wr_valid <= ($urandom_range(7) < wr_rate);
    wr_data  <= Width'($urandom);
  end
  always @(posedge wr_clk) if (wr_rst_n && wr_valid && wr_ready) begin
    expected.push_back(wr_data);
    sent++;
  end

  always @(negedge rd_clk) rd_ready <= ($urandom_range(7) < rd_rate);
  always @(posedge rd_clk) if (rd_rst_n) begin
    cycles++;
    if (waiting && !rd_valid) $fatal(1, "rd_valid fell before rd_ready");
    if (waiting && rd_data != held) $fatal(1, "rd_data moved before rd_ready");
    waiting = rd_valid && !rd_ready;
    held    = rd_data;
    if (rd_valid && rd_ready) begin
      if (expected.size() == 0) $fatal(1, "word %0d was never sent", received);
      if (rd_data != expected[0]) $fatal(1, "word %0d is %h, not %h", received, rd_data, expected[0]);
      void'(expected.pop_front());
      received++;
    end
  end

  // A pointer that changes two bits at once can be read as a value that it never had. The words do not always show it,
  // so look at the pointers themselves.
  logic [$clog2(Depth):0] wr_gray_old = 0, rd_gray_old = 0;
  always @(negedge wr_clk) begin
    if ($countones(dut.wr_gray ^ wr_gray_old) > 1) $fatal(1, "wr_gray changes several bits at once");
    wr_gray_old = dut.wr_gray;
  end
  always @(negedge rd_clk) begin
    if ($countones(dut.rd_gray ^ rd_gray_old) > 1) $fatal(1, "rd_gray changes several bits at once");
    rd_gray_old = dut.rd_gray;
  end

  task automatic settle();
    repeat (Depth + 20) @(posedge wr_clk);
    repeat (Depth + 20) @(posedge rd_clk);
  endtask

  task automatic stream(int wr, int rd);
    int target = sent + Words;
    wr_rate = wr;
    rd_rate = rd;
    wait (sent >= target);
  endtask

  initial begin
    #1 arst_n = 0;
    #100 arst_n = 1;
    wait (wr_rst_n && rd_rst_n);
    for (int i = 0; i < 3; i++) begin
      wr_rate = 8;
      rd_rate = 0;
      settle();
      if (expected.size() != Depth + 1) $fatal(1, "holds %0d words, not %0d", expected.size(), Depth + 1);
      if (wr_ready) $fatal(1, "wr_ready is high when it is full");
      wr_rate = 0;
      rd_rate = 8;
      settle();
      if (expected.size() != 0 || rd_valid) $fatal(1, "not empty: %0d words left", expected.size());
    end
    stream(8, 2);
    stream(2, 8);
    stream(5, 5);
    start  = received;
    cycles = 0;
    stream(8, 8);
    $display("tb_cdc_fifo: ok, depth %0d, half periods %0d and %0d ps, %0d words in 100 cycles of rd_clk", Depth,
             src_half, dst_half, (received - start) * 100 / cycles);
    wr_rate = 0;
    settle();
    if (received != sent) $fatal(1, "%0d words sent, %0d received", sent, received);
    $finish;
  end

  initial #50ms $fatal(1, "blocked after %0d words", received);

endmodule
