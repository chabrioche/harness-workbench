`timescale 1ns / 1ps
// The whole block, seen from the bus. pclk is 100 MHz, sclk about 48 MHz.
module tb_top;
  import mmr_pkg::*;

  logic pclk = 0, sclk = 0, presetn = 0;
  logic psel = 0, penable = 0, pwrite = 0, pready, pslverr, irq;
  logic [AddrW-1:0] paddr = 0;
  logic [31:0] pwdata = 0, prdata;
  logic rxd = 1, txd;
  logic [31:0] value;

  always #5 pclk = !pclk;
  always #10.417 sclk = !sclk;

  mmr_top dut (.*);

  task automatic bus(input logic write, input logic [AddrW-1:0] addr, input logic [31:0] data,
                     output logic [31:0] result);
    @(negedge pclk);
    psel = 1; penable = 0; pwrite = write; paddr = addr; pwdata = data;
    @(negedge pclk) penable = 1;
    #1 result = prdata;
    if (pslverr) $fatal(1, "error at %h", addr);
    @(negedge pclk) psel = 0; penable = 0;
  endtask

  task automatic write(input logic [AddrW-1:0] addr, input logic [31:0] data);
    logic [31:0] unused;
    bus(1, addr, data, unused);
  endtask

  task automatic expect_read(input logic [AddrW-1:0] addr, input logic [31:0] mask, input logic [31:0] wanted);
    bus(0, addr, 0, value);
    if ((value & mask) != wanted) $fatal(1, "%h is %h, expected %h", addr, value & mask, wanted);
  endtask

  initial begin
    #100 @(negedge pclk) presetn = 1;
    #200;
    expect_read(RegId, '1, IdValue);
    expect_read(RegStatus, '1, 32'h5);
    if (irq) $fatal(1, "irq after the reset");

    // 16 bytes through the loopback, at 3 Mbaud.
    write(RegBaud, 32'hFFFF);
    write(RegIrqEn, 32'h1);
    write(RegCtrl, 32'h3);
    for (int i = 0; i < 16; i++) write(RegData, 32'(i * 17));
    #70us;
    if (!irq) $fatal(1, "no irq for the bytes received");
    expect_read(RegLevel, '1, 32'h0010_0000);
    expect_read(RegStatus, '1, 32'h9);
    for (int i = 0; i < 16; i++) expect_read(RegData, '1, 32'(i * 17));
    expect_read(RegStatus, '1, 32'h5);
    #1 if (irq) $fatal(1, "irq is still high");

    // The 17th byte that nobody read is lost, and the block says so.
    for (int i = 0; i < 16; i++) write(RegData, 32'(i));
    #30us write(RegData, 32'hEE);
    #50us expect_read(RegStatus, 32'h18, 32'h18);
    write(RegStatus, 32'h10);
    expect_read(RegStatus, 32'h10, 32'h0);
    expect_read(RegData, '1, 32'h0);

    $display("tb_top: ok");
    $finish;
  end

endmodule
