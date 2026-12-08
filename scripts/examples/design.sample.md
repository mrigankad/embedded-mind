# Design: coolant pump controller

## Scope and hardware
MCU: 32-bit, 512 KB flash, 128 KB RAM, board revision C. Control loop period 1 ms (real-time deadline). Pump drive output updates every period. Power: 24 V supply with a 3.3 V regulator, battery backup for the sensor node only. Safety class: the pump must stop on fault within 50 ms.

## Memory map
Flash 512 KB: bootloader 16 KB, slot A 200 KB, slot B 200 KB, config 16 KB, unassigned 80 KB. Image used by build 2.3.1: 172 KB in a 200 KB slot, headroom 14 percent.
RAM 128 KB: stacks 16 KB (main 8 KB, four tasks 2 KB each), static data 61 KB, pools 12 KB, free 39 KB. Measured from the linker map on build 2.3.1.

## Allocation
Static allocation only. Message pool 16 slots of 64 bytes, allocated in the static area. Event pool 8 slots. Heap disabled after boot, allocator symbols absent from the release map. Real-time path has no blocking call and a bounded loop count.

## Interrupts and timing
ISR list: timer tick (priority 1), fault input (priority 0), UART receive (priority 3). The UART ISR copies one byte into a ring buffer, worst case 1.8 us. The fault ISR clears the output enable, worst case 2.1 us.
Interrupt latency: fault input to pump output disabled, worst case 14 us, measured on board revision C with a logic analyzer, 200 trials, longest critical section 9 us in the logging code.
Control loop period 1.000 ms, jitter 4 us p99 over 60 s. Measured by toggling a GPIO at the start and end of the loop and capturing on a scope. Capture file stored as ctrl_loop_2026-10-14.png in the design folder.

## Tasks and deadlines
Control loop: period 1 ms, deadline 1 ms, worst case 0.42 ms.
Sensor read: period 10 ms, deadline 8 ms, worst case 1.1 ms.
Comms parser: period 20 ms, worst case 3.5 ms. No deadline, runs after the control loop.
Logging: period 1 s, worst case 2 ms, never inside the control loop.

## Shared state
Shared flags are declared volatile. The fault flag is written by the ISR and read by the control loop. The 32-bit tick counter is read with interrupts masked for 2 us. The config struct is updated only in a critical section under 5 us.
Critical sections: longest 6 us in the timer tick, helper nests and restores the previous state. No critical section longer than 10 us is allowed by code review.

## Watchdog
Window watchdog timeout 500 ms. Kicked at the end of the control loop only after the sensor and actuator checks pass. The timer interrupt does not kick it. Reset reason stored in the fault log before the reset.

## Power budget
Pump drive is off in sleep. This device is a pump controller on mains power, so the battery figures apply to the sensor node only.
Sensor node: active 9 mA for 40 ms per 10 s cycle, sleep 3 uA, radio transmit 28 mA for 12 ms per cycle, radio receive 11 mA for 8 ms per cycle. Average 0.09 mA. A 2,400 mAh battery gives about 3 years (26,700 h). Measured average 0.11 mA on board revision C with a power analyzer, so the measured battery life is about 2.5 years.

## Fail-safe behaviour
Pump output de-energised on reset, on watchdog reset, and on brown-out below 21 V. Output enable is held low until the self-test passes. Pump stops within 50 ms when the pressure sensor reads out of range for 3 consecutive samples at 10 ms each. Safe state is pump off, valve closed.

## Errors and logging
Every driver call returns an error code. Driver read returns ERR_TIMEOUT after 2 ms. The caller retries twice, then sets the sensor fault and logs code 0x31 with uptime. Faults are stored in non-volatile memory with a counter and a timestamp, 64 entries, oldest overwritten. Assert is compiled in development builds only, and it logs and halts the pump safely in release builds.

## Update and rollback
Two image slots, A and B. The new image is written to the inactive slot, the signature and CRC are checked, then the slot is marked as a trial with a boot count of 3. The image confirms itself after the sensor and radio self-test pass. If it does not confirm within 3 boots, the bootloader rolls back to the previous slot. Rollback tested on 2026-10-02 by cutting power 5 times during the trial boot, with 5 of 5 rollbacks completed.

## Test plan
Bench: unit tests for the control law and the error paths, run on the host with the driver stubbed.
Hardware-in-the-loop rig: fault injection on the pressure sensor, sensor disconnect, bus timeout at 2 ms, and power cut during a flash write, 500 cycles with 0 corrupted config records and 0 boot failures.
Pass criteria: fault input to pump off under 50 ms in 100 of 100 runs. Watchdog reset counted and logged in 20 of 20 forced starvations.

## Stack and calibration
Comms task stack 2 KB, high-water mark 1.1 KB under the largest frame, measured on 2026-10-10. Keep at least 30 percent free.
Calibration block version 2 with CRC-32. A CRC or version mismatch loads defaults, logs code 0x42, and sets the calibration-needed flag. Defaults are the values from the bench sheet, version 2.

## Decisions and open questions
- D1: static allocation only after boot. Reason: heap fragmentation is not testable in the time we have.
- D2: pump stops on the fault input in hardware and in software. Reason: a 50 ms stop is required and the hardware path is the fastest.
- Open question: does the 21 V brown-out threshold hold at -20 C? Owner: hardware lead. Due 2026-11-15.
