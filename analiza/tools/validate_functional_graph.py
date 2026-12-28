#!/usr/bin/env python3
"""Validate the evidence graph and its checked-in exports (stdlib only).

Run from any working directory:
    python3 analiza/tools/validate_functional_graph.py
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GRAPH = ROOT / "docs" / "graf_funkcjonalny"
CONFIDENCE = {"STRONG", "MEASURED", "INFERENCE", "OPEN"}
VALIDATION = {"STATIC", "EMULATED", "REAL_DEVICE"}
EDGE_FIELDS = [
    "from", "to", "relation", "confidence", "validation",
    "firmware_address", "ram", "pid", "can", "condition", "evidence", "notes",
]


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def read_csv(path: Path, expected_columns: int) -> tuple[list[str], list[dict[str, str]]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fields = reader.fieldnames or []
            rows = list(reader)
    except (OSError, csv.Error) as exc:
        fail(f"{path.relative_to(ROOT)}: {exc}")
    if len(fields) != expected_columns:
        fail(f"{path.relative_to(ROOT)}: expected {expected_columns} columns, got {len(fields)}")
    for number, row in enumerate(rows, start=2):
        if None in row or any(value is None for value in row.values()):
            fail(f"{path.relative_to(ROOT)}:{number}: malformed CSV row / field count")
    return fields, rows


def main() -> None:
    graph_path = GRAPH / "functional_graph_v2.json"
    try:
        graph = json.loads(graph_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read graph JSON: {exc}")

    nodes = graph.get("nodes")
    edges = graph.get("edges")
    if not isinstance(nodes, list) or not isinstance(edges, list):
        fail("graph must contain nodes[] and edges[]")

    node_ids = [node.get("id") for node in nodes]
    if len(node_ids) != len(set(node_ids)):
        fail("duplicate node IDs")
    node_set = set(node_ids)
    if any(not isinstance(node.get("label"), str) or not node["label"] for node in nodes):
        fail("every node must have a non-empty label")

    edge_keys = set()
    for index, edge in enumerate(edges):
        for key in ("from", "to", "relation", "confidence", "validation", "evidence"):
            if not edge.get(key):
                fail(f"edge {index} is missing required field {key}")
        if edge["from"] not in node_set or edge["to"] not in node_set:
            fail(f"dangling edge {index}: {edge['from']} -> {edge['to']}")
        if edge["confidence"] not in CONFIDENCE:
            fail(f"edge {index} has invalid confidence {edge['confidence']}")
        if edge["validation"] not in VALIDATION:
            fail(f"edge {index} has invalid validation {edge['validation']}")
        key = (edge["from"], edge["to"], edge["relation"])
        if key in edge_keys:
            fail(f"duplicate edge {key}")
        edge_keys.add(key)

    edge_fields, edge_rows = read_csv(GRAPH / "edges_v2.csv", len(EDGE_FIELDS))
    if edge_fields != EDGE_FIELDS:
        fail(f"edges_v2.csv header mismatch: {edge_fields}")
    if len(edge_rows) != len(edges):
        fail(f"edges_v2.csv has {len(edge_rows)} rows; JSON has {len(edges)} edges")
    for index, (edge, row) in enumerate(zip(edges, edge_rows)):
        for field in EDGE_FIELDS:
            expected = "" if edge.get(field) is None else str(edge.get(field, ""))
            if row.get(field, "") != expected:
                fail(f"edges_v2.csv row {index + 2}, field {field}: {row.get(field)!r} != {expected!r}")

    scheduler_fields, scheduler_rows = read_csv(GRAPH / "scheduler_objects_v1.csv", 13)
    if scheduler_fields != [
        "object_id", "ram", "constructor", "vptr", "slot0", "base_ctor",
        "base_ctor_arg", "period_reload", "initial_countdown",
        "registration_confidence", "validation", "notes", "evidence",
    ]:
        fail("scheduler_objects_v1.csv header mismatch")
    if len(scheduler_rows) != 13:
        fail(f"scheduler_objects_v1.csv expected 13 records, got {len(scheduler_rows)}")
    if len({row["object_id"] for row in scheduler_rows}) != len(scheduler_rows):
        fail("duplicate scheduler object_id")

    # Measured runtime inventory: exact object pointers and vtable-class aggregation.
    instance_fields, instance_rows = read_csv(GRAPH / "scheduler_instances_v2.csv", 10)
    expected_instance_fields = [
        "idx", "this_runtime", "vptr_runtime", "tick_runtime", "tick_project",
        "reload", "countdown_snapshot", "class_instances", "known_role", "evidence",
    ]
    if instance_fields != expected_instance_fields:
        fail(f"scheduler_instances_v2.csv header mismatch: {instance_fields}")
    class_fields, class_rows = read_csv(GRAPH / "scheduler_classes_v2.csv", 7)
    expected_class_fields = [
        "vptr_runtime", "tick_runtime", "tick_project", "instances",
        "first_this", "role_hint", "evidence",
    ]
    if class_fields != expected_class_fields:
        fail(f"scheduler_classes_v2.csv header mismatch: {class_fields}")
    this_values = [row["this_runtime"].upper() for row in instance_rows]
    if len(this_values) != len(set(this_values)):
        fail("duplicate this_runtime in scheduler_instances_v2.csv")
    if any(row["evidence"] != "MEASURED_EMULATOR_RAM_SNAPSHOT" for row in instance_rows):
        fail("scheduler_instances_v2.csv contains a non-emulator evidence label")
    if any(row["evidence"] != "MEASURED_EMULATOR_RAM_SNAPSHOT" for row in class_rows):
        fail("scheduler_classes_v2.csv contains a non-emulator evidence label")
    by_vptr = Counter(row["vptr_runtime"].upper() for row in instance_rows)
    class_by_vptr = {row["vptr_runtime"].upper(): row for row in class_rows}
    if len(class_by_vptr) != len(class_rows):
        fail("duplicate vptr in scheduler_classes_v2.csv")
    if set(by_vptr) != set(class_by_vptr):
        fail("scheduler_classes_v2.csv vptr set differs from scheduler_instances_v2.csv")
    for row in instance_rows:
        if int(row["class_instances"]) != by_vptr[row["vptr_runtime"].upper()]:
            fail(f"{row['this_runtime']}: class_instances does not match vptr group")
        if int(row["tick_runtime"], 16) - 0x10000 != int(row["tick_project"], 16):
            fail(f"{row['this_runtime']}: tick_project/runtime bases disagree")
    for vptr, row in class_by_vptr.items():
        if int(row["instances"]) != by_vptr[vptr]:
            fail(f"{vptr}: class instance count does not match instance CSV")
        if int(row["tick_runtime"], 16) - 0x10000 != int(row["tick_project"], 16):
            fail(f"{vptr}: class tick_project/runtime bases disagree")
        if row["first_this"].upper() not in {
            item["this_runtime"].upper() for item in instance_rows
            if item["vptr_runtime"].upper() == vptr
        }:
            fail(f"{vptr}: first_this is not a member of its class")
    if sum(int(row["instances"]) for row in class_rows) != len(instance_rows):
        fail("scheduler class counts do not sum to scheduler instance count")

    semantic_role_groups = {
        "0x080A1CA0": ("provider_state_writer", 61),
        "0x080A1BD8": ("provider_parameter_cache", 48),
        "0x080A1C78": ("periodic_callback_dispatcher", 1),
        "0x0808B810": ("alarm_state_monitor", 7),
        "0x0808B7A0": ("can_module_watchdog", 9),
        "0x080A1C00": ("can_input_value_tracker", 5),
    }
    for vptr, (role, expected_count) in semantic_role_groups.items():
        # instance_rows and class_by_vptr are normalized to uppercase above.
        # Normalize the expected literal too (0x -> 0X), otherwise no role group can match.
        vptr = vptr.upper()
        members = [row for row in instance_rows if row["vptr_runtime"].upper() == vptr]
        if len(members) != expected_count or any(row["known_role"] != role for row in members):
            fail(f"{vptr}: expected {expected_count} instances labelled {role}")
        if class_by_vptr.get(vptr, {}).get("role_hint") != role:
            fail(f"{vptr}: class role_hint does not match {role}")

    semantic_fields, semantic_rows = read_csv(GRAPH / "scheduler_semantic_fields_v2.csv", 42)
    expected_semantic_fields = [
        "idx", "this_runtime", "vptr_runtime", "tick_runtime", "known_role", "field_profile",
        "provider_pointer", "selector_raw", "selector_u8", "state", "previous_state",
        "default_value", "applied_value", "counter", "threshold",
        "conversion_mode", "status", "cache_primary", "cache_secondary", "scaled_value",
        "callback_pointer", "callback_id", "callback_counter", "callback_argument", "buffer_hex",
        "watchdog_counter", "offline_flag",
        "alarm_state_flag", "alarm_counter_a", "alarm_counter_b", "alarm_counter_limit", "alarm_counter_value",
        "source_pointer_a", "source_pointer_b", "field_08_u16", "field_0C_u16", "field_1A_u16",
        "field_12_u8", "field_16_u8", "field_2C_u8", "field_10_u32", "field_14_u32",
    ]
    if semantic_fields != expected_semantic_fields:
        fail("scheduler_semantic_fields_v2.csv header mismatch")
    if len(semantic_rows) != len(instance_rows):
        fail("scheduler_semantic_fields_v2.csv row count differs from runtime inventory")
    semantic_by_this = {row["this_runtime"].upper(): row for row in semantic_rows}
    if set(semantic_by_this) != set(this_values):
        fail("scheduler_semantic_fields_v2.csv this_runtime set differs from runtime inventory")
    for row in semantic_rows:
        source = next(item for item in instance_rows if item["this_runtime"].upper() == row["this_runtime"].upper())
        if row["vptr_runtime"].upper() != source["vptr_runtime"].upper() or row["known_role"] != source["known_role"]:
            fail(f"{row['this_runtime']}: semantic fields class identity differs from runtime inventory")
    profile_counts = Counter(row["field_profile"] for row in semantic_rows if row["field_profile"])
    expected_profiles = {
        "provider_state_writer": 61,
        "provider_parameter_cache": 48,
        "periodic_callback_dispatcher": 1,
        "alarm_state_monitor": 7,
        "can_module_watchdog": 9,
        "can_input_value_tracker": 5,
    }
    if profile_counts != Counter(expected_profiles):
        fail(f"scheduler semantic field profiles mismatch: {dict(profile_counts)}")
    for role in ("provider_state_writer", "provider_parameter_cache"):
        members = [row for row in semantic_rows if row["field_profile"] == role]
        if any(not row["provider_pointer"] or not row["selector_u8"] for row in members):
            fail(f"{role}: provider pointer/selector field is missing")

    for filename, columns, expected_rows in (
        ("scheduler_base_ctor_xrefs.csv", 15, 54),
        ("scheduler_vtable_candidates.csv", 17, 69),
        ("scheduler_slot0_inventory.csv", 9, 51),
    ):
        _, rows = read_csv(GRAPH / filename, columns)
        if len(rows) != expected_rows:
            fail(f"{filename}: expected {expected_rows} records, got {len(rows)}")

    confidence_counts = Counter(edge["confidence"] for edge in edges)
    validation_counts = Counter(edge["validation"] for edge in edges)
    readme = (GRAPH / "README.md").read_text(encoding="utf-8")
    runtime_match = re.search(
        r"Runtime inventory: \*\*(\d+) instancji / (\d+) klasy / (\d+) slot0 targetów\*\*",
        readme,
    )
    runtime_totals = (len(instance_rows), len(class_rows), len({row["tick_runtime"] for row in class_rows}))
    if not runtime_match or tuple(map(int, runtime_match.groups())) != runtime_totals:
        fail(f"README runtime inventory totals do not match CSV: {runtime_totals}")
    node_match = re.search(r"\*\*(\d+) węzłów, (\d+) relac(?:je|ji)\.\*\*", readme)
    if not node_match or tuple(map(int, node_match.groups())) != (len(nodes), len(edges)):
        fail("README graph node/edge totals do not match JSON")
    conf_match = re.search(r"Confidence: \*\*(.*?)\*\*", readme)
    val_match = re.search(r"Validation: \*\*(.*?)\*\*", readme)
    if not conf_match or not val_match:
        fail("README confidence/validation totals are missing")
    for key, count in confidence_counts.items():
        if f"{count} {key}" not in conf_match.group(1):
            fail(f"README confidence count for {key} is stale")
    for key, count in validation_counts.items():
        if f"{count} {key}" not in val_match.group(1):
            fail(f"README validation count for {key} is stale")

    mermaid = GRAPH / "functional_graph_v2.mmd"
    if not mermaid.is_file() or mermaid.stat().st_size == 0:
        fail("functional_graph_v2.mmd is missing or empty")
    if any(node_id == "nvm" for node_id in node_set):
        fail("obsolete ambiguous nvm node remains; use settings_recovery and provider_flash_store separately")

    print(
        "OK: graph=%d nodes/%d edges; confidence=%s; validation=%s; "
        "scheduler-static=%d objects; runtime=%d instances/%d classes/%d slot0 targets"
        % (
            len(nodes), len(edges), dict(confidence_counts), dict(validation_counts),
            len(scheduler_rows), len(instance_rows), len(class_rows),
            len({row["tick_runtime"] for row in class_rows}),
        )
    )


if __name__ == "__main__":
    main()
