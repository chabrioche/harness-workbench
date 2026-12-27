/* A limit for each wait on the hardware, with a tick counter of 32 bits that wraps.
 *
 * Use:     uint32_t start = ticks();
 *          while (!ready()) {
 *              if (time_over(ticks(), start, limit))
 *                  return false;
 *          }
 * Limits:  the counter uses its 32 bits and goes up. It works across the wrap, but the function must be called at least once
 *          per turn of the counter: 49 days at 1 kHz, 25 s at 168 MHz.
 *          For a counter of another width, such as SysTick (24 bits, and it goes down), convert it to a count of 32 bits first.
 * Not for: a wait inside an interrupt that has the priority of the tick, or a higher one: the ticks stop there. Count the
 *          tries instead.
 */
#ifndef TIME_LIMIT_H
#define TIME_LIMIT_H

#include <stdbool.h>
#include <stdint.h>

/* The difference is right after a wrap, while `now >= start + limit` is not. */
static inline bool time_over(uint32_t now, uint32_t start, uint32_t limit)
{
    return (uint32_t)(now - start) >= limit;
}

#endif
