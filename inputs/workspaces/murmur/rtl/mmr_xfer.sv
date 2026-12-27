// Moves one word at a time from src_clk to dst_clk. A word takes about three cycles of each clock.
module mmr_xfer #(
  parameter int unsigned Width = 8
) (
  input  logic             src_clk,
  input  logic             src_rst_n,
  input  logic             src_valid,
  output logic             src_ready,
  input  logic [Width-1:0] src_data,

  input  logic             dst_clk,
  input  logic             dst_rst_n,
  output logic             dst_valid,
  input  logic             dst_ready,
  output logic [Width-1:0] dst_data
);

  logic             req, req_dst;
  logic             ack, ack_src;
  logic [Width-1:0] data;

  assign src_ready = (req == ack_src);

  always_ff @(posedge src_clk or negedge src_rst_n) begin
    if (!src_rst_n) begin
      req  <= 1'b0;
      data <= '0;
    end else if (src_valid && src_ready) begin
      req  <= !req;
      data <= src_data;
    end
  end

  mmr_sync_bit u_req (.clk(dst_clk), .rst_n(dst_rst_n), .d(req), .q(req_dst));
  mmr_sync_bit u_ack (.clk(src_clk), .rst_n(src_rst_n), .d(ack), .q(ack_src));

  assign dst_valid = (req_dst != ack);
  assign dst_data  = data;

  always_ff @(posedge dst_clk or negedge dst_rst_n) begin
    if (!dst_rst_n) begin
      ack <= 1'b0;
    end else if (dst_valid && dst_ready) begin
      ack <= req_dst;
    end
  end

endmodule
