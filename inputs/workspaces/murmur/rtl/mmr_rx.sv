// Receives eight data bits. Each bit is the majority of three samples in its middle.
// valid lasts one cycle. frame_err says that the stop bit was low.
module mmr_rx (
  input  logic       clk,
  input  logic       rst_n,
  input  logic       en,
  input  logic       tick,
  input  logic       rxd,     // already synchronous to clk
  output logic       valid,
  output logic [7:0] data,
  output logic       frame_err
);

  typedef enum logic [1:0] {StIdle, StStart, StData, StStop} state_e;

  state_e     state;
  logic [3:0] phase;
  logic [2:0] idx;
  logic [1:0] seen;  // the first two samples
  logic       vote;

  assign vote = (seen[0] & seen[1]) | (seen[0] & rxd) | (seen[1] & rxd);

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      state     <= StIdle;
      phase     <= '0;
      idx       <= '0;
      seen      <= '1;
      valid     <= 1'b0;
      data      <= '0;
      frame_err <= 1'b0;
    end else begin
      valid <= 1'b0;
      if (!en) begin
        state <= StIdle;
      end else if (state == StIdle) begin
        phase <= '0;
        idx   <= '0;
        if (!rxd) state <= StStart;
      end else if (tick) begin
        phase <= phase + 1'b1;
        if (phase == 4'd6) seen[0] <= rxd;
        if (phase == 4'd7) seen[1] <= rxd;
        if (phase == 4'd8) begin
          unique case (state)
            StStart: if (vote) state <= StIdle;  // too short to be a start bit
            StData:  data <= {vote, data[7:1]};
            StStop: begin
              valid     <= 1'b1;
              frame_err <= !vote;
              state     <= StIdle;
            end
            default: state <= StIdle;
          endcase
        end
        if (phase == 4'd15) begin
          if (state == StStart) state <= StData;
          if (state == StData) begin
            idx <= idx + 1'b1;
            if (idx == 3'd7) state <= StStop;
          end
        end
      end
    end
  end

endmodule
