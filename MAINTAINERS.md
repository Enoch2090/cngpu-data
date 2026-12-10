# Maintainer SOP (`cngpu-data` → `cngpu.org` & `cngpu-kit`)

This document defines the end-to-end maintenance workflow whenever a community PR lands in **`cngpu/cngpu-data`**.

---

## 1. Reviewing & Merging a PR in `cngpu/cngpu-data`

1. **Automated gate**: Confirm the `validate-data` GitHub Actions check is green (`python3 scripts/validate.py` + `build_cards_bundle.py`).
2. **Rubric audit**: Apply [`spec/LIGHTING-RUBRIC.md`](spec/LIGHTING-RUBRIC.md):
   - For `cards/<id>.json` (`status: "verified"`): verify public repo, `LICENSE`, reproducible hardware/SDK setup, real benchmark evidence matching `highlights[]`, and clean `https://` links.
   - For `errata.json` / `guards.json`: verify `calibrated_positive` / `calibrated_regression` are `null` unless backed by real-silicon reproduction evidence.
   - For `baselines/<card>/`: verify sanitized hostname/IPs and valid 4-state counts.
3. **Approve & Merge to `main`** (`@spyzss` CODEOWNERS approval required).

---

## 2. Syncing to the Website (`cngpu/cngpu.github.io` / `cngpu.org`)

### Automated Path (Recommended — One-Time Secret Setup)

Because GitHub's default `GITHUB_TOKEN` cannot send cross-repo `repository_dispatch` events and PRs created by `GITHUB_TOKEN` intentionally do **not** trigger required CI checks (`validate-cards`), configure a single organization-level fine-grained PAT secret named **`CNGPU_SYNC_TOKEN`**:

1. Create a Fine-Grained Personal Access Token (or GitHub App installation token) scoped to `cngpu/cngpu.github.io` with:
   - **Contents**: Read and write
   - **Pull requests**: Read and write
   - **Actions**: Read and write
2. Store it as an organization secret visible to `cngpu-data` and `cngpu.github.io`:
   ```bash
   gh secret set CNGPU_SYNC_TOKEN --org cngpu --repos cngpu-data,cngpu.github.io
   ```

Once `CNGPU_SYNC_TOKEN` is set:
- Merging any `cards/**` change into `cngpu/cngpu-data:main` automatically fires `.github/workflows/notify-consumers.yml` → dispatches `cngpu-data-updated` to `cngpu/cngpu.github.io`.
- `cngpu.github.io`'s `sync-seo.yml` pulls `cngpu/cngpu-data@main`, regenerates `data/cards.json`, all 26 `/cards/<id>/` pages, `sitemap.xml`, and `llms*.txt`, and opens/updates the `chore/sync-seo` PR using `CNGPU_SYNC_TOKEN` — which **automatically triggers `validate-cards` CI** cleanly.
- Review and merge the green `chore/sync-seo` PR → GitHub Pages publishes to `cngpu.org`.

### Without `CNGPU_SYNC_TOKEN` (current state)

- `cngpu-data` merges do not notify the site; `sync-seo.yml` still runs daily at 02:00 UTC, so the site lags by up to a day.
- When there is a change, the job pushes `chore/sync-seo` and runs `validate-cards` on it, but the org setting "Allow GitHub Actions to create pull requests" is off, so it cannot open the PR itself. The run ends with a warning containing a compare link: open the PR from that link, wait for `validate-cards`, approve, merge.
- To sync immediately instead of waiting for the daily run, use Option A below.

### Manual Fallback (Before `CNGPU_SYNC_TOKEN` Is Configured, or Local Sync)

```bash
# Option A: trigger workflow on GitHub
gh workflow run sync-seo.yml -R cngpu/cngpu.github.io -f sync_data=true -f data_ref=main

# Option B: sync locally inside cngpu.github.io checkout
python3 scripts/sync_from_cngpu_data.py --ref main
python3 scripts/validate_cards.py data/cards.json
python3 scripts/build_site.py
python3 scripts/build_site.py --check
```

---

### Misplaced PRs (someone edits `data/cards.json` in `cngpu.github.io`)

`validate-cards` fails such PRs with a message pointing to this repository. Do not merge them with an admin override; the next sync would silently overwrite the change. Either ask the author to reopen it here, or port the change yourself into `cards/<id>.json` with a `Co-authored-by: <author>` trailer, link the new PR, and close the old one. Reply template:

> 感谢贡献！卡片数据现在统一维护在 https://github.com/cngpu/cngpu-data ，网站的 `data/cards.json` 是自动生成的，直接改会被覆盖。麻烦把同样的改动提到 `cngpu-data` 的 `cards/<card-id>.json`（或者我们帮你搬过去并保留你的署名）。

## 3. Syncing to the CLI (`cngpu/cngpu-kit`)

- **End users / Agents** can pull the latest `cngpu-data` immediately without waiting for a new `cngpu-kit` release:
  ```bash
  cngpu data update --json
  cngpu data status --json
  ```
- **Maintainers** periodically refresh the bundled offline snapshot inside `cngpu/cngpu-kit` (for air-gapped GPU servers):
  ```bash
  cd cngpu-kit
  python3 scripts/sync_data.py --ref main
  python3 -m unittest discover -s tests -v
  ```
