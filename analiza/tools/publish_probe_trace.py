#!/usr/bin/env python3
"""Trace local parameter publication and TX adapter call-sites.

Runs the canonical firmware in the existing Unicorn startup harness. It
preserves the publish_probe behavior (queue-send is stubbed as successful),
but additionally records entry into FUN_0801117C, TX adapter FUN_0806E59C,
and xQueueGenericSend FUN_08057224.

All addresses below are RUNTIME addresses (PROJECT + 0x10000).
This is an emulator-only probe; it does not connect to or write a real boiler.
"""
from __future__ import annotations

import json
import os
import struct
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emu_startup as E
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (
    UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP,
    UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
)

MANAGER = 0x20008D84
SENTINEL = 0x08010002
CALLBACK = 0x08020FCE       # PROJECT 0x08010FCE
PUBLISHER = 0x0802117C      # PROJECT 0x0801117C
TX_ADAPTER = 0x0807E59C     # PROJECT 0x0806E59C
QUEUE_SEND = 0x08067224     # PROJECT 0x08057224
LANGUAGE_STORAGE = 0x20021FAA

REGS = {
    "r0": UC_ARM_REG_R0, "r1": UC_ARM_REG_R1,
    "r2": UC_ARM_REG_R2, "r3": UC_ARM_REG_R3,
    "sp": UC_ARM_REG_SP, "lr": UC_ARM_REG_LR,
}

def safe_read(mu, address: int, size: int) -> bytes | None:
    try:
        return bytes(mu.mem_read(address, size))
    except Exception:
        return None

def decode_frame(raw: bytes | None) -> dict:
    if raw is None or len(raw) < 20:
        return {"available": False}
    return {
        "available": True,
        "raw_hex": raw.hex(),
        "std_id": "0x%03X" % (struct.unpack_from("<I", raw, 0)[0] & 0x7FF),
        "ext_id_word": "0x%08X" % struct.unpack_from("<I", raw, 4)[0],
        "dlc": raw[10],
        "data_hex": raw[11:19].hex(),
        "metadata": raw[19],
    }

def main() -> int:
    if len(sys.argv) < 2:
        print("usage: publish_probe_trace.py FW2213TK_kopia.bin [out.json]", file=sys.stderr)
        return 2

    firmware = Path(sys.argv[1])
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("publish_probe_trace.json")
    mu, raw = E.boot(str(firmware))
    events: list[dict] = []
    phase = {"name": "baseline"}

    def snapshot(uc, address: int, kind: str) -> dict:
        regs = {name: uc.reg_read(reg) for name, reg in REGS.items()}
        record = safe_read(uc, regs["r1"], 20)
        lr = regs["lr"]
        return {
            "phase": phase["name"],
            "event": kind,
            "hook_pc": "0x%08X" % address,
            "registers": {k: "0x%08X" % v for k, v in regs.items()},
            "lr_minus_4_candidate": "0x%08X" % ((lr - 4) & 0xFFFFFFFF),
            "frame_from_r1": decode_frame(record),
        }

    def on_publisher(uc, address, size, user_data):
        events.append(snapshot(uc, address, "publisher_entry"))

    def on_adapter(uc, address, size, user_data):
        events.append(snapshot(uc, address, "tx_adapter_entry"))

    def on_queue(uc, address, size, user_data):
        events.append(snapshot(uc, address, "queue_send_entry"))
        # Same controlled queue stub as publish_probe.py: successful enqueue.
        uc.reg_write(UC_ARM_REG_R0, 1)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    def stop(uc, address, size, user_data):
        uc.emu_stop()

    mu.hook_add(UC_HOOK_CODE, on_publisher, begin=PUBLISHER, end=PUBLISHER)
    mu.hook_add(UC_HOOK_CODE, on_adapter, begin=TX_ADAPTER, end=TX_ADAPTER)
    mu.hook_add(UC_HOOK_CODE, on_queue, begin=QUEUE_SEND, end=QUEUE_SEND)
    mu.hook_add(UC_HOOK_CODE, stop, begin=SENTINEL & ~1, end=SENTINEL & ~1)

    def tick(count: int = 1):
        for _ in range(count):
            mu.reg_write(UC_ARM_REG_R0, MANAGER)
            mu.reg_write(UC_ARM_REG_LR, SENTINEL | 1)
            mu.reg_write(UC_ARM_REG_SP, 0x20011000)
            mu.emu_start(CALLBACK | 1, 0, count=3_000_000)

    tick(200)
    baseline_events = len(events)
    phase["name"] = "local_language_change"
    mu.mem_write(LANGUAGE_STORAGE, b"\x07")
    tick(200)
    changed_events = events[baseline_events:]
    phase["name"] = "post_change_noop"
    after_change_events = len(events)
    tick(200)
    noop_events = events[after_change_events:]

    report = {
        "firmware": str(firmware),
        "firmware_size": len(raw),
        "address_space": "RUNTIME = PROJECT + 0x10000",
        "hooks": {
            "publisher": "0x%08X" % PUBLISHER,
            "tx_adapter": "0x%08X" % TX_ADAPTER,
            "queue_send": "0x%08X" % QUEUE_SEND,
        },
        "baseline_event_count": baseline_events,
        "change_event_count": len(changed_events),
        "noop_event_count": len(noop_events),
        "change_events": changed_events,
        "all_events": events,
        "interpretation_note": (
            "lr_minus_4_candidate is a BL-site candidate only; it is not valid "
            "for tail branches or every Thumb call form. Compare hook events and "
            "inspect raw caller instructions before assigning an edge."
        ),
    }
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "output": str(out_path),
        "baseline_events": baseline_events,
        "change_events": len(changed_events),
        "noop_events": len(noop_events),
        "publisher_entries_after_change": sum(e["event"] == "publisher_entry" for e in changed_events),
        "adapter_entries_after_change": sum(e["event"] == "tx_adapter_entry" for e in changed_events),
        "queue_entries_after_change": sum(e["event"] == "queue_send_entry" for e in changed_events),
    }, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
