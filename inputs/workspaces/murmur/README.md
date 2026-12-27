# murmur

A small UART for the APB bus of our sensor boards. The bus and the serial line have their own clocks, so the speed of
the processor can change without touching the line.

- 8 data bits, no parity, 1 stop bit, up to one sixteenth of `sclk`
- A FIFO of 16 bytes in each direction
- One interrupt, and a loopback to test a board without a cable

The Lumen board carries it on an ECP5, with `pclk` at 100 MHz and `sclk` at 48 MHz.

## Checks

```sh
make lint
make synth
make sim
make sim-fifo   # one bench only
```

They need Verilator 5 or later, and Yosys. A change goes in when the three pass without a warning from the lint.

## Files

| Folder | What it holds |
| --- | --- |
| `rtl/` | The block. `mmr_top.sv` is its top |
| `tb/` | One bench per file. Each one stops at the first error |
| `sw/` | The C driver |
| `constraints/` | The timing constraints to include in the project of the board |
| `docs/` | [The registers](docs/registers.md), [how the block is made](docs/architecture.md) and [the known defects](docs/errata.md) |

## Speed of the line

`BAUD` = speed × 16 × 65536 / `sclk`, rounded. For 115200 baud at 48 MHz: 2517. The error is then below 0.01 %.
