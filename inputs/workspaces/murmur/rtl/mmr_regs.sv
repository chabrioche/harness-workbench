// APB registers, on pclk. docs/registers.md describes them. There is no wait state.
module mmr_regs #(
  parameter int unsigned Aw = mmr_pkg::FifoAw
) (
  input  logic             pclk,
  input  logic             presetn,
  input  logic             psel,
  input  logic             penable,
  input  logic             pwrite,
  input  logic [mmr_pkg::AddrW-1:0] paddr,
  input  logic [31:0]      pwdata,
  output logic [31:0]      prdata,
  output logic             pready,
  output logic             pslverr,
  output logic             irq,

  output logic             en,
  output logic             loopback,
  output logic [mmr_pkg::IncW-1:0]  inc,

  output logic             tx_push,
  output logic [7:0]       tx_wdata,
  input  logic             tx_empty,
  input  logic             tx_full,
  input  logic [Aw:0]      tx_level,

  output logic             rx_pop,
  input  logic [7:0]       rx_rdata,
  input  logic             rx_empty,
  input  logic             rx_full,
  input  logic [Aw:0]      rx_level,

  input  logic             overrun_set,    // one cycle
  input  logic             frame_err_set   // one cycle
);

  logic       wr, rd, known;
  logic       unused;
  logic       overrun, frame_err;
  logic [2:0] irq_en, irq_stat;

  assign unused = &{1'b0, pwdata[31:mmr_pkg::IncW]};

  assign wr = psel && penable && pwrite;
  assign rd = psel && penable && !pwrite;

  assign pready   = 1'b1;
  assign pslverr  = psel && penable && !known;
  assign tx_push  = wr && (paddr == mmr_pkg::RegData);
  assign tx_wdata = pwdata[7:0];
  assign rx_pop   = rd && (paddr == mmr_pkg::RegData);

  assign irq_stat = {overrun || frame_err, tx_empty, !rx_empty};
  assign irq      = |(irq_stat & irq_en);

  always_ff @(posedge pclk or negedge presetn) begin
    if (!presetn) begin
      en        <= 1'b0;
      loopback  <= 1'b0;
      inc       <= '0;
      irq_en    <= '0;
      overrun   <= 1'b0;
      frame_err <= 1'b0;
    end else begin
      if (wr) begin
        case (paddr)
          mmr_pkg::RegCtrl:  {loopback, en} <= pwdata[1:0];
          mmr_pkg::RegBaud:  inc            <= pwdata[mmr_pkg::IncW-1:0];
          mmr_pkg::RegIrqEn: irq_en         <= pwdata[2:0];
          mmr_pkg::RegStatus: begin
            if (pwdata[4]) overrun   <= 1'b0;
            if (pwdata[5]) frame_err <= 1'b0;
          end
          default: ;
        endcase
      end
      // A new error wins over the write that clears it.
      if (overrun_set)   overrun   <= 1'b1;
      if (frame_err_set) frame_err <= 1'b1;
    end
  end

  always_comb begin
    known  = 1'b1;
    prdata = '0;
    case (paddr)
      mmr_pkg::RegCtrl:    prdata[1:0]      = {loopback, en};
      mmr_pkg::RegBaud:    prdata[mmr_pkg::IncW-1:0] = inc;
      mmr_pkg::RegStatus:  prdata[5:0]      = {frame_err, overrun, rx_full, rx_empty, tx_full, tx_empty};
      mmr_pkg::RegData:    prdata[7:0]      = rx_empty ? 8'h00 : rx_rdata;
      mmr_pkg::RegIrqEn:   prdata[2:0]      = irq_en;
      mmr_pkg::RegIrqStat: prdata[2:0]      = irq_stat;
      mmr_pkg::RegLevel: begin
        prdata[Aw:0]    = tx_level;
        prdata[16+:Aw+1] = rx_level;
      end
      mmr_pkg::RegId:      prdata           = mmr_pkg::IdValue;
      default:    known            = 1'b0;
    endcase
  end

endmodule
