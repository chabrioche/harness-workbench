`timescale 1ns / 1ps
// A bench that checks itself, for a block with a valid/ready stream at each side. A model to copy and to adapt.
// Needs stream_checker.
//
// Adapt:   the instance of the block, and the function expected(), which says what must come out. Write it from the
//          specification, never from the RTL: a copy of the RTL has the same faults.
// Fails:   with $fatal, so that the command returns an error, on a wrong word, a word too many, a word that is missing,
//          a rule of the stream, or a simulation that does not end.
// Seed:    +seed=N runs the same words again. It is printed at the start.
module tb_my_block;

  localparam int unsigned Width = 8;
  localparam int unsigned Words = 2000;

  logic             clk = 1'b0, rst_n = 1'b0;
  logic             in_valid = 1'b0, in_ready, out_valid, out_ready = 1'b0;
  logic [Width-1:0] in_data = '0, out_data;

  int unsigned      seed = 1;
  int unsigned      sent = 0, received = 0, resets = 0;
  logic [Width-1:0] scoreboard [$];  // what must still come out, in order

  always #5 clk = !clk;

  my_block #(.Width(Width)) dut (.*);

  stream_checker #(.Width(Width), .Name("in"))  u_in  (.clk, .rst_n, .valid(in_valid),  .ready(in_ready),  .data(in_data));
  stream_checker #(.Width(Width), .Name("out")) u_out (.clk, .rst_n, .valid(out_valid), .ready(out_ready), .data(out_data));

  function automatic logic [Width-1:0] expected(input logic [Width-1:0] data);
    return data;
  endfunction

  // The values at the limits come more often than chance would bring them.
  function automatic logic [Width-1:0] stimulus();
    case ($urandom_range(7))
      0:       return '0;
      1:       return '1;
      default: return Width'($urandom);
    endcase
  endfunction

  // Inputs move on the falling edge: on the rising one, the block and the bench would race.
  always @(negedge clk) begin
    if (!rst_n) begin
      in_valid  <= 1'b0;
      out_ready <= 1'b0;
    end else begin
      // Long phases with and without ready fill the block, then empty it. A ready that changes at each cycle does neither.
      out_ready <= (received[6] ? $urandom_range(7) == 0 : $urandom_range(7) != 0);
      if (!in_valid || in_taken) begin
        in_valid <= (sent < Words) && ($urandom_range(3) != 0);
        in_data  <= stimulus();
      end
    end
  end

  logic in_taken = 1'b0;  // the word on the input was accepted at the last rising edge

  always @(posedge clk) begin
    in_taken <= rst_n && in_valid && in_ready;
    if (!rst_n) begin
      scoreboard.delete();
    end else begin
      if (in_valid && in_ready) begin
        scoreboard.push_back(expected(in_data));
        sent <= sent + 1;
      end
      if (out_valid && out_ready) begin
        if (scoreboard.size() == 0)           $fatal(1, "a word came out that nobody sent: %h", out_data);
        if (out_data !== scoreboard[0])       $fatal(1, "word %0d is %h, expected %h", received, out_data, scoreboard[0]);
        void'(scoreboard.pop_front());
        received <= received + 1;
      end
    end
  end

  initial begin
    void'($value$plusargs("seed=%d", seed));
    void'($urandom(seed));
    $display("tb_my_block: seed %0d", seed);

    repeat (3) @(negedge clk);
    rst_n = 1'b1;
    // A second reset in the middle of the work: a register without a reset only shows there.
    wait (sent > Words / 4);
    @(negedge clk) rst_n = 1'b0;
    repeat (2) @(negedge clk);
    if (out_valid !== 1'b0) $fatal(1, "out_valid is %b during the reset", out_valid);
    rst_n = 1'b1;
    resets++;

    wait (sent == Words);
    wait (scoreboard.size() == 0);
    repeat (20) @(posedge clk);  // a word too many would come now

    // A bench that compared nothing must not say ok.
    if (received < Words / 2 || u_in.stalls == 0 || u_out.stalls == 0 || resets == 0)
      $fatal(1, "not tested: %0d words, %0d and %0d stalls", received, u_in.stalls, u_out.stalls);
    $display("tb_my_block: ok, %0d words, %0d stalls at the input", received, u_in.stalls);
    $finish;
  end

  initial #1ms $fatal(1, "stuck after %0d words sent and %0d received", sent, received);

endmodule
