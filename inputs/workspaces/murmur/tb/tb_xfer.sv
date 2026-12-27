`timescale 1ns / 1ps
// 500 words in order, from a fast clock to a slow one, with a receiver that is not always ready.
module tb_xfer;

  localparam int unsigned Words = 500;

  logic src_clk = 0, dst_clk = 0, src_rst_n = 0, dst_rst_n = 0;
  logic src_valid = 0, src_ready, dst_valid, dst_ready = 0;
  logic [7:0] src_data = 0, dst_data;
  int received = 0;

  always #3.7 src_clk = !src_clk;
  always #11.3 dst_clk = !dst_clk;

  mmr_xfer #(.Width(8)) dut (.*);

  initial begin
    #50 @(negedge src_clk) src_rst_n = 1;
    @(negedge dst_clk) dst_rst_n = 1;
    for (int i = 0; i < Words; i++) begin
      @(negedge src_clk);
      src_valid = 1;
      src_data  = 8'(i * 7);
      while (!src_ready) @(negedge src_clk);
      @(negedge src_clk) src_valid = 0;
    end
  end

  always @(negedge dst_clk) dst_ready <= 1'($urandom);

  always @(posedge dst_clk) begin
    if (dst_valid && dst_ready) begin
      if (dst_data != 8'(received * 7)) $fatal(1, "word %0d is %h", received, dst_data);
      received <= received + 1;
      if (received == Words - 1) begin
        $display("tb_xfer: ok");
        $finish;
      end
    end
  end

  initial #2ms $fatal(1, "only %0d words arrived", received);

endmodule
