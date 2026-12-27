// Addresses and widths shared by the modules of murmur.
package mmr_pkg;

  localparam int unsigned AddrW = 12;
  localparam int unsigned IncW  = 16;  // fraction of the serial clock that makes a tick
  localparam int unsigned FifoAw = 4;  // 16 entries

  localparam logic [31:0] IdValue = 32'h4D4D_0120;  // "MM", then the version

  typedef enum logic [AddrW-1:0] {
    RegCtrl    = 12'h000,
    RegBaud    = 12'h004,
    RegStatus  = 12'h008,
    RegData    = 12'h00C,
    RegIrqEn   = 12'h010,
    RegIrqStat = 12'h014,
    RegLevel   = 12'h018,
    RegId      = 12'h01C
  } reg_addr_e;

endpackage
