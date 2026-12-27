# Known defects

## E-01: An error is lost when it arrives as software clears the previous one

- Versions: 1.0.0 and 1.1.0
- State: Fixed in 1.2.0

The write to STATUS won over the new error.

## E-02: TX_EMPTY comes before the end of the last byte

- Versions: all
- State: Open

It only looks at the FIFO, while up to two bytes are still on their way to the line. Before you set EN to 0, wait for the time
of two bytes after TX_EMPTY.

## E-03: A long break fills the receive FIFO

- Versions: all
- State: Open

While `rxd` stays low, the receiver takes it for bytes `0x00` without a stop bit, one after the other. Software can throw away
the bytes `0x00` that come with FRAME_ERR.
