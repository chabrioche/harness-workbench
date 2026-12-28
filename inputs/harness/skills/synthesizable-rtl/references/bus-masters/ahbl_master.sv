// =================================================================================================
//  ahbl_master
//
//  AHB-Lite master: turns the accesses of a register port into single transfers on the bus.
// =================================================================================================
//  Use        Logic that reads and writes on an AHB-Lite bus. Behind apb_slave, axil_slave or
//             ahbl_slave, it makes a bridge from their bus to AHB-Lite.
//  Not for    Moving blocks of data: there is no burst, and the next address waits for the data of
//             the previous one.
//
//  Ports      Hold reg_req high, with the rest stable, until reg_ready. The access takes place in
//             that cycle, and only then: read reg_rdata and reg_error in it. reg_addr is in bytes,
//             and is the one of a word. A read brings the whole word. hready is the common ready of
//             the bus.
//  Latency    Without wait, two cycles: the address, then the data.
//  Rate       One access every two cycles at best.
//
//  Limits     hresp gives reg_error. AHB-Lite only writes 1, 2, 4... bytes at an address that is a
//             multiple of their number: a write with other bytes gives reg_error, and one without
//             any byte gives none. Neither reaches the bus. A slave that never raises hready blocks
//             the port for ever.
//  Reset      hresetn, asserted at any time and released on an edge of hclk. Hold reg_req low
//             during it.
//  Timing     The bus follows the register port, and the register port follows the bus, without a
//             register in between.
//
//  Left out   Hburst, to tie to 3'b000, hmastlock, to 1'b0, and hprot, to 4'b0011. The choice of
//             hsel between several slaves, to decode from haddr.
// =================================================================================================

module ahbl_master #(
  parameter int unsigned AddrWidth = 32,  // 4 or more
  parameter int unsigned DataWidth = 32   // 32 or 64
) (
  input  logic                   hclk,
  input  logic                   hresetn,

  // Register port: an access takes place in the cycle where reg_req and reg_ready are both high
  input  logic                   reg_req,
  input  logic                   reg_write,
  input  logic [AddrWidth-1:0]   reg_addr,
  input  logic [DataWidth-1:0]   reg_wdata,
  input  logic [DataWidth/8-1:0] reg_wstrb,
  output logic                   reg_ready,
  output logic [DataWidth-1:0]   reg_rdata,
  output logic                   reg_error,

  // AHB-Lite
  output logic [1:0]             htrans,
  output logic                   hwrite,
  output logic [2:0]             hsize,
  output logic [AddrWidth-1:0]   haddr,
  output logic [DataWidth-1:0]   hwdata,
  input  logic                   hready,
  input  logic                   hresp,
  input  logic [DataWidth-1:0]   hrdata
);

  if (DataWidth != 32 && DataWidth != 64) begin : g_check_data_width
    $error("DataWidth must be 32 or 64");
  end

  if (AddrWidth < 4) begin : g_check_addr_width
    $error("AddrWidth must be 4 or more");
  end

  localparam int unsigned          Bytes    = DataWidth / 8;
  localparam int unsigned          Lsb      = $clog2(Bytes);  // the bits of the address that are inside a word
  localparam logic [AddrWidth-1:0] ByteMask = AddrWidth'(Bytes) - AddrWidth'(1);
  localparam logic [1:0]           Idle     = 2'b00;
  localparam logic [1:0]           NonSeq   = 2'b10;

  // ---- Bytes of the access ----------------------------------------------------------------------

  logic           aligned;  // the bus can write these bytes in one transfer
  logic [2:0]     size;     // their number, as a power of two
  logic [Lsb-1:0] first;    // the first of them

  // Compares the bytes with each group that the bus knows. A read keeps the default: the whole word.
  always_comb begin
    aligned = !reg_write;
    size    = 3'(Lsb);
    first   = '0;

    for (int unsigned s = 0; s <= Lsb; s++) begin
      for (int unsigned b = 0; b < Bytes; b++) begin
        if (reg_write && (b % (32'd1 << s)) == 0 && reg_wstrb == Bytes'(((32'd1 << (32'd1 << s)) - 1) << b)) begin
          aligned = 1'b1;
          size    = 3'(s);
          first   = Lsb'(b);
        end
      end
    end
  end

  // ---- Transfer ---------------------------------------------------------------------------------

  logic data_phase;  // the address has been taken, and the bus is at the data
  logic refused;     // the access ends here, without a transfer

  // A write whose bytes do not form one transfer of the bus, such as the bytes 0 and 2. A write without any byte ends
  // here too, and is not an error.
  assign refused = reg_req && !aligned;

  always_ff @(posedge hclk or negedge hresetn) begin
    if (!hresetn)    data_phase <= 1'b0;
    // The bus only moves when hready is high: until then, the address stays in place.
    else if (hready) data_phase <= (htrans == NonSeq);
  end

  // Never two transfers at once: the next address waits for the end of the data.
  assign htrans = (reg_req && aligned && !data_phase) ? NonSeq : Idle;
  assign hwrite = reg_write;
  assign hsize  = size;
  assign haddr  = (reg_addr & ~ByteMask) | AddrWidth'(first);
  // reg_wdata stays stable until reg_ready, so it is still there in the data phase.
  assign hwdata = reg_wdata;

  // ---- Answer -----------------------------------------------------------------------------------

  assign reg_ready = refused || (data_phase && hready);
  assign reg_rdata = hrdata;
  assign reg_error = refused ? (reg_wstrb != '0) : hresp;

endmodule
