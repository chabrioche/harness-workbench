// =================================================================================================
//  axi_read_master
//
//  AXI4 read master: reads a block of memory with bursts, and gives it as a stream of words.
// =================================================================================================
//  Use        The read side of a DMA, or any logic that needs a block of memory in order.
//  Not for    Single accesses to registers: use axil_master.
//  Needs      axi_burst_splitter.
//
//  Ports      A command is taken when cmd_valid and cmd_ready are both high, and a word is given
//             when out_valid and out_ready are both high. out_last marks the last word of the
//             command. done is then high for one cycle, with error. cmd_addr is in bytes, and the
//             bits inside a word are ignored.
//  Latency    One cycle from the command to arvalid, none from the bus to the stream, two from the
//             last word to done.
//  Rate       One word per cycle inside a command, if the slave accepts an address before the end
//             of a burst.
//
//  Limits     A burst never crosses a multiple of 4096 bytes. An error of the bus does not stop the
//             command: the words are given, and error is high with done. A command of 0 word reads
//             nothing, and gives done.
//  Reset      aresetn, asserted at any time and released on an edge of aclk, together with the
//             slave: the words that it still owes would be taken for those of the next command.
//  Timing     rready follows out_ready, and the stream follows the bus, without a register in
//             between.
//
//  Left out   Rlast, as the words are counted. arid, to tie to one value, as the words must come
//             back in order. arlock, arprot and arqos, to tie to 0, and arcache, to 4'b0011.
// =================================================================================================

module axi_read_master #(
  parameter int unsigned AddrWidth  = 32,  // 13 or more
  parameter int unsigned DataWidth  = 32,  // a power of two, from 8 to 1024
  parameter int unsigned CountWidth = 16,  // of the number of words in a command, 9 or more
  parameter int unsigned MaxBurst   = 16   // in words, from 1 to 256
) (
  input  logic                  aclk,
  input  logic                  aresetn,

  // The block to read
  input  logic                  cmd_valid,
  output logic                  cmd_ready,
  input  logic [AddrWidth-1:0]  cmd_addr,
  input  logic [CountWidth-1:0] cmd_beats,  // the number of words
  output logic                  done,
  output logic                  error,

  // The words read, in order
  output logic                  out_valid,
  input  logic                  out_ready,
  output logic [DataWidth-1:0]  out_data,
  output logic                  out_last,

  // Address of the reads
  output logic                  arvalid,
  input  logic                  arready,
  output logic [AddrWidth-1:0]  araddr,
  output logic [7:0]            arlen,
  output logic [2:0]            arsize,
  output logic [1:0]            arburst,

  // Data of the reads
  input  logic                  rvalid,
  output logic                  rready,
  input  logic [DataWidth-1:0]  rdata,
  input  logic [1:0]            rresp
);

  localparam logic [1:0]  Incr     = 2'b01;
  localparam int unsigned ErrorBit = 1;  // SLVERR and DECERR have this bit of the response at 1, OKAY has it at 0

  logic                  busy;    // a command is under way
  logic [CountWidth-1:0] left;    // the words that it still has to give
  logic                  accept;  // a command is taken in this cycle
  logic                  give;    // a word is given in this cycle

  assign cmd_ready = !busy;
  assign accept    = cmd_valid && cmd_ready;
  assign give      = rvalid && rready;

  // ---- Addresses --------------------------------------------------------------------------------

  // They leave without waiting for the data, so that the next burst is ready when the previous one ends.
  axi_burst_splitter #(
    .AddrWidth  (AddrWidth),
    .DataWidth  (DataWidth),
    .CountWidth (CountWidth),
    .MaxBurst   (MaxBurst)
  ) u_splitter (
    .clk         (aclk),
    .rst_n       (aresetn),
    .start       (accept),
    .start_addr  (cmd_addr),
    .start_beats (cmd_beats),
    .burst_valid (arvalid),
    .burst_ready (arready),
    .burst_addr  (araddr),
    .burst_len   (arlen)
  );

  assign arsize  = 3'($clog2(DataWidth / 8));
  assign arburst = Incr;

  // ---- Data -------------------------------------------------------------------------------------

  // Outside of a command, nothing is taken from the bus nor given to the stream.
  assign out_valid = rvalid && (left != '0);
  assign out_data  = rdata;
  assign out_last  = (left == CountWidth'(1));

  assign rready = out_ready && (left != '0);

  // ---- Progress of the command ------------------------------------------------------------------

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      busy  <= 1'b0;
      left  <= '0;
      done  <= 1'b0;
      error <= 1'b0;
    end else begin
      done <= 1'b0;

      if (accept) begin
        busy  <= 1'b1;
        left  <= cmd_beats;
        error <= 1'b0;
      end else if (give) begin
        left  <= left - CountWidth'(1);
        error <= error || rresp[ErrorBit];
      // A block of 0 word comes here too, and ends without using the bus.
      end else if (busy && left == '0) begin
        busy <= 1'b0;
        done <= 1'b1;
      end
    end
  end

endmodule
