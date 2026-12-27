// FIFO on one clock. The oldest word is on rdata as long as empty is low.
// A write when it is full and a read when it is empty are ignored.
module mmr_fifo #(
  parameter int unsigned Width = 8,
  parameter int unsigned Aw    = 4   // 2**Aw entries
) (
  input  logic             clk,
  input  logic             rst_n,
  input  logic             push,
  input  logic [Width-1:0] wdata,
  input  logic             pop,
  output logic [Width-1:0] rdata,
  output logic             empty,
  output logic             full,
  output logic [Aw:0]      level
);

  logic [Width-1:0] mem [2**Aw];
  logic [Aw:0]      wptr, rptr;  // one more bit than the address, to tell full from empty

  assign level = wptr - rptr;
  assign empty = (wptr == rptr);
  assign full  = level[Aw];
  assign rdata = mem[rptr[Aw-1:0]];

  always_ff @(posedge clk) begin
    if (push && !full) mem[wptr[Aw-1:0]] <= wdata;
  end

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      wptr <= '0;
      rptr <= '0;
    end else begin
      if (push && !full) wptr <= wptr + 1'b1;
      if (pop && !empty) rptr <= rptr + 1'b1;
    end
  end

endmodule
