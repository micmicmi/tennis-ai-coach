"""Local bounding-box annotator for the 37 curated hard-frame review candidates."""
from __future__ import annotations

import argparse
import hashlib
import json
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from PIL import Image, ImageTk

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "outputs/hard_frame_review_20261129/manifest.json"
OUT_ROOT = ROOT / "data/annotations/youtube_hard_frames_v1/drafts"
SPLIT_BY_VIDEO = {"01": "train", "02": "train", "03": "validation"}
COLORS = {"player": "orange", "tennis_ball": "lime", "tennis_racket": "cyan"}


def sha256(path: Path) -> str:
    """Return lowercase SHA256 hex digest of a file."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_candidates(manifest_path: Path = MANIFEST) -> dict[str, dict]:
    """Load the 37 hard-frame review manifest and enforce split rules."""
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not set(SPLIT_BY_VIDEO).issubset(data["videos"]):
        raise ValueError("Hard-frame manifest is missing expected videos 01-03")
    return data


def annotation_target(number: str, clean_image_rel: str, out_root: Path = OUT_ROOT) -> Path:
    """Resolve draft JSON path preserving train vs validation separation."""
    split = SPLIT_BY_VIDEO[number]
    stem = Path(clean_image_rel).stem
    return out_root / split / f"youtube_{number}" / f"{stem}.json"


def summarize_progress(manifest_path: Path = MANIFEST, out_root: Path = OUT_ROOT) -> dict[str, dict]:
    """Report draft annotation progress across all 37 hard frames without launching UI."""
    data = load_candidates(manifest_path)
    summary: dict[str, dict] = {}
    for number in ("01", "02", "03"):
        candidates = data["videos"][number]["candidates"]
        drafted = 0
        for item in candidates:
            target = annotation_target(number, item["clean_image"], out_root)
            if target.is_file():
                drafted += 1
        summary[number] = {
            "split": SPLIT_BY_VIDEO[number],
            "total": len(candidates),
            "drafted": drafted,
            "remaining": len(candidates) - drafted,
        }
    return summary


class HardFrameAnnotator:
    """Tkinter box annotator showing the clean candidate frame and model distraction reason."""

    def __init__(self, number: str) -> None:
        if number not in SPLIT_BY_VIDEO:
            raise ValueError(f"Unsupported video number: {number}")
        self.number = number
        self.split = SPLIT_BY_VIDEO[number]
        manifest = load_candidates()
        video_meta = manifest["videos"][number]["video"]
        video_path = ROOT / video_meta["path"]
        if sha256(video_path) != video_meta["sha256"].lower():
            raise ValueError(f"Video SHA256 mismatch for YouTube {number}")
        self.candidates = manifest["videos"][number]["candidates"]
        self.output = OUT_ROOT / self.split / f"youtube_{number}"
        self.output.mkdir(parents=True, exist_ok=True)
        self.index = 0
        self.boxes: list[dict] = []
        self.start: tuple[int, int] | None = None
        self.dirty = False

        self.root = tk.Tk()
        policy = "VALIDATION ONLY (keep out of train)" if self.split == "validation" else "TRAIN"
        self.root.title(f"Hard Frames Annotator - YouTube {number} ({policy})")
        self.kind = tk.StringVar(value="player")
        self.status = tk.StringVar()
        controls = tk.Frame(self.root)
        controls.pack()
        for label in COLORS:
            tk.Radiobutton(controls, text=label, variable=self.kind, value=label).pack(side="left")
        for label, action in [
            ("Previous", lambda: self.move(-1)),
            ("Next", lambda: self.move(1)),
            ("Undo", self.undo),
            ("Save", self.save),
        ]:
            tk.Button(controls, text=label, command=action).pack(side="left")
        tk.Label(self.root, textvariable=self.status).pack()
        self.canvas = tk.Canvas(self.root, width=405, height=720, bg="black")
        self.canvas.pack()
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.load()

    def current_candidate(self) -> dict:
        return self.candidates[self.index]

    def annotation_path(self) -> Path:
        return annotation_target(self.number, self.current_candidate()["clean_image"])

    def load(self) -> None:
        cand = self.current_candidate()
        img_path = ROOT / cand["clean_image"]
        self.image = Image.open(img_path).convert("RGB")
        self.scale = min(405 / self.image.width, 720 / self.image.height)
        resized = self.image.resize((round(self.image.width * self.scale), round(self.image.height * self.scale)))
        self.photo = ImageTk.PhotoImage(resized)
        target = self.annotation_path()
        self.data = json.loads(target.read_text(encoding="utf-8")) if target.exists() else {}
        self.boxes = list(self.data.get("boxes", []))
        self.dirty = False
        self.redraw()

    def redraw(self) -> None:
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")
        for box in self.boxes:
            x1, y1, x2, y2 = [v * self.scale for v in box["xyxy"]]
            color = COLORS[box["class"]]
            self.canvas.create_rectangle(x1, y1, x2, y2, outline=color, width=2)
            self.canvas.create_text(x1, max(8, y1 - 8), text=box["class"], fill=color, anchor="w")
        cand = self.current_candidate()
        state = self.data.get("status", "not annotated")
        self.status.set(
            f"{self.index + 1}/{len(self.candidates)} | frame {cand['frame']} ({cand['reason']}) | {state}"
        )

    def press(self, event: tk.Event) -> None:
        self.start = (event.x, event.y)

    def release(self, event: tk.Event) -> None:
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
        if coords[2] > coords[0] and coords[3] > coords[1]:
            self.boxes.append({"class": self.kind.get(), "xyxy": coords})
            self.dirty = True
            self.redraw()
        self.start = None

    def undo(self) -> None:
        if self.boxes:
            self.boxes.pop()
            self.dirty = True
            self.redraw()

    def save(self) -> None:
        cand = self.current_candidate()
        img_path = ROOT / cand["clean_image"]
        self.data.update(
            status="manual_draft_needs_review",
            annotator="user",
            reviewer=None,
            source_image=img_path.relative_to(ROOT).as_posix(),
            source_image_sha256=sha256(img_path),
            split=self.split,
            video=f"youtube_{self.number}",
            frame_index=int(cand["frame"]),
            selection_reason=cand["reason"],
            image_width=self.image.width,
            image_height=self.image.height,
            coordinate_format="xyxy_pixels",
            boxes=self.boxes,
            note="Hard-frame manual draft; label only clear player, racket, and true balls (never shoes/wall marks).",
        )
        self.annotation_path().write_text(json.dumps(self.data, indent=2) + "\n", encoding="utf-8")
        self.dirty = False
        self.redraw()

    def move(self, step: int) -> None:
        if self.dirty and not messagebox.askyesno("Unsaved", "Discard unsaved changes? Save first to keep them."):
            return
        self.index = max(0, min(len(self.candidates) - 1, self.index + step))
        self.load()

    def close(self) -> None:
        if not self.dirty or messagebox.askyesno("Unsaved", "Close and discard unsaved changes?"):
            self.root.destroy()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", choices=("01", "02", "03"), default="01")
    parser.add_argument("--summary", action="store_true", help="Print draft progress for all 37 hard frames")
    args = parser.parse_args()
    if args.summary:
        print(json.dumps(summarize_progress(), indent=2, ensure_ascii=False))
        return
    HardFrameAnnotator(args.video).root.mainloop()


if __name__ == "__main__":
    main()
