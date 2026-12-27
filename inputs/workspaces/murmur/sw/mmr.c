#include "mmr.h"

#define MMR_ID 0x4D4Du /* the upper half of ID, the same in every version */

bool mmr_open(struct mmr_regs *regs, uint32_t sclk_hz, uint32_t speed)
{
    uint64_t inc;

    if ((regs->id >> 16) != MMR_ID || sclk_hz == 0)
        return false;
    inc = (((uint64_t)speed * 16u << 16) + sclk_hz / 2) / sclk_hz;
    if (inc == 0 || inc > 0xFFFFu)
        return false;

    regs->ctrl = 0; /* BAUD is only taken while EN is 0 */
    regs->baud = (uint32_t)inc;
    regs->status = MMR_STATUS_OVERRUN | MMR_STATUS_FRAME_ERR;
    regs->ctrl = MMR_CTRL_EN;
    return true;
}

void mmr_write(struct mmr_regs *regs, const uint8_t *bytes, size_t count)
{
    for (size_t i = 0; i < count; i++) {
        while (regs->status & MMR_STATUS_TX_FULL)
            ;
        regs->data = bytes[i];
    }
}

size_t mmr_read(struct mmr_regs *regs, uint8_t *bytes, size_t count)
{
    size_t done = 0;

    while (done < count && !(regs->status & MMR_STATUS_RX_EMPTY))
        bytes[done++] = (uint8_t)regs->data;
    return done;
}
