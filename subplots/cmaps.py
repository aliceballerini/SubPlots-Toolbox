# amy/cmaps.py
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple, Optional

import numpy as np


def _cmaps_dir() -> Path:
    return Path(__file__).resolve().parent / "cmaps"


def list_cmaps() -> List[str]:
    d = _cmaps_dir()
    if not d.exists():
        return []
    return sorted([p.stem for p in d.glob("*.csv")])


def load_cmap_csv(name: str) -> np.ndarray:
    """
    Returns an (N,3) float array in [0,1].
    Accepts CSV with either:
      - 3 columns (r,g,b) with values in [0,1] or [0,255]
      - or 4 columns (idx,r,g,b) -> idx is ignored
    Also tolerates a header line.
    """
    d = _cmaps_dir()
    p = d / f"{name}.csv"

    # if missing, try reverse logic
    if not p.exists() and name.endswith("_r"):
        base = name[:-2]
        p2 = d / f"{base}.csv"
        if p2.exists():
            arr = load_cmap_csv(base)
            return arr[::-1].copy()

    if not p.exists():
        raise ValueError(f"Unknown cmap '{name}'. Available: {list_cmaps()}")

    # robust read: try skip header if present
    raw = p.read_text(encoding="utf-8", errors="ignore").strip().splitlines()
    # remove empty/comment lines
    rows = [r for r in raw if r.strip() and not r.strip().startswith("#")]

    # detect header: if first token isn't a number
    first = rows[0].split(",")[0].strip()
    skip = 1 if not _is_number(first) else 0

    arr = np.loadtxt(rows[skip:], delimiter=",", dtype=float)

    if arr.ndim == 1:
        arr = np.atleast_2d(arr)

    if arr.shape[1] == 4:  # idx + rgb
        arr = arr[:, 1:4]
    if arr.shape[1] != 3:
        raise ValueError(f"{p.name}: expected 3 (or 4) columns, got {arr.shape[1]}")

    # normalize to [0,1]
    mx = np.nanmax(arr) if arr.size else 0.0
    if mx > 1.0:
        arr = arr / 255.0

    arr = np.clip(arr, 0.0, 1.0)
    return arr


def as_vtk_table_uint8(name: str, n: int = 256) -> np.ndarray:
    """
    Returns (n,4) uint8 RGBA table suitable for vtkLookupTable.SetTableValue.
    If the CSV has a different length, it is resampled to n.
    """
    rgb = load_cmap_csv(name)  # (m,3) in [0,1]
    m = rgb.shape[0]
    if m == 0:
        raise ValueError(f"Colormap '{name}' is empty")

    if m != n:
        # linear resample
        x_old = np.linspace(0, 1, m)
        x_new = np.linspace(0, 1, n)
        rgb_rs = np.empty((n, 3), float)
        for c in range(3):
            rgb_rs[:, c] = np.interp(x_new, x_old, rgb[:, c])
        rgb = rgb_rs

    rgba = np.concatenate([rgb, np.ones((rgb.shape[0], 1), float)], axis=1)
    rgba_u8 = (rgba * 255.0 + 0.5).astype(np.uint8)
    return rgba_u8


def _is_number(s: str) -> bool:
    try:
        float(s)
        return True
    except Exception:
        return False
