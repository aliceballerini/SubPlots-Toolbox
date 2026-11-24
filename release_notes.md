# Release notes

All notable changes to this project are documented here. Format loosely follows [Keep a Changelog](https://keepachangelog.com/).


## [0.1.0] — first release

### Features
- **Amygdala**: `amy-plot` CLI command, 9-region template (`lateral, basal, accessory_basal, paralaminar, central, medial, cortical, anterior_amygdaloid, corticoamygdaloid`), light/dark presets.
- **Hippocampus**: `hippo-plot` CLI command, 9-region template (`ca1, ca2ca3, ca4, dg, ml, fissure, subiculum, fimbria, tail` — CA2 and CA3 merged into `ca2ca3`), light/dark presets.
- **Thalamus**: `thal-plot` CLI command, 14-region template (`av, va, cem, vla, cm, pf, mdl, cl, ld, lp, vlp, vpl, mdm, pulvinar` — the pulvinar subdivisions merged into `pulvinar`), light/dark presets.
- 2.5D rendering pipeline shared by all three commands: illumination map, shaded "pill" base, drop shadow, opaque region colorization, geometry-aware shading, optional colorbar.
- Automatic `vmin`/`vmax` range: symmetric (±max|value|) when the data cross zero, literal data range when all values share the same sign.
- FreeSurfer-to-CSV converters in `tools/` (`amy_volumes_to_csv.py`, `hippo_volumes_to_csv.py`, `thal_volumes_to_csv.py`, contributed by Tudor Sintu), accepting both the FreeSurfer `.stats` files and the `segment_subregions` text output (FreeSurfer 7.3+).
- Example input files in `examples/` for all three structures.
- Installation via `pip install .` from a local clone, including templates and colormaps.
- Licensing: code under BSD 3-Clause (`LICENSE`), templates under CC BY 4.0 (`subplots/data/templates/LICENSE`).
- Citation metadata (`CITATION.cff`).

### Known issues
- `--edges_width` / `--edges_color` have no visible effect with the light preset: region separations there are rendered as gaps between template polygons, not as drawn edge lines.
