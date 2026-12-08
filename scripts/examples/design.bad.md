# Design: sensor node firmware

## Overview
A sensor node that works most of the time and runs fast enough. The battery should last a long time.

## Memory
We have plenty of memory. The config is read from flash on every boot.

## Control loop
The control loop calls malloc for each reading and then free. Timing was checked in the simulator and it looked fine.

## Interrupts
The UART interrupt parses the whole frame and writes to flash in the ISR. Latency is fine.

## Watchdog
We will add the watchdog later. The timer interrupt kicks it so the device never resets.

## Power
Radio is the main drain. Sleep is default.

## Failure
Relay output is active at reset until main runs, then we switch it off. Rare race condition on the counter, we will ignore it.

## Updates
Firmware is written over the single image slot, which is erased first. No rollback for now.

## Errors
Errors are handled with exceptions and try/catch in the driver layer.

## Testing
Tested only in the simulator. Pull the power is TBD.
