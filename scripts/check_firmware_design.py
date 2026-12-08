#!/usr/bin/env python3
"""Review a firmware design doc (markdown) against the embedded-mind checklist.

Usage:
    python check_firmware_design.py design.md

Checks that the doc names: the MCU and memory sizes, a memory map with
headroom, static allocation and a heap rule, real-time deadlines with
worst-case times, minimal ISRs with a duration, interrupt latency, timing
measured on the target with a scope or logic analyser, a watchdog kicked by
the main loop with a reset reason, a power budget in mA or uA with battery
life, volatile and critical-section rules, fail-safe outputs, error codes with
a fault log, A/B updates with rollback, hardware-in-the-loop fault tests, stack
high-water marks, and calibration data with a CRC and defaults. It also reads
red-flag phrases such as "malloc in the control loop" or "watchdog later".

Each check prints OK, WARN or FAIL. Score: OK counts 1, WARN counts 0.5,
FAIL counts 0, over all checks. Each red flag then takes points off
(FAIL 5, WARN 2), never below 0. Exit code is always 0.
"""
import argparse
import re

DIGIT = re.compile(r"\d")

# (label, patterns, need). OK when at least `need` patterns hit,
# WARN when at least one hits, FAIL when none hit.
KEYWORD_CHECKS = [
    ("scope: MCU, memory sizes and deadlines",
     [r"\bMCU\b|microcontroller|\bchip\b", r"\b\d+\s*(KB|MB|KiB)\b", r"deadline|period|real[- ]time|\b\d+\s*(ms|us)\b"], 3),
    ("memory map: flash and RAM regions with headroom",
     [r"\bflash\b", r"\bRAM\b|\bSRAM\b", r"linker map|link map|map file", r"headroom|free\b"], 3),
    ("allocation: static pools and heap rule",
     [r"static(ally)? alloc|pre-?allocat|fixed pool|static pool", r"\bheap\b"], 2),
    ("real-time path: bounded and worst case",
     [r"real[- ]time|hard deadline|control loop", r"worst[- ]case", r"no (blocking|allocation)|bounded"], 2),
    ("isr: minimal work and flag or queue hand-off",
     [r"\bISRs?\b|interrupt handler|interrupt service", r"flag|ring buffer|queue|defer|post to"], 2),
    ("latency: budget, priorities and masked sections",
     [r"latency", r"priorit|nested", r"critical section|interrupts? (masked|disabled)"], 2),
    ("timing: measured on the target with a scope or analyser",
     [r"scope|logic analy", r"GPIO|pin toggle|toggle", r"target|board|hardware"], 3),
    ("watchdog: type, kick rule and reset reason",
     [r"watchdog", r"kick|feed|refresh", r"reset reason|reset cause"], 3),
    ("power: mA or uA per state, duty cycle and battery life",
     [r"\b(mA|uA|nA)\b", r"sleep|stop mode|idle", r"duty cycle|battery life|battery"], 3),
    ("shared state: volatile and protected updates",
     [r"volatile", r"shared|read by both|ISR and", r"atomic|critical section|mutex|lock"], 3),
    ("fail-safe: safe state at reset and fault",
     [r"fail[- ]safe|safe state|safe default", r"reset", r"brown[- ]?out|power loss|power[- ]on"], 3),
    ("errors: return codes, fault log and assert policy",
     [r"error code|return code|status code|\bERR_", r"fault log|non-?volatile|\bNVM\b|EEPROM|persistent", r"assert"], 2),
    ("update: A/B slots, signature, trial and rollback",
     [r"A/B|dual bank|two slots|two partitions|image slot", r"rollback|roll back|revert",
      r"signature|CRC|hash", r"trial|confirm"], 3),
    ("test: hardware-in-the-loop rig and fault injection",
     [r"hardware[- ]in[- ]the[- ]loop|\bHIL\b|\brig\b", r"fault injection|inject", r"power cut|brown[- ]out|pull the power"], 2),
    ("stack: size, high-water mark and limit",
     [r"stack", r"high[- ]water|watermark|stack (usage|measure)", r"recursi"], 2),
    ("calibration: CRC, version and defaults",
     [r"calibrat|config", r"CRC|checksum", r"default", r"version"], 3),
    ("decisions: numbered with open questions",
     [r"(?m)^\s*(-\s*)?D\d+\b", r"open question", r"owner"], 2),
]

# (label, anchor regex, value regex). The anchor line must also carry the value.
NUMBER_CHECKS = [
    ("memory: used and free bytes", r"flash|RAM", r"\d+\s*(KB|MB|KiB)\b"),
    ("isr: worst-case duration in us", r"ISR|interrupt", r"\d+(\.\d+)?\s*us\b"),
    ("latency: worst case in us or ms", r"latency", r"\d+(\.\d+)?\s*(us|ms)\b"),
    ("timing: loop period or jitter with a unit", r"period|jitter|loop", r"\d+(\.\d+)?\s*(us|ms)\b"),
    ("power: current in mA or uA", r"\bmA\b|\buA\b|\bnA\b", r"\d+(\.\d+)?\s*(mA|uA|nA)\b"),
    ("power: battery life in months or years", r"battery", r"\d+(\.\d+)?\s*(months?|years?)\b"),
    ("watchdog: timeout in ms or s", r"watchdog", r"\d+\s*(ms|s)\b"),
    ("stack: size in bytes or KB", r"stack", r"\d+\s*(bytes?|B|KB)\b"),
    ("test: cycles or trials counted", r"power cut|HIL|rig|fault injection", r"\d+"),
]

# Each entry: regex, message, penalty, mode.
# mode "always" flags any line; "no-number" flags only lines without a digit.
RED_FLAGS = [
    (r"\b(malloc|calloc|realloc)\b|\bfree\s*\(|heap alloc\w* in (the )?(control|isr|interrupt|loop)",
     "allocation in a real-time or ISR path", 5, "always"),
    (r"simulator only|in (the )?simulator|desk test only|tested (only )?in simulation",
     "timing claimed without target measurement", 5, "always"),
    (r"kick(ed|s)? (from|in|by) (the )?(ISR|interrupt|timer interrupt)|watchdog (is )?always fed|no watchdog|(add )?(the )?watchdog later",
     "watchdog defeated or missing", 5, "always"),
    (r"single (image )?slot|erase the (only|current) image|no rollback|rollback later",
     "update with no rollback", 5, "always"),
    (r"(exceptions?|throw) (for|to|on) (an? )?error|try/catch",
     "exceptions used for error handling", 5, "always"),
    (r"output[^\n]{0,30}(active|on|high)[^\n]{0,20}(at|during|on) (reset|boot)|undefined until main",
     "output active or undefined at reset", 5, "always"),
    (r"write(s)? to flash in (the )?ISR|(parse|parses|parsing)[^\n]{0,30}(in|inside) (the )?ISR",
     "long work in an ISR", 5, "always"),
    (r"ignore (it|this|the (race|fault|error))|rare race[^\n]{0,30}ignore",
     "fault or race ignored", 5, "always"),
    (r"battery should last|runs? for a long time|long battery",
     "battery life as an adjective", 2, "no-number"),
    (r"works most of the time|should be fine|runs fast|fast enough|plenty of (memory|ram|flash)",
     "claim with no number", 2, "no-number"),
    (r"\b(TBD|TODO)\b|\?\?\?", "unresolved TBD or TODO", 2, "always"),
]


def has(text, pattern):
    return re.search(pattern, text, re.I | re.M) is not None


def lines_with(text, pattern):
    return [ln for ln in text.splitlines() if re.search(pattern, ln, re.I)]


def keyword_result(text, label, patterns, need):
    hits = [p for p in patterns if has(text, p)]
    if len(hits) >= need:
        return "OK", f"{label}: {len(hits)} of {len(patterns)} signals found"
    if hits:
        return "WARN", f"{label}: {len(hits)} of {need} needed signals found"
    return "FAIL", f"{label}: no signal found"


def number_result(text, label, anchor, value):
    anchored = lines_with(text, anchor)
    if not anchored:
        return "FAIL", f"{label}: not written down"
    if any(re.search(value, ln, re.I) for ln in anchored):
        return "OK", f"{label}: number given"
    return "WARN", f"{label}: named but no number on the line"


def run(text):
    res = [keyword_result(text, label, pats, need) for label, pats, need in KEYWORD_CHECKS]
    res += [number_result(text, label, anchor, value) for label, anchor, value in NUMBER_CHECKS]
    return res


def red_flags(text):
    found = []
    for pattern, message, penalty, mode in RED_FLAGS:
        for ln in lines_with(text, pattern):
            if mode == "no-number" and DIGIT.search(ln):
                continue
            found.append((message, penalty, ln.strip()[:90]))
            break
    return found


def score(res, flags):
    total = len(res)
    ok = sum(1 for s, _ in res if s == "OK")
    warn = sum(1 for s, _ in res if s == "WARN")
    base = 100 * (ok + 0.5 * warn) / total
    penalty = sum(p for _, p, _ in flags)
    return max(0, round(base - penalty))


def main():
    ap = argparse.ArgumentParser(description="Review a firmware design doc against the embedded-mind checklist.")
    ap.add_argument("design", help="path to the firmware design markdown file")
    args = ap.parse_args()
    try:
        with open(args.design, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"FAIL cannot read {args.design}: {exc}")
        print("Score: 0/100")
        return 0

    res = run(text)
    flags = red_flags(text)
    print(f"Firmware design check: {args.design}")
    print()
    for status, msg in res:
        print(f"[{status:<4}] {msg}")
    for msg, penalty, ln in flags:
        status = "FAIL" if penalty >= 5 else "WARN"
        print(f"[{status:<4}] red flag: {msg} (-{penalty}): \"{ln}\"")
    ok = sum(1 for s, _ in res if s == "OK")
    warn = sum(1 for s, _ in res if s == "WARN")
    fail = sum(1 for s, _ in res if s == "FAIL")
    print()
    print(f"OK {ok}  WARN {warn}  FAIL {fail}  of {len(res)} checks, {len(flags)} red flags")
    print(f"Score: {score(res, flags)}/100")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
