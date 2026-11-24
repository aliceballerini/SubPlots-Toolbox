#!/usr/bin/env python3
"""
amy_plot.py 

Renders 2.5D visualisations of amygdala subregions from normalised
polygon templates (.npz) and per-region scalar values (.csv). Supports two
official presets (light, dark) and full manual parameter control via CLI
flags. If --vmin/--vmax are omitted, the colormap range is auto-computed
from --values_csv: symmetric around zero when the data crosses zero (so the
diverging colormap stays centered at zero), or the literal data range when
the data is single-sign (e.g. raw volumes).

Usage:
    amy-plot --preset light --cmap RdBu_r \\
               --values_csv examples/amy_values.csv --out out/amy_light.png
"""

from __future__ import annotations

import argparse
import csv
import os
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# Matplotlib (used only for colorbar rendering)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import colors, colormaps


# ----------------------------
# Utilities
# ----------------------------

def resolve_path(p: str, must_exist: bool = False) -> str:
    """
    Resolve a path relative to cwd, script location, or repo root.
    If must_exist=True, raises FileNotFoundError with a clear message
    if the file cannot be found anywhere.
    """
    p = os.path.expanduser(p)
    if os.path.isabs(p) and os.path.exists(p):
        return p
    if os.path.exists(p):
        return os.path.abspath(p)

    here = os.path.dirname(os.path.abspath(__file__))
    cand = os.path.abspath(os.path.join(here, p))
    if os.path.exists(cand):
        return cand

    repo = os.path.abspath(os.path.join(here, "..", ".."))
    cand = os.path.abspath(os.path.join(repo, p))
    if os.path.exists(cand):
        return cand

    cand = os.path.abspath(os.path.join(repo, "examples", os.path.basename(p)))
    if os.path.exists(cand):
        return cand

    resolved = os.path.abspath(p)
    if must_exist:
        raise FileNotFoundError(
            f"File not found: '{p}'\n"
            f"  Looked in: cwd, {here}, {repo}, {repo}/examples"
        )
    return resolved


def normalize_region_name(s: str) -> str:
    s = (s or "").strip().lower()
    s = s.replace("-", "_").replace(" ", "_")
    if s.endswith("_xy"):
        s = s[:-3]
    return s


def normalize_hemi(s: str) -> Optional[str]:
    s = (s or "").strip().lower()
    if s in ("lh", "left", "l"):
        return "lh"
    if s in ("rh", "right", "r"):
        return "rh"
    return None


def ensure_closed(poly: np.ndarray) -> np.ndarray:
    poly = np.asarray(poly, dtype=float)
    if poly.ndim != 2 or poly.shape[1] != 2 or poly.shape[0] < 3:
        return poly
    if np.allclose(poly[0], poly[-1]):
        return poly
    return np.vstack([poly, poly[0]])


def remove_consecutive_duplicates(poly: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    poly = np.asarray(poly, dtype=float)
    if poly.shape[0] < 2:
        return poly
    keep = [0]
    for i in range(1, poly.shape[0]):
        if np.linalg.norm(poly[i] - poly[keep[-1]]) > eps:
            keep.append(i)
    return poly[keep]


def xy_to_pixels(poly_xy: np.ndarray, size: int, pad: int) -> List[Tuple[int, int]]:
    poly_xy = np.asarray(poly_xy, dtype=float)
    x = poly_xy[:, 0]
    y = poly_xy[:, 1]
    x_px = pad + (x + 0.5) * (size - 2 * pad)
    y_px = pad + (0.5 - y) * (size - 2 * pad)  # flip y so +y is up
    pts = np.stack([x_px, y_px], axis=1)
    pts = np.round(pts).astype(int)
    return [(int(a), int(b)) for a, b in pts]


def poly_to_mask(poly_px: List[Tuple[int, int]], size: int) -> np.ndarray:
    img = Image.new("L", (size, size), 0)
    dr = ImageDraw.Draw(img)
    dr.polygon(poly_px, fill=255)
    return np.array(img, dtype=np.uint8)


def rasterize_labels(
    outline_px: List[Tuple[int, int]],
    region_polys_px: Dict[str, List[Tuple[int, int]]],
    size: int,
    region_order: List[str],
) -> Tuple[np.ndarray, np.ndarray]:
    mask = poly_to_mask(outline_px, size=size).astype(np.uint8)
    labels = np.zeros((size, size), dtype=np.int32)

    for idx, name in enumerate(region_order, start=1):
        if name not in region_polys_px:
            continue
        rmask = poly_to_mask(region_polys_px[name], size=size).astype(bool)
        rmask = rmask & (mask > 0)
        labels[rmask] = idx

    labels[mask == 0] = 0
    return mask, labels


def compute_edges_from_labels(labels: np.ndarray) -> np.ndarray:
    lab = labels
    edges = np.zeros(lab.shape, dtype=bool)
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        nb = np.roll(lab, shift=(dy, dx), axis=(0, 1))
        edges |= (lab != nb) & (lab > 0) & (nb > 0)
    return edges


def compute_outline_from_mask(mask_u8: np.ndarray) -> np.ndarray:
    m = mask_u8 > 0
    img = Image.fromarray(m.astype(np.uint8) * 255)
    er = img.filter(ImageFilter.MinFilter(size=3))  # erosion
    er = (np.array(er) > 0)
    return m & (~er)


def dilate_binary(mask: np.ndarray, radius: int) -> np.ndarray:
    if radius <= 0:
        return mask.astype(bool)
    img = Image.fromarray(mask.astype(np.uint8) * 255)
    k = 2 * radius + 1
    img = img.filter(ImageFilter.MaxFilter(size=k))
    return (np.array(img) > 0)


def make_shadow(mask_u8: np.ndarray, dx: int, dy: int, blur: int, alpha: int) -> Image.Image:
    m = Image.fromarray(mask_u8)
    sh = m.filter(ImageFilter.GaussianBlur(radius=blur))
    sh_np = np.array(sh, dtype=np.float32)
    sh_np = np.clip(sh_np / 255.0 * alpha, 0, 255).astype(np.uint8)
    sh_rgba = Image.new("RGBA", m.size, (0, 0, 0, 0))
    sh_rgba.putalpha(Image.fromarray(sh_np))
    return sh_rgba.transform(
        sh_rgba.size,
        Image.AFFINE,
        (1, 0, dx, 0, 1, dy),
        resample=Image.BILINEAR,
    )


def make_illum_map(size: int, light_dir: Tuple[float, float], dome_strength: float = 0.35) -> np.ndarray:
    H = W = size
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    x = (xx / (W - 1)) * 2 - 1
    y = (yy / (H - 1)) * 2 - 1

    lx, ly = light_dir
    # directional component (0..1)
    dirv = -(x * lx + y * ly)
    dirv = (dirv - dirv.min()) / (dirv.max() - dirv.min() + 1e-9)

    # dome component (center brighter): 0..1
    r2 = x * x + y * y
    dome = 1.0 - np.clip(r2 / (r2.max() + 1e-9), 0.0, 1.0)

    illum = (1.0 - dome_strength) * dirv + dome_strength * dome
    illum = np.clip(illum, 0.0, 1.0)
    return illum.astype(np.float32)


def make_pill_base(mask_u8: np.ndarray, base_gray: int, light_strength: float, illum: np.ndarray) -> Image.Image:
    H, W = mask_u8.shape
    base = np.full((H, W), float(base_gray), dtype=np.float32)
    shade = (illum - 0.5) * (light_strength * 2.0) * 255.0
    val = np.clip(base + shade, 0, 255).astype(np.uint8)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[..., 0] = val
    rgba[..., 1] = val
    rgba[..., 2] = val
    rgba[..., 3] = mask_u8
    return Image.fromarray(rgba)


def colorize_regions_opaque(
    labels: np.ndarray,
    values_by_region: Dict[str, float],
    region_order: List[str],
    cmap_name: str,
    vmin: float,
    vmax: float,
    mask_u8: np.ndarray,
) -> Image.Image:
    H, W = labels.shape
    overlay = np.zeros((H, W, 4), dtype=np.uint8)
    cmap = colormaps.get_cmap(cmap_name)
    norm = colors.Normalize(vmin=vmin, vmax=vmax, clip=True)

    name_to_id = {name: i + 1 for i, name in enumerate(region_order)}

    for name, val in values_by_region.items():
        name = normalize_region_name(name)
        if name not in name_to_id:
            continue
        rid = name_to_id[name]
        m = (labels == rid) & (mask_u8 > 0)
        if not np.any(m):
            continue
        r, g, b, _ = cmap(norm(val))
        rgb = (np.array([r, g, b]) * 255).astype(np.uint8)
        overlay[m, 0] = rgb[0]
        overlay[m, 1] = rgb[1]
        overlay[m, 2] = rgb[2]
        overlay[m, 3] = 255  # IMPORTANT: fully opaque

    return Image.fromarray(overlay)


def apply_shading_to_colors_geom(
    color_rgba: Image.Image,
    mask_u8: np.ndarray,
    illum: np.ndarray,
    strength: float = 0.55,
) -> Image.Image:
    col = np.array(color_rgba).astype(np.float32) / 255.0
    f = float(np.clip(strength, 0.0, 1.0))

    lum = illum[..., None]  # [H,W,1] in 0..1
    # Map illum around 1.0 (keep midtones stable)
    factor = (1.0 - f) + f * lum

    out = col.copy()
    out[..., :3] = out[..., :3] * factor
    out[..., 3] = col[..., 3]
    out = np.clip(out * 255.0, 0, 255).astype(np.uint8)
    out[..., 3] = np.where(mask_u8 > 0, out[..., 3], 0)
    return Image.fromarray(out)


def render_colorbar_png(
    cmap_name: str,
    vmin: float,
    vmax: float,
    width: int,
    height: int,
    ticks: int = 5,
) -> Image.Image:
    fig = plt.figure(figsize=(width / 200, height / 200), dpi=200)
    ax = fig.add_axes([0.08, 0.35, 0.84, 0.35])
    norm = colors.Normalize(vmin=vmin, vmax=vmax)
    cb = matplotlib.colorbar.ColorbarBase(
        ax, cmap=colormaps.get_cmap(cmap_name), norm=norm, orientation="horizontal"
    )
    cb.set_ticks(np.linspace(vmin, vmax, ticks))
    cb.outline.set_linewidth(0.8)
    cb.ax.tick_params(labelsize=8, length=2)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor((1, 1, 1, 0))

    fig.canvas.draw()
    w, h = fig.canvas.get_width_height()
    img = np.frombuffer(fig.canvas.buffer_rgba(), dtype=np.uint8).reshape(h, w, 4).copy()
    plt.close(fig)
    return Image.fromarray(img)


def parse_rgb_triplet(s: str, arg_name: str) -> Tuple[int, int, int]:
    parts = [p.strip() for p in (s or "").split(",")]
    if len(parts) != 3:
        raise SystemExit(f"{arg_name} must be 'R,G,B'")
    rgb = tuple(int(x) for x in parts)
    for x in rgb:
        if x < 0 or x > 255:
            raise SystemExit(f"{arg_name} values must be in [0..255]")
    return rgb  # type: ignore[return-value]


# ----------------------------
# NPZ loading
# ----------------------------

@dataclass
class SignatureNPZ:
    outline_xy: np.ndarray
    regions_xy: Dict[str, np.ndarray]
    region_order: List[str]


def load_signature_npz(npz_path: str, explicit_order: Optional[List[str]] = None) -> SignatureNPZ:
    npz_path = resolve_path(npz_path, must_exist=True)
    d = np.load(npz_path, allow_pickle=True)

    if "outline_xy" not in d:
        raise RuntimeError(f"{npz_path}: missing key 'outline_xy'")

    outline = d["outline_xy"].astype(float)

    regions: Dict[str, np.ndarray] = {}
    for k in d.files:
        if k.endswith("_xy") and k != "outline_xy":
            name = normalize_region_name(k[:-3])
            regions[name] = d[k].astype(float)

    if explicit_order is not None:
        order = [normalize_region_name(n) for n in explicit_order if normalize_region_name(n) in regions]
    else:
        pref = [
            "lateral",
            "basal",
            "accessory_basal",
            "paralaminar",
            "central",
            "medial",
            "cortical",
            "anterior_amygdaloid",
            "corticoamygdaloid",
        ]
        order = [n for n in pref if n in regions] + [n for n in sorted(regions) if n not in pref]

    return SignatureNPZ(outline_xy=outline, regions_xy=regions, region_order=order)


# ----------------------------
# Values CSV
# ----------------------------

def load_values_csv_by_hemi(csv_path: str) -> Tuple[Dict[str, float], Dict[str, float]]:
    """
    Returns (values_lh, values_rh).
    Accepts:
      - region,value                  -> applied to both hemispheres
      - hemi,region,value             -> split per hemi
    """
    csv_path = resolve_path(csv_path, must_exist=True)
    values_lh: Dict[str, float] = {}
    values_rh: Dict[str, float] = {}

    with open(csv_path, "r", newline="") as f:
        rdr = csv.DictReader(f)
        if not rdr.fieldnames:
            return values_lh, values_rh

        cols = [c.strip().lower() for c in rdr.fieldnames]
        has_hemi = "hemi" in cols

        skipped_hemi = 0
        for row in rdr:
            # Normalize keys once so header casing (e.g. "HeMi", "REGION") never
            # causes a row to be silently dropped further down.
            row = {(k or "").strip().lower(): v for k, v in row.items()}

            region = row.get("region")
            value = row.get("value")
            hemi = row.get("hemi")

            if region is None or value is None:
                continue

            region = normalize_region_name(region)
            try:
                v = float(value)
            except ValueError:
                continue

            if has_hemi:
                h = normalize_hemi(hemi or "")
                if h == "lh":
                    values_lh[region] = v
                elif h == "rh":
                    values_rh[region] = v
                else:
                    skipped_hemi += 1
                    continue
            else:
                values_lh[region] = v
                values_rh[region] = v

    if skipped_hemi:
        print(f"[WARN] {skipped_hemi} row(s) in {csv_path} skipped: unrecognized "
              f"'hemi' value (expected one of lh/rh/left/right/l/r).")

    return values_lh, values_rh


# ----------------------------
# Main render
# ----------------------------

def render_one_hemi(
    sig: SignatureNPZ,
    values: Optional[Dict[str, float]],
    cmap_name: str,
    vmin: float,
    vmax: float,
    size: int,
    pad: int,
    supersample: int,
    base_gray: int,
    light_strength: float,
    dome_strength: float,
    shadow_dx: int,
    shadow_dy: int,
    shadow_blur: int,
    shadow_alpha: int,
    edges_width: int,
    edges_alpha: int,
    edges_rgb: Tuple[int, int, int],
    edges_include_outline: bool,
    shade_mode: str,
    shade_strength: float,
) -> Image.Image:
    S = int(size * supersample)
    P = int(pad * supersample)

    outline = ensure_closed(remove_consecutive_duplicates(sig.outline_xy))
    outline_px = xy_to_pixels(outline, size=S, pad=P)

    region_polys_px: Dict[str, List[Tuple[int, int]]] = {}
    for name in sig.region_order:
        if name not in sig.regions_xy:
            continue
        poly = ensure_closed(remove_consecutive_duplicates(sig.regions_xy[name]))
        region_polys_px[name] = xy_to_pixels(poly, size=S, pad=P)

    mask_u8, labels = rasterize_labels(
        outline_px=outline_px,
        region_polys_px=region_polys_px,
        size=S,
        region_order=sig.region_order,
    )

    # geometric illumination map (base_gray-independent)
    illum = make_illum_map(size=S, light_dir=(1.0, 1.0), dome_strength=float(dome_strength))

    # pill + shadow
    pill = make_pill_base(mask_u8=mask_u8, base_gray=int(base_gray), light_strength=float(light_strength), illum=illum)

    shadow = make_shadow(
        mask_u8=mask_u8,
        dx=int(shadow_dx * supersample),
        dy=int(shadow_dy * supersample),
        blur=int(shadow_blur * supersample),
        alpha=int(shadow_alpha),
    )

    # edges (optional) - LAST layer
    if edges_alpha > 0 and edges_width > 0:
        inner = compute_edges_from_labels(labels)
        if edges_include_outline:
            outer = compute_outline_from_mask(mask_u8)
            edges_bin = inner | outer
        else:
            edges_bin = inner

        edges_bin = dilate_binary(edges_bin, radius=max(0, int(round(edges_width * supersample / 2))))
        edges_layer = np.zeros((S, S, 4), dtype=np.uint8)
        a = int(np.clip(edges_alpha, 0, 255))
        edges_layer[edges_bin, 0] = edges_rgb[0]
        edges_layer[edges_bin, 1] = edges_rgb[1]
        edges_layer[edges_bin, 2] = edges_rgb[2]
        edges_layer[edges_bin, 3] = a
        edges_img = Image.fromarray(edges_layer)
    else:
        edges_img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # compose: pill -> colormap -> shading -> edges
    canvas = Image.new("RGBA", (S, S), (255, 255, 255, 255))
    canvas = Image.alpha_composite(canvas, shadow)
    canvas = Image.alpha_composite(canvas, pill)

    if values and len(values) > 0:
        col = colorize_regions_opaque(labels, values, sig.region_order, cmap_name, vmin, vmax, mask_u8)
        if shade_mode == "on_data":
            col = apply_shading_to_colors_geom(col, mask_u8=mask_u8, illum=illum, strength=float(shade_strength))
        canvas = Image.alpha_composite(canvas, col)

    canvas = Image.alpha_composite(canvas, edges_img)

    if supersample > 1:
        canvas = canvas.resize((size, size), resample=Image.LANCZOS)

    return canvas.convert("RGBA")


def main():
    # ----------------------------
    # Official presets
    # ----------------------------
    _HERE = os.path.dirname(os.path.abspath(__file__))
    _SIG_DIR = os.path.join(_HERE, "..", "data", "templates", "signature")

    PRESETS = {
        "light": dict(
            npz_lh=os.path.join(_SIG_DIR, "signature_amy_lh_norm.npz"),
            npz_rh=os.path.join(_SIG_DIR, "signature_amy_rh_norm.npz"),
            size=2200, pad=140, supersample=2,
            base_gray=250, light_strength=0.055, dome_strength=0.35,
            shadow_dx=22, shadow_dy=26, shadow_blur=30, shadow_alpha=50,
            shade_mode="on_data", shade_strength=0.10,
            edges_width=1, edges_alpha=45, edges_color="dark",
        ),
        "dark": dict(
            npz_lh=os.path.join(_SIG_DIR, "signature_amy_lh_norm.npz"),
            npz_rh=os.path.join(_SIG_DIR, "signature_amy_rh_norm.npz"),
            size=2200, pad=140, supersample=2,
            base_gray=50, light_strength=0.055, dome_strength=0.35,
            shadow_dx=22, shadow_dy=26, shadow_blur=30, shadow_alpha=50,
            shade_mode="on_data", shade_strength=0.10,
            edges_width=1, edges_alpha=45, edges_color="light",
        ),
    }

    # fallback defaults (used when no preset is given)
    FALLBACK = dict(
        npz_lh=None, npz_rh=None,
        size=2200, pad=140, supersample=2,
        base_gray=250, light_strength=0.055, dome_strength=0.35,
        shadow_dx=22, shadow_dy=26, shadow_blur=30, shadow_alpha=50,
        shade_mode="on_data", shade_strength=0.10,
        edges_width=2, edges_alpha=90, edges_color="light",
    )

    ap = argparse.ArgumentParser(
        prog="amy-plot",
        usage="%(prog)s --preset {light,dark} --values_csv CSV --out PNG [options]",
        description="Amygdala nuclei: 2.5D figure (left + right hemisphere) "
                    "from a CSV of region-wise values.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
regions:
  lateral, basal, accessory_basal, paralaminar, central, medial,
  cortical, anterior_amygdaloid, corticoamygdaloid

examples:
  amy-plot --preset light --cmap RdBu_r --values_csv examples/amy_values.csv --out out/amy_light.png
  amy-plot --preset dark --cmap RdBu_r --vmin -2 --vmax 2 \\
      --values_csv examples/amy_values.csv --out out/amy_dark.png
""",
    )

    # ---- main options ----
    main_opts = ap.add_argument_group("main options")
    main_opts.add_argument(
        "--preset", default=None, choices=["light", "dark"],
        help="Official style; loads the built-in templates. Any option below overrides it.")
    main_opts.add_argument(
        "--values_csv", default=None, metavar="CSV",
        help="Input CSV with columns hemi, region, value. Regions not listed stay grey.")
    main_opts.add_argument("--out", default=None, metavar="PNG", help="Output PNG file (required).")
    main_opts.add_argument("--cmap", default=None, metavar="NAME",
                           help="Matplotlib colormap (default: RdBu_r).")
    main_opts.add_argument("--vmin", type=float, default=None,
                           help="Lower colormap limit (use together with --vmax).")
    main_opts.add_argument("--vmax", type=float, default=None,
                           help="Upper colormap limit. If both are omitted: symmetric around 0 "
                                "when values cross zero, otherwise the data min-max.")
    cb = main_opts.add_mutually_exclusive_group()
    cb.add_argument("--colorbar", dest="colorbar", action="store_true",
                    help="Draw the colorbar (default).")
    cb.add_argument("--no-colorbar", dest="colorbar", action="store_false",
                    help="Omit the colorbar.")
    ap.set_defaults(colorbar=True)

    # ---- appearance (advanced) ----
    adv = ap.add_argument_group(
        "appearance (advanced)",
        "Defaults come from --preset (light / dark). Edge options may have no visible "
        "effect with the light preset.")
    adv.add_argument("--npz_lh", default=None, metavar="NPZ", help="Custom left-hemisphere template.")
    adv.add_argument("--npz_rh", default=None, metavar="NPZ", help="Custom right-hemisphere template.")
    adv.add_argument("--size", type=int, default=None, metavar="PX",
                     help="Size of each hemisphere in pixels (2200).")
    adv.add_argument("--pad", type=int, default=None, metavar="PX", help="Margin around each hemisphere (140).")
    adv.add_argument("--supersample", type=int, default=None, metavar="N",
                     help="Supersampling factor for smoother boundaries (2).")
    adv.add_argument("--base_gray", type=int, default=None, metavar="0-255",
                     help="Gray level of the template (250 / 50).")
    adv.add_argument("--light_strength", type=float, default=None, metavar="F",
                     help="Shading of the gray template (0.055).")
    adv.add_argument("--dome_strength", type=float, default=None, metavar="0-1",
                     help="Weight of central vs directional light (0.35).")
    adv.add_argument("--shade_mode", type=str, default=None, choices=["on_data", "off"],
                     help="Shade the coloured regions or not (on_data).")
    adv.add_argument("--shade_strength", type=float, default=None, metavar="F",
                     help="Shading of the coloured regions (0.10).")
    adv.add_argument("--shadow_dx", type=int, default=None, metavar="PX", help="Shadow x offset (22).")
    adv.add_argument("--shadow_dy", type=int, default=None, metavar="PX", help="Shadow y offset (26).")
    adv.add_argument("--shadow_blur", type=int, default=None, metavar="PX", help="Shadow blur radius (30).")
    adv.add_argument("--shadow_alpha", type=int, default=None, metavar="0-255", help="Shadow opacity (50).")
    adv.add_argument("--edges_color", type=str, default=None,
                     choices=["light", "dark", "custom", "none"],
                     help="Edge colour (dark / light).")
    adv.add_argument("--edges_rgb", type=str, default="190,190,190", metavar="R,G,B",
                     help="Edge colour when --edges_color custom.")
    adv.add_argument("--edges_width", type=int, default=None, metavar="PX", help="Edge width (1).")
    adv.add_argument("--edges_alpha", type=int, default=None, metavar="0-255", help="Edge opacity (45).")
    adv.add_argument("--edges_include_outline", action="store_true",
                     help="Also draw the outer amygdala boundary.")

    args = ap.parse_args()

    # ----------------------------
    # Resolve: preset -> fallback -> explicit CLI override
    # ----------------------------
    base = FALLBACK.copy()
    if args.preset:
        base.update(PRESETS[args.preset])

    def resolve(attr, cast=None):
        """Return explicit CLI value if provided, else base default."""
        v = getattr(args, attr)
        if v is not None:
            return cast(v) if cast else v
        return base.get(attr)

    npz_lh         = resolve("npz_lh")
    npz_rh         = resolve("npz_rh")
    size           = resolve("size", int)
    pad            = resolve("pad", int)
    supersample    = resolve("supersample", int)
    base_gray      = resolve("base_gray", int)
    light_strength = resolve("light_strength", float)
    dome_strength  = resolve("dome_strength", float)
    shadow_dx      = resolve("shadow_dx", int)
    shadow_dy      = resolve("shadow_dy", int)
    shadow_blur    = resolve("shadow_blur", int)
    shadow_alpha   = resolve("shadow_alpha", int)
    shade_mode     = resolve("shade_mode")
    shade_strength = resolve("shade_strength", float)
    edges_width    = resolve("edges_width", int)
    edges_alpha_raw= resolve("edges_alpha", int)
    edges_color    = resolve("edges_color")
    cmap_name      = resolve("cmap") or "RdBu_r"
    vmin           = resolve("vmin", float)
    vmax           = resolve("vmax", float)

    # ----------------------------
    # Validate (I/O)
    # ----------------------------
    if npz_lh is None or npz_rh is None:
        raise SystemExit(
            "[ERROR] --npz_lh and --npz_rh are required unless --preset is used.\n"
            "  Tip: use --preset light or --preset dark to load built-in templates automatically."
        )

    if args.out is None:
        raise SystemExit("[ERROR] --out is required. Specify the output PNG path, e.g. --out out/amy_light.png")

    # ----------------------------
    # Load values CSV early (needed to auto-compute vmin/vmax below)
    # ----------------------------
    values_lh: Optional[Dict[str, float]] = None
    values_rh: Optional[Dict[str, float]] = None
    if args.values_csv:
        vl, vr = load_values_csv_by_hemi(args.values_csv)
        values_lh, values_rh = vl, vr

    # ----------------------------
    # vmin/vmax: explicit CLI values always win. If neither is given, the
    # range is computed from the input data: symmetric around zero when the
    # data cross zero, literal min-max otherwise (see below).
    # Suggested by S. Lariviere.
    # ----------------------------
    if (vmin is None) != (vmax is None):
        raise SystemExit(
            "[ERROR] --vmin and --vmax must be provided together, or omitted together "
            "to compute the range automatically from --values_csv."
        )

    if vmin is None and vmax is None:
        all_vals = list((values_lh or {}).values()) + list((values_rh or {}).values())
        if not all_vals:
            raise SystemExit(
                "[ERROR] --vmin/--vmax were not provided and there is no --values_csv to infer them from.\n"
                "  Either pass --vmin/--vmax explicitly, or provide --values_csv so the range can be "
                "computed automatically."
            )
        arr = np.asarray(all_vals, dtype=float)
        data_min = float(np.nanmin(arr))
        data_max = float(np.nanmax(arr))
        if not np.isfinite(data_min) or not np.isfinite(data_max) or data_min == data_max:
            raise SystemExit(
                "[ERROR] Could not infer a valid vmin/vmax range from --values_csv "
                "(constant or non-finite data). Pass --vmin/--vmax explicitly instead."
            )
        if data_min < 0 < data_max:
            # Data crosses zero (e.g. z-scores, effect sizes): use a symmetric range
            # so the diverging colormap's white point sits exactly at zero.
            max_abs = max(abs(data_min), abs(data_max))
            vmin, vmax = -max_abs, max_abs
            print(f"[INFO] --vmin/--vmax not provided: data crosses zero, auto-computed "
                  f"symmetric range [{vmin:.4g}, {vmax:.4g}] from data.")
        else:
            # Data is single-sign (e.g. raw volumes in mm^3): a symmetric range around
            # zero would waste half the colormap, so use the literal data range instead.
            vmin, vmax = data_min, data_max
            print(f"[INFO] --vmin/--vmax not provided: data does not cross zero, "
                  f"auto-computed literal range [{vmin:.4g}, {vmax:.4g}] from data.")

    if vmin >= vmax:
        raise SystemExit(f"[ERROR] --vmin ({vmin}) must be less than --vmax ({vmax})")

    # decide edges color
    if edges_color == "none" or edges_alpha_raw <= 0 or edges_width <= 0:
        edges_rgb = (0, 0, 0)
        edges_alpha = 0
    else:
        if edges_color == "light":
            edges_rgb = (190, 190, 190)
        elif edges_color == "dark":
            edges_rgb = (0, 0, 0)
        else:  # custom
            edges_rgb = parse_rgb_triplet(args.edges_rgb, "--edges_rgb")
        edges_alpha = int(np.clip(edges_alpha_raw, 0, 255))

    sig_lh = load_signature_npz(npz_lh)
    sig_rh = load_signature_npz(npz_rh)

    lh_img = render_one_hemi(
        sig=sig_lh,
        values=values_lh,
        cmap_name=cmap_name,
        vmin=vmin,
        vmax=vmax,
        size=size,
        pad=pad,
        supersample=supersample,
        base_gray=base_gray,
        light_strength=light_strength,
        dome_strength=dome_strength,
        shadow_dx=shadow_dx,
        shadow_dy=shadow_dy,
        shadow_blur=shadow_blur,
        shadow_alpha=shadow_alpha,
        edges_width=edges_width,
        edges_alpha=edges_alpha,
        edges_rgb=edges_rgb,
        edges_include_outline=bool(args.edges_include_outline),
        shade_mode=shade_mode,
        shade_strength=shade_strength,
    )

    rh_img = render_one_hemi(
        sig=sig_rh,
        values=values_rh,
        cmap_name=cmap_name,
        vmin=vmin,
        vmax=vmax,
        size=size,
        pad=pad,
        supersample=supersample,
        base_gray=base_gray,
        light_strength=light_strength,
        dome_strength=dome_strength,
        shadow_dx=shadow_dx,
        shadow_dy=shadow_dy,
        shadow_blur=shadow_blur,
        shadow_alpha=shadow_alpha,
        edges_width=edges_width,
        edges_alpha=edges_alpha,
        edges_rgb=edges_rgb,
        edges_include_outline=bool(args.edges_include_outline),
        shade_mode=shade_mode,
        shade_strength=shade_strength,
    )

    # layout
    gap = int(size * 0.06)
    top_margin = int(size * 0.04)
    bottom_margin = int(size * 0.10)

    want_cb = bool(args.colorbar) and (args.values_csv is not None)
    cb_h = int(size * 0.16) if want_cb else 0

    W = size * 2 + gap + 2 * top_margin
    H = size + top_margin + bottom_margin + cb_h

    canvas = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    x0 = top_margin
    y0 = top_margin
    canvas.alpha_composite(lh_img, dest=(x0, y0))
    canvas.alpha_composite(rh_img, dest=(x0 + size + gap, y0))

    if want_cb:
        cb_w = int(W * 0.42)
        cb_img = render_colorbar_png(cmap_name, vmin, vmax, width=cb_w, height=int(cb_h * 0.9))
        cb_x = (W - cb_img.size[0]) // 2
        cb_y = y0 + size + int(bottom_margin * 0.25)
        canvas.alpha_composite(cb_img, dest=(cb_x, cb_y))

    out_path = resolve_path(args.out)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    canvas.save(out_path)
    print(f"[OK] wrote {out_path}")


if __name__ == "__main__":
    main()
