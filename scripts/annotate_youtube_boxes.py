"""Local bounding-box annotation for YouTube video 02; no network access."""
import argparse
import hashlib
import json
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from PIL import Image, ImageTk

ROOT = Path(__file__).resolve().parents[1]
COLORS = {'player': 'orange', 'tennis_ball': 'lime', 'tennis_racket': 'cyan'}


class Annotator:
    def __init__(self, number):
        self.split, self.video = {'01': ('train', 'video_01_train_drills'), '02': ('train', 'video_02_train_blue'), '03': ('validation', 'video_03_validation_indoor'), '04': ('test', 'video_04_test_target')}[number]
        self.output = ROOT / 'data/annotations/youtube_training_v1/drafts' / self.split / self.video
        images = ROOT / 'data/processed/youtube_training_frames_v1' / self.split / self.video
        self.files = sorted(images.glob('*.png'))
        if not self.files:
            raise RuntimeError(f'No video {number} frames found')
        self.output.mkdir(parents=True, exist_ok=True)
        self.index = 0
        self.boxes = []
        self.start = None
        self.dirty = False
        self.root = tk.Tk()
        self.root.title(f'Tennis annotation - video {number} ({self.split})')
        self.kind = tk.StringVar(value='player')
        self.status = tk.StringVar()
        controls = tk.Frame(self.root)
        controls.pack()
        for label in COLORS:
            tk.Radiobutton(controls, text=label, variable=self.kind, value=label).pack(side='left')
        for label, action in [('Previous', lambda: self.move(-1)), ('Next', lambda: self.move(1)),
                              ('Undo', self.undo), ('Save', self.save)]:
            tk.Button(controls, text=label, command=action).pack(side='left')
        tk.Label(self.root, textvariable=self.status).pack()
        self.canvas = tk.Canvas(self.root, width=405, height=720, bg='black')
        self.canvas.pack()
        self.canvas.bind('<ButtonPress-1>', self.press)
        self.canvas.bind('<ButtonRelease-1>', self.release)
        self.root.protocol('WM_DELETE_WINDOW', self.close)
        self.load()

    def annotation_path(self):
        return self.output / (self.files[self.index].stem + '.json')

    def load(self):
        path = self.files[self.index]
        self.image = Image.open(path).convert('RGB')
        self.scale = min(405 / self.image.width, 720 / self.image.height)
        self.photo = ImageTk.PhotoImage(self.image.resize((round(self.image.width*self.scale), round(self.image.height*self.scale))))
        target = self.annotation_path()
        self.data = json.loads(target.read_text(encoding='utf-8')) if target.exists() else {}
        self.boxes = self.data.get('boxes', [])
        self.dirty = False
        self.redraw()

    def redraw(self):
        self.canvas.delete('all')
        self.canvas.create_image(0, 0, image=self.photo, anchor='nw')
        for box in self.boxes:
            x1, y1, x2, y2 = [v*self.scale for v in box['xyxy']]
            color = COLORS[box['class']]
            self.canvas.create_rectangle(x1, y1, x2, y2, outline=color, width=2)
            self.canvas.create_text(x1, max(8, y1-8), text=box['class'], fill=color, anchor='w')
        state = self.data.get('status', 'not annotated')
        self.status.set(f'{self.index+1}/{len(self.files)}  {self.files[self.index].name}  {state}')

    def press(self, event):
        self.start = (event.x, event.y)

    def release(self, event):
        if self.start is None:
            return
        x1, x2 = sorted((self.start[0], event.x))
        y1, y2 = sorted((self.start[1], event.y))
        coords = [max(0, round(x1/self.scale)), max(0, round(y1/self.scale)),
                  min(self.image.width, round(x2/self.scale)), min(self.image.height, round(y2/self.scale))]
        if coords[2] > coords[0] and coords[3] > coords[1]:
            self.boxes.append({'class': self.kind.get(), 'xyxy': coords})
            self.dirty = True
            self.redraw()
        self.start = None

    def undo(self):
        if self.boxes:
            self.boxes.pop()
            self.dirty = True
            self.redraw()

    def save(self):
        p = self.files[self.index]
        self.data.update(status='manual_draft_needs_review', annotator='user', reviewer=None,
                         source_image=p.relative_to(ROOT).as_posix(),
                         source_image_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                         split=self.split, video=self.video+'.mp4',
                         frame_index=int(p.stem.split('_')[-1]), image_width=self.image.width,
                         image_height=self.image.height, coordinate_format='xyxy_pixels', boxes=self.boxes,
                         note='Manual draft; review completeness and uncertainty before training.')
        self.annotation_path().write_text(json.dumps(self.data, indent=2)+'\n', encoding='utf-8')
        self.dirty = False
        self.redraw()

    def move(self, step):
        if self.dirty and not messagebox.askyesno('Unsaved', 'Discard unsaved changes? Save first to keep them.'):
            return
        self.index = max(0, min(len(self.files)-1, self.index+step))
        self.load()

    def close(self):
        if not self.dirty or messagebox.askyesno('Unsaved', 'Close and discard unsaved changes?'):
            self.root.destroy()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('number', nargs='?', choices=('01', '02', '03', '04'), default='02')
    args = parser.parse_args()
    Annotator(args.number).root.mainloop()
