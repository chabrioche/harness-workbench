// Makes 16 ticks per bit: a tick each time that the sum of inc goes over 2**16.
// inc is written by the bus. It is only taken while en is low, when software may change it.
module mmr_baud (
  input  logic            clk,
  input  logic            rst_n,
  input  logic            en,
  input  logic [mmr_pkg::IncW-1:0] inc,
  output logic            tick
);

  logic [mmr_pkg::IncW-1:0] inc_q, acc;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      inc_q <= '0;
      acc   <= '0;
      tick  <= 1'b0;
    end else if (!en) begin
      inc_q <= inc;
      acc   <= '0;
      tick  <= 1'b0;
    end else begin
      {tick, acc} <= {1'b0, acc} + {1'b0, inc_q};
    end
  end

endmodule
