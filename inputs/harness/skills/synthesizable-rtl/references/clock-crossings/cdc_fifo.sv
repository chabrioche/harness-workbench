// =================================================================================================
//  cdc_fifo
//
//  FIFO between two clocks: words are written on wr_clk and read on rd_clk, in order.
// =================================================================================================
//  Use        A stream of words, or bursts.
//  Not for    One word now and then: cdc_word is smaller. Two sides on the same clock: use
//             sync_fifo.
//  Needs      cdc_sync_bit.
//
//  Ports      A word moves on each side when valid and ready are both high. Once rd_valid is high,
//             it stays high and rd_data stays stable until rd_ready.
//  Latency    About Stages + 1 edges of rd_clk from a write to rd_valid.
//  Rate       One word per cycle of the slower clock from a Depth of 8, with 2 stages. Less with 2
//             or 4.
//
//  Limits     It holds Depth words, and one more in the output register. Full, wr_ready is low and
//             nothing is lost. The memory has a registered read and no reset, so it can become
//             block RAM.
//  Reset      Both sides together, from the same source. With one side alone, the content is wrong.
//  Timing     Between the bits of wr_gray, and between those of rd_gray, the difference of delay to
//             the other clock stays below one period of the clock that they leave. A plain false
//             path does not check it.
//
//  Left out   The number of words inside, and the flags that say almost full or almost empty.
// =================================================================================================

module cdc_fifo #(
  parameter int unsigned Width  = 8,   // 1 or more
  parameter int unsigned Depth  = 16,  // a power of two, 2 or more
  parameter int unsigned Stages = 2    // 2 or more
) (
  // The clock that writes
  input  logic             wr_clk,
  input  logic             wr_rst_n,
  input  logic             wr_valid,
  output logic             wr_ready,
  input  logic [Width-1:0] wr_data,

  // The clock that reads
  input  logic             rd_clk,
  input  logic             rd_rst_n,
  output logic             rd_valid,
  input  logic             rd_ready,
  output logic [Width-1:0] rd_data
);

  if (Width < 1) begin : g_check_width
    $error("Width must be 1 or more");
  end

  // With another depth, two bits of the Gray code would change at once when the pointer goes back to 0.
  if (Depth < 2 || (Depth & (Depth - 1)) != 0) begin : g_check_depth
    $error("Depth must be a power of two, 2 or more");
  end

  // At least 1, so that a refused Depth gives the message above, and not an error on a width.
  localparam int unsigned AddrWidth = (Depth < 2) ? 1 : $clog2(Depth);

  // In Gray code, a pointer that is Depth words ahead differs only by its two upper bits.
  localparam logic [AddrWidth:0] FullMask = (AddrWidth+1)'(3) << (AddrWidth - 1);

  logic [Width-1:0] mem [Depth];
  logic             write, read;

  // Each pointer exists in binary, to address the memory, and in Gray code, to cross to the other clock. They have one
  // more bit than the address, to tell full from empty. _rd and _wr give the clock that a copy has reached.
  logic [AddrWidth:0] wr_ptr, wr_ptr_next, wr_gray, wr_gray_rd;
  logic [AddrWidth:0] rd_ptr, rd_ptr_next, rd_gray, rd_gray_wr;

  // ---- Write side -------------------------------------------------------------------------------

  // The copy of the read pointer is late: wr_ready can stay low for a little too long, but it is never high when there
  // is no room.
  assign wr_ready = (wr_gray != (rd_gray_wr ^ FullMask));

  assign write       = wr_valid && wr_ready;
  assign wr_ptr_next = wr_ptr + (AddrWidth+1)'(write);

  always_ff @(posedge wr_clk or negedge wr_rst_n) begin
    if (!wr_rst_n) begin
      wr_ptr  <= '0;
      wr_gray <= '0;
    end else begin
      wr_ptr  <= wr_ptr_next;
      wr_gray <= wr_ptr_next ^ (wr_ptr_next >> 1);
    end
  end

  // No reset: a memory that has one cannot become block RAM.
  always_ff @(posedge wr_clk) begin
    if (write) mem[wr_ptr[AddrWidth-1:0]] <= wr_data;
  end

  // ---- Read side --------------------------------------------------------------------------------

  // The next word goes to the output register as soon as there is room.
  assign read        = (rd_gray != wr_gray_rd) && (!rd_valid || rd_ready);
  assign rd_ptr_next = rd_ptr + (AddrWidth+1)'(read);

  always_ff @(posedge rd_clk or negedge rd_rst_n) begin
    if (!rd_rst_n) begin
      rd_ptr   <= '0;
      rd_gray  <= '0;
      rd_valid <= 1'b0;
    end else begin
      rd_ptr   <= rd_ptr_next;
      rd_gray  <= rd_ptr_next ^ (rd_ptr_next >> 1);
      rd_valid <= read || (rd_valid && !rd_ready);
    end
  end

  // This register belongs to the block RAM, so it has no reset either. rd_valid says when to read it.
  always_ff @(posedge rd_clk) begin
    if (read) rd_data <= mem[rd_ptr[AddrWidth-1:0]];
  end

  // ---- Crossing ---------------------------------------------------------------------------------

  // One synchronizer per bit is safe here only because one bit of a Gray code changes at a time.
  for (genvar i = 0; i <= AddrWidth; i++) begin : g_sync
    cdc_sync_bit #(.Stages(Stages)) u_wr (.clk(rd_clk), .rst_n(rd_rst_n), .d(wr_gray[i]), .q(wr_gray_rd[i]));
    cdc_sync_bit #(.Stages(Stages)) u_rd (.clk(wr_clk), .rst_n(wr_rst_n), .d(rd_gray[i]), .q(rd_gray_wr[i]));
  end

endmodule
