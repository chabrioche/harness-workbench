`timescale 1ns / 1ps
// Fills, empties, and mixes both at random against a queue.
module tb_fifo;

  localparam int unsigned Aw = 4;

  logic clk = 0, rst_n = 0;
  logic push = 0, pop = 0, empty, full;
  logic [7:0] wdata = 0, rdata;
  logic [Aw:0] level;
  logic [7:0] model [$];

  always #5 clk = !clk;

  mmr_fifo #(.Width(8), .Aw(Aw)) dut (.*);

  // Drives one cycle, then compares with the queue.
  task automatic cycle(input logic do_push, input logic do_pop, input logic [7:0] value);
    @(negedge clk);
    push = do_push; pop = do_pop; wdata = value;
    if (do_pop && model.size() > 0 && rdata != model[0]) $fatal(1, "read %h, expected %h", rdata, model[0]);
    @(posedge clk);
    begin
      automatic int count = model.size();
      if (do_pop && count > 0) void'(model.pop_front());
      if (do_push && count < 2**Aw) model.push_back(value);
    end
    #1;
    if (int'(level) != model.size()) $fatal(1, "level %0d, expected %0d", level, model.size());
    if (empty != (model.size() == 0)) $fatal(1, "empty is wrong at %0d", model.size());
    if (full != (model.size() == 2**Aw)) $fatal(1, "full is wrong at %0d", model.size());
  endtask

  initial begin
    repeat (3) @(posedge clk);
    @(negedge clk) rst_n = 1;
    for (int i = 0; i < 2**Aw + 2; i++) cycle(1, 0, 8'(i));
    for (int i = 0; i < 2**Aw + 2; i++) cycle(0, 1, 0);
    for (int i = 0; i < 2000; i++) cycle(1'($urandom), 1'($urandom), 8'($urandom));
    $display("tb_fifo: ok");
    $finish;
  end

endmodule
