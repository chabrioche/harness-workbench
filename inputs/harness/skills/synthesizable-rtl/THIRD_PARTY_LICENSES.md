# Third-party code

These files of `references/` are based on [WB2AXIP](https://github.com/ZipCPU/wb2axip), commit
`2e8d3bc2d26ddc33d1881022a2a2b9d3f0c16b9b` of 2026-06-02:

| File | Based on |
| --- | --- |
| `bus-slaves/axi_slave.sv` | `demofull.v`, `axi_addr.v` |
| `bus-crossbars/*.sv` | `axixbar.v`, `axilxbar.v`, `addrdecode.v` |
| `handshake-buffers/skid_buffer.sv` | `skidbuffer.v` |

They are modified: written again in SystemVerilog, with another structure, other names and other ports.

- Copyright (C) 2019-2025, Gisselquist Technology, LLC. Author of the original: Dan Gisselquist, Ph.D.
- License: [Apache License, Version 2.0](http://www.apache.org/licenses/LICENSE-2.0). When you copy one of these files to a project, copy
  this text to where the project keeps its credits.
