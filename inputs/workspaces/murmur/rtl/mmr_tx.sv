// Sends one start bit, eight data bits, the lowest first, and one stop bit.
module mmr_tx (
  input  logic       clk,
  input  logic       rst_n,
  input  logic       en,
  input  logic       tick,
  input  logic       valid,
  output logic       ready,
  input  logic [7:0] data,
  output logic       txd
);

  logic       busy;
  logic [3:0] phase;   // ticks in the current bit
  logic [3:0] bits;    // bits left after the current one
  logic [8:0] shift;

  assign ready = en && !busy;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      busy  <= 1'b0;
      phase <= '0;
      bits  <= '0;
      shift <= '1;
      txd   <= 1'b1;
    end else if (!en) begin
      busy <= 1'b0;
      txd  <= 1'b1;
    end else if (!busy) begin
      if (valid) begin
        busy  <= 1'b1;
        phase <= '0;
        bits  <= 4'd9;
        shift <= {1'b1, data};
        txd   <= 1'b0;
      end
    end else if (tick) begin
      phase <= phase + 1'b1;
      if (phase == 4'd15) begin
        if (bits == 4'd0) begin
          busy <= 1'b0;
        end else begin
          bits  <= bits - 1'b1;
          txd   <= shift[0];
          shift <= {1'b1, shift[8:1]};
        end
      end
    end
  end

endmodule
