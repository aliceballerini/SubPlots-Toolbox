# Release notes

All notable changes to this project are documented here. Format loosely follows [Keep a Changelog](https://keepachangelog.com/).

SubPlots has not yet had a public release — nothing has been published on PyPI or made public on GitHub so far. This changelog starts at the first version intended for public release; the amygdala-only prototype that preceded it (internally called "AmyFF") is summarized below for context, not as a past release.


## [0.1.0] — first public release (in preparation)

### Added
- **Amygdala**: `amy-plot` CLI command, 9-region template (`lateral, basal, accessory_basal, paralaminar, central, medial, cortical, anterior_amygdaloid, corticoamygdaloid`), light/dark presets.
- **Hippocampus**: `hippo-plot` CLI command, 9-region template (`ca1, ca2ca3, ca4, dg, ml, fissure, subiculum, fimbria, tail` — CA2 and CA3 merged into `ca2ca3`, since FreeSurfer does not segment them separately), light/dark presets.
- **Thalamus**: `thal-plot` CLI command, 14-region template (`av, va, cem, vla, cm, pf, mdl, cl, ld, lp, vlp, vpl, mdm, pulvinar`), light/dark presets.
- 2.5D rendering pipeline shared by all three commands: illumination map, shaded "pill" base, drop shadow, opaque region colorization, geometry-aware shading, internal/outer edge detection, optional colorbar.
- Adaptive `vmin`/`vmax` auto-range logic in `hippo-plot`: uses a symmetric range only when the data actually crosses zero, otherwise the literal data range — avoids wasting half the colormap on single-sign data (e.g. raw volumes). Not yet backported to `amy-plot`/`thal-plot` — see "Planned" above.
- `amygdala_volumes_to_csv.py` FreeSurfer-to-CSV converter (contributed by Sara Larivière).
- Developer smoke test (`tests/test_smoke.py`) covering NPZ loading, CSV loading, rendering with/without values, and PNG save/reload.

### Known issues
- `vmin`/`vmax` auto-range behavior currently differs between structures (see "Planned" above).
- `hippocampus_volumes_to_csv.py` / `thalamus_volumes_to_csv.py` not yet available; hippocampus and thalamus users currently need to build their values CSV by hand or adapt `amygdala_volumes_to_csv.py`.

---

### Background: the AmyFF prototype

Before the multi-structure rewrite, an amygdala-only internal prototype existed under the working name "AmyFF" (CLI: `amy-render`, package name `amy`). It was never published — no PyPI package, no public repository — so it is not a numbered release, just the starting point this version was built from. Its scope (amygdala only, 9 regions, light/dark presets, the same core 2.5D rendering approach) has been carried forward and generalized into `amy-plot` above.
