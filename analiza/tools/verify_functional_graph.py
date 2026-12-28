#!/usr/bin/env python3
"""Independent verifier for the functional graph and measured scheduler snapshot.

The verifier checks static vtable claims against the firmware, then independently
reconstructs the scheduler vector from the committed gzip RAM snapshot and checks
both v2 CSV exports against RAM and the firmware image.
"""
from __future__ import annotations

import bisect
import collections
import csv
import gzip
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
G = ROOT / "docs" / "graf_funkcjonalny"
ARCH = ROOT / "analiza" / "analiza_archiwum" / "FW2213TK-2026-11-22"
BIN = ROOT / "analiza" / "FW2213TK_kopia.bin"
SNAP = ARCH / "data" / "ui_model" / "graf" / "ram_after_boot.bin.gz"
BASE = 0x08010000
RAM_BASE = 0x20000000
RAM_SIZE = 0x40000
SCHEDULER_STATE = 0x200246E8
SCHEDULER_VECTOR = SCHEDULER_STATE + 8
CODE_END = BASE + 0xA6000
errors, warnings = [], []


def err(message: str) -> None:
    errors.append(message)


def warn(message: str) -> None:
    warnings.append(message)


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def verify_runtime_scheduler(data: bytes, start_set: set[int]) -> dict[str, int]:
    if not SNAP.is_file():
        err(f"missing runtime RAM snapshot: {SNAP}")
        return {"instances": 0, "classes": 0, "slot0_targets": 0}

    try:
        ram = gzip.decompress(SNAP.read_bytes())
    except (OSError, EOFError) as exc:
        err(f"cannot decompress RAM snapshot: {exc}")
        return {"instances": 0, "classes": 0, "slot0_targets": 0}
    if len(ram) != RAM_SIZE:
        err(f"RAM snapshot size {len(ram):#x}, expected {RAM_SIZE:#x}")
        return {"instances": 0, "classes": 0, "slot0_targets": 0}

    def r32(address: int) -> int:
        offset = address - RAM_BASE
        if not (0 <= offset <= len(ram) - 4):
            raise ValueError(f"RAM read out of range: {address:#010x}")
        return struct.unpack_from("<I", ram, offset)[0]

    def r8(address: int) -> int:
        offset = address - RAM_BASE
        if not (0 <= offset < len(ram)):
            raise ValueError(f"RAM byte read out of range: {address:#010x}")
        return ram[offset]

    def f32(address: int) -> int:
        offset = address - BASE
        if not (0 <= offset <= len(data) - 4):
            raise ValueError(f"firmware read out of range: {address:#010x}")
        return struct.unpack_from("<I", data, offset)[0]

    try:
        begin = r32(SCHEDULER_VECTOR + 4)
        end = r32(SCHEDULER_VECTOR + 8)
    except ValueError as exc:
        err(str(exc))
        return {"instances": 0, "classes": 0, "slot0_targets": 0}

    if begin % 4 or end % 4 or not (RAM_BASE <= begin < end <= RAM_BASE + RAM_SIZE):
        err(f"invalid scheduler vector bounds: {begin:#010x}..{end:#010x}")
        return {"instances": 0, "classes": 0, "slot0_targets": 0}
    if (end - begin) % 4:
        err(f"scheduler vector span is not pointer-aligned: {end - begin}")
        return {"instances": 0, "classes": 0, "slot0_targets": 0}

    try:
        instance_rows = read_rows(G / "scheduler_instances_v2.csv")
        class_rows = read_rows(G / "scheduler_classes_v2.csv")
        candidate_rows = read_rows(G / "scheduler_vtable_candidates.csv")
    except (OSError, csv.Error) as exc:
        err(f"cannot read measured scheduler CSVs: {exc}")
        return {"instances": 0, "classes": 0, "slot0_targets": 0}

    observed_count = (end - begin) // 4
    if len(instance_rows) != observed_count:
        err(f"scheduler_instances_v2.csv has {len(instance_rows)} rows; RAM vector has {observed_count}")

    by_this: dict[int, dict[str, str]] = {}
    groups: dict[int, list[dict[str, str]]] = collections.defaultdict(list)
    for index in range(observed_count):
        try:
            obj = r32(begin + index * 4)
            if obj % 4 or not (RAM_BASE <= obj <= RAM_BASE + RAM_SIZE - 6):
                err(f"invalid object pointer at scheduler index {index}: {obj:#010x}")
                continue
            if obj in by_this:
                err(f"duplicate object pointer in scheduler vector: {obj:#010x}")
                continue
            vptr = r32(obj)
            if vptr % 4 or not (BASE <= vptr <= BASE + len(data) - 4):
                err(f"invalid vptr for object {obj:#010x}: {vptr:#010x}")
                continue
            tick_raw = f32(vptr)
            if not (tick_raw & 1):
                err(f"vtable slot0 is not a Thumb pointer: object={obj:#010x}, vptr={vptr:#010x}, slot0={tick_raw:#010x}")
                continue
            tick = tick_raw & ~1
            if not (BASE <= tick < BASE + len(data)):
                err(f"slot0 target outside firmware: {tick:#010x}")
                continue
            row = {
                "idx": str(index),
                "this_runtime": f"0x{obj:08X}",
                "vptr_runtime": f"0x{vptr:08X}",
                "tick_runtime": f"0x{tick:08X}",
                "tick_project": f"0x{tick - 0x10000:08X}",
                "reload": str(r8(obj + 4)),
                "countdown_snapshot": str(r8(obj + 5)),
            }
            by_this[obj] = row
            groups[vptr].append(row)
            if index < len(instance_rows):
                stored = instance_rows[index]
                for field in ("idx", "this_runtime", "vptr_runtime", "tick_runtime", "tick_project", "reload", "countdown_snapshot"):
                    if stored.get(field, "").upper() != row[field].upper():
                        err(f"scheduler_instances_v2.csv row {index + 2}, {field}: {stored.get(field)!r} != RAM {row[field]!r}")
        except (ValueError, struct.error) as exc:
            err(f"scheduler index {index}: {exc}")

    if len(by_this) != observed_count:
        err(f"only {len(by_this)} unique valid object pointers reconstructed from {observed_count} slots")

    # Per-instance class counts and evidence labels.
    for obj, row in by_this.items():
        stored = instance_rows[int(row["idx"])] if int(row["idx"]) < len(instance_rows) else {}
        expected_class_count = len(groups[int(row["vptr_runtime"], 16)])
        try:
            if int(stored.get("class_instances", "-1")) != expected_class_count:
                err(f"this={obj:#010x}: class_instances does not match vptr group size {expected_class_count}")
        except ValueError:
            err(f"this={obj:#010x}: invalid class_instances value")
        if stored.get("evidence") != "MEASURED_EMULATOR_RAM_SNAPSHOT":
            err(f"this={obj:#010x}: evidence label is not MEASURED_EMULATOR_RAM_SNAPSHOT")

    # Class CSV must be an exact aggregation of the reconstructed instance list.
    class_by_vptr = {int(row["vptr_runtime"], 16): row for row in class_rows}
    if len(class_by_vptr) != len(class_rows):
        err("duplicate vptr rows in scheduler_classes_v2.csv")
    if set(class_by_vptr) != set(groups):
        err("scheduler_classes_v2.csv vptr set differs from RAM snapshot")
    for vptr, group in groups.items():
        row = class_by_vptr.get(vptr)
        if not row:
            continue
        tick = int(group[0]["tick_runtime"], 16)
        first_this = int(group[0]["this_runtime"], 16)
        if int(row.get("tick_runtime", "0"), 16) != tick:
            err(f"vptr {vptr:#010x}: class CSV tick differs from RAM")
        if int(row.get("tick_project", "0"), 16) != tick - 0x10000:
            err(f"vptr {vptr:#010x}: project/runtime address mapping is wrong")
        if int(row.get("instances", "-1")) != len(group):
            err(f"vptr {vptr:#010x}: class CSV count differs from RAM")
        if int(row.get("first_this", "0"), 16) != first_this:
            err(f"vptr {vptr:#010x}: first_this differs from RAM list order")
        if row.get("evidence") != "MEASURED_EMULATOR_RAM_SNAPSHOT":
            err(f"vptr {vptr:#010x}: evidence label is not MEASURED_EMULATOR_RAM_SNAPSHOT")

    # Cross-check known role anchors and exact parent -> embedded-child offsets.
    role_anchors = {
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
    for address, role in role_anchors.items():
        row = instance_rows[next((i for i, x in enumerate(instance_rows) if int(x["this_runtime"], 16) == address), -1)] if any(int(x["this_runtime"], 16) == address for x in instance_rows) else None
        if row is None or row.get("known_role") != role:
            err(f"known role anchor {address:#010x}={role} missing or mislabeled in scheduler_instances_v2.csv")

    def require_class(address: int, vptr: int, label: str) -> None:
        row = by_this.get(address)
        if row is None:
            err(f"{label}: embedded instance {address:#010x} absent from scheduler vector")
        elif int(row["vptr_runtime"], 16) != vptr:
            err(f"{label}: {address:#010x} has vptr {row['vptr_runtime']}, expected {vptr:#010x}")

    co_parents = sorted(address for address, row in by_this.items() if int(row["vptr_runtime"], 16) == 0x080A4460)
    if len(co_parents) != 4:
        err(f"CO class expected 4 runtime instances, found {len(co_parents)}")
    for parent in co_parents:
        require_class(parent + 0x30, 0x080A4508, "CO embedded pump")
        require_class(parent + 0x48, 0x080A44CC, "CO embedded mixer")
    require_class(0x20020ED4 + 0xD0, 0x080A4508, "boiler embedded pump")
    require_class(0x20020ED4 + 0xE8, 0x080A44CC, "boiler embedded mixer")
    require_class(0x20020ED4 + 0x118, 0x080A44FC, "boiler embedded power PID")
    require_class(0x20022148 + 0x24, 0x080A4508, "CWU pump 1")
    require_class(0x20022148 + 0x3C, 0x080A4508, "CWU pump 2")
    require_class(0x200221E0 + 0x24, 0x080A4508, "solar pump")

    pump_count = len(groups.get(0x080A4508, []))
    mixer_count = len(groups.get(0x080A44CC, []))
    if pump_count != 8:
        err(f"expected 8 embedded generic pump instances, found {pump_count}")
    if mixer_count != 5:
        err(f"expected 5 embedded generic mixer instances, found {mixer_count}")

    candidate_vptrs = set()
    for row in candidate_rows:
        try:
            candidate_vptrs.add(int(row["vtable_runtime"], 16))
        except (KeyError, ValueError):
            err("scheduler_vtable_candidates.csv contains an invalid vtable_runtime")
    measured_vptrs = set(groups)
    not_in_static = sorted(measured_vptrs - candidate_vptrs)
    not_observed = sorted(candidate_vptrs - measured_vptrs)
    if not_in_static:
        warn("runtime vptrs absent from static candidate scan (new constructor/registration paths to trace): " +
             ", ".join(f"0x{x:08X}" for x in not_in_static))
    if not_observed:
        warn("static candidate vptrs not instantiated in this snapshot (may be conditional): " +
             ", ".join(f"0x{x:08X}" for x in not_observed))

    unlisted_ticks = sorted({int(row["tick_runtime"], 16) for group in groups.values() for row in group} - start_set)
    if unlisted_ticks:
        warn("slot0 targets absent as function starts in functions.json; disassemble these entries instead of inventing names: " +
             ", ".join(f"0x{x:08X}" for x in unlisted_ticks))

    return {
        "instances": len(by_this),
        "classes": len(groups),
        "slot0_targets": len({int(row["tick_runtime"], 16) for group in groups.values() for row in group}),
    }


def main() -> None:
    data = BIN.read_bytes()
    funcs = json.loads((ARCH / "binarka_pelna" / "functions.json").read_text(encoding="utf-8"))["functions"]
    starts = sorted(int(item["addr"], 16) for item in funcs)
    start_set = set(starts)
    table = {}
    for row in csv.DictReader((ARCH / "data" / "runtime_param_table_655.csv").open(encoding="utf-8")):
        table[row["key"].upper()] = row["storage"].upper()

    def u32(address: int) -> int:
        offset = address - BASE
        if not (0 <= offset <= len(data) - 4):
            raise ValueError(f"firmware read out of range: {address:#010x}")
        return struct.unpack_from("<I", data, offset)[0]

    # 1. Static scheduler candidate inventory.
    rows = read_rows(G / "scheduler_objects_v1.csv")
    for row in rows:
        oid = row["object_id"]
        ctor, vptr, slot0 = (int(row[key], 16) for key in ("constructor", "vptr", "slot0"))
        for name, address in (("constructor", ctor), ("slot0", slot0)):
            if address + 0x10000 not in start_set:
                err(f"{oid}: {name} {address:#010x} (PROJECT) +0x10000 is not a function start")
        if not (BASE <= vptr < BASE + len(data) - 3):
            err(f"{oid}: vptr {vptr:#010x} outside firmware image")
            continue
        raw = u32(vptr)
        if raw != slot0 + 0x10000 + 1:
            err(f"{oid}: binary slot0 at {vptr:#010x} = {raw:#010x}; CSV expects {slot0 + 0x10001:#010x}")

    # 2. Verify measured RAM inventory against the raw snapshot and vtables.
    runtime = verify_runtime_scheduler(data, start_set)

    # 3/4. Graph addresses and PID storage crosswalk.
    graph = json.loads((G / "functional_graph_v2.json").read_text(encoding="utf-8"))
    for node in graph["nodes"]:
        for key, value in node.items():
            if not isinstance(value, str) or not re.fullmatch(r"0x08[0-9A-Fa-f]{6}", value):
                continue
            address = int(value, 16) & ~1
            if key.endswith("_project") and address + 0x10000 not in start_set and key not in ("constructor_cluster_project",):
                if address in start_set:
                    err(f"node {node['id']}.{key}={value}: runtime address mislabeled as project")
            if key.endswith("_runtime") and address not in start_set and address + 0x10000 in start_set:
                err(f"node {node['id']}.{key}={value}: project address mislabeled as runtime")

    pid_pattern = re.compile(r"0x[0-9A-Fa-f]{4}")
    for edge in graph["edges"]:
        pids = pid_pattern.findall(edge.get("pid") or "")
        for pid in pids:
            if "0X" + pid[2:].upper() not in table:
                err(f"edge {edge['from']}->{edge['to']}: PID {pid} absent from 655 table")
        if len(pids) == 1 and edge.get("ram") and "," not in edge["ram"]:
            storage = table.get("0X" + pids[0][2:].upper())
            if storage and storage != edge["ram"].upper():
                err(f"edge {edge['from']}->{edge['to']}: RAM {edge['ram']} != storage {storage} for PID {pids[0]}")

    # 5. Instruction-boundary verification (Capstone is installed by graph-audit CI).
    try:
        from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
        md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
        md.skipdata = True
        cache = {}

        def is_instruction(address: int) -> bool:
            address &= ~1
            if not (BASE <= address < min(CODE_END, BASE + len(data))):
                return False
            index = bisect.bisect_right(starts, address) - 1
            if index < 0:
                return False
            function_start = starts[index]
            if function_start not in cache:
                end = min(starts[index + 1] if index + 1 < len(starts) else function_start + 0x800,
                          function_start + 0x1200, BASE + len(data))
                cache[function_start] = {ins.address for ins in md.disasm(
                    data[function_start - BASE:end - BASE], function_start
                )}
            return address in cache[function_start]

        # Kazdy rekord z `firmware_address` musi jawnie podac `address_base` (runtime|project|mixed|unresolved);
        # deklarowana baza musi dawac granice instrukcji (D1 z 16_AUDYT). 'project' = runtime - 0x10000.
        unresolved = checked = 0
        for kind in ("nodes", "edges"):
            for rec in graph[kind]:
                text = rec.get("firmware_address") or ""
                matches = re.findall(r"0x08[0-9A-Fa-f]{6}", text)
                if not matches:
                    continue
                name = rec.get("id") or f"{rec.get('from')}->{rec.get('to')}"
                base = rec.get("address_base")
                if base not in ("runtime", "project", "mixed", "unresolved"):
                    err(f"{kind[:-1]} {name}: firmware_address requires address_base in runtime|project|mixed|unresolved (got {base!r})")
                    continue
                if base == "unresolved":
                    unresolved += 1
                    continue
                for match in matches:
                    address = int(match, 16)
                    ok = ({"runtime": is_instruction(address), "project": is_instruction(address + 0x10000)}.get(base)
                          if base != "mixed" else (is_instruction(address) or is_instruction(address + 0x10000)))
                    checked += 1
                    if not ok:
                        err(f"{kind[:-1]} {name}: {match} is not an instruction boundary in declared base {base}")
        if unresolved:
            warn(f"{unresolved} graph records have address_base=unresolved (OPEN, see 16_AUDYT D1)")

        # A slot0 target may be a valid Thumb entry even if Ghidra did not create a function record.
        snapshot_rows = read_rows(G / "scheduler_classes_v2.csv")
        for row in snapshot_rows:
            address = int(row["tick_runtime"], 16)
            code = data[address - BASE:min(address - BASE + 8, len(data))]
            if not list(md.disasm(code, address, count=1)):
                err(f"runtime scheduler slot0 {address:#010x} cannot be decoded as Thumb code")
    except ImportError:
        warn("Capstone is unavailable; instruction-boundary checks were skipped")

    for warning in warnings:
        print("WARNING:", warning)
    if errors:
        for error in errors:
            print("ERROR:", error, file=sys.stderr)
        sys.exit(1)

    print(
        f"OK: static candidates={len(rows)}; runtime scheduler={runtime['instances']} instances/"
        f"{runtime['classes']} classes/{runtime['slot0_targets']} slot0 targets; "
        "graph nodes/edges and PID storage crosswalk verified"
    )


if __name__ == "__main__":
    main()
