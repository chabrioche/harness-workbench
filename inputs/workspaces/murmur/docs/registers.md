# Registers

Each register has 32 bits. The bits that are not described read 0. Another address answers with `PSLVERR`.

| Address | Name | Access | After reset |
| --- | --- | --- | --- |
| `0x00` | [CTRL](#ctrl) | Read, write | `0x0` |
| `0x04` | [BAUD](#baud) | Read, write | `0x0` |
| `0x08` | [STATUS](#status) | Read, write 1 to clear | `0x5` |
| `0x0C` | [DATA](#data) | Read, write | `0x0` |
| `0x10` | [IRQ_EN](#irq_en-and-irq_stat) | Read, write | `0x0` |
| `0x14` | [IRQ_STAT](#irq_en-and-irq_stat) | Read | `0x2` |
| `0x18` | [LEVEL](#level) | Read | `0x0` |
| `0x1C` | ID | Read | `0x4D4D0120` |

## CTRL

| Bits | Name | Meaning |
| --- | --- | --- |
| 0 | EN | Runs the line. At 0, the byte being sent is cut, and nothing is received |
| 1 | LOOPBACK | The receiver listens to the transmitter, not to `rxd` |

## BAUD

Bits 15 to 0: how much is added at each cycle of `sclk` to a sum of 16 bits. Each time that it goes over, there is a tick, and
a bit lasts 16 ticks. A new value is only taken while EN is 0.

## STATUS

| Bits | Name | Meaning |
| --- | --- | --- |
| 0 | TX_EMPTY | The transmit FIFO is empty |
| 1 | TX_FULL | The transmit FIFO is full. A byte written now is lost |
| 2 | RX_EMPTY | The receive FIFO is empty |
| 3 | RX_FULL | The receive FIFO is full |
| 4 | OVERRUN | A byte arrived while the receive FIFO was full, and was lost. Write 1 to clear |
| 5 | FRAME_ERR | A byte arrived without its stop bit. It is in the FIFO all the same. Write 1 to clear |

## DATA

Bits 7 to 0. A write adds a byte to the transmit FIFO, a read takes one from the receive FIFO. A read when it is empty
gives 0.

## IRQ_EN and IRQ_STAT

`irq` is high while a bit is 1 in both. No write clears IRQ_STAT: remove the cause.

| Bits | Name | Cause |
| --- | --- | --- |
| 0 | RX | The receive FIFO is not empty |
| 1 | TX | The transmit FIFO is empty |
| 2 | LINE | OVERRUN or FRAME_ERR is 1 |

## LEVEL

| Bits | Meaning |
| --- | --- |
| 4 to 0 | Bytes in the transmit FIFO |
| 20 to 16 | Bytes in the receive FIFO |
