#!/usr/bin/env python3
"""Check the 30x30 schematic against the GPIO map and, optionally, a Betaflight config.h."""

from __future__ import annotations

import argparse
import collections
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCH = ROOT / "hardware" / "OpenFC.kicad_sch"
MAC_CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"


def export(cli):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "OpenFC.xml"
        subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadxml",
                        "-o", str(path), str(SCH)], check=True, stdout=sys.stderr)
        return ET.parse(path)


def gpio_map(text):
    section = text.partition("### GPIO map\n")[2].partition("\n##")[0]
    labels = {}
    for pins, function in re.findall(r"^\| *([\d, \-]+|Free) *\| *([^|\n]+)\|", section, re.M):
        if not pins.strip("- "):
            continue
        free = pins.strip() == "Free"
        for part in (function if free else pins).split(","):
            start, _, stop = part.strip().partition("-")
            for number in range(int(start), int(stop or start) + 1):
                if number in labels:
                    raise ValueError(f"duplicate GPIO{number} in AGENTS.md")
                labels[number] = "Free" if free else function.strip()
    if not labels:
        raise ValueError("missing GPIO map in AGENTS.md")
    return labels


def target_pins(text):
    """Read direct PA<n> assignments, without running a C preprocessor."""
    text = re.sub(r"/\*.*?\*/|//[^\n]*", " ", text, flags=re.S)
    if re.search(r"^\s*#\s*(if|include|undef)", text, re.M):
        raise ValueError("expected a flat config.h with literal pin definitions")
    defines = {}
    for name, value in re.findall(r"^[ \t]*#[ \t]*define[ \t]+(\w+)\b(.*)$", text, re.M):
        if name in defines:
            raise ValueError(f"multiple definitions of {name}")
        defines[name] = value.strip()
    if (defines.get("BOARD_NAME"), defines.get("MANUFACTURER_ID"),
            defines.get("FC_TARGET_MCU")) != ("OPENFC_LITE", "ODRO", "RP2350B"):
        raise ValueError("expected the OPENFC_LITE target (ODRO, RP2350B)")
    pins = {}
    for name, value in defines.items():
        if name.endswith("_PIN"):
            if not re.fullmatch(r"PA(?:0|[1-9][0-9]*)", value):
                raise ValueError(f"expected a literal PA pin for {name}, found {value!r}")
            pins[name[:-4]] = int(value[2:])
    return pins


def order(ref):
    return [int(s) if s.isdigit() else s for s in re.split(r"(\d+)", ref)]


def table(title, columns, rows):
    def row(cells):
        return "| " + " | ".join(str(cell).replace("|", r"\|") for cell in cells) + " |"
    return "\n".join([f"## {title}\n", row(columns), row(["---"] * len(columns)),
                      *map(row, rows), ""])


def audit(xml, labels, target=None):
    parts = {p.get("ref"): p for p in xml.findall("./components/comp")
             if p.find('property[@name="dnp"]') is None
             and p.find('property[@name="exclude_from_board"]') is None}
    mcus = [ref for ref, part in parts.items() if re.match(r"RP235[04]B", part.findtext("value", ""))]
    if len(mcus) != 1:
        raise ValueError(f"expected one RP235xB, found {len(mcus)}")
    mcu, = mcus
    nets = collections.defaultdict(set)
    pins = collections.defaultdict(dict)
    pad_count = collections.Counter()
    functions = {}
    for net in xml.findall("./nets/net"):
        name = net.get("name")
        for node in net.findall("node"):
            ref, pin = node.get("ref"), node.get("pin")
            if ref not in parts:
                continue
            pins[ref][pin] = name
            nets[name].add(ref)
            pad_count[name] += 1
            if ref == mcu:
                functions[pin] = node.get("pinfunction", "")

    def between(net, prefix, other):
        return sorted((r for r in nets[net] if re.fullmatch(prefix + r"\d+", r)
                       and set(pins[r].values()) == {net, other} and net != other), key=order)

    def across(net, prefix):
        for ref in nets[net]:
            if re.fullmatch(prefix + r"\d+", ref) and len(pins[ref]) == 2:
                yield from set(pins[ref].values()) - {net}

    def value(ref):
        return parts[ref].findtext("value", "")

    def blue_led(net):
        seen, pending = set(), [net]
        while pending:
            n = pending.pop()
            if n in seen or n.startswith("+") or n == "GND":
                continue
            seen.add(n)
            if any("blue" in value(d).lower() for d in between(n, "D", "GND")):
                return True
            pending.extend(across(n, "R"))
        return False

    # Net names vary by sheet. Current, RSSI and the spare ADC input are
    # unnamed at the MCU. Use the far side of the series resistor to identify
    # them, but check for their filter capacitors at the MCU itself.
    def signal(net):
        aliases = {
            "GYRO_INT": "GYRO_1_EXTI", "CLKIN": "GYRO_1_CLKIN", "CS": "GYRO_1_CS",
            "FLASH_CS": "SDCARD_SPI_CS", "LED_STRIP_L": "LED_STRIP", "10V_ENABLE": "PINIO1",
            "PU1TX": "PIOUART1_TX", "PU1RX": "PIOUART1_RX", "U1RX": "UART1_RX",
            "CURRENT": "ADC_CURR", "RSSI": "ADC_RSSI", "ADC2": "ADC_EXTERNAL1",
        }
        name = net.split("/")[-1].replace(".", "_")
        if name.startswith("Net-("):
            sources = [n.split("/")[-1] for n in across(net, "R") if n.startswith("/PADS/")]
            if len(sources) == 1:
                name = sources[0]
        if re.fullmatch(r"M[1-4]", name):
            return "MOTOR" + name[1]
        return aliases.get(name, name.replace("_MOSI", "_SDO").replace("_MISO", "_SDI"))

    findings, rows, observed = [], [], {}
    gpio = {int(m[1]): pin for pin, f in functions.items() if (m := re.match(r"GPIO(\d+)", f))}
    if set(gpio) != set(range(48)):
        findings.append(f"Expected GPIO0 through GPIO47 on {mcu}, found {len(gpio)}")
    for number in sorted(gpio.keys() | labels.keys()):
        pin, label = gpio.get(number), labels.get(number)
        net = pins[mcu].get(pin, "")
        peers = sorted(nets[net] - {mcu}, key=order)
        used = pad_count[net] > 1
        if used and not peers:
            findings.append(f"GPIO{number} shares {net} with another pin of {mcu}")
        if not pin or not label:
            findings.append(f"GPIO{number} missing from " + ("netlist" if not pin else "AGENTS.md"))
        elif used == (label == "Free"):
            findings.append(f"GPIO{number} is " + ("wired but marked free" if used else "unwired"))
        if not used:
            continue
        role = signal(net)
        if role in observed:
            findings.append(f"{role} on GPIO{observed[role]} and GPIO{number}")
        observed[role] = number
        if role == "ADC_VBAT":
            for rail, expected in (("+BATT", "100k"), ("GND", "10k")):
                if [value(r) for r in between(net, "R", rail)] != [expected]:
                    findings.append(f"VBAT divider expected {expected} from {net} to {rail}")
        if label and label.startswith("ADC"):
            caps = between(net, "C", "GND")
            if not any(value(c) == "100n" for c in caps):
                findings.append(f"GPIO{number} has no 100 nF capacitor to ground at {mcu}.{pin}")
            if role != "ADC_VBAT":
                sources = [n for n in across(net, "R") if n.startswith("/PADS/")]
                if len(sources) != 1 or not any(value(r) == "1k" for r in between(net, "R", sources[0])):
                    findings.append(f"GPIO{number} needs a 1 kΩ path to its ADC input pad")
        if role.endswith(("_CS", "_SDA", "_SCL")) and not between(net, "R", "+3.3V"):
            findings.append(f"GPIO{number} ({role}) has no pull-up to 3.3 V")
        if label and "Status LED" in label and not blue_led(net):
            findings.append(f"GPIO{number} does not reach a blue LED through series resistors")
        rows.append((number, pin, role, net, ", ".join(peers)))

    headers = [r for r in parts if value(r).startswith("SM08B-SRSS-TB")]
    if len(headers) != 1:
        findings.append("Expected one 8-pin SH connector")
    else:
        header, = headers
        signals = ("+BATT", "GND", "ADC_CURR", "PIOUART1_RX", "MOTOR1", "MOTOR2", "MOTOR3", "MOTOR4")
        for number, expected in enumerate(signals, start=1):
            actual = signal(pins[header].get(str(number), ""))
            if actual != expected:
                findings.append(f"{header}.{number} expected {expected}, found {actual or 'open'}")

    run = [pins[mcu][p] for p, f in functions.items() if f.split("_")[0] == "RUN"]
    if len(run) != 1 or (run[0] != "+3.3V" and not between(run[0], "R", "+3.3V")):
        findings.append("RUN is neither tied nor pulled up to 3.3 V")
    if target is not None:
        for name in sorted(observed.keys() | target.keys()):
            if target.get(name) != observed.get(name):
                findings.append(f"{name}_PIN maps to GPIO {target.get(name, '–')} in the target"
                                f" and {observed.get(name, '–')} in the schematic")

    notes = ["# OpenFC Lite 30×30\n",
             f"{mcu} · {value(mcu)} · {len(parts)} board references · {len(rows)} GPIOs in use\n"]
    if target is not None:
        notes.append(f"Compared {len(target)} literal pin definitions in the OPENFC_LITE target.\n")
    if findings:
        notes.append("\n".join(f"- {f}" for f in findings) + "\n")
    notes.append(table("Wired GPIOs", ["GPIO", f"{mcu} pin", "Signal", "Net", "Connected parts"], rows))
    notes.append(table("Rails", ["Net", "Capacitors to ground"],
                       [(n, ", ".join(between(n, "C", "GND")) or "–")
                        for n in sorted(nets) if n.startswith("+")]))
    notes.append(table(f"{mcu} pinout", ["Pin", "Function", "Net"],
                       [(p, functions[p], pins[mcu][p]) for p in sorted(functions, key=order)]))
    rows = []
    for r in sorted(parts, key=order):
        if r == mcu:
            continue
        part = parts[r]
        fields = {a.get("name"): a.text for a in part.findall("./fields/field")}
        connected = ", ".join(f"{p} → {pins[r][p]}" for p in sorted(pins[r], key=order))
        rows.append((r, value(r), fields.get("MPN") or "–", fields.get("LCSC") or "–",
                     part.findtext("footprint", "").split(":")[-1], connected))
    notes.append(table("Circuit", ["Part", "Value", "MPN", "LCSC", "Footprint", "Pin connections"], rows))
    return "\n".join(notes), findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kicad-cli", default=shutil.which("kicad-cli") or MAC_CLI)
    parser.add_argument("--target", type=Path, help="OPENFC_LITE config.h with literal pin assignments")
    args = parser.parse_args()
    try:
        labels = gpio_map((ROOT / "AGENTS.md").read_text(encoding="utf-8"))
        target = target_pins(args.target.read_text(encoding="utf-8")) if args.target else None
        report, findings = audit(export(args.kicad_cli), labels, target)
        print(report, end="")
    except (OSError, ValueError, ET.ParseError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    return int(bool(findings))


if __name__ == "__main__":
    sys.exit(main())
