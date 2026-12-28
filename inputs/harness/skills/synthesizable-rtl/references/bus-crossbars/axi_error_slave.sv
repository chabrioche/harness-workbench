// =================================================================================================
//  axi_error_slave
//
//  AXI4 slave that refuses every burst: it takes the words of a write, gives as many as a read asks
//  for, and answers DECERR.
// =================================================================================================
//  Use        Behind an interconnect, for the addresses that no slave has. Without it, a wrong
//             address blocks the master.
//  Not for    A slave that has some valid addresses: it must give the error itself.
//
//  Ports      The ones of AXI4 that it needs. The words of a read are 0.
//  Latency    One edge from the address of a read to its first word, and from the last word of a
//             write to its response.
//  Rate       One word per cycle inside a burst, one burst at a time in each direction.
//
//  Reset      aresetn, asserted at any time and released on an edge of aclk. Bursts under way are
//             dropped.
//  Timing     Every output comes from a register, or from a comparison on one.
//
//  Left out   The address, the data and the other fields, that nothing here depends on.
// =================================================================================================

module axi_error_slave #(
  parameter int unsigned DataWidth = 32,
  parameter int unsigned IdWidth   = 4
) (
  input  logic                 aclk,
  input  logic                 aresetn,

  // Address of the writes
  input  logic                 awvalid,
  output logic                 awready,
  input  logic [IdWidth-1:0]   awid,

  // Data of the writes
  input  logic                 wvalid,
  output logic                 wready,
  input  logic                 wlast,

  // Responses to the writes
  output logic                 bvalid,
  input  logic                 bready,
  output logic [IdWidth-1:0]   bid,
  output logic [1:0]           bresp,

  // Address of the reads
  input  logic                 arvalid,
  output logic                 arready,
  input  logic [IdWidth-1:0]   arid,
  input  logic [7:0]           arlen,

  // Data of the reads
  output logic                 rvalid,
  input  logic                 rready,
  output logic [IdWidth-1:0]   rid,
  output logic [DataWidth-1:0] rdata,
  output logic [1:0]           rresp,
  output logic                 rlast
);

  localparam logic [1:0] DecErr = 2'b11;

  // ---- Writes -----------------------------------------------------------------------------------

  typedef enum logic [1:0] {
    WriteAddr,  // waits for an address
    WriteData,  // takes the words, up to the last one
    WriteResp   // gives the response
  } write_state_e;

  write_state_e write_state;

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn) begin
      write_state <= WriteAddr;
    end else begin
      case (write_state)
        WriteAddr: if (awvalid)         write_state <= WriteData;
        WriteData: if (wvalid && wlast) write_state <= WriteResp;
        WriteResp: if (bready)          write_state <= WriteAddr;
        default:                        write_state <= WriteAddr;
      endcase
    end
  end

  // No reset: bvalid says when to read it.
  always_ff @(posedge aclk) begin
    if (awvalid && awready) bid <= awid;
  end

  assign awready = (write_state == WriteAddr);
  assign wready  = (write_state == WriteData);
  assign bvalid  = (write_state == WriteResp);
  assign bresp   = DecErr;

  // ---- Reads ------------------------------------------------------------------------------------

  logic [7:0] left;  // the words still to give, minus one

  always_ff @(posedge aclk or negedge aresetn) begin
    if (!aresetn)                rvalid <= 1'b0;
    else if (arvalid && arready) rvalid <= 1'b1;
    else if (rready && rlast)    rvalid <= 1'b0;
  end

  // No reset: rvalid says when to read them.
  always_ff @(posedge aclk) begin
    if (arvalid && arready) begin
      rid  <= arid;
      left <= arlen;
    end else if (rvalid && rready) begin
      left <= left - 8'd1;
    end
  end

  assign arready = !rvalid;
  // AXI wants all the words of the burst, even if each one is an error.
  assign rdata   = '0;
  assign rresp   = DecErr;
  assign rlast   = (left == '0);

endmodule
