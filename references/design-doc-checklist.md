# Firmware design doc checklist

The checker looks for each item below. An item passes when its section names a concrete value, not only a heading. Use this list as the template, in this order.

## 1. Scope and hardware
- MCU part class, flash and RAM sizes, board revision.
- Real-time deadlines with their periods, in ms or us.
- Power source and whether the device runs on battery, mains, or harvested energy.
- Safety class and the safe-stop time the product must meet.

Good: "32-bit MCU, 512 KB flash, 128 KB RAM, board rev C. Control loop 1 ms period, pump off within 50 ms of fault."
Bad: "A small microcontroller with enough memory."

## 2. Memory map
- Flash regions with sizes: bootloader, slot A, slot B, config, unused.
- RAM regions with sizes: stacks, static data, pools, free.
- Headroom per region as a percentage, measured from the linker map on a named build.

## 3. Allocation
- Static buffers and pool sizes, with the element size.
- Heap rule: disabled after boot, or banned in runtime.
- The linker map check that proves no allocator is linked into the runtime path.

## 4. Real-time path
- The list of functions in the hard real-time path.
- Worst-case execution time per function, in us.
- No blocking calls, no unbounded loops, and what happens when a deadline is missed.

## 5. Interrupts
- Each ISR with its priority, its worst-case duration in us, and its job.
- Work done in the ISR is limited to flag, copy, or queue post.
- Interrupt latency: worst case in us, from input edge to output change, with the measurement setup.

## 6. Tasks and timing measurement
- Each task with period, deadline, worst-case time in ms.
- Timing method: GPIO toggle with a scope or logic analyser on the target board.
- Jitter figure with its percentile (p99 or max) and the number of runs or the duration.
- Where the capture file is stored.

## 7. Watchdog
- Type (independent or window) and timeout in ms.
- What the kick depends on: the healthy state of the main tasks, not a timer.
- Reset reason stored before the reset, and where it is shown.

## 8. Power budget
- Current per state in mA or uA: active, idle, sleep, deep sleep, radio tx, radio rx, sensors.
- Time in each state per cycle and the average current.
- Battery capacity in mAh and the life in months or years.
- Measured figure on the board with the power analyser, and the date.

## 9. Shared state and critical sections
- Variables read by an ISR and a task, declared volatile.
- Multi-byte values and how they are read or written atomically.
- Longest critical section in us and the reason.

## 10. Fail-safe behaviour
- Output state at power-on, reset, watchdog reset, and brown-out.
- Behaviour on sensor fault: the number of bad samples before the safe state, and the time to safe state in ms.
- The safe state for each actuator, written as a name (valve closed, heater off).

## 11. Errors and logging
- Return codes or status enum used by each driver.
- Retry count and timeouts for each bus operation, in ms.
- Persistent fault log: size in entries, what is stored, overwrite rule.
- Assert policy for development and release builds.

## 12. Updates and rollback
- Slot layout (A/B or dual bank) with sizes.
- Signature and CRC check before the trial boot.
- Trial boot count, the confirmation rule, and the rollback trigger.
- Date of the last rollback test and how many forced power cuts passed.

## 13. Test plan
- Bench tests on the host with stubs, and what they cover.
- Hardware-in-the-loop rig: fault injections, bus faults, power cuts, watchdog starvation.
- Pass criteria in numbers for each test, and the cycle count.

## 14. Stack and calibration
- Stack per task in bytes and the measured high-water mark with the largest input.
- Calibration or config block: version, CRC, defaults, and the behaviour on mismatch.

## 15. Decisions and open questions
- Decisions numbered D1, D2 with the reason for each.
- Open questions with an owner and a due date.
