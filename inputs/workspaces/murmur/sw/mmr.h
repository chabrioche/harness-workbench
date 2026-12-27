#ifndef MMR_H
#define MMR_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct mmr_regs {
    volatile uint32_t ctrl;
    volatile uint32_t baud;
    volatile uint32_t status;
    volatile uint32_t data;
    volatile uint32_t irq_en;
    volatile uint32_t irq_stat;
    volatile uint32_t level;
    volatile uint32_t id;
};

#define MMR_CTRL_EN         (1u << 0)
#define MMR_CTRL_LOOPBACK   (1u << 1)

#define MMR_STATUS_TX_EMPTY  (1u << 0)
#define MMR_STATUS_TX_FULL   (1u << 1)
#define MMR_STATUS_RX_EMPTY  (1u << 2)
#define MMR_STATUS_RX_FULL   (1u << 3)
#define MMR_STATUS_OVERRUN   (1u << 4)
#define MMR_STATUS_FRAME_ERR (1u << 5)

/* Returns false if the block is not there, or if it cannot reach this speed. */
bool mmr_open(struct mmr_regs *regs, uint32_t sclk_hz, uint32_t speed);

/* Waits while the FIFO is full. */
void mmr_write(struct mmr_regs *regs, const uint8_t *bytes, size_t count);

/* Never waits. Returns the number of bytes that were read. */
size_t mmr_read(struct mmr_regs *regs, uint8_t *bytes, size_t count);

#endif
