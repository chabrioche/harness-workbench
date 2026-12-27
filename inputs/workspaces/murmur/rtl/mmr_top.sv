// UART on an APB bus. The bus runs on pclk, the line on sclk: the two clocks are not related.
module mmr_top (
  input  logic             pclk,
  input  logic             presetn,  // released in step with pclk
  input  logic             psel,
  input  logic             penable,
  input  logic             pwrite,
  input  logic [mmr_pkg::AddrW-1:0] paddr,
  input  logic [31:0]      pwdata,
  output logic [31:0]      prdata,
  output logic             pready,
  output logic             pslverr,
  output logic             irq,

  input  logic             sclk,
  input  logic             rxd,
  output logic             txd
);

  // pclk
  logic              en, loopback;
  logic [mmr_pkg::IncW-1:0]   inc;
  logic              tx_push, tx_empty, tx_full, tx_word_ready;
  logic [7:0]        tx_wdata, tx_rdata;
  logic [mmr_pkg::FifoAw:0]   tx_level, rx_level;
  logic              rx_pop, rx_empty, rx_full, rx_word_valid, rx_word_err;
  logic [7:0]        rx_rdata, rx_word;

  // sclk
  logic              srst_n, en_s, loopback_s, tick;
  logic              tx_valid_s, tx_ready_s, rxd_s, rx_line;
  logic              rx_valid_s, rx_err_s, unused;
  logic [7:0]        tx_data_s, rx_data_s;

  mmr_regs u_regs (
    .pclk, .presetn, .psel, .penable, .pwrite, .paddr, .pwdata, .prdata, .pready, .pslverr, .irq,
    .en, .loopback, .inc,
    .tx_push, .tx_wdata, .tx_empty, .tx_full, .tx_level,
    .rx_pop, .rx_rdata, .rx_empty, .rx_full, .rx_level,
    .overrun_set  (rx_word_valid && rx_full),
    .frame_err_set(rx_word_valid && rx_word_err)
  );

  mmr_fifo #(.Width(8), .Aw(mmr_pkg::FifoAw)) u_tx_fifo (
    .clk(pclk), .rst_n(presetn),
    .push(tx_push), .wdata(tx_wdata),
    .pop(tx_word_ready), .rdata(tx_rdata),
    .empty(tx_empty), .full(tx_full), .level(tx_level)
  );

  mmr_fifo #(.Width(8), .Aw(mmr_pkg::FifoAw)) u_rx_fifo (
    .clk(pclk), .rst_n(presetn),
    .push(rx_word_valid), .wdata(rx_word),
    .pop(rx_pop), .rdata(rx_rdata),
    .empty(rx_empty), .full(rx_full), .level(rx_level)
  );

  mmr_rst_sync u_srst (.clk(sclk), .arst_n(presetn), .rst_n(srst_n));

  mmr_sync_bit u_en       (.clk(sclk), .rst_n(srst_n), .d(en),       .q(en_s));
  mmr_sync_bit u_loopback (.clk(sclk), .rst_n(srst_n), .d(loopback), .q(loopback_s));

  mmr_sync_bit #(.ResetValue(1'b1)) u_rxd (.clk(sclk), .rst_n(srst_n), .d(rxd), .q(rxd_s));

  mmr_xfer #(.Width(8)) u_tx_xfer (
    .src_clk(pclk), .src_rst_n(presetn),
    .src_valid(!tx_empty), .src_ready(tx_word_ready), .src_data(tx_rdata),
    .dst_clk(sclk), .dst_rst_n(srst_n),
    .dst_valid(tx_valid_s), .dst_ready(tx_ready_s), .dst_data(tx_data_s)
  );

  // The receiver does not wait: a word lasts far longer than its transfer.
  mmr_xfer #(.Width(9)) u_rx_xfer (
    .src_clk(sclk), .src_rst_n(srst_n),
    .src_valid(rx_valid_s), .src_ready(unused), .src_data({rx_err_s, rx_data_s}),
    .dst_clk(pclk), .dst_rst_n(presetn),
    .dst_valid(rx_word_valid), .dst_ready(1'b1), .dst_data({rx_word_err, rx_word})
  );

  mmr_baud u_baud (.clk(sclk), .rst_n(srst_n), .en(en_s), .inc, .tick);

  mmr_tx u_tx (
    .clk(sclk), .rst_n(srst_n), .en(en_s), .tick,
    .valid(tx_valid_s), .ready(tx_ready_s), .data(tx_data_s), .txd
  );

  assign rx_line = loopback_s ? txd : rxd_s;

  mmr_rx u_rx (
    .clk(sclk), .rst_n(srst_n), .en(en_s), .tick, .rxd(rx_line),
    .valid(rx_valid_s), .data(rx_data_s), .frame_err(rx_err_s)
  );

endmodule
