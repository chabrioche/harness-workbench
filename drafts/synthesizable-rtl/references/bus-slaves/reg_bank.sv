// Bank of registers behind apb_slave, axil_slave or ahbl_slave, on the clock of the bus.
//
// Use:     the control, status and event bits of a block. RwMask and ClearMask give the kind of each bit:
//            RwMask     software writes it, and value gives it to the block
//            ClearMask  hw sets it when it is high for one cycle, and software clears it by writing 1
//            neither    software only reads it, straight from hw
//          These parameters, hw and value hold all the registers: {register 2, register 1, register 0}.
// Not for: a read that has an effect, such as the one of a FIFO: write this register apart.
// Races:   when hw sets a bit in the cycle where software clears it, the bit stays set: no event is lost.
// Access:  in one cycle, reg_ready is always high. An address after the last register gives an error and changes nothing.
//          A write to a bit that software only reads is ignored, without an error.
// Clocks:  hw comes from the clock of the bus, and value leaves on it. From another clock, cross first.
module reg_bank #(
  parameter int unsigned AddrWidth = 12,
  parameter int unsigned DataWidth = 32,  // 8, 16, 32 or 64, as on the bus
  parameter int unsigned NumRegs   = 4,   // one word each, from address 0
  parameter logic [NumRegs*DataWidth-1:0] ResetValue = '0,  // of the bits that are in one of the masks
  parameter logic [NumRegs*DataWidth-1:0] RwMask     = '1,
  parameter logic [NumRegs*DataWidth-1:0] ClearMask  = '0
) (
  input  logic                   clk,
  input  logic                   rst_n,

  input  logic                   reg_req,
  input  logic                   reg_write,
  input  logic [AddrWidth-1:0]   reg_addr,
  input  logic [DataWidth-1:0]   reg_wdata,
  input  logic [DataWidth/8-1:0] reg_wstrb,
  output logic                   reg_ready,
  output logic [DataWidth-1:0]   reg_rdata,
  output logic                   reg_error,

  input  logic [NumRegs*DataWidth-1:0] hw,
  output logic [NumRegs*DataWidth-1:0] value
);

  localparam int unsigned Lsb = $clog2(DataWidth / 8);

  if (DataWidth != 8 && DataWidth != 16 && DataWidth != 32 && DataWidth != 64) begin : g_check_data_width
    $error("DataWidth must be 8, 16, 32 or 64");
  end
  if (NumRegs < 1 || AddrWidth <= Lsb || AddrWidth > 32 || $clog2(NumRegs) > AddrWidth - Lsb) begin : g_check_num_regs
    $error("NumRegs must be 1 or more, and fit in AddrWidth, which goes up to 32");
  end
  if ((RwMask & ClearMask) != '0) begin : g_check_masks
    $error("ClearMask must be apart from RwMask");
  end

  logic [31:0]          index;
  logic [DataWidth-1:0] wmask;  // the bits of the bytes that are written

  assign index     = 32'(reg_addr) >> Lsb;
  assign reg_ready = 1'b1;
  assign reg_error = reg_req && (index >= NumRegs);

  always_comb begin
    for (int unsigned i = 0; i < DataWidth; i++) wmask[i] = reg_wstrb[i/8];
  end

  always_comb begin
    reg_rdata = '0;
    for (int unsigned r = 0; r < NumRegs; r++) begin
      if (index == r) reg_rdata = value[r*DataWidth+:DataWidth];
    end
  end

  for (genvar r = 0; r < NumRegs; r++) begin : g_reg
    localparam logic [DataWidth-1:0] Rw    = RwMask[r*DataWidth+:DataWidth];
    localparam logic [DataWidth-1:0] Clear = ClearMask[r*DataWidth+:DataWidth];
    localparam logic [DataWidth-1:0] Reset = ResetValue[r*DataWidth+:DataWidth];

    logic                 write;
    logic [DataWidth-1:0] stored, rw_next, event_next, set;

    assign set = hw[r*DataWidth+:DataWidth];
    assign value[r*DataWidth+:DataWidth] = (stored & (Rw | Clear)) | (set & ~(Rw | Clear));

    assign write      = reg_req && reg_write && (index == r);
    assign rw_next    = write ? ((stored & ~wmask) | (reg_wdata & wmask)) : stored;
    assign event_next = (write ? (stored & ~(reg_wdata & wmask)) : stored) | set;

    always_ff @(posedge clk or negedge rst_n) begin
      if (!rst_n) stored <= Reset & (Rw | Clear);
      else        stored <= (rw_next & Rw) | (event_next & Clear);
    end
  end

endmodule
