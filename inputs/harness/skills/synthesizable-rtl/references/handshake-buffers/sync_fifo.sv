// =================================================================================================
//  sync_fifo
//
//  FIFO on one clock: words are written on one side and read on the other, in order.
// =================================================================================================
//  Use        A stream whose two sides do not have the same rhythm, or a burst to keep until
//             somebody reads it.
//  Not for    Two clocks: use cdc_fifo. Only a path that is too slow: skid_buffer is smaller.
//  Needs      ram_dual_port.
//
//  Ports      A word moves on each side when valid and ready are both high. Once out_valid is high,
//             it stays high and out_data stays stable until out_ready. level is the number of words
//             inside.
//  Latency    Two cycles from a write in the empty FIFO to out_valid.
//  Rate       One word per cycle on each side, at the same time, without a gap.
//
//  Limits     It holds Depth words, and one more in the output register: level goes up to
//             Depth + 1. in_ready is low when the memory is full, even if a word leaves in the same
//             cycle, and nothing is lost.
//  Reset      rst_n, asserted at any time and released on an edge of clk. The words inside are
//             dropped.
//  Timing     No path goes from one side to the other. out_data comes from the register of the
//             memory.
//
//  Left out   Flags that say almost full or almost empty: compare level. A way to empty it without
//             a reset.
// =================================================================================================

module sync_fifo #(
  parameter int unsigned Width = 8,   // 1 or more
  parameter int unsigned Depth = 16,  // 2 or more, not only a power of two
  localparam int unsigned LevelWidth = $clog2(Depth + 2)
) (
  input  logic                  clk,
  input  logic                  rst_n,

  // The words that come in
  input  logic                  in_valid,
  output logic                  in_ready,
  input  logic [Width-1:0]      in_data,

  // The words that go out
  output logic                  out_valid,
  input  logic                  out_ready,
  output logic [Width-1:0]      out_data,

  // The number of words inside, with the one of the output
  output logic [LevelWidth-1:0] level
);

  if (Width < 1) begin : g_check_width
    $error("Width must be 1 or more");
  end

  if (Depth < 2) begin : g_check_depth
    $error("Depth must be 2 or more");
  end

  // At least 1, so that a refused Depth gives the message above, and not an error on a width.
  localparam int unsigned          AddrWidth = (Depth < 2) ? 1 : $clog2(Depth);
  localparam logic [AddrWidth-1:0] LastAddr  = AddrWidth'(Depth - 1);

  logic [AddrWidth-1:0]  wr_addr, rd_addr;
  logic [LevelWidth-1:0] stored;  // the words in the memory, without the one of the output register
  logic                  write;   // a word goes into the memory
  logic                  read;    // a word goes from the memory to the output register

  // It only looks at registers, so no path comes from out_ready.
  assign in_ready = (stored != LevelWidth'(Depth));

  assign write = in_valid && in_ready;
  // The output register takes the next word as soon as it is empty, or when its word leaves.
  assign read  = (stored != '0) && (!out_valid || out_ready);

  assign level = stored + LevelWidth'(out_valid);

  // ---- Place of the words -----------------------------------------------------------------------

  // The addresses go back to 0 by a comparison, and not by their width: Depth can be any number.
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      wr_addr <= '0;
      rd_addr <= '0;
    end else begin
      if (write) wr_addr <= (wr_addr == LastAddr) ? '0 : wr_addr + AddrWidth'(1);
      if (read)  rd_addr <= (rd_addr == LastAddr) ? '0 : rd_addr + AddrWidth'(1);
    end
  end

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      stored    <= '0;
      out_valid <= 1'b0;
    end else begin
      stored    <= stored + LevelWidth'(write) - LevelWidth'(read);
      out_valid <= read || (out_valid && !out_ready);
    end
  end

  // ---- Memory -----------------------------------------------------------------------------------

  // A word is counted in stored one cycle after its write, so it is never read in the cycle that writes it.
  ram_dual_port #(
    .Width     (Width),
    .Depth     (Depth),
    .LaneWidth (Width)
  ) u_ram (
    .clk   (clk),
    .write (write),
    .waddr (wr_addr),
    .wdata (in_data),
    .wstrb (1'b1),
    .read  (read),
    .raddr (rd_addr),
    .rdata (out_data)
  );

endmodule
