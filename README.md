# `cngpu-data` — Single Source of Truth for CNGPU

**`cngpu-data`** is the canonical, community-maintained knowledge repository for [cngpu.org](https://cngpu.org) (website) and [`cngpu/cngpu-kit`](https://github.com/cngpu/cngpu-kit) (agent-native CLI). Both consumers read from this repository — **do not edit generated snapshots inside `cngpu-kit` or `cngpu.github.io`; submit all data PRs here.**

## Directory Layout

```text
cards/
  index.json                   # Display order of all 26 tracked domestic GPU/NPU cards
  <card-id>.json               # Unified card metadata + projects[] + upstream[] (feeds both cngpu.org & `cngpu catalog`)
  <card-id>/
    errata.json                # Verified SDK/compiler/runtime errata + probe & fix specs
    capabilities.json          # Reusable wheels, kernels, runtime patches, and serving stacks
    guards.json                # Calibrated performance & accuracy regression baselines
baselines/
  <card-id>/
    <sdk>-<date>-<contributor>.json  # Live-silicon `cngpu selftest` version-matrix snapshots
spec/
  cngpu-manifest-spec.md       # `cngpu.yaml` plugin manifest specification
  schemas/*.schema.json        # JSON Schemas for card, errata, capability, guard
scripts/
  validate.py                  # Zero-dependency stdlib validator (enforced in CI)
  build_cards_bundle.py        # Compiles cards/*.json into website cards.json
```

## How to Contribute

**Contributors always retain full ownership of their own repositories.** You never need to transfer your repo into the `cngpu` organization to light up a card or contribute data.

1. **Light up a card / add a project**: Edit `cards/<card-id>.json` (or add a new `cards/<card-id>.json` and append `<card-id>` to `cards/index.json`).
2. **Add an errata entry or reusable capability**: Edit `cards/<card-id>/errata.json` or `cards/<card-id>/capabilities.json`.
   - Calibration invariant: never set `calibrated_positive` (for errata probes) or `calibrated_regression` (for guards) without real-silicon reproduction evidence.
3. **Contribute a live-silicon `selftest` baseline**:
   ```bash
   cngpu selftest --out baselines/<card-id>/<sdk>-YYYY-MM-<your-github-handle>.json --json
   ```
   Sanitize internal hostnames/IPs, place the JSON under `baselines/<card-id>/`, and open a PR.
4. **Validate locally before opening a PR**:
   ```bash
   python3 scripts/validate.py
   ```
5. **Review rubric & maintainer workflow**: See [`spec/LIGHTING-RUBRIC.md`](spec/LIGHTING-RUBRIC.md) for card-lighting audit standards and [`MAINTAINERS.md`](MAINTAINERS.md) for merging and syncing updates to `cngpu.org` and `cngpu-kit`.

## Repository Naming Convention (For Future Repositories)

- **Hardware-specific adaptation repos**: `<vendor>-<model>-<domain>`, e.g. `mtt-s4000-infra`, `thead-zw890-infra`, `ascend-910b-sim`.
- **Cross-card / meta-layer repos**: `cngpu-*`, e.g. `cngpu-kit`, `cngpu-data`.
- **Legacy grandfather clause**: `s5000-infra`, `s5000-sim-lab`, and `zw810e-infra` were created before this convention and intentionally keep their original names so external blog posts, citations, and links never break.

## License

Apache-2.0 — see [LICENSE](LICENSE).
