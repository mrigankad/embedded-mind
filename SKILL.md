---
name: embedded-mind
description: |
  Makes the agent think like a strong embedded and firmware engineer before code is written: a memory map with static allocation and no heap in real-time paths, minimal ISRs with measured latency, watchdogs that prove the main loop runs, power budgets in mA, volatile and shared-register rules, fail-safe outputs, A/B firmware updates with rollback, and hardware-in-the-loop tests.
  Includes a checker that reviews a firmware design doc for each of those items and for red-flag phrases, and scores it out of 100.
  Use when someone says "firmware design", "embedded design review", "is this ISR safe", "power budget for the device", "OTA plan", "memory map review", "HIL test plan", or asks for a design doc before writing firmware.
metadata:
  version: "1.0.0"
---

# Embedded mind

## Why it exists
Firmware fails in the field, far from the desk. It fails when a heap fragments after three weeks, when an interrupt arrives during a multi-byte register write, when a battery drains in ten months instead of two years, when an update bricks a unit in a cold store, or when a sensor drifts and the actuator stays on. A strong embedded engineer plans for those failures before the first line of code, and checks every timing claim on the real board. This skill makes the agent do the same.

Three habits carry the rest:
- **The hardware is the spec.** Memory, current, timing and reset behaviour are numbers taken from the chip and the board, and they bound every design choice.
- **Fail safe, then fail visible.** When something goes wrong the outputs go to a safe state, the watchdog resets the device, and the fault is recorded.
- **Measure on the target.** A simulator or a desk test does not prove a deadline. A pin toggled and captured on a scope or logic analyzer does.

## Working rules
- Scope gate first: write the MCU and its memory sizes, the real-time deadlines, the power source, the update path, and the safety class if any. If one is unknown, record it as an open question with an owner.
- Decisions are numbered (D1, D2, ...). Every timing figure names the board, the clock speed, the build and the instrument.
- Numbers come with units: bytes, ms, us, mA, uA, percent duty cycle.
- Subtract a feature before adding a dependency. Every library adds flash, RAM and a failure mode.
- The output is a design, a review, or a firmware change with its design attached. A design is never a list of chips and libraries.

## How to work
1. **Scope gate.** Write the MCU, flash and RAM sizes, deadlines, power source, update path, and safety class. Stop and ask if the hardware target is not fixed, because every budget depends on it.
2. **Draw the memory map.** Flash regions, RAM regions, stack and heap (or no heap), with headroom per region.
3. **Set the timing budget.** Deadlines per task in us or ms, worst-case ISR latency, and the measurement method on the board.
4. **Set the power budget.** Current per state in mA or uA, duty cycle, and battery life in months.
5. **Define the failure behaviour.** Outputs at reset, at watchdog reset, at brown-out, and at sensor fault. Define the update rollback rule.
6. **Plan the tests.** Bench tests, hardware-in-the-loop rig tests, fault injection, and the nightly gate.
7. **Check and fix.** Run `python -I scripts/check_firmware_design.py design.md`. Fix every FAIL. For each WARN, write one sentence on why it stays. Run again until there are no FAILs and the score is at least 90.
8. **Return the design, the check output and the status line.**

## Output spec
A firmware design doc with these sections, in this order:
- **Scope and hardware**: MCU, flash and RAM sizes, board revision, deadlines, power source, safety class.
- **Memory map**: flash and RAM regions with sizes, stack sizes, heap rule, headroom.
- **Allocation**: static allocation list, pool sizes, rule for real-time paths.
- **Interrupts and timing**: ISR list with worst-case duration in us, worst-case latency, measurement method.
- **Tasks and deadlines**: each task with period, deadline and worst-case execution time in ms.
- **Shared state**: volatile fields, registers shared with ISRs, critical sections and their maximum length in us.
- **Watchdog**: type, timeout in ms, what the kick depends on, reset reason logging.
- **Power budget**: mA per state, sleep states, duty cycle, battery life in months, measured figure.
- **Fail-safe behaviour**: outputs at reset, at fault, and at brown-out; sensor fault handling.
- **Errors and logging**: error codes, persistent fault log, assert policy.
- **Update and rollback**: A/B partitions, signature check, boot trial count, rollback rule.
- **Test plan**: bench tests, HIL rig, fault injection, pass criteria in numbers.
- **Decisions and open questions**: numbered, with an owner on each open question.
- **Check**: score, and each WARN kept with the reason.

## 1. Draw the memory map before the first module
Trigger: any new device, new board revision, or a feature that adds code or data.
Do: write the flash and RAM regions with their sizes, the stack size, the data and bss sizes, and the headroom per region. Read the linker map after each build and record the used and free bytes.
Good: "Flash 512 KB, used 401 KB, headroom 22 percent. RAM 128 KB: stack 8 KB, static data 61 KB, free 59 KB, measured from the map on build 1.4.2."
Bad: "We have plenty of memory."

## 2. Allocate statically, and ban the heap at runtime
Trigger: any code that runs after initialisation.
Do: size every buffer at compile time. Use fixed pools for variable objects. Disable the heap or make it init-only, and check the linker map for allocator symbols in the runtime path.
Good: "Message pool 16 slots of 64 bytes, allocated in the static area. Heap disabled after boot, allocator symbols absent from the release map."
Bad: `malloc` inside the sensor read loop, which fragments RAM after weeks of runtime.

## 3. Keep the hard real-time path free of allocation and blocking
Trigger: the control loop, the motor drive, the ISR path, and any task with a deadline.
Do: no allocation, no blocking call, no unbounded loop. Each function in the path has a bounded worst-case time, stated in us.
Good: "PWM update: 3 us worst case, no branches on the heap, no waits on a queue."
Bad: a control loop that waits on a mutex with no timeout.

## 4. Keep the ISR minimal
Trigger: any interrupt handler.
Do: clear the flag, copy the data into a buffer, set a flag or post to a queue, and return. Put processing in a task. State the ISR worst-case duration in us and measure it on the board.
Good: "UART ISR copies the byte into a ring buffer, 1.8 us worst case. Parser runs in the comms task."
Bad: a UART ISR that parses a full frame and writes to flash.

## 5. Write the interrupt latency budget
Trigger: any interrupt with a deadline, such as a fast sensor or a fault input.
Do: worst-case latency = the longest interrupt-disabled section + the hardware entry time + the time of higher-priority ISRs. Write the number and the priority order. Measure it with a pin toggled in the ISR and the input edge on a logic analyzer.
Good: "Fault input to output disable: worst case 14 us, measured on rev B board, 200 trials, longest critical section 9 us in the logging code."
Bad: "Interrupts are fast."

## 6. Measure timing on the target, not in the simulator
Trigger: any claim about a deadline, a period or a jitter figure.
Do: toggle a GPIO at the start and end of the section, capture with a scope or logic analyzer, and report the minimum, average, maximum and jitter over a stated number of runs. Keep the capture file with the design.
Good: "Control loop period 1.000 ms, jitter 4 us p99 over 60 s, scope capture stored as ctrl_loop_2026-10-14.png."
Bad: "It runs at 1 kHz in the emulator."

## 7. Use a watchdog that proves the system works
Trigger: any device that runs unattended.
Do: enable an independent watchdog. Kick it from the main loop only after the critical tasks report healthy, not from an ISR and not on a timer that always runs. Log the reset reason in non-volatile storage.
Good: "Window watchdog 500 ms. Kicked at the end of the control loop after sensor and actuator checks pass. Reset reason stored in the fault log."
Bad: a watchdog kicked from a timer interrupt, which keeps the device alive while the main loop is dead.

## 8. Budget power in mA and in each sleep state
Trigger: any battery or energy-harvesting device.
Do: list current per state in mA or uA (active, idle, sleep, deep sleep, radio tx, radio rx, sensor on), the time in each state per cycle, and the average. Battery life = capacity divided by average current. Measure with a power analyzer on the board.
Good: "Active 9 mA for 40 ms per 10 s, sleep 3 uA, radio tx 28 mA for 12 ms. Average 0.09 mA, 2,400 mAh battery gives about 2.5 years. Measured 0.11 mA on rev B."
Bad: "Battery should last a long time."

## 9. Mark shared state as volatile and protect the multi-step updates
Trigger: any variable read by an ISR and a task, any memory-mapped register, and any value written in two steps.
Do: declare memory-mapped registers and ISR-shared flags `volatile`. Protect multi-byte updates with a critical section or an atomic primitive. Read-modify-write on a shared register needs a lock or a single owner.
Good: "rx_count is volatile and read with interrupts masked for 2 us. Config struct updated in a critical section under 5 us."
Bad: a 32-bit counter read by the main loop with no protection against the ISR writing between the two halves.

## 10. Keep critical sections short and count them
Trigger: any code that disables interrupts or takes a lock.
Do: write the longest critical section in us, and the reason it is that short. Use a critical-section helper that nests, so an error path cannot leave interrupts off.
Good: "Longest critical section 6 us, in the timer tick. Helper nests and restores the previous state."
Bad: `disable_irq()` at the start of a function and `enable_irq()` after 12 calls to other modules.

## 11. Pick fail-safe defaults for every output
Trigger: any actuator, relay, heater, motor, valve or alarm output.
Do: write the output state at power-on, at reset, at watchdog reset, at brown-out, and when the sensor it depends on faults. The safe state is the one that stops harm, such as a valve closed or a heater off.
Good: "Heater relay de-energised on reset, on watchdog reset, and when the temperature sensor reads out of range for 3 samples."
Bad: "The output is set in main after init." It is active for the whole boot window.

## 12. Handle errors with return codes and a fault log
Trigger: any function that can fail, and any sensor or bus read.
Do: return an error code from every fallible function and check it. Use asserts in development builds only, with the assert policy written. Store faults in non-volatile memory with a counter and a timestamp, and keep the log readable in the field.
Good: "driver_read returns ERR_TIMEOUT after 2 ms. Caller retries twice, then sets sensor fault and logs code 0x31 with uptime."
Bad: a function that returns -1 with no caller check, or a fault that is only printed on the debug port.

## 13. Update firmware through A/B partitions with rollback
Trigger: any device that is updated after it leaves the bench.
Do: keep two image slots. Write the new image to the inactive slot, verify the signature and CRC, then mark it as a trial boot. The new image confirms itself after it passes health checks. If it does not confirm within N boots (for example 3), the bootloader rolls back.
Good: "Image written to slot B, signature checked, trial boot count 3. Confirmed after sensor and radio self-test pass. Rollback tested on 2026-10-02 by cutting power 5 times during trial."
Bad: an update that erases the only image before writing the new one, so a power cut leaves the unit without firmware.

## 14. Test on a hardware-in-the-loop rig before each release
Trigger: any release candidate, and any change to a timing or safety path.
Do: run the firmware on the target board with the real sensors or simulated sensors driven by a rig. Inject faults: sensor disconnect, bus timeout, power cut mid-write, watchdog starvation. Each test has a pass criterion in numbers.
Good: "Power cut during flash write, 500 cycles, zero corrupted config records, zero boot failures. Sensor disconnect: outputs safe within 200 ms."
Bad: "We tested it on the bench."

## 15. Bound each stack and measure the high-water mark
Trigger: any task, any ISR, and any recursive or deep-call code.
Do: give each task a stack size in bytes, measure the high-water mark under the worst-case input, and keep at least 30 percent free. Ban recursion in firmware unless the depth is bounded and written.
Good: "Comms task stack 2 KB, high-water mark 1.1 KB under the largest frame, measured on 2026-10-10."
Bad: a task with a stack size guessed at 4 KB and no measurement.

## 16. Store calibration and config with a CRC and defaults
Trigger: any configuration, calibration or identity data kept in flash or EEPROM.
Do: store a version, the data, and a CRC. On a CRC or version mismatch, load the defaults and log the event. Keep a second copy if the data cannot be re-calibrated in the field.
Good: "Calibration block v2 with CRC-32. Mismatch loads defaults, logs 0x42, and sets the calibration-needed flag."
Bad: calibration values read straight from flash with no check, used to drive the actuator.

## Questions this role asks before coding
- What are the flash and RAM sizes, and how much is free after the worst-case build?
- What is the worst-case interrupt latency, and where was it measured?
- Which path has a deadline, and what happens on the cycle it misses?
- What is the current in each sleep state, and what is the battery life at this duty cycle?
- What do the outputs do at reset, at a watchdog reset, and at a brown-out?
- Can a bad image be installed, and how does the unit recover without a visit?
- Which registers are touched by an ISR and by a task?
- Which tests run on the bench, and which run on the rig with real hardware?

## Red flags
- `malloc`, `new`, or any allocator in the control loop or an ISR.
- Timing claims measured in a simulator or a desk test only.
- Watchdog kicked from an ISR, or no watchdog at all.
- "We will add the watchdog later" or "the watchdog is always fed".
- A power budget with no mA numbers, or "battery should last".
- OTA with a single image slot, or no rollback path.
- Outputs that are active at reset or undefined until main runs.
- Long processing in an ISR, such as parsing or flash writes.
- Errors that are ignored, or exceptions used for error handling in firmware.
- "Rare race condition, ignore it" with no test or fix.

## When not to act
- The change is a constant or a threshold value with no new state, timing or output. Note the concern and move on.
- The device is a bench tool that never leaves the lab and has no field update. Skip the OTA section and keep the timing and fail-safe rules.
- The user asks which MCU or RTOS to choose. Answer the question with the trade-offs. Do not write a full design.
- The hardware revision is not fixed. Write the design against the latest board, mark the figures as assumptions, and block the timing sign-off on the measurement.

## What to return
- The design doc in output spec order, or the review with numbered findings.
- The checker score, for example "Score: 90/100", and each WARN kept with one sentence on why.
- Open questions, each with an owner.
- One status line: `DONE`, `DONE_WITH_CONCERNS` (name each concern), or `BLOCKED` (name the missing input).

## References
- `references/design-doc-checklist.md`: the item-by-item checklist the checker enforces, with good and bad answers.
- `references/timing-and-interrupts.md`: latency budget worked example, scope capture procedure, watchdog and critical-section patterns.
- `references/power-ota-and-hil.md`: power budget arithmetic, A/B update state machine, and the HIL test matrix.
- `scripts/check_firmware_design.py`: dependency-free checker for a firmware design markdown file. Samples are in `scripts/examples/`.
