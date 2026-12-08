<p align="center"><img src="assets/logo.png" width="88" alt="embedded-mind logo"></p>
<h1 align="center">embedded-mind</h1>
<p align="center">How a strong firmware engineer thinks: static memory, tiny ISRs, watchdogs, a power budget in mA, safe A/B updates with rollback.</p>
<p align="center"><a href="https://github.com/mrigankad/embedded-mind/releases"><img src="https://img.shields.io/github/v/release/mrigankad/embedded-mind?color=111111&label=release" alt="release"></a> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-111111" alt="MIT"></a> <img src="https://img.shields.io/badge/python-3.8%2B-111111?logo=python&logoColor=white" alt="python"> <img src="https://img.shields.io/badge/Claude%20Code-skill-111111?logo=anthropic&logoColor=white" alt="Claude Code skill"></p>
<p align="center"><img src="assets/hero.png" alt="embedded-mind"></p>
## What it does
Makes the agent think like a strong embedded and firmware engineer before code is written: a memory map with static allocation and no heap in real-time paths, minimal ISRs with measured latency, watchdogs that prove the main loop runs, power budgets in mA, volatile and shared-register rules, fail-safe outputs, A/B firmware updates with rollback, and hardware-in-the-loop tests. Includes a checker that reviews a firmware design doc for each of those items and for red-flag phrases, and scores it out of 100. Use when someone says "firmware design", "embedded design review", "is this ISR safe", "power budget for the device", "OTA plan", "memory map review", "HIL test plan", or asks for a design doc before writing firmware.

## How it works
1. **Scope gate.** Write the MCU, flash and RAM sizes, deadlines, power source, update path, and safety class. Stop and ask if the hardware target is not fixed, because every budget depends on it.
2. **Draw the memory map.** Flash regions, RAM regions, stack and heap (or no heap), with headroom per region.
3. **Set the timing budget.** Deadlines per task in us or ms, worst-case ISR latency, and the measurement method on the board.
4. **Set the power budget.** Current per state in mA or uA, duty cycle, and battery life in months.
5. **Define the failure behaviour.** Outputs at reset, at watchdog reset, at brown-out, and at sensor fault. Define the update rollback rule.
6. **Plan the tests.** Bench tests, hardware-in-the-loop rig tests, fault injection, and the nightly gate.
7. **Check and fix.** Run `python -I scripts/check_firmware_design.py design.md`. Fix every FAIL. For each WARN, write one sentence on why it stays. Run again until there are no FAILs and the score is at least 90.
8. **Return the design, the check output and the status line.**

## Install
```sh
git clone https://github.com/mrigankad/embedded-mind ~/.claude/skills/embedded-mind
```
Restart Claude Code, then ask for it by name or run `/embedded-mind`.

## Check the output
Every run ends with a checker pass. You can also run it yourself, no dependencies:
```sh
python scripts/check_firmware_design.py scripts/examples/design.bad.md
```

## The rules (16)
| # | Rule |
|---|---|
| 1 | Draw the memory map before the first module |
| 2 | Allocate statically, and ban the heap at runtime |
| 3 | Keep the hard real-time path free of allocation and blocking |
| 4 | Keep the ISR minimal |
| 5 | Write the interrupt latency budget |
| 6 | Measure timing on the target, not in the simulator |
| 7 | Use a watchdog that proves the system works |
| 8 | Budget power in mA and in each sleep state |
| 9 | Mark shared state as volatile and protect the multi-step updates |
| 10 | Keep critical sections short and count them |
| 11 | Pick fail-safe defaults for every output |
| 12 | Handle errors with return codes and a fault log |
| 13 | Update firmware through A/B partitions with rollback |
| 14 | Test on a hardware-in-the-loop rig before each release |
| 15 | Bound each stack and measure the high-water mark |
| 16 | Store calibration and config with a CRC and defaults |

Full rules with examples are in [SKILL.md](SKILL.md).

## Repo layout
| Path | What |
|---|---|
| `SKILL.md` | the skill Claude loads |
| `references/design-doc-checklist.md` | design doc checklist |
| `references/power-ota-and-hil.md` | power ota and hil |
| `references/timing-and-interrupts.md` | timing and interrupts |
| `scripts/check_firmware_design.py` | output checker |

## Part of a set
One of a family of Claude Code skills that ship with a checker and a designed README. See also [humanize](https://github.com/mrigankad/humanize).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
[MIT](LICENSE)
