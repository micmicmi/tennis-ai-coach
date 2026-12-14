"""Upgraded Stage 34 bounding-box annotator for v3 hard-frame review candidates.

Supports both portrait (1080x1920, 576x1024) and landscape (1920x1080) frames,
pre-loads v2 player/racket boxes (>= 0.50), shows v2 ball predictions as
non-saved dashed reference overlays (press B to accept), and writes approved
annotations + annotation_progress.json under data/annotations/v3_hard_frames_v1/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from typing import Any

from PIL import Image, ImageTk

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "outputs/stage34_v3_mining_20261214/manifest.json"
OUT_ROOT = ROOT / "data/annotations/v3_hard_frames_v1/approved"
PROGRESS_PATH = ROOT / "data/annotations/v3_hard_frames_v1/annotation_progress.json"

MAX_CANVAS_W = 1120
MAX_CANVAS_H = 760
COLORS = {"player": "#ff9800", "tennis_ball": "#00e676", "tennis_racket": "#00e5ff"}


def sha256(path: Path) -> str:
    """Return lowercase SHA256 hex digest of a file."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_manifest(manifest_path: Path = MANIFEST) -> dict[str, Any]:
    """Load the Stage 34 hard-frame review manifest."""
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Stage 34 manifest not found: {manifest_path}")
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def annotation_target(cand: dict[str, Any], out_root: Path = OUT_ROOT) -> Path:
    """Resolve approved annotation JSON path preserving split and source_group."""
    return out_root / cand["split"] / cand["source_group"] / f"{cand['id']}.json"


def _pred_to_xyxy(pred: dict[str, Any], width: int, height: int) -> list[int] | None:
    x1 = max(0, round(float(pred["x"]) - float(pred["width"]) * 0.5))
    y1 = max(0, round(float(pred["y"]) - float(pred["height"]) * 0.5))
    x2 = min(width, round(float(pred["x"]) + float(pred["width"]) * 0.5))
    y2 = min(height, round(float(pred["y"]) + float(pred["height"]) * 0.5))
    if x2 <= x1 or y2 <= y1:
        return None
    return [x1, y1, x2, y2]


def _preload_boxes(cand: dict[str, Any], width: int, height: int) -> list[dict[str, Any]]:
    """Pre-populate only v2 high-confidence player & tennis_racket boxes (never ball)."""
    boxes: list[dict[str, Any]] = []
    for pred in cand.get("v2_predictions_high", []):
        cls_name = pred.get("class")
        if cls_name not in ("player", "tennis_racket"):
            continue
        xyxy = _pred_to_xyxy(pred, width, height)
        if xyxy is not None:
            boxes.append({"class": cls_name, "xyxy": xyxy})
    return boxes


def _reference_balls(cand: dict[str, Any], width: int, height: int) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    for band, preds in (
        ("high", cand.get("v2_predictions_high", [])),
        ("low", cand.get("v2_predictions_low", [])),
    ):
        for pred in preds:
            if pred.get("class") != "tennis_ball":
                continue
            xyxy = _pred_to_xyxy(pred, width, height)
            if xyxy is not None:
                refs.append(
                    {
                        "band": band,
                        "confidence": float(pred["confidence"]),
                        "xyxy": xyxy,
                    }
                )
    refs.sort(key=lambda r: -r["confidence"])
    return refs


def sync_progress(
    candidates: list[dict[str, Any]],
    out_root: Path = OUT_ROOT,
    progress_path: Path = PROGRESS_PATH,
) -> dict[str, Any]:
    """Regenerate annotation_progress.json and return per-split / per-source summary."""
    records: list[dict[str, Any]] = []
    by_split: dict[str, dict[str, int]] = {}
    by_source: dict[str, dict[str, int]] = {}

    for cand in candidates:
        split = cand["split"]
        group = cand["source_group"]
        by_split.setdefault(split, {"total": 0, "approved": 0, "remaining": 0})
        by_source.setdefault(group, {"split": split, "total": 0, "approved": 0, "remaining": 0})
        by_split[split]["total"] += 1
        by_source[group]["total"] += 1

        target = annotation_target(cand, out_root)
        status = "pending_review"
        if target.is_file():
            try:
                payload = json.loads(target.read_text(encoding="utf-8"))
                status = str(payload.get("status", "pending_review"))
            except (OSError, ValueError):
                status = "invalid_json"

        is_approved = status == "approved_by_user"
        if is_approved:
            by_split[split]["approved"] += 1
            by_source[group]["approved"] += 1
        else:
            by_split[split]["remaining"] += 1
            by_source[group]["remaining"] += 1

        records.append(
            {
                "id": cand["id"],
                "split": split,
                "source_group": group,
                "clip_id": cand["clip_id"],
                "frame": int(cand["frame"]),
                "reason": cand["reason"],
                "clean_image": cand["clean_image"],
                "annotation": target.relative_to(ROOT).as_posix() if target.is_file() else None,
                "status": status,
            }
        )

    progress_path.parent.mkdir(parents=True, exist_ok=True)
    progress_payload = {
        "total": len(candidates),
        "approved": sum(v["approved"] for v in by_split.values()),
        "remaining": sum(v["remaining"] for v in by_split.values()),
        "by_split": by_split,
        "by_source_group": by_source,
        "frames": records,
    }
    progress_path.write_text(json.dumps(progress_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {
        "total": progress_payload["total"],
        "approved": progress_payload["approved"],
        "remaining": progress_payload["remaining"],
        "by_split": by_split,
        "by_source_group": by_source,
    }


class V3HardFrameAnnotator:
    """Tkinter annotator supporting portrait/landscape auto-scaling and v2 pre-loading."""

    def __init__(self, candidates: list[dict[str, Any]], all_candidates: list[dict[str, Any]]) -> None:
        if not candidates:
            raise ValueError("No candidates match the selected filter")
        self.candidates = candidates
        self.all_candidates = all_candidates
        # Start on first unapproved frame if available
        self.index = next(
            (i for i, c in enumerate(self.candidates) if not annotation_target(c).is_file()),
            0,
        )
        self.boxes: list[dict[str, Any]] = []
        self.ref_balls: list[dict[str, Any]] = []
        self.start: tuple[int, int] | None = None
        self.preview_rect: int | None = None
        self.dirty = False
        self.scale = 1.0
        self.disp_w = MAX_CANVAS_W
        self.disp_h = MAX_CANVAS_H

        self.root = tk.Tk()
        self.root.title("Stage 34 — RF-DETR v3 Hard Frame Annotator")
        self.kind = tk.StringVar(value="tennis_ball")
        self.status = tk.StringVar()

        controls = tk.Frame(self.root)
        controls.pack(fill="x", padx=8, pady=4)
        for key_hint, label in (("1", "player"), ("2", "tennis_ball"), ("3", "tennis_racket")):
            tk.Radiobutton(
                controls,
                text=f"[{key_hint}] {label}",
                variable=self.kind,
                value=label,
                fg=COLORS[label],
                selectcolor="#222222",
                takefocus=0,
                command=self.redraw,
            ).pack(side="left", padx=4)

        for label, action in [
            ("Prev (Left)", lambda: self.move(-1)),
            ("Next (Right)", lambda: self.move(1)),
            ("Accept v2 Ball (B)", self.accept_v2_ball),
            ("Undo (U)", self.undo),
            ("Clear (C)", self.clear_boxes),
            ("Approve & Next (Enter/Space)", self.approve_and_next),
        ]:
            tk.Button(controls, text=label, command=action, takefocus=0).pack(side="left", padx=3)

        tk.Label(self.root, textvariable=self.status, anchor="w").pack(fill="x", padx=8)
        tk.Label(
            self.root,
            text="Left-drag: draw box | Right-click box: delete | 1/2/3: class | B: accept dashed v2 ball | Enter/Space: approve & next",
            fg="#666666",
            anchor="w",
        ).pack(fill="x", padx=8)

        self.canvas = tk.Canvas(self.root, width=MAX_CANVAS_W, height=MAX_CANVAS_H, bg="black")
        self.canvas.pack(padx=8, pady=6)

        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.canvas.bind("<Button-3>", self.right_click_delete)

        self.root.bind_all("<KeyPress>", self._on_key)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.load()
        self.root.lift()
        self.root.focus_force()
        self.canvas.focus_set()

    def current_candidate(self) -> dict[str, Any]:
        return self.candidates[self.index]

    def load(self) -> None:
        cand = self.current_candidate()
        img_path = ROOT / cand["clean_image"]
        self.image = Image.open(img_path).convert("RGB")
        self.scale = min(MAX_CANVAS_W / self.image.width, MAX_CANVAS_H / self.image.height)
        self.disp_w = round(self.image.width * self.scale)
        self.disp_h = round(self.image.height * self.scale)
        self.canvas.config(width=self.disp_w, height=self.disp_h)
        resized = self.image.resize((self.disp_w, self.disp_h), Image.Resampling.LANCZOS)
        self.photo = ImageTk.PhotoImage(resized)

        target = annotation_target(cand)
        if target.is_file():
            self.data = json.loads(target.read_text(encoding="utf-8"))
            self.boxes = list(self.data.get("boxes", []))
            self.dirty = False
        else:
            self.data = {}
            self.boxes = _preload_boxes(cand, self.image.width, self.image.height)
            self.dirty = False

        self.ref_balls = _reference_balls(cand, self.image.width, self.image.height)
        self.redraw()
        self.canvas.focus_set()

    def redraw(self) -> None:
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")

        # Draw non-saved v2 reference balls (dashed)
        for idx, ref in enumerate(self.ref_balls):
            x1, y1, x2, y2 = [v * self.scale for v in ref["xyxy"]]
            color = "#76ff03" if ref["band"] == "high" else "#ffea00"
            self.canvas.create_rectangle(x1, y1, x2, y2, outline=color, width=2, dash=(4, 3))
            tag = "v2 ball*" if idx == 0 else "v2 ball"
            self.canvas.create_text(
                x1,
                min(self.disp_h - 10, y2 + 10),
                text=f"{tag} {ref['confidence']:.2f}",
                fill=color,
                anchor="w",
            )

        # Draw saved / editable boxes
        for box in self.boxes:
            x1, y1, x2, y2 = [v * self.scale for v in box["xyxy"]]
            color = COLORS[box["class"]]
            self.canvas.create_rectangle(x1, y1, x2, y2, outline=color, width=2)
            self.canvas.create_text(x1, max(10, y1 - 9), text=box["class"], fill=color, anchor="w")

        cand = self.current_candidate()
        state = self.data.get("status", "pending_review (pre-loaded player/racket)")
        if self.dirty:
            state = f"{state} *unsaved*"
        self.status.set(
            f"{self.index + 1}/{len(self.candidates)} | active={self.kind.get()} | "
            f"[{cand['split']}] {cand['source_group']} | {cand['id']} | "
            f"{self.image.width}x{self.image.height} | reason={cand['reason']} | {state}"
        )

    def _on_key(self, event: tk.Event) -> str | None:
        """Handle keyboard shortcuts independent of English/Hebrew layout or button focus."""
        keysym = str(getattr(event, "keysym", "") or "")
        keysym_lo = keysym.lower()
        keycode = int(getattr(event, "keycode", -1) or -1)
        ctrl_held = bool(int(getattr(event, "state", 0) or 0) & 0x4)

        if keysym in ("1", "KP_1") or keycode in (49, 97):
            self.kind.set("player")
            self.redraw()
            return "break"
        if keysym in ("2", "KP_2") or keycode in (50, 98):
            self.kind.set("tennis_ball")
            self.redraw()
            return "break"
        if keysym in ("3", "KP_3") or keycode in (51, 99):
            self.kind.set("tennis_racket")
            self.redraw()
            return "break"
        if keysym_lo == "b" or keycode == 66:
            self.accept_v2_ball()
            return "break"
        if keysym_lo == "u" or keycode == 85 or (ctrl_held and (keysym_lo == "z" or keycode == 90)):
            self.undo()
            return "break"
        if keysym_lo == "c" or keycode == 67:
            self.clear_boxes()
            return "break"
        if keysym == "Left" or keycode == 37:
            self.move(-1)
            return "break"
        if keysym == "Right" or keycode == 39:
            self.move(1)
            return "break"
        if keysym in ("Return", "KP_Enter", "space") or keycode in (13, 32):
            self.approve_and_next()
            return "break"
        return None

    def press(self, event: tk.Event) -> None:
        self.canvas.focus_set()
        self.start = (event.x, event.y)
        if self.preview_rect is not None:
            self.canvas.delete(self.preview_rect)
            self.preview_rect = None

    def drag(self, event: tk.Event) -> None:
        if self.start is None:
            return
        if self.preview_rect is not None:
            self.canvas.delete(self.preview_rect)
        color = COLORS[self.kind.get()]
        self.preview_rect = self.canvas.create_rectangle(
            self.start[0], self.start[1], event.x, event.y, outline=color, width=2, dash=(2, 2)
        )

    def release(self, event: tk.Event) -> None:
        if self.preview_rect is not None:
            self.canvas.delete(self.preview_rect)
            self.preview_rect = None
        if self.start is None:
            return
        x1, x2 = sorted((self.start[0], event.x))
        y1, y2 = sorted((self.start[1], event.y))
        coords = [
            max(0, round(x1 / self.scale)),
            max(0, round(y1 / self.scale)),
            min(self.image.width, round(x2 / self.scale)),
            min(self.image.height, round(y2 / self.scale)),
        ]
        if coords[2] > coords[0] + 1 and coords[3] > coords[1] + 1:
            self.boxes.append({"class": self.kind.get(), "xyxy": coords})
            self.dirty = True
            self.redraw()
        self.start = None

    def right_click_delete(self, event: tk.Event) -> None:
        px = event.x / self.scale
        py = event.y / self.scale
        hits = []
        for idx, box in enumerate(self.boxes):
            x1, y1, x2, y2 = box["xyxy"]
            if x1 <= px <= x2 and y1 <= py <= y2:
                area = (x2 - x1) * (y2 - y1)
                hits.append((area, idx))
        if hits:
            _, target_idx = min(hits, key=lambda item: item[0])
            self.boxes.pop(target_idx)
            self.dirty = True
            self.redraw()

    def accept_v2_ball(self) -> None:
        if not self.ref_balls:
            return
        best = self.ref_balls[0]
        coords = list(best["xyxy"])
        if not any(b["class"] == "tennis_ball" and b["xyxy"] == coords for b in self.boxes):
            self.boxes.append({"class": "tennis_ball", "xyxy": coords})
            self.dirty = True
            self.redraw()

    def undo(self) -> None:
        if self.boxes:
            self.boxes.pop()
            self.dirty = True
            self.redraw()

    def clear_boxes(self) -> None:
        if self.boxes:
            self.boxes.clear()
            self.dirty = True
            self.redraw()

    def save_approved(self) -> None:
        cand = self.current_candidate()
        img_path = ROOT / cand["clean_image"]
        target = annotation_target(cand)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "status": "approved_by_user",
            "annotator": "user",
            "source_image": cand["clean_image"],
            "source_image_sha256": sha256(img_path),
            "split": cand["split"],
            "source_group": cand["source_group"],
            "clip_id": cand["clip_id"],
            "frame": int(cand["frame"]),
            "width": self.image.width,
            "height": self.image.height,
            "selection_reason": cand["reason"],
            "coordinate_format": "xyxy_pixels",
            "boxes": self.boxes,
        }
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.data = payload
        self.dirty = False
        sync_progress(self.all_candidates)
        self.redraw()

    def approve_and_next(self) -> None:
        self.save_approved()
        if self.index < len(self.candidates) - 1:
            self.index += 1
            self.load()
        else:
            messagebox.showinfo("Done", "Approved the last candidate in this list!")

    def move(self, step: int) -> None:
        if self.dirty and not messagebox.askyesno("Unsaved", "Discard unsaved edits on this frame?"):
            return
        self.index = max(0, min(len(self.candidates) - 1, self.index + step))
        self.load()

    def close(self) -> None:
        if not self.dirty or messagebox.askyesno("Unsaved", "Close and discard unsaved edits?"):
            self.root.destroy()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", action="store_true", help="Print split/source progress summary and exit")
    parser.add_argument("--split", choices=("train", "validation"), default=None)
    parser.add_argument("--source", default=None, help="Filter by source_group (e.g. youtube_06_1024p)")
    args = parser.parse_args()

    manifest = load_manifest()
    all_candidates = list(manifest["candidates"])

    if args.summary:
        summary = sync_progress(all_candidates)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return

    filtered = [
        c
        for c in all_candidates
        if (args.split is None or c["split"] == args.split)
        and (args.source is None or c["source_group"] == args.source)
    ]
    V3HardFrameAnnotator(filtered, all_candidates).root.mainloop()


if __name__ == "__main__":
    main()
