/* Bytes from an interrupt to the main loop, or the reverse, without masking the interrupts.
 *
 * Use:     one writer and one reader, such as the handler of a UART and the main loop.
 * Not for: two writers or two readers, even at two priorities: mask the interrupts around the access, or use a queue of
 *          the RTOS. A DMA that writes in memory: it does not move head.
 * Full:    ring_put refuses the byte and counts it in lost. The bytes that are already there stay.
 * Size:    a power of two, and all of it can be used.
 * Needs:   C11 atomics on 32 bits, without a lock: a load and a store on every Cortex-M. With an older compiler, use what
 *          the project has for its barriers. volatile alone does not keep the byte before head.
 */
#ifndef RING_BUFFER_H
#define RING_BUFFER_H

#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>

struct ring {
    uint8_t *bytes;
    uint32_t mask;         /* size - 1 */
    _Atomic uint32_t head; /* bytes written since the start, only changed by the writer. It wraps, and may */
    _Atomic uint32_t tail; /* bytes read since the start, only changed by the reader */
    _Atomic uint32_t lost; /* only changed by the writer */
};

/* Before the interrupt is enabled. Returns false if size is not a power of two. */
static inline bool ring_init(struct ring *ring, uint8_t *bytes, uint32_t size)
{
    if (size == 0 || (size & (size - 1)) != 0)
        return false;
    ring->bytes = bytes;
    ring->mask = size - 1;
    atomic_init(&ring->head, 0);
    atomic_init(&ring->tail, 0);
    atomic_init(&ring->lost, 0);
    return true;
}

/* Only the writer. Never waits. */
static inline bool ring_put(struct ring *ring, uint8_t byte)
{
    uint32_t head = atomic_load_explicit(&ring->head, memory_order_relaxed);
    uint32_t tail = atomic_load_explicit(&ring->tail, memory_order_acquire);

    if (head - tail > ring->mask) {
        /* Not atomic_fetch_add: a Cortex-M0 has no instruction for it, and there is only one writer. */
        uint32_t lost = atomic_load_explicit(&ring->lost, memory_order_relaxed);
        atomic_store_explicit(&ring->lost, lost + 1, memory_order_relaxed);
        return false;
    }
    ring->bytes[head & ring->mask] = byte;
    /* The byte is in memory before the reader sees the new head. */
    atomic_store_explicit(&ring->head, head + 1, memory_order_release);
    return true;
}

/* Only the reader. Never waits. */
static inline bool ring_get(struct ring *ring, uint8_t *byte)
{
    uint32_t tail = atomic_load_explicit(&ring->tail, memory_order_relaxed);
    uint32_t head = atomic_load_explicit(&ring->head, memory_order_acquire);

    if (head == tail)
        return false;
    *byte = ring->bytes[tail & ring->mask];
    /* The byte is read before the writer can use its place again. */
    atomic_store_explicit(&ring->tail, tail + 1, memory_order_release);
    return true;
}

/* How many bytes were refused since ring_init. It wraps. */
static inline uint32_t ring_lost(struct ring *ring)
{
    return atomic_load_explicit(&ring->lost, memory_order_relaxed);
}

#endif
