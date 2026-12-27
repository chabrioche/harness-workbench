`timescale 1ns / 1ps
// The transmitter against the time of each bit, and the receiver against frames made by hand.
module tb_line;
  import mmr_pkg::*;

  // A tick every 4 cycles: a bit lasts 64 cycles of 20 ns.
  localparam time Bit = 1280ns;

  logic clk = 0, rst_n = 0, en = 0, tick;
  logic tx_valid = 0, tx_ready, txd;
  logic [7:0] tx_data = 0;
  logic rxd = 1, rx_valid, frame_err;
  logic [7:0] rx_data;
  logic [8:0] got [$];

  always #10 clk = !clk;

  mmr_baud u_baud (.clk, .rst_n, .en, .inc(16'h4000), .tick);
  mmr_tx u_tx (.clk, .rst_n, .en, .tick, .valid(tx_valid), .ready(tx_ready), .data(tx_data), .txd);
  mmr_rx u_rx (.clk, .rst_n, .en, .tick, .rxd, .valid(rx_valid), .data(rx_data), .frame_err);

  always @(posedge clk) if (rx_valid) got.push_back({frame_err, rx_data});

  task automatic check_tx(input logic [7:0] value);
    @(negedge clk);
    while (!tx_ready) @(negedge clk);
    tx_valid = 1; tx_data = value;
    @(negedge clk) tx_valid = 0;
    #(Bit / 2);
    if (txd != 0) $fatal(1, "no start bit for %h", value);
    for (int i = 0; i < 8; i++) begin
      #(Bit);
      if (txd != value[i]) $fatal(1, "bit %0d of %h is wrong", i, value);
    end
    #(Bit);
    if (txd != 1) $fatal(1, "no stop bit for %h", value);
  endtask

  task automatic frame(input logic [7:0] value, input logic stop);
    rxd = 0; #(Bit);
    for (int i = 0; i < 8; i++) begin rxd = value[i]; #(Bit); end
    rxd = stop; #(Bit);
    rxd = 1; #(Bit);
  endtask

  task automatic check_rx(input logic [7:0] value, input logic err);
    if (got.size() != 1 || got[0] != {err, value}) $fatal(1, "%0d words, %h expected", got.size(), value);
    got.delete();
  endtask

  initial begin
    repeat (3) @(posedge clk);
    @(negedge clk) rst_n = 1;
    repeat (3) @(negedge clk);
    en = 1;
    check_tx(8'h00); check_tx(8'hA5); check_tx(8'hFF);
    frame(8'h3C, 1); check_rx(8'h3C, 0);
    frame(8'h81, 1); check_rx(8'h81, 0);
    // A pulse shorter than half a bit is not a start bit.
    rxd = 0; #(Bit / 4); rxd = 1; #(2 * Bit);
    if (got.size() != 0) $fatal(1, "a glitch was received");
    // One bad sample in the middle of a bit changes nothing.
    fork
      frame(8'h00, 1);
      begin #(Bit * 3 + Bit / 2 - 40ns); rxd = 1; #80ns rxd = 0; end
    join
    check_rx(8'h00, 0);
    frame(8'hC3, 0);
    if (got.size() == 0 || got[0] != {1'b1, 8'hC3}) $fatal(1, "the missing stop bit was not seen");
    $display("tb_line: ok");
    $finish;
  end

endmodule
