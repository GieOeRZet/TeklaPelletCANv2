#!/usr/bin/env python3
"""Build the measured scheduler inventory from a deterministic emulator RAM snapshot.

The scheduler state starts at 0x200246E8. FUN_08014764 initializes the vector
at state+8 (0x200246F0); FUN_0801478C/FUN_080147C8 use vector+4/+8 as
begin/end. The RAM snapshot is emulator evidence, not a real-boiler capture.
"""
from __future__ import annotations

import collections
import csv
import gzip
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SNAP = ROOT / "analiza" / "analiza_archiwum" / "FW2213TK-2026-11-22" / "data" / "ui_model" / "graf" / "ram_after_boot.bin.gz"
BIN = ROOT / "analiza" / "FW2213TK_kopia.bin"
OUT = ROOT / "docs" / "graf_funkcjonalny"

RAM_BASE = 0x20000000
RAM_SIZE = 0x40000
FLASH_BASE = 0x08010000
SCHEDULER_STATE = 0x200246E8
SCHEDULER_VECTOR = SCHEDULER_STATE + 8
MAX_INSTANCES = 512

KNOWN = {
    0x20020C4C: "palnik",
    0x20020ED4: "kociol",
    0x20020FEC: "regulator_mocy",
    0x20022148: "CWU",
    0x20022090: "bufor",
    0x200221E0: "solar",
    0x2002435C: "kaskada",
    0x20024630: "temp_zewn",
    0x20022300: "paliwo",
    0x20008D84: "menedzer_parametrow",
    0x20008D1C: "RTC",
    0x2002466C: "poller_CAN",
    0x20021E90: "menedzer_alarmow",
    0x20021FA0: "konfiguracja",
    0x200208EC: "CO1",
}


KNOWN_BY_VPTR = {
    0x080A1CA0: "provider_state_writer",
    0x080A1BD8: "provider_parameter_cache",
    0x080A1C78: "periodic_callback_dispatcher",
    0x0808B810: "alarm_state_monitor",
    0x0808B7A0: "can_module_watchdog",
    0x080A1C00: "can_input_value_tracker",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit("ERROR: " + message)


def main() -> None:
    require(SNAP.is_file(), f"missing RAM snapshot: {SNAP}")
    require(BIN.is_file(), f"missing firmware image: {BIN}")
    ram = gzip.decompress(SNAP.read_bytes())
    fw = BIN.read_bytes()
    require(len(ram) == RAM_SIZE, f"RAM snapshot size {len(ram):#x}, expected {RAM_SIZE:#x}")
    require(len(fw) > 0xA0000, f"firmware image unexpectedly short: {len(fw):#x}")

    def ram_u32(address: int) -> int:
        offset = address - RAM_BASE
        require(0 <= offset <= len(ram) - 4, f"RAM read out of range: {address:#010x}")
        return struct.unpack_from("<I", ram, offset)[0]

    def ram_u8(address: int) -> int:
        offset = address - RAM_BASE
        require(0 <= offset < len(ram), f"RAM byte read out of range: {address:#010x}")
        return ram[offset]

    def flash_u32(address: int) -> int:
        offset = address - FLASH_BASE
        require(0 <= offset <= len(fw) - 4, f"vtable outside firmware image: {address:#010x}")
        return struct.unpack_from("<I", fw, offset)[0]

    begin = ram_u32(SCHEDULER_VECTOR + 4)
    end = ram_u32(SCHEDULER_VECTOR + 8)
    require(begin % 4 == 0 and end % 4 == 0, f"unaligned scheduler vector bounds: {begin:#x}..{end:#x}")
    require(RAM_BASE <= begin < end <= RAM_BASE + RAM_SIZE, f"scheduler vector outside RAM: {begin:#x}..{end:#x}")
    span = end - begin
    require(span % 4 == 0, f"scheduler vector byte span is not pointer-aligned: {span}")
    count = span // 4
    require(0 < count <= MAX_INSTANCES, f"implausible scheduler instance count: {count}")

    objects = []
    seen = set()
    for index in range(count):
        obj = ram_u32(begin + index * 4)
        require(obj % 4 == 0, f"unaligned object pointer at list index {index}: {obj:#010x}")
        require(RAM_BASE <= obj <= RAM_BASE + RAM_SIZE - 6, f"object pointer outside RAM at list index {index}: {obj:#010x}")
        require(obj not in seen, f"duplicate object pointer in scheduler vector: {obj:#010x}")
        seen.add(obj)

        vptr = ram_u32(obj)
        require(vptr % 4 == 0, f"unaligned vptr for object {obj:#010x}: {vptr:#010x}")
        tick_raw = flash_u32(vptr)
        require(tick_raw & 1 == 1, f"vtable slot0 is not a Thumb pointer: object={obj:#010x}, vptr={vptr:#010x}, slot0={tick_raw:#010x}")
        tick = tick_raw & ~1
        require(FLASH_BASE <= tick < FLASH_BASE + len(fw), f"slot0 target outside firmware image: {tick:#010x}")

        objects.append({
            "idx": index,
            "this": obj,
            "vptr": vptr,
            "tick_runtime": tick,
            "tick_project": tick - 0x10000,
            "reload": ram_u8(obj + 4),
            "countdown": ram_u8(obj + 5),
            "role": KNOWN.get(obj, KNOWN_BY_VPTR.get(vptr, "")),
        })

    classes = collections.defaultdict(list)
    for obj in objects:
        classes[obj["vptr"]].append(obj)

    instances_path = OUT / "scheduler_instances_v2.csv"
    classes_path = OUT / "scheduler_classes_v2.csv"
    OUT.mkdir(parents=True, exist_ok=True)

    with instances_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow("idx,this_runtime,vptr_runtime,tick_runtime,tick_project,reload,countdown_snapshot,class_instances,known_role,evidence".split(","))
        for obj in objects:
            writer.writerow([
                obj["idx"], f'0x{obj["this"]:08X}', f'0x{obj["vptr"]:08X}',
                f'0x{obj["tick_runtime"]:08X}', f'0x{obj["tick_project"]:08X}',
                obj["reload"], obj["countdown"], len(classes[obj["vptr"]]),
                obj["role"], "MEASURED_EMULATOR_RAM_SNAPSHOT",
            ])

    with classes_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow("vptr_runtime,tick_runtime,tick_project,instances,first_this,role_hint,evidence".split(","))
        for vptr, group in sorted(classes.items(), key=lambda item: item[1][0]["tick_runtime"]):
            first_role = next((obj["role"] for obj in group if obj["role"]), "")
            first = group[0]
            writer.writerow([
                f'0x{vptr:08X}', f'0x{first["tick_runtime"]:08X}',
                f'0x{first["tick_project"]:08X}', len(group),
                f'0x{first["this"]:08X}', first_role,
                "MEASURED_EMULATOR_RAM_SNAPSHOT",
            ])

    reloads = collections.Counter(obj["reload"] for obj in objects)
    countdowns = collections.Counter(obj["countdown"] for obj in objects)
    print(
        f"OK: {len(objects)} instancji, {len(classes)} klas, "
        f"{len({obj['tick_runtime'] for obj in objects})} slot0 targetow; "
        f"reload={dict(reloads)}, countdown_snapshot={dict(countdowns)}"
    )


if __name__ == "__main__":
    main()
