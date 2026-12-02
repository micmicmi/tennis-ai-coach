"""Enrich Graphify's AST graph with the project's explicit data contract.

Run this after ``graphify extract . --code-only``.  The AST extractor maps
Python symbols and calls; this script adds the repository-level relationships
that live in CSV/JSON/Markdown: sessions, immutable videos, dataset splits,
wall calibrations, event annotations, schemas, and report inputs/outputs.

Every added relationship is derived from a current project file.  The legacy
graph is used only as a schema reference and is never copied into this graph.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = ROOT / "graphify-out" / "graph.json"
MANIFEST_PATH = ROOT / "data" / "manifests" / "video_manifest.csv"
SPLIT_PATH = ROOT / "data" / "splits" / "split_v1.json"


def rel(path: Path) -> str:
    """Return a stable POSIX-style path relative to the project root."""

    return path.relative_to(ROOT).as_posix()


def slug(value: str) -> str:
    """Create a stable, Graphify-friendly identifier."""

    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def line_of(path: Path, needle: str) -> str:
    """Locate evidence for an edge without hard-coding brittle line numbers."""

    try:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if needle in line:
                return f"L{number}"
    except (OSError, UnicodeDecodeError):
        pass
    return "L1"


def main() -> None:
    graph = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    nodes: list[dict[str, Any]] = graph.setdefault("nodes", [])
    links: list[dict[str, Any]] = graph.setdefault("links", [])
    node_ids = {node["id"] for node in nodes}
    edge_keys = {
        (edge.get("source"), edge.get("target"), edge.get("relation"), edge.get("context"))
        for edge in links
    }

    def add_node(node_id: str, label: str, node_type: str, source: str, **extra: Any) -> str:
        file_type = extra.pop("file_type", "data")
        source_location = extra.pop("source_location", "L1")
        node = {
            "id": node_id,
            "label": label,
            "norm_label": label.casefold(),
            "type": node_type,
            "file_type": file_type,
            "source_file": source,
            "source_location": source_location,
            "_origin": "deterministic_project_index",
            **extra,
        }
        if node_id not in node_ids:
            node["community"] = -1
            nodes.append(node)
            node_ids.add(node_id)
        else:
            current = next(item for item in nodes if item["id"] == node_id)
            if current.get("_origin") == "deterministic_project_index":
                current.update(node)
        return node_id

    def add_edge(
        source: str,
        target: str,
        relation: str,
        evidence_file: str,
        evidence_location: str = "L1",
        context: str = "project_data_contract",
    ) -> None:
        key = (source, target, relation, context)
        if source not in node_ids or target not in node_ids or key in edge_keys:
            return
        links.append(
            {
                "source": source,
                "target": target,
                "relation": relation,
                "context": context,
                "confidence": "EXTRACTED",
                "confidence_score": 1.0,
                "weight": 1.0,
                "source_file": evidence_file,
                "source_location": evidence_location,
                "_origin": "deterministic_project_index",
            }
        )
        edge_keys.add(key)

    def ast_file_node(source_file: str) -> str | None:
        basename = Path(source_file).name
        candidates = [
            node
            for node in nodes
            if node.get("source_file") == source_file and node.get("label") == basename
        ]
        if candidates:
            return candidates[0]["id"]
        candidates = [node for node in nodes if node.get("source_file") == source_file]
        return candidates[0]["id"] if candidates else None

    # A small hierarchy keeps the map navigable without turning every file into
    # a direct neighbor of one oversized project node.
    project = add_node(
        "project_tennis_ai_coach",
        "Tennis AI Coach",
        "project",
        "README.md",
        file_type="concept",
    )
    areas = {
        "code": add_node("area_code", "Code & Tests", "area", "docs/CODE_MAP.md", file_type="concept"),
        "data": add_node("area_data", "Dataset Contract", "area", "docs/DATA_PROTOCOL.md", file_type="concept"),
        "docs": add_node("area_docs", "Documentation", "area", "docs/CODE_MAP.md", file_type="concept"),
        "reports": add_node("area_reports", "Process Report", "area", "reports/process/README.md", file_type="concept"),
    }
    for area in areas.values():
        add_edge(project, area, "contains_area", "docs/CODE_MAP.md")

    # Markdown and YAML files are first-class documentation/configuration nodes.
    document_nodes: dict[str, str] = {}
    document_paths = sorted(ROOT.rglob("*.md")) + sorted((ROOT / "configs").glob("*.yaml"))
    for path in document_paths:
        relative = rel(path)
        if relative.startswith(("graphify-out/", ".pytest_cache/", ".ruff_cache/")):
            continue
        kind = "configuration" if path.suffix == ".yaml" else "document"
        node_id = add_node(
            f"document_{slug(relative)}",
            relative,
            kind,
            relative,
            file_type="document",
        )
        document_nodes[relative] = node_id
        parent = areas["reports"] if relative.startswith("reports/") else areas["docs"]
        add_edge(parent, node_id, "contains_document", relative)

    # Collection nodes describe the durable data layout.
    collections = {
        "manifest": add_node("data_video_manifest", "Video Manifest", "dataset_manifest", rel(MANIFEST_PATH)),
        "split": add_node("data_split_v1", "Session Split v1", "dataset_split", rel(SPLIT_PATH)),
        "videos": add_node("collection_raw_videos", "Immutable Raw Videos", "data_collection", "data/README.md"),
        "annotations": add_node("collection_event_annotations", "Event Ground Truth", "data_collection", "data/annotations/README.md"),
        "calibrations": add_node("collection_wall_calibrations", "2D Wall Calibrations", "data_collection", "data/calibration/README.md"),
    }
    for collection in collections.values():
        add_edge(areas["data"], collection, "contains_dataset", "docs/DATA_PROTOCOL.md")

    annotation_schema_path = ROOT / "data" / "annotations" / "schema_v2.json"
    calibration_schema_path = ROOT / "data" / "calibration" / "schema_v1.json"
    annotation_schema = add_node(
        "schema_event_annotations_v2",
        "Event Annotation Schema v2",
        "schema",
        rel(annotation_schema_path),
    )
    calibration_schema = add_node(
        "schema_wall_calibration_v1",
        "Wall Calibration Schema v1",
        "schema",
        rel(calibration_schema_path),
    )
    add_edge(collections["annotations"], annotation_schema, "governed_by", rel(annotation_schema_path))
    add_edge(collections["calibrations"], calibration_schema, "governed_by", rel(calibration_schema_path))

    split_payload = json.loads(SPLIT_PATH.read_text(encoding="utf-8"))
    split_nodes: dict[str, str] = {}
    for split_name in ("train", "validation", "test", "excluded"):
        split_nodes[split_name] = add_node(
            f"split_{split_name}",
            split_name.title(),
            "split",
            rel(SPLIT_PATH),
            source_location=line_of(SPLIT_PATH, f'"{split_name}"'),
        )
        add_edge(collections["split"], split_nodes[split_name], "defines_partition", rel(SPLIT_PATH), line_of(SPLIT_PATH, f'"{split_name}"'))

    with MANIFEST_PATH.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    session_nodes: dict[str, str] = {}
    video_nodes: dict[str, str] = {}
    for row_number, row in enumerate(rows, 2):
        session_id = row["session_id"]
        session = add_node(
            f"session_{session_id}",
            session_id,
            "session",
            rel(MANIFEST_PATH),
            source_location=f"L{row_number}",
            split=row["split"],
            included=row["included"].lower() == "true",
            frames=int(row["frames"]),
            fps=float(row["fps"]),
            duration_seconds=float(row["duration_seconds"]),
            resolution=row["resolution"],
            sha256=row["sha256"],
        )
        session_nodes[session_id] = session
        video = add_node(
            f"video_{session_id}",
            row["active_filename"],
            "video",
            f"data/raw/{row['active_filename']}",
            source_location=f"L{row_number}",
            file_type="video",
            included=row["included"].lower() == "true",
            original_relative_path=row["original_relative_path"],
        )
        video_nodes[session_id] = video
        add_edge(collections["manifest"], session, "registers_session", rel(MANIFEST_PATH), f"L{row_number}")
        add_edge(session, video, "uses_video", rel(MANIFEST_PATH), f"L{row_number}")
        add_edge(collections["videos"], video, "contains_video" if row["included"].lower() == "true" else "excludes_video", rel(MANIFEST_PATH), f"L{row_number}")
        add_edge(session, split_nodes[row["split"]], "belongs_to_split", rel(SPLIT_PATH), line_of(SPLIT_PATH, session_id))

    # Individual annotation/calibration assets link the session contract to its
    # current ground truth and wall ROI. Missing files remain visibly absent.
    artifact_nodes: dict[str, str] = {}
    for path in sorted((ROOT / "data" / "annotations").rglob("session*.annotations.v2.json")):
        relative = rel(path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        session_id = payload["session_id"]
        node_id = add_node(
            f"annotation_{session_id}",
            relative,
            "annotation",
            relative,
            event_count=len(payload.get("events", [])),
            annotation_status=payload.get("annotation_status"),
        )
        artifact_nodes[relative] = node_id
        add_edge(collections["annotations"], node_id, "contains_annotation", relative)
        add_edge(node_id, session_nodes[session_id], "annotates_session", relative, line_of(path, '"session_id"'))
        add_edge(annotation_schema, node_id, "validates", rel(annotation_schema_path))

    calibration_roots = [ROOT / "data" / "calibration"]
    for path in sorted(p for base in calibration_roots for p in base.rglob("session*.wall.v1.json")):
        relative = rel(path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        session_id = payload["session_id"]
        node_id = add_node(
            f"calibration_{session_id}",
            relative,
            "wall_calibration",
            relative,
            player_wall_distance_m=payload.get("player_wall_distance_m"),
            geometry_check=payload.get("quality", {}).get("geometry_check"),
        )
        artifact_nodes[relative] = node_id
        add_edge(collections["calibrations"], node_id, "contains_calibration", relative)
        add_edge(node_id, session_nodes[session_id], "calibrates_session", relative, line_of(path, '"session_id"'))
        add_edge(calibration_schema, node_id, "validates", rel(calibration_schema_path))

    report_data_path = ROOT / "reports" / "process" / "report_data.json"
    report_data = add_node("data_process_report", "Process Report Data", "report_data", rel(report_data_path))
    report_html = add_node("artifact_process_report_html", "Process Report HTML", "generated_artifact", "reports/process/index.html", file_type="artifact")
    report_pdf = add_node("artifact_process_report_pdf", "Process Report PDF", "generated_artifact", "reports/process/TENNIS_AI_COACH_PROCESS_REPORT.pdf", file_type="artifact")
    add_edge(areas["reports"], report_data, "uses_data_source", rel(report_data_path))
    add_edge(report_data, report_html, "renders_as", rel(report_data_path))
    add_edge(report_data, report_pdf, "renders_as", rel(report_data_path))

    # Script-to-data I/O comes from constants and path operations in each file.
    script_io = {
        "scripts/verify_dataset.py": [
            (collections["manifest"], "reads", "video_manifest.csv"),
            (collections["split"], "reads", "split_v1.json"),
            (collections["videos"], "validates", '"data" / "raw"'),
        ],
        "scripts/calibrate_wall.py": [
            (collections["manifest"], "reads", "video_manifest.csv"),
            (collections["videos"], "reads", '"data/raw"'),
            (collections["calibrations"], "writes", '"data/calibration"'),
        ],
        "scripts/create_annotation_template.py": [
            (collections["manifest"], "reads", "video_manifest.csv"),
            (collections["split"], "reads", "split_v1.json"),
            (collections["annotations"], "writes", '"data/annotations"'),
        ],
        "scripts/annotate_events.py": [
            (collections["videos"], "reads", '"data/raw"'),
            (collections["calibrations"], "reads_and_updates", '"data/calibration"'),
            (collections["annotations"], "reads_and_writes", '"data/annotations"'),
        ],
        "scripts/validate_annotations.py": [
            (collections["annotations"], "validates", "validate_file"),
            (annotation_schema, "uses_schema", "schema_v2"),
        ],
        "scripts/build_process_report.py": [
            (report_data, "reads", "report_data.json"),
            (collections["annotations"], "summarizes", "data/annotations"),
            (collections["calibrations"], "summarizes", "data/calibration"),
            (report_html, "generates", "index.html"),
        ],
    }
    for source_file, operations in script_io.items():
        source_node = ast_file_node(source_file)
        if source_node is None:
            continue
        add_edge(areas["code"], source_node, "contains_script", source_file)
        source_path = ROOT / source_file
        for target, relation, needle in operations:
            add_edge(source_node, target, relation, source_file, line_of(source_path, needle), "code_data_flow")

    # Link documents only when a current file path or unique basename is
    # literally mentioned. This avoids speculative semantic edges.
    reference_targets = {
        rel(MANIFEST_PATH): collections["manifest"],
        MANIFEST_PATH.name: collections["manifest"],
        rel(SPLIT_PATH): collections["split"],
        SPLIT_PATH.name: collections["split"],
        rel(annotation_schema_path): annotation_schema,
        annotation_schema_path.name: annotation_schema,
        rel(calibration_schema_path): calibration_schema,
        rel(report_data_path): report_data,
        report_data_path.name: report_data,
    }
    reference_targets.update(artifact_nodes)
    for relative, document_node in document_nodes.items():
        path = ROOT / relative
        text = path.read_text(encoding="utf-8")
        for token, target in reference_targets.items():
            if token in text and target != document_node:
                add_edge(document_node, target, "references", relative, line_of(path, token), "explicit_document_reference")

    metadata = graph.setdefault("graph", {})
    metadata.update(
        {
            "name": "tennis-ai-coach",
            "purpose": "Code, data-contract, calibration, annotation, and reporting map",
            "archive_schema_reference": "../archive/tennis-ai-coach-legacy-2026-11-10/src/graphify-out/graph.json",
            "archive_nodes_copied": 0,
            "semantic_enrichment": "deterministic_project_index",
        }
    )
    GRAPH_PATH.write_text(json.dumps(graph, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Enriched graph: {len(nodes)} nodes, {len(links)} links")


if __name__ == "__main__":
    main()
