# Card Lighting & Data Audit Rubric (`cngpu-data`)

Authoritative review rubric for Pull Requests against [`cngpu/cngpu-data`](https://github.com/cngpu/cngpu-data). Apply every applicable check before approving and merging to `main`.

---

## Part A — Card Lighting (`cards/<id>.json` → `projects[]` with `status: "verified"`)

### 1. Open-source & accessibility
- Repository is publicly readable on GitHub, Gitee, or GitCode without login.
- Repository contains an explicit OSI-approved (or standard open-source) `LICENSE` file or clear license declaration.
- Code is genuinely present (not an empty placeholder repo, slide deck, or docs-only announcement).
- **Ownership boundary**: Contributors retain full ownership of their own repositories; never require transfer into the `cngpu` organization, and preserve original `maintainers` attribution.

### 2. Reproducible hardware & software setup
- README (or linked deploy guide) states concrete hardware and software conditions: target GPU/NPU model, card count, driver / SDK version (e.g., MUSA, CANN, DTK, PPU_SDK / SAIL), and framework version (e.g., vLLM, SGLang, PyTorch, Triton).
- Installation and execution steps are concrete enough for another developer with the same card to reproduce.

### 3. Real-hardware benchmark evidence
- At least one quantitative, real-hardware measurement exists in the repository (README, `benchmarks/`, or linked technical report).
- Every numeric claim copied into `cards/<id>.json` (`highlights[]`) matches the source repository's actual reported numbers and carries its test conditions (model, batch size / sequence length, precision, card count, baseline).
- Flag exaggerated marketing numbers, unattributed speedups without a stated baseline, or numbers absent from the linked repo as **Blockers**.

### 4. Scope accuracy & community vs. upstream boundary
- `summary` (10–160 chars), `scope[]`, and `frameworks[]` accurately reflect what the repo actually implements (flag aspirational/roadmap features presented as shipped).
- Distinguish **community / ecosystem infra** (`projects[]`) from **vendor base SDKs** (`upstream[]`):
  - Acceptable in `projects[]`: independent community projects (`s5000-infra`, `s4000-infra`, `cycles_musa`, `z100-vllm`, `zw810e-infra`, etc.) or major open-source ecosystem hardware plugins/kernels (`vllm-ascend`, `vllm-sail`, `triton-ascend`, `tilelang-ascend`, `LMCache-Ascend`, `DeepInfer` / `FlashMLA`).
  - Belongs in `upstream[]` (does **not** light a card): vendor's own base PyTorch/CANN/MUSA/SAIL SDK forks or promotional mirrors without independent community verification. When borderline, escalate to maintainer (`NEEDS MANUAL CHECK`).
- If the card already has projects, confirm the PR describes whether the new entry complements or supersedes existing projects.

### 5. Metadata & date integrity
- `verifiedAt` is valid `YYYY-MM-DD` and not in the future (omitted for `wip`).
- `links[]` point directly to relevant technical docs, benchmarks, or deployment guides (clean `https://`, no expiring share/tracking parameters like `xsec_token`, `apptime`, `share_id`).

---

## Part B — Errata, Capabilities, Guards & Live Baselines

### 6. Calibration honesty (HARD invariant)
- **`errata.json`**: `probe.calibrated_positive` may ONLY be non-null if the probe genuinely returned `present` on real hardware (with `date`, `env`, and concrete `evidence`). Otherwise keep `calibrated_positive: null`.
- **`guards.json`**: `calibrated_regression` may ONLY be non-null if the guard genuinely returned `fail` on a known degraded configuration (with `date`, `env`, and concrete `evidence`). Otherwise keep `calibrated_regression: null`.
- **`verified_by`**: Use `"local-hw"` only when directly verified on hardware; use `"upstream-reported"` when transcribed from an upstream repo/issue without local hardware rerun.

### 7. Capability schema alignment (`capabilities.json`)
- Every entry must have non-empty `id`, `card` (matching directory), `title == name`, `kind`, `type`, `tasks`, `summary`, `source_repo`, and `verified_by`.

### 8. Live-silicon baseline hygiene (`baselines/<card>/<sdk>-<date>-<contributor>.json`)
- Must conform to `schema_version: "cngpu-selftest/v1"` with full `environment` coordinates and strict 4-state verdicts (`present` / `absent` / `skipped` / `inconclusive`).
- Confirm internal pod hostnames, private IPs, and local home directory paths are sanitized before merging.
