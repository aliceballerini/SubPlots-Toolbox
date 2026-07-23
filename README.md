# SubPlots 🧠✨

**2.5D publication-ready figures of subcortical nuclei** — amygdala, hippocampus, thalamus — straight from a CSV of your own scalar values (volumes, t-values, effect sizes, whatever you've got).

Born as *AmyFF* (amygdala-only), now all grown up. Same philosophy, more brains:

- 🎨 produce publication-ready figures,
- 🔁 be fully reproducible,
- 🪶 require no FreeSurfer / VTK / heavy dependencies at plot-time,
- ⚡ work out-of-the-box via one CLI command per structure.

Built in the same spirit as [ENIGMA-Toolbox](https://github.com/MICA-MNI/ENIGMA)'s plotting functions — a lightweight visualization layer, not an analysis pipeline. It doesn't segment or compute anything; it just draws what you give it, beautifully.

---

## 🧩 Features

- 2.5D "pill" rendering of left and right hemispheres, for 3 structures
- Subnuclei/subregion overlays straight from your CSV values
- Built-in anatomical templates — no external atlas or FreeSurfer install required to *plot*
- Official **Light** / **Dark** presets, fully reproducible
- Single PNG output per run (LH + RH, optional colorbar)

| Structure | Command | Regions |
|---|---|---|
| Amygdala | `amy-plot` | 9 — lateral, basal, accessory_basal, paralaminar, central, medial, cortical, anterior_amygdaloid, corticoamygdaloid |
| Hippocampus | `hippo-plot` | 9 — ca1, ca2ca3, ca4, dg, ml, fissure, subiculum, fimbria, tail |
| Thalamus | `thal-plot` | 14 — av, va, cem, vla, cm, pf, mdl, cl, ld, lp, vlp, vpl, mdm, pulvinar |

---

## 📦 Installation

Create a clean environment (recommended):

```bash
python -m venv .subplots
source .subplots/bin/activate
pip install -U pip
pip install subplots
```

Requires Python ≥ 3.9. Dependencies (`numpy`, `Pillow`, `matplotlib`) come along for the ride automatically.

```bash
# after installation, check any of the three commands
amy-plot --help
hippo-plot --help
thal-plot --help
```

---

## 🚀 Quick start

Each structure ships two official presets, `light` and `dark`, which auto-load the right templates and aesthetic defaults. Bring your data and a colormap, that's it:

```bash
amy-plot   --preset light --cmap RdBu_r --values_csv examples/amy_values.csv   --out amy.png
hippo-plot --preset dark  --cmap RdBu_r --values_csv examples/hippo_values.csv --out hippo.png
thal-plot  --preset light --cmap RdBu_r --values_csv examples/thal_values.csv  --out thal.png
```

Omit `--vmin`/`--vmax` and the colormap range is computed automatically from your data. Pin it explicitly whenever you need the same scale across a batch of figures:

```bash
amy-plot --preset light --cmap RdBu_r --vmin -2 --vmax 2 \
         --values_csv examples/amy_values.csv --out amy.png
```

---

## 📁 Project structure

```
SubPlots-Toolbox/
│
├── subplots/
│   ├── __init__.py
│   ├── cmaps.py
│   ├── cmaps/
│   ├── data/
│   │   └── templates/signature/     # NPZ templates, per structure & hemisphere
│   └── scripts/
│       ├── amy_plot.py              # amy-plot entrypoint
│       ├── hippo_plot.py            # hippo-plot entrypoint
│       └── thal_plot.py             # thal-plot entrypoint
│
├── docs/
│   ├── out_examples/                # example outputs
│   └── qc/                          # QC signature images
│
├── examples/
│   ├── amy_values.csv
│   ├── hippo_values.csv
│   └── thal_values.csv
│
├── out/                              # your rendered PNGs land here
├── pyproject.toml
├── MANIFEST.in
└── README.md
```

---

## 📄 Inputs

Your CSV needs three columns:

- `hemi` — `lh`/`left`/`l` or `rh`/`right`/`r` (case-insensitive)
- `region` — a region name from the table above, for the structure you're plotting (capitalization/hyphens/spaces are normalized automatically)
- `value` — any float; regions you leave out just stay uncoloured (plain grey template)

**Example — `examples/amy_values.csv`:**

```csv
hemi,region,value
lh,lateral,-2.0
lh,basal,-1.5
lh,accessory_basal,-1.0
lh,corticoamygdaloid,-0.5
lh,anterior_amygdaloid,0.0
lh,medial,0.5
lh,central,1.0
lh,cortical,1.5
lh,paralaminar,2.0
rh,lateral,2.0
rh,basal,1.5
...
```

---

## 🗺️ Templates

SubPlots ships with built-in, normalized anatomical templates for all three structures, at `subplots/data/templates/signature/`. Bundled straight into the package, so you get:

- no external downloads,
- identical rendering across systems,
- full reproducibility, every time.

---

## 🎛️ Official presets

Recommended defaults, fully reproducible. Swap `amy-plot` for `hippo-plot`/`thal-plot` and the matching `examples/*.csv` to render the other structures.

```bash
# ☀️ light preset
amy-plot --preset light --cmap RdBu_r --vmin -2 --vmax 2 \
         --values_csv examples/amy_values.csv --out out/amy_light.png

# 🌙 dark preset
amy-plot --preset dark --cmap RdBu_r --vmin -2 --vmax 2 \
         --values_csv examples/amy_values.csv --out out/amy_dark.png
```

Want full manual control instead of a preset? Every underlying parameter (canvas size/padding, shadow, edges, shading strength, colorbar on/off...) can be set explicitly — run `amy-plot --help` for the complete list.

---

## 📜 License

BSD 3-Clause — see `LICENSE`.

## ✍️ Citing

If SubPlots earns a place in your figures, please cite the accompanying software paper (in preparation) and give a nod to [ENIGMA-Toolbox](https://github.com/MICA-MNI/ENIGMA), whose conventions inspired this project.

## 📣 Acknowledgments

Developed at the University of Modena and Reggio Emilia (Italy) by Alice Ballerini, with contributions from Sara Larivière (Université de Sherbrooke, Canada). 
Visual conventions inspired by ENIGMA-Toolbox.
