# How the block is made

```text
        pclk                                  |              sclk
APB -> mmr_regs -> mmr_fifo ------------> mmr_xfer ----> mmr_tx ----> txd
          ^                                   |
          +------- mmr_fifo <------------ mmr_xfer <---- mmr_rx <---- rxd
                                              |             ^
                                              |          mmr_baud
```

- `mmr_regs` answers the bus. Everything that software sees is on `pclk`.
- `mmr_xfer` carries one byte at a time to the other clock.
- `mmr_baud` makes the ticks, 16 per bit. `mmr_tx` and `mmr_rx` count them.
- `mmr_sync_bit` and `mmr_rst_sync` bring a level and the reset to the other clock.

`BAUD` goes to `sclk` without a synchronizer: `mmr_baud` takes it while EN is 0, and holds it afterwards.

A transfer takes about three cycles of each clock. The receiver does not wait for it, so `pclk` must be faster than a
fortieth of `sclk`. On the Lumen board, there is no risk.
