// =================================================================================================
//  axi_write_master
//
//  AXI4 write master: writes a stream of words to a block of memory, with bursts.
// =================================================================================================
//  Use        The write side of a DMA, or any logic that fills a block of memory in order.
//  Not for    Single accesses to registers: use axil_master.
//  Needs      axi_burst_splitter.
//
//  Ports      A command is taken when cmd_valid and cmd_ready are both high, and a word is taken
//             when in_valid and in_ready are both high. done is high for one cycle, with error,
//             once the slave has answered every burst. cmd_addr is in bytes, and the bits inside a
//             word are ignored. in_strb gives the bytes to write.
//  Latency    Two cycles from the command to awvalid, none from the stream to the bus.
//  Rate       One word per cycle, without a gap between two bursts if the slave has taken the
//             address of the first.
//
//  Limits     A burst never crosses a multiple of 4096 bytes. An error of the bus does not stop the
//             command: every word is sent, and error is high with done. A command of 0 word writes
//             nothing, and gives done. The bus is held while the stream has no word.
//  Reset      aresetn, asserted at any time and released on an edge of aclk, together with the
//             slave: a burst that is cut would leave it waiting for words.
//  Timing     in_ready follows wready, and the bus follows the stream, without a register in
//             between.
//
//  Left out   Awid, to tie to one value. awlock, awprot and awqos, to tie to 0, and awcache, to
//             4'b0011.
// =================================================================================================

module axi_write_master #(
  parameter int unsigned AddrWidth  = 32,  // 13 or more
  parameter int unsigned DataWidth  = 32,  // a power of two, from 8 to 1024
  parameter int unsigned CountWidth = 16,  // of the number of words in a command, 9 or more
  parameter int unsigned MaxBurst   = 16   // in words, from 1 to 256
) (
  input  logic                   aclk,
  input  logic                   aresetn,

  // The block to write
  input  logic                   cmd_valid,
  output logic                   cmd_ready,
  input  logic [AddrWidth-1:0]   cmd_addr,
  input  logic [CountWidth-1:0]  cmd_beats,  // the number of words
  output logic                   done,
  output logic                   error,

  // The words to write, in order
  input  logic                   in_valid,
  output logic                   in_ready,
  input  logic [DataWidth-1:0]   in_data,
  input  logic [DataWidth/8-1:0] in_strb,

  // Address of the writes
  output logic                   awvalid,
  input  logic                   awready,
  output logic [AddrWidth-1:0]   awaddr,
  output logic [7:0]             awlen,
  output logic [2:0]             awsize,
  output logic [1:0]             awburst,

  // Data of the writes
  output logic                   wvalid,
  input  logic                   wready,
  output logic [DataWidth-1:0]   wdata,
  output logic [DataWidth/8-1:0] wstrb,
  output logic                   wlast,

  // Responses to the writes
  input  logic                   bvalid,
  output logic                   bready,
  input  logic [1:0]             bresp
);

  localparam logic [1:0]  Incr     = 2'b01;
  localparam int unsigned ErrorBit = 1;  // SLVERR and DECERR have this bit of the response at 1, OKAY has it at 0

  logic busy;    // a command is under way
  logic accept;  // a command is taken in this cycle

  assign cmd_ready = !busy;
  assign accept    = cmd_valid && cmd_ready;

  // ---- Bursts -----------------------------------------------------------------------------------

  logic                 burst_valid, burst_start;
  logic [AddrWidth-1:0] burst_addr;
  logic [7:0]           burst_len;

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
    .burst_valid (burst_valid),
    .burst_ready (burst_start),
    .burst_addr  (burst_addr),
    .burst_len   (burst_len)
  );

  logic [8:0] left;       // the words that the current burst still has to send
  logic       send;       // a word is sent in this cycle
  logic       addr_free;  // the address of the current burst has been taken, or is taken in this cycle
  logic       data_free;  // the same for its last word

  assign send      = wvalid && wready;
  assign addr_free = !awvalid || awready;
  assign data_free = (left == '0) || (send && wlast);

  // The address and the data of a burst start together. The data must not wait until the address is taken: AXI allows a
  // slave to wait for both.
  assign burst_start = burst_valid && addr_free && data_free;

  // ---- Address ----------------------------------------------------------------------------------

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn)         awvalid <= 1'b0;
    else if (burst_start) awvalid <= 1'b1;
    else if (awready)     awvalid <= 1'b0;
  end

  // No reset: awvalid says when to read them.
  always_ff @(posedge aclk) begin
    if (burst_start) begin
      awaddr <= burst_addr;
      awlen  <= burst_len;
    end
  end

  assign awsize  = 3'($clog2(DataWidth / 8));
  assign awburst = Incr;

  // ---- Data -------------------------------------------------------------------------------------

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn)         left <= '0;
    else if (burst_start) left <= 9'(burst_len) + 9'd1;
    else if (send)        left <= left - 9'd1;
  end

  // The words wait until the burst that carries them has started.
  assign wvalid = in_valid && (left != '0);
  assign wdata  = in_data;
  assign wstrb  = in_strb;
  assign wlast  = (left == 9'd1);

  assign in_ready = wready && (left != '0);

  // ---- Responses --------------------------------------------------------------------------------

  // There are never more bursts than words, so CountWidth is wide enough.
  logic [CountWidth-1:0] unanswered;  // the bursts started whose response has not come
  logic                  answer;      // a response comes in this cycle

  assign bready = (unanswered != '0);
  assign answer = bvalid && bready;

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) unanswered <= '0;
    else          unanswered <= unanswered + CountWidth'(burst_start) - CountWidth'(answer);
  end

  // ---- Progress of the command ------------------------------------------------------------------

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      busy  <= 1'b0;
      done  <= 1'b0;
      error <= 1'b0;
    end else begin
      done <= 1'b0;

      if (accept) begin
        busy  <= 1'b1;
        error <= 1'b0;
      end else if (answer) begin
        error <= error || bresp[ErrorBit];
      // The last word is not the end: the slave can still give an error in its response.
      end else if (busy && !burst_valid && unanswered == '0) begin
        busy <= 1'b0;
        done <= 1'b1;
      end
    end
  end

endmodule
