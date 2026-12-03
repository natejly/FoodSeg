"""madima track: readers for the Madima23 dataset (docs/MADIMA23.md).  Standard library + numpy + PIL only.

The dataset directory is UNTRUSTED input: nothing in it is executed, np.load uses allow_pickle=False, the xlsx is parsed with zipfile + xml.etree, meshes with a
line parser, .rcm (an Autodesk ReCap zip) is only listed.  Pass the directory as an argument and run any script that reads it with ``python -I``.

Layout (root = the folder that holds ``MADIMA23 PUBLISHED``):
    <group>/MealNN/MEALNN_{GT_RECAP,INTELRS,LIDAR,STEREO,ZOE}/{40,60}/...      group = "Plastic Food" (Meal00-09) | "Real Food" (Meal10-19)
    Volume GT Meals _ MADIMA2023.xlsx   (MEAL_ID, FOOD, VOLUME; E column marks the first plastic / real row)

Facts this module encodes (all verified by eval.madima_inventory, not assumed):
  * LIDAR/<d>/real_depth.npy is float64 (768, 576, 3), the 3 channels identical, integers; real_depth == g(PNG gray level) for a fixed linear g per distance
    (x 3.243 at 40 cm, x 4.055 at 60 cm) and 0 where the PNG is below a threshold.  It is NOT documented as metric depth: see eval.madima_depth.
  * mask.png labels are defined by the details.txt NEXT TO IT and the label order differs between meals, distances and sensors: always parse, never assume.
  * a mask may be stored at 3024 x 4032 (Meal10/60) instead of 576 x 768: resized with nearest neighbour.
"""
from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = 200_000_000
PUBLISHED = "MADIMA23 PUBLISHED"
GROUPS = {"Plastic Food": "plastic", "Real Food": "real"}
DISTANCES = ("40", "60")
DEPTH_HW = (768, 576)


# ----------------------------------------------------------------------------------------------- layout
def published_dir(root) -> Path:
    root = Path(root)
    return root / PUBLISHED if (root / PUBLISHED).is_dir() else root


def list_meals(root) -> list[dict]:
    """[{meal: 'Meal07', group: 'plastic'|'real', dir: Path}] sorted by meal number."""
    pub = published_dir(root)
    out = []
    for gdir, g in GROUPS.items():
        for d in sorted((pub / gdir).glob("Meal[0-9][0-9]")):
            out.append({"meal": d.name, "group": g, "dir": d})
    return sorted(out, key=lambda m: m["meal"])


def _find_ci(d: Path, name: str) -> Path | None:
    """Case-insensitive file lookup in d (the dataset mixes details.txt / Details.txt)."""
    if not d.is_dir():
        return None
    for p in d.iterdir():
        if p.name.lower() == name.lower():
            return p
    return None


def lidar_dir(meal_dir: Path, dist: str) -> Path:
    return Path(meal_dir) / f"{Path(meal_dir).name.upper()}_LIDAR" / dist


def zoe_dir(meal_dir: Path, dist: str) -> Path:
    return Path(meal_dir) / f"{Path(meal_dir).name.upper()}_ZOE" / dist


def gt_dir(meal_dir: Path) -> Path:
    return Path(meal_dir) / f"{Path(meal_dir).name.upper()}_GT_RECAP"


def rgb_path(meal_dir: Path, dist: str) -> Path | None:
    """The iPhone RGB of a LiDAR view: LIDAR/<d>/image_1_original.png, or the other .png of that folder that is not the depth / mask (Meal01/40 has MEAL01_IMG_7141.png),
    or, when the LIDAR folder has none (Meal10/60), the ZOE folder's image_1_original.png (byte-identical to the LIDAR one wherever both exist: checked in the inventory)."""
    d = lidar_dir(meal_dir, dist)
    p = _find_ci(d, "image_1_original.png")
    if p is not None:
        return p
    cands = [q for q in sorted(d.glob("*.png")) if q.name.lower() not in ("image_1_original_depth.png", "mask.png")] if d.is_dir() else []
    if cands:
        return cands[0]
    return _find_ci(zoe_dir(meal_dir, dist), "image_1_original.png")


# ----------------------------------------------------------------------------------------------- details.txt
_LINE = re.compile(r"^\s*(\d+(?:\s*,\s*\d+)*)\s*[:\-]\s*(.*?)\s*$")


def norm_name(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9() ]", " ", s.lower())).strip()


def parse_details(text: str) -> dict[int, str]:
    """details.txt -> {label: lower-case name}.  Lines look like '1: tenderloin', '2,3: apple', '255: ref card', '0: Everything Else'.  Header lines ('mask:', 'mask.png - img1')
    and blank lines are ignored.  If a label occurs twice (two masks described in one file: STEREO) the FIRST description wins; callers that need mask2 read the second block themselves."""
    out: dict[int, str] = {}
    for ln in text.splitlines():
        m = _LINE.match(ln)
        if not m:
            continue
        name = norm_name(m.group(2))
        for lab in re.split(r"\s*,\s*", m.group(1)):
            out.setdefault(int(lab), name)
    return out


# ----------------------------------------------------------------------------------------------- xlsx (stdlib only)
_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def read_xlsx_rows(path) -> list[dict]:
    """First worksheet of an .xlsx as a list of {cell_ref: value} per row, strings resolved through sharedStrings.  No pickle, no formulas evaluated (cached values read)."""
    with zipfile.ZipFile(path) as z:
        ss = []
        if "xl/sharedStrings.xml" in z.namelist():
            ss = ["".join(t.text or "" for t in si.iter("{%s}t" % _NS["m"])) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", _NS)]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    rows = []
    for row in sheet.iter("{%s}row" % _NS["m"]):
        r = {}
        for c in row.findall("m:c", _NS):
            v = c.find("m:v", _NS)
            if v is None or v.text is None:
                continue
            r[re.sub(r"\d+", "", c.get("r"))] = ss[int(v.text)] if c.get("t") == "s" else v.text
        rows.append(r)
    return rows


def read_volume_gt(path) -> list[dict]:
    """Volume GT Meals xlsx -> [{meal, food, volume_ml, group}] (column A meal id, B food, C volume; E: 'PLASTIC FOOD' / 'REAL FOOD' on the first row of each block).  Units are not stated
    in the file; the values are consistent with cm^3 (= mL) against the cm-scaled meshes (inventory)."""
    rows = read_xlsx_rows(path)
    out = []
    group = None
    for r in rows[1:]:
        e = r.get("E", "").strip().upper()
        if e.startswith("PLASTIC"):
            group = "plastic"
        elif e.startswith("REAL"):
            group = "real"
        if "A" not in r or "C" not in r:
            continue
        out.append({"meal": r["A"].strip(), "food": r.get("B", "").strip(), "volume_ml": float(r["C"]), "group": group})
    return out


# ----------------------------------------------------------------------------------------------- obj meshes
def parse_obj(path) -> dict:
    """Wavefront obj -> {v (n,3) float64, f (m,3) int64 triangulated fan, vt (k,2) or None, ft (m,3) or None}.  Only v / vt / f lines are read; materials are not opened."""
    v, vt, f, ft = [], [], [], []
    with open(path, "r", errors="replace") as fh:
        for ln in fh:
            if ln.startswith("v "):
                v.append([float(x) for x in ln.split()[1:4]])
            elif ln.startswith("vt "):
                vt.append([float(x) for x in ln.split()[1:3]])
            elif ln.startswith("f "):
                toks = [t.split("/") for t in ln.split()[1:]]
                vi = [int(t[0]) for t in toks]
                ti = [int(t[1]) if len(t) > 1 and t[1] else 0 for t in toks]
                nv = len(v)
                vi = [i - 1 if i > 0 else nv + i for i in vi]
                for k in range(1, len(vi) - 1):
                    f.append([vi[0], vi[k], vi[k + 1]])
                    ft.append([ti[0] - 1, ti[k] - 1, ti[k + 1] - 1])
    f = np.array(f, np.int64).reshape(-1, 3)
    return {"v": np.array(v, np.float64).reshape(-1, 3), "f": f,
            "vt": np.array(vt, np.float64).reshape(-1, 2) if vt else None, "ft": np.array(ft, np.int64).reshape(-1, 3) if vt and ft else None}


def mesh_stats(v: np.ndarray, f: np.ndarray) -> dict:
    """Bounding box, area, divergence volume (origin-dependent for open meshes) and the number of boundary edges."""
    tri = v[f]
    cr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    sv = float(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6.0)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return {"n_vertices": int(len(v)), "n_faces": int(len(f)), "bbox_lo": v.min(0).round(3).tolist(), "bbox_hi": v.max(0).round(3).tolist(),
            "area_cm2": float(0.5 * np.linalg.norm(cr, axis=1).sum()), "signed_volume": sv, "open_edges": int((cnt == 1).sum()), "nonmanifold_edges": int((cnt > 2).sum())}


def cap_volume(v: np.ndarray, f: np.ndarray, z0: float) -> float:
    """Volume between a z-up surface and the plane z = z0: sum over triangles of the signed projected area times (mean z - z0).  Exact for a closed-above surface whose boundary
    lies on z0; for overhangs the projected areas of the underside cancel the top."""
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    return float((0.5 * n[:, 2] * (tri[:, :, 2].mean(1) - z0)).sum())


def meal_meshes(meal_dir: Path) -> dict:
    """{'scaled': Path or None, 'items': {folder_suffix: Path}} for GT_RECAP: each item folder holds one .obj (whole meal = the 'Scaled' folder, possibly nested one level)."""
    g = gt_dir(meal_dir)
    items, scaled = {}, None
    if not g.is_dir():
        return {"scaled": None, "items": {}}
    for d in sorted(p for p in g.iterdir() if p.is_dir()):
        objs = sorted(d.glob("*.obj")) or sorted(d.glob("*/*.obj"))
        if not objs:
            continue
        suffix = re.sub(r"^meal\d\d_?", "", d.name, flags=re.I)
        if suffix.lower() == "scaled":
            scaled = objs[0]
        else:
            items[suffix] = objs[0]
    return {"scaled": scaled, "items": items}


# ----------------------------------------------------------------------------------------------- LiDAR view
def _resize_label(m: np.ndarray, hw: tuple[int, int]) -> np.ndarray:
    if m.shape == hw:
        return m
    return np.asarray(Image.fromarray(m).resize((hw[1], hw[0]), Image.NEAREST))


def load_lidar(meal_dir: Path, dist: str) -> dict:
    """One LiDAR view: {rgb (H,W,3) uint8 or None, depth (H,W) float64 (real_depth.npy channel 0), channels_equal, gray (H,W) uint8 PNG or None, mask (H,W) uint8 resized to the
    depth grid, mask_native_shape, labels {int: name} from details.txt, files {...}}.  No unit conversion is applied here."""
    d = lidar_dir(meal_dir, dist)
    arr = np.load(d / "real_depth.npy", allow_pickle=False)
    assert arr.ndim == 3 and arr.shape[2] == 3, arr.shape
    depth = arr[..., 0].astype(np.float64)
    hw = depth.shape
    mk = np.asarray(Image.open(d / "mask.png"))
    if mk.ndim == 3:
        mk = mk[..., 0]
    rp = rgb_path(meal_dir, dist)
    rgb = np.asarray(Image.open(rp).convert("RGB")) if rp else None
    gp = _find_ci(d, "image_1_original_depth.png")
    gray = np.asarray(Image.open(gp).convert("L")) if gp else None
    dp = _find_ci(d, "details.txt")
    labels = parse_details(dp.read_text(errors="replace")) if dp else {}
    labels_source = "lidar"
    present = {int(x) for x in np.unique(mk) if int(x) not in (0, 255)}
    if not present <= {k for k in labels if k not in (0, 255)}:
        # the LiDAR details.txt does not describe the labels its own mask contains (Meal12/40: '0: couscous, 1: falafel' for a {0,1,2} mask): the ZOE folder holds the SAME RGB with its own
        # mask + details; use its description if that one is consistent with this mask.
        zp = _find_ci(zoe_dir(meal_dir, dist), "details.txt")
        zl = parse_details(zp.read_text(errors="replace")) if zp else {}
        if present <= {k for k in zl if k not in (0, 255)}:
            labels, labels_source = zl, "zoe"
    return {"rgb": rgb, "depth": depth, "channels_equal": bool(np.array_equal(arr[..., 0], arr[..., 1]) and np.array_equal(arr[..., 1], arr[..., 2])), "gray": gray,
            "mask": _resize_label(mk.astype(np.uint8), hw), "mask_native_shape": tuple(mk.shape), "labels": labels, "labels_source": labels_source,
            "files": {"rgb": str(rp) if rp else None, "depth_png": str(gp) if gp else None, "details": str(dp) if dp else None}}


def item_masks(view: dict) -> dict[str, np.ndarray]:
    """{item name: bool mask} for every label except 0 (background) and 255 (reference card); labels without a details line are named 'label<k>'."""
    out = {}
    for lab in np.unique(view["mask"]):
        lab = int(lab)
        if lab in (0, 255):
            continue
        name = view["labels"].get(lab, f"label{lab}")
        out[name] = view["mask"] == lab
    return out
