# Power, updates and hardware-in-the-loop tests

Three areas where a field failure costs a site visit. This file gives the arithmetic, the update state machine, and the test matrix to write into the design doc.

## Power budget arithmetic
Average current = sum over states of (current in state x fraction of time in state).

Worked example for a sensor node that wakes every 10 s:

| State | Current | Time per cycle | Share of cycle | Contribution |
|---|---|---|---|---|
| Active (sample, compute) | 9 mA | 40 ms | 0.40 percent | 0.036 mA |
| Radio transmit | 28 mA | 12 ms | 0.12 percent | 0.034 mA |
| Radio receive window | 11 mA | 8 ms | 0.08 percent | 0.009 mA |
| Sleep | 3 uA | 9,940 ms | 99.40 percent | 0.003 mA |
| Total | | 10,000 ms | 100 percent | 0.082 mA |

Battery life = usable capacity / average current. A 2,400 mAh cell with 80 percent usable capacity gives 1,920 mAh, so 1,920 / 0.082 = 23,400 h, about 2.7 years. Add a self-discharge allowance (for lithium primary cells, check the datasheet) and a margin of 20 percent for measurement error.

Rules:
- Measure the sleep current on the board, not from the datasheet. Pull-ups, LDOs and idle sensors often add 10 to 100 uA.
- Record the measured average and compare it with the estimate. A gap above 25 percent means one of the states is wrong.
- Include the worst case: a failed radio transmit with three retries triples that state's time.
- Put every current in the doc with its condition: voltage, temperature, clock speed.

## Power state checklist
- Every peripheral has an off state in the state table.
- Unused pins are set to a defined level, not floating.
- The wake sources are listed, and each has a latency in ms.
- Brown-out threshold and the action on brown-out are named.

## A/B update state machine
States and transitions:
1. **Running A, idle.** Normal operation. The current slot is marked as confirmed.
2. **Download to B.** Write the image to the inactive slot. Power loss here leaves A untouched and valid.
3. **Verify B.** Check the signature and the CRC of the full image. Failure returns to state 1 and deletes the B image.
4. **Trial boot B.** Mark B as trial with a boot count of 3. Set the active slot to B.
5. **Confirm B.** The new image runs its self-test (sensors, radio, storage). On pass, mark B confirmed and reset the boot count.
6. **Rollback.** If the boot count reaches 0 before confirmation, the bootloader sets the active slot back to A and marks B as bad.

Rules:
- The bootloader is never updated by the normal path. Keep it small and separately signed, and test its update in the lab.
- Rollback must work with no network. The decision uses only local state.
- Store the boot count and trial flag in a write-protected or CRC-checked block, so a power cut does not corrupt it.
- Log every transition with the image version, so a field report is traceable.

## Update test matrix
| Test | Method | Pass criterion |
|---|---|---|
| Clean update | Full cycle on a bench unit, 20 times | 20 of 20 confirmed |
| Power cut during download | Cut power at 10 random points | Unit boots A, retries download, 10 of 10 |
| Power cut during verify | Cut at 3 points | Unit boots A, no B image used |
| Trial failure | Image that fails self-test | Rollback to A within 3 boots, 5 of 5 |
| Power cut during trial | Cut power 5 times during trial | Rollback or confirm, never a brick |
| Wrong signature | Modified image | Rejected before trial, 5 of 5 |
| Version skip | Update from oldest supported version | Config migrated, confirmed |

## HIL rig setup
- Real board, real power supply with a programmable source, and a relay to cut power on command.
- Sensor simulators on the real connectors (for example a programmable resistor or a DAC), so the firmware sees real electrical behaviour.
- A logic analyser on the key pins, and a serial log captured with timestamps.
- A rig controller script that runs the test list, records each result with the build id, and fails the build on any miss.

## Fault injection list
- Sensor disconnect, short to ground, short to supply.
- Bus timeout at the specified timeout plus 1 ms.
- Corrupt a byte in a config record, then in the image.
- Power cut during flash erase and write.
- Watchdog starvation for longer than its timeout.
- Brown-out at the threshold minus 0.2 V for 10 ms.
- Stuck actuator: output commanded but feedback unchanged for N cycles.

Each fault has: the expected safe state, the expected log entry, and the time limit to reach the safe state in ms.

## Nightly and release gates
- Nightly: the fault injection list and a 1,000-cycle power-cut run on the rig.
- Release candidate: the full update matrix, the timing captures re-taken, and the power measurement re-taken on the release build.
- Release is blocked when any test is below its pass count.
