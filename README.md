# SubPlots 🧠✨

**2.5D publication-ready figures of subcortical nuclei** — amygdala, hippocampus, thalamus — straight from a CSV of your own scalar values (volumes, t-values, effect sizes, whatever you've got).

What it's built to do:

- 🎨 produce publication-ready figures,
- 🔁 be fully reproducible,
- 🪶 require no FreeSurfer / VTK / heavy dependencies at plot-time,
- ⚡ work out-of-the-box via one CLI command per structure.

Built in the same spirit as [ENIGMA Toolbox](https://github.com/MICA-MNI/ENIGMA), SubPlots is a lightweight visualization layer, not an analysis pipeline. It doesn't segment or compute anything; it just draws what you give it, beautifully 💅🏻

---

## 🎬 See it in action

From installation to your first figures in under 3 minutes: [video 🎬](https://github.com/user-attachments/assets/92859bd1-7a1c-4a29-be57-d53a35c87d2e)

---

## 🧩 Features

- 2.5D rendering of left and right hemispheres for 3 structures
- Subnuclei/subregion overlays straight from your CSV values
- Built-in anatomical templates — no external atlas or FreeSurfer install required to *plot*
- Official **Light** / **Dark** presets, fully reproducible
- Single PNG output per run (LH + RH, optional colorbar)
- Helper scripts to turn FreeSurfer subregional volumes into a ready-to-plot CSV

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
source .subplots/bin/activate        # Windows: .subplots\Scripts\activate
pip install -U pip
```

Clone the repository and install SubPlots from the local folder:

```bash
git clone https://github.com/aliceballerini/SubPlots-Toolbox.git
cd SubPlots-Toolbox
pip install .
```

Requires Python ≥ 3.9. Dependencies (`numpy`, `Pillow`, `matplotlib`) come along for the ride automatically.

```bash
# after installation, check any of the three commands
amy-plot --help
hippo-plot --help
thal-plot --help
```

Planning to modify the code? Install in editable mode instead, so your changes take effect without reinstalling:

```bash
pip install -e .
```

To update to the latest version:

```bash
cd SubPlots-Toolbox
git pull
pip install .
```

---

## 🚀 Quick start

Each structure ships two official presets, `light` and `dark`, which auto-load the right templates and aesthetic defaults. Bring your data and a colormap, that's it (run from the repository folder, where `examples/` lives):

```bash
amy-plot   --preset light --cmap RdBu_r --values_csv examples/amy_values.csv   --out out/amy.png
hippo-plot --preset dark  --cmap RdBu_r --values_csv examples/hippo_values.csv --out out/hippo.png
thal-plot  --preset light --cmap RdBu_r --values_csv examples/thal_values.csv  --out out/thal.png
```

Omit `--vmin`/`--vmax` and the colormap range is computed automatically from your data: symmetric around zero when your values cross zero, the literal data range when they're all the same sign. Pin it explicitly whenever you need the same scale across a batch of figures:

```bash
amy-plot --preset light --cmap RdBu_r --vmin -2 --vmax 2 \
         --values_csv examples/amy_values.csv --out out/amy.png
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

## 🔄 From FreeSurfer to CSV

Ran the FreeSurfer subregional segmentation? The scripts in `tools/` convert its volumetric output into a SubPlots-ready CSV, one script per structure:

| Structure | Script |
|---|---|
| Amygdala | `tools/amy_volumes_to_csv.py` |
| Hippocampus | `tools/hippo_volumes_to_csv.py` |
| Thalamus | `tools/thal_volumes_to_csv.py` |

Each script reads the left- and right-hemisphere volume files, maps the FreeSurfer labels to the SubPlots region names, and writes a bilateral `hemi,region,value` CSV. Both input formats are accepted:

- the standard FreeSurfer statistics files (e.g. `amygdalar-nuclei.lh.T1.v22.stats` / `amygdalar-nuclei.rh.T1.v22.stats`),
- the two-column text output of `segment_subregions`, FreeSurfer 7.3+ (e.g. `lh.amygNucVolumes.txt` / `rh.amygNucVolumes.txt`).

For the hippocampus and thalamus, FreeSurfer labels that SubPlots represents as a single region (e.g. CA2 and CA3 → `ca2ca3`, the pulvinar subdivisions → `pulvinar`) are summed within each hemisphere.

```bash
python tools/amy_volumes_to_csv.py --help     # see the arguments for each script
```

Already have your own statistics? Skip the conversion and write the CSV yourself.

---

## 🗺️ Templates

SubPlots ships with built-in, normalized anatomical templates for all three structures, at `subplots/data/templates/signature/`. Bundled straight into the package, so you get:

- no external downloads,
- identical rendering across systems,
- full reproducibility, every time.

The templates are original drawings, created from FreeSurfer subregional segmentations inspected in 3D Slicer. They are schematic, not stereotaxic: they preserve which regions border one another, not metric distances.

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

Want full manual control instead of a preset? The underlying parameters (canvas size/padding, shadow, shading strength, colorbar on/off...) can be set explicitly — run `amy-plot --help` for the complete list.

---

## 📁 Project structure

```
SubPlots-Toolbox/
│
├── subplots/
│   ├── __init__.py
│   ├── cmaps.py
│   ├── cmaps/                       # custom colormaps (CSV)
│   ├── data/
│   │   └── templates/
│   │       ├── LICENSE              # CC BY 4.0, templates only
│   │       └── signature/           # NPZ templates, per structure & hemisphere
│   └── scripts/
│       ├── __init__.py
│       ├── amy_plot.py              # amy-plot entrypoint
│       ├── hippo_plot.py            # hippo-plot entrypoint
│       └── thal_plot.py             # thal-plot entrypoint
│
├── tools/
│   ├── amy_volumes_to_csv.py        # FreeSurfer → CSV converters
│   ├── hippo_volumes_to_csv.py
│   └── thal_volumes_to_csv.py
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
├── out/                             # your rendered PNGs land here
├── CITATION.cff
├── LICENSE                          # BSD 3-Clause, code
├── pyproject.toml
├── release_notes.md
└── README.md
```

---

## 🤝 Contributing & support

Found a bug, have a question, or want a new feature? Open an [issue](https://github.com/aliceballerini/SubPlots-Toolbox/issues). Contributions are welcome through pull requests.

---

## 📜 License

- **Code**: BSD 3-Clause — see [`LICENSE`](LICENSE).
- **Templates** (`subplots/data/templates/`): CC BY 4.0 — see [`subplots/data/templates/LICENSE`](subplots/data/templates/LICENSE). Reusing them outside SubPlots? Please credit SubPlots-Toolbox.

## ✍️ Citing

If SubPlots earns a place in your figures, please cite the accompanying software paper (submitted). [Pre print](https://www.biorxiv.org/content/10.64898/2026.12.15.774116v1) available on bioRxiv.
Citation metadata are provided in [`CITATION.cff`](CITATION.cff) — or just hit **"Cite this repository"** on the GitHub page. And give a nod to [ENIGMA Toolbox](https://github.com/MICA-MNI/ENIGMA), whose conventions inspired this project.

## 📣 Acknowledgments

Developed at the University of Modena and Reggio Emilia (Italy) by Alice Ballerini, under the supervision of Anna Elisabetta Vaudano, with contributions from Sara Larivière and Tudor Sintu (Université de Sherbrooke, Canada). 
