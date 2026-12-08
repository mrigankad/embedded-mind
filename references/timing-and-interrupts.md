# Timing and interrupts

Timing claims are cheap to write and expensive to be wrong about. This file gives the arithmetic, the measurement procedure, and the code patterns that keep the numbers honest.

## Interrupt latency budget
Worst-case latency for an interrupt is the sum of three parts:
1. The longest interrupt-disabled section anywhere in the firmware (critical sections, lower-priority ISR bodies that mask higher ones).
2. The hardware entry time to the vector, from the reference manual, in cycles converted to us at the clock speed.
3. The execution time of any higher-priority ISR that can run first.

Worked example at 64 MHz:
- Longest critical section: 9 us (logging code).
- Entry time: 16 cycles = 0.25 us.
- Higher-priority ISR (timer tick): 1.2 us.
- Total worst case: 10.45 us. Stated budget: 14 us with 3.5 us margin.

Write the budget as a table with the source of each figure. If a critical section grows, the latency budget changes, so the critical section length belongs in the design doc too.

## ISR design rules
- Clear the source flag first, then do the minimum work.
- Copy data into a ring buffer sized for the worst burst, not for the average.
- Set a flag or post to a queue that a task reads. Do not call functions that take locks.
- Keep the ISR body under a stated number of us, for example 5 us, and measure it.
- Never write to non-volatile memory, call a driver that waits, or log text inside an ISR.

Good ISR:
```c
void UART_RX_IRQHandler(void) {
    uint8_t b = UART->DATA;        // read clears the flag on this part
    ring_put(&rx_ring, b);         // bounded, never blocks
    rx_pending = 1;                // volatile flag, the task does the parsing
}
```

Bad ISR: the same handler calls a frame parser, writes a log line to flash, and then returns. Its worst case depends on the frame length and the flash erase time, neither of which is bounded.

## Measuring on the target
Procedure for a timing claim:
1. Add one GPIO set at the start of the section and one clear at the end. Use a pin that the scope can reach.
2. Build the release configuration, not the debug one. Debug builds change timing.
3. Run the section for a stated duration (for example 60 s) or a stated count (for example 200 trials).
4. Capture on the scope or logic analyser. Record minimum, average, maximum, and p99 of the pulse width or the period.
5. For interrupt latency, trigger the input edge from a second pin on the same analyser, and measure edge to output pin.
6. Save the capture screenshot or the export, the board revision, the clock speed, and the build id in the design folder.

Simulator numbers are useful for finding the slow function. They are not a timing sign-off.

## Watchdog patterns
- Independent watchdog for the whole device, window watchdog when the main loop has a known period.
- Kick at one point in the main loop, after the checks pass: sensor sanity, actuator readback, task heartbeats.
- Heartbeat pattern: each critical task sets a bit. The main loop kicks only when all bits are set, then clears them.
- Log the reset reason on boot from the reset status register, before anything else clears it.
- Test: force starvation by blocking the heartbeat for longer than the timeout, and check that the reset happens and the reason is logged. Count the passes.

## Critical sections
- Use a helper that saves and restores the previous interrupt state, so nested calls do not enable interrupts early.
- Write the longest section in us in the design doc.
- Review rule: any loop inside a critical section needs a bound and a comment with its worst-case count.
- Multi-byte shared values: read them in a loop that repeats until two reads match, or read them with interrupts masked.

## Volatile and shared registers
- `volatile` tells the compiler the value can change outside the code path. It does not make an operation atomic.
- Memory-mapped registers are volatile by definition. Access them through a typed pointer or the vendor header.
- Read-modify-write on a register shared by two tasks needs one owner or a lock.
- A flag set in an ISR and cleared in a task needs both volatile and an atomic clear, or a critical section around the test and clear.
