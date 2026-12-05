#!/usr/bin/env python3
"""annotate_regions.py: the click tool of amendment A5 (docs/REAL_SESSION_PREREG.md): ONE click on every weighed food, in ONE reference frame of every scan.  Images only.

    python3 scripts/real_session/annotate_regions.py SESSION_DIR [--scans-root DIR] [--out FILE] [--plate P01] [--scan FOLDER] [--redo]
    python3 scripts/real_session/annotate_regions.py SESSION_DIR --list         which scans would be shown (nothing is opened)
    python3 scripts/real_session/annotate_regions.py SESSION_DIR --check        does every valid scan of a food plate have a valid annotation?  (exit 1 if not)

Reads items.csv and scans.csv of SESSION_DIR (only plate, item id, kind, food name, scan folder, mode, validity: never a volume, a mass or any pipeline output) and the scan folders (frames.jsonl, rgb/).
Writes SESSION_DIR/regions.csv, one scan at a time as soon as its last point is placed (a scan that is already annotated is skipped, --redo shows it again).  Do it BEFORE
`run_session.sh` submits the chain: the command copies regions.csv at submission, and the sensitivity row refuses a file that changed afterwards (REAL_SESSION_PREREG.md, A5 point 4).

The window shows the reference frame of the scan (rule REF: the most overhead of the first frames) and asks for one food at a time, by name.  Click on the food itself: its middle, on the food and
not on its shadow, the plate or a neighbouring food.
    left click   place the point for the food named at the top          u            undo the last point
    n            a food is NOT VISIBLE in this frame (hidden or outside the image): show the next most overhead frame (the points of this frame are dropped)
    Enter        save the scan (when every food has a point)             s            skip this scan (nothing is written)           q / Escape   quit (finished scans are already saved)
A partly hidden food is visible: click on the part you see.  The window needs tkinter and Pillow; it does not use matplotlib.

The file can also be typed by hand.  Format (CSV, a line starting with # is a comment): one row per food and scan
    scan_folder,item_id,frame,x,y
    20261205_101500_p07_g1,P07a,143,812.5,640
    20261205_101500_p07_g1,P07b,143,1210,905
`frame` = the index of the reference frame (python3 -m eval.realsession_idmatch check ... shows which frame a scan needs; or this tool with --list); (x, y) = a point on the food in the image
rgb/<frame as 6 digits>.jpg of that scan, in pixels of that full-resolution image (origin top left, x right, y down; decimals allowed).  All rows of a scan name the same frame, which must be one of its
candidates (rule REF), and every food of the scan's plate has exactly one row.  Optional columns written by this tool: image_w, image_h, rank (0 = the most overhead frame), annotated_at.
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "pipeline"))

from eval import realsession_idmatch as I  # noqa: E402


# ----------------------------------------------------------------------------------------------------------------------------
# What is shown: the plan (no volume is read)
# ----------------------------------------------------------------------------------------------------------------------------

def read_sheet(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        lines = [ln for ln in f if ln.strip() and not ln.lstrip().startswith("#")]
    return [{k.strip(): (v or "").strip() for k, v in r.items() if k is not None} for r in csv.DictReader(lines)]          # a cell beyond the header (a trailing comma) is dropped, as the sheet reader does


def default_scans_root(session: Path) -> Path:
    return session / "scans" if (session / "scans").is_dir() else session


class Task:
    def __init__(self, scan_folder: str, plate_id: str, mode: str, foods: list[tuple[str, str]], candidates: list[dict], scan_dir: Path):
        self.scan_folder, self.plate_id, self.mode, self.foods, self.candidates, self.scan_dir = scan_folder, plate_id, mode, foods, candidates, scan_dir


def build_plan(session: Path, scans_root: Path, regions: Path, plate: str | None = None, scan: str | None = None, redo: bool = False) -> tuple[list[Task], list[str]]:
    """(tasks, notes).  Tasks: the valid scans of food plates, in the order of the scans sheet, that have no valid annotation yet (all of them with redo)."""
    items = read_sheet(session / "items.csv")
    scans = read_sheet(session / "scans.csv")
    foods: dict[str, list[tuple[str, str]]] = {}
    for it in items:
        if it.get("kind", "food") == "food" and it.get("plate_id") and it.get("item_id"):
            foods.setdefault(it["plate_id"], []).append((it["item_id"], it.get("food_name", "")))
    rows, _ = I.read_regions(regions) if regions.is_file() else ([], [])
    by_scan: dict[str, list[dict]] = {}
    for r in rows:
        by_scan.setdefault(r["scan_folder"], []).append(r)
    tasks: list[Task] = []
    notes: list[str] = []
    for s in scans:
        folder, pid = s.get("scan_folder", ""), s.get("plate_id", "")
        if not folder or (plate and pid != plate) or (scan and folder != scan):
            continue
        if pid not in foods:
            continue                                                                                   # control and calibration plates have no region row
        if s.get("scan_valid", "yes").lower() == "no":
            notes.append(f"{folder}: marked invalid in the sheet, not shown")
            continue
        sd = scans_root / folder
        try:
            cands = I.reference_candidates(sd)
        except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError) as e:
            notes.append(f"{folder}: no usable frames.jsonl under {sd} ({str(e)[:60]}), not shown")
            continue
        if not cands:
            notes.append(f"{folder}: no frames, not shown")
            continue
        ids = [i for i, _ in foods[pid]]
        problems, _info = I.validate_scan_rows(folder, ids, by_scan.get(folder, []), cands)
        if not problems and not redo:
            continue
        tasks.append(Task(folder, pid, s.get("mode", ""), foods[pid], cands, sd))
    return tasks, notes


# ----------------------------------------------------------------------------------------------------------------------------
# The logic of one scan (no window)
# ----------------------------------------------------------------------------------------------------------------------------

class Annotator:
    """The state of one scan: the candidate frame in use (rank 0 = the most overhead), the points placed so far in the order of the foods."""

    def __init__(self, task: Task):
        self.task = task
        self.rank = 0
        self.points: list[tuple[float, float]] = []
        self.message = ""

    @property
    def cand(self) -> dict:
        return self.task.candidates[self.rank]

    @property
    def current(self) -> tuple[str, str] | None:
        return self.task.foods[len(self.points)] if len(self.points) < len(self.task.foods) else None

    @property
    def complete(self) -> bool:
        return len(self.points) == len(self.task.foods)

    def click(self, x: float, y: float) -> bool:
        if self.complete:
            self.message = "every food has a point: press Enter to save, u to undo"
            return False
        c = self.cand
        if not (0.0 <= x < c["w"] and 0.0 <= y < c["h"]):
            self.message = "outside the image"
            return False
        pix = (int(math.floor(x)), int(math.floor(y)))
        if any((int(math.floor(px)), int(math.floor(py))) == pix for px, py in self.points):
            self.message = "that pixel already holds another food's point"
            return False
        self.points.append((round(float(x), 2), round(float(y), 2)))
        self.message = ""
        return True

    def undo(self) -> None:
        if self.points:
            self.points.pop()
        self.message = ""

    def next_frame(self) -> bool:
        """A food is not visible: the next most overhead candidate; the points placed in this frame are dropped."""
        if self.rank + 1 >= len(self.task.candidates):
            self.message = "no further candidate frame: press s to skip this scan (it will have no region row)"
            return False
        self.rank += 1
        self.points = []
        self.message = f"next frame (rank {self.rank})"
        return True

    def rows(self, when: datetime | None = None) -> list[dict]:
        if not self.complete:
            raise ValueError("not every food has a point")
        c = self.cand
        stamp = (when or datetime.now()).strftime("%Y-%m-%dT%H:%M:%S")
        return [{"scan_folder": self.task.scan_folder, "item_id": item, "frame": c["index"], "x": x, "y": y, "image_w": c["w"], "image_h": c["h"], "rank": self.rank, "annotated_at": stamp}
                for (item, _name), (x, y) in zip(self.task.foods, self.points)]


# ----------------------------------------------------------------------------------------------------------------------------
# The window
# ----------------------------------------------------------------------------------------------------------------------------

class App:
    """tkinter window over a list of tasks.  `on_click` and `on_key` take any object with .x / .y or .keysym, so that the logic is testable without a display."""

    def __init__(self, root, tasks: list[Task], out: Path, max_w: int | None = None, max_h: int | None = None):
        import tkinter as tk
        self.tk = tk
        self.root, self.tasks, self.out = root, tasks, Path(out)
        self.k = -1
        self.saved = 0
        self.skipped: list[str] = []
        self.ann: Annotator | None = None
        self.image_ok = False
        self.scale = 1.0
        self.photo = None
        self.max_w = max_w or max(600, root.winfo_screenwidth() - 120)
        self.max_h = max_h or max(450, root.winfo_screenheight() - 260)
        self.title_var, self.status_var = tk.StringVar(), tk.StringVar()
        tk.Label(root, textvariable=self.title_var, font=("TkDefaultFont", 16, "bold"), anchor="w", justify="left").pack(fill="x", padx=8, pady=(6, 0))
        self.canvas = tk.Canvas(root, cursor="crosshair", highlightthickness=0, bg="black")
        self.canvas.pack(padx=8, pady=4)
        tk.Label(root, textvariable=self.status_var, anchor="w", justify="left", fg="#a00000").pack(fill="x", padx=8)
        tk.Label(root, text="click = place the point   u = undo   n = a food is not visible: next frame   Enter = save the scan   s = skip the scan   q = quit", anchor="w").pack(fill="x", padx=8, pady=(0, 6))
        self.canvas.bind("<Button-1>", self.on_click)
        root.bind("<Key>", self.on_key)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self.advance()

    # ---- flow
    def advance(self) -> None:
        self.k += 1
        if self.k >= len(self.tasks):
            self.title_var.set("Done.")
            self.status_var.set(f"{self.saved} scan(s) saved to {self.out}" + (f"; skipped: {', '.join(self.skipped)}" if self.skipped else ""))
            self.canvas.delete("all")
            self.root.after(800, self.root.destroy)
            return
        self.ann = Annotator(self.tasks[self.k])
        self.show()

    def show(self) -> None:
        from PIL import Image, ImageTk
        ann = self.ann
        c, t = ann.cand, ann.task
        img_path = t.scan_dir / "rgb" / f"{c['index']:06d}.jpg"
        self.image_ok = False                                                                    # no point can be placed and no scan saved until the right picture is on the screen
        try:
            img = Image.open(img_path).convert("RGB")
        except OSError as e:
            self.canvas.delete("all")
            self.status_var.set(f"cannot open {img_path}: {e}; press n for the next frame or s to skip")
            return
        if (img.width, img.height) != (c["w"], c["h"]):
            self.canvas.delete("all")
            self.status_var.set(f"{img_path.name} is {img.width} x {img.height} but frames.jsonl says {c['w']} x {c['h']}: not the picture of this frame; press n for the next frame or s to skip")
            return
        self.image_ok = True
        self.scale = min(1.0, self.max_w / img.width, self.max_h / img.height)
        shown = img.resize((max(1, round(img.width * self.scale)), max(1, round(img.height * self.scale)))) if self.scale < 1.0 else img
        self.photo = ImageTk.PhotoImage(shown)
        self.canvas.config(width=shown.width, height=shown.height)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")
        for (item, name), (x, y) in zip(t.foods, ann.points):
            cx, cy = x * self.scale, y * self.scale
            self.canvas.create_oval(cx - 7, cy - 7, cx + 7, cy + 7, outline="#ff2020", width=3)
            self.canvas.create_line(cx - 12, cy, cx + 12, cy, fill="#ff2020", width=2)
            self.canvas.create_line(cx, cy - 12, cx, cy + 12, fill="#ff2020", width=2)
            self.canvas.create_text(cx + 14, cy - 14, text=name or item, anchor="sw", fill="#ffff40", font=("TkDefaultFont", 14, "bold"))
        cur = ann.current
        what = "all points placed: press Enter to save (u to undo)" if cur is None else f"click on:  {cur[1] or cur[0]}   ({cur[0]})   point {len(ann.points) + 1} of {len(t.foods)}"
        self.title_var.set(f"scan {self.k + 1} of {len(self.tasks)}   {t.scan_folder}   frame {c['index']}" + (f" (rank {ann.rank})" if ann.rank else "") + f"\n{what}")
        self.status_var.set(ann.message)

    # ---- events
    def on_click(self, event) -> None:
        if self.ann is None or self.k >= len(self.tasks) or not self.image_ok:
            return
        self.ann.click(event.x / self.scale, event.y / self.scale)
        self.show()

    def on_key(self, event) -> None:
        if self.ann is None or self.k >= len(self.tasks):
            return
        key = getattr(event, "keysym", "")
        if key in ("u", "U", "BackSpace"):
            self.ann.undo()
        elif key in ("n", "N"):
            self.ann.next_frame()
        elif key in ("s", "S"):
            self.skipped.append(self.ann.task.scan_folder)
            self.advance()
            return
        elif key in ("Return", "KP_Enter"):
            if not self.image_ok:
                self.ann.message = "the picture of this frame is not on the screen: nothing can be saved (n = next frame, s = skip)"
            elif not self.ann.complete:
                self.ann.message = "not every food has a point yet"
            else:
                I.merge_scan_rows(self.out, self.ann.task.scan_folder, self.ann.rows())
                self.saved += 1
                self.advance()
                return
        elif key in ("q", "Q", "Escape"):
            self.quit()
            return
        self.show()

    def quit(self) -> None:
        self.root.destroy()


# ----------------------------------------------------------------------------------------------------------------------------
# Command line
# ----------------------------------------------------------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog="Run with --help-long for the full text.")
    ap.add_argument("session", type=Path, nargs="?", help="session folder with items.csv and scans.csv (and scans/ or --scans-root)")
    ap.add_argument("--scans-root", type=Path)
    ap.add_argument("--out", type=Path, help="default SESSION_DIR/regions.csv")
    ap.add_argument("--plate")
    ap.add_argument("--scan")
    ap.add_argument("--redo", action="store_true", help="show scans that already have a valid annotation too")
    ap.add_argument("--list", action="store_true", help="print the scans that would be shown and the frame each needs; open nothing")
    ap.add_argument("--check", action="store_true", help="validate regions.csv against the sheets and the scans; exit 1 if a valid scan has no valid annotation")
    ap.add_argument("--help-long", action="store_true")
    a = ap.parse_args(argv)
    if a.help_long:
        print(__doc__)
        return 0
    if a.session is None:
        ap.error("the session folder is required")
    session = a.session.resolve()
    scans_root = (a.scans_root or default_scans_root(session)).resolve()
    out = (a.out or session / "regions.csv").resolve()
    tasks, notes = build_plan(session, scans_root, out, a.plate, a.scan, a.redo)
    for n in notes:
        print("note:", n)
    if a.check:
        unusable = [n for n in notes if "frames" in n]                                                  # a scan that cannot be shown cannot be annotated: that is a problem, not a pass
        print(f"{len(tasks)} scan(s) without a valid annotation" + (f", {len(unusable)} scan(s) that cannot be shown (no usable frames.jsonl: see the notes above)" if unusable else "")
              if (tasks or unusable) else "every valid scan of a food plate has a valid annotation")
        for t in tasks:
            print(f"  {t.scan_folder} ({t.plate_id}, {t.mode}): {', '.join(n or i for i, n in t.foods)}")
        return 1 if (tasks or unusable) else 0
    if a.list:
        print(f"{len(tasks)} scan(s) to annotate; regions file {out}")
        for t in tasks:
            print(f"  {t.scan_folder} ({t.plate_id}, {t.mode}): frame {t.candidates[0]['index']} first; foods: " + ", ".join(f"{n or i} ({i})" for i, n in t.foods))
        return 0
    if not tasks:
        print(f"nothing to do: every valid scan of a food plate already has a valid annotation in {out} (--redo shows them again)")
        return 0
    import tkinter as tk
    try:
        root = tk.Tk()
    except tk.TclError as e:
        print(f"cannot open a window ({e}). Run this on the desktop (DISPLAY set), or type the file by hand: python3 {sys.argv[0]} --help-long")
        return 2
    root.title("A5 region annotation: one click per food")
    app = App(root, tasks, out)
    root.mainloop()
    print(f"{app.saved} scan(s) saved to {out}" + (f"; skipped {len(app.skipped)}: {', '.join(app.skipped)}" if app.skipped else ""))
    left, _ = build_plan(session, scans_root, out, a.plate, a.scan, False)
    if left:
        print(f"{len(left)} scan(s) still without a valid annotation (run the tool again)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
