#!/usr/bin/env python3
"""Build a unified cards.json bundle from cards/index.json + cards/*.json."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess


def _git_sha(root: Path) -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=root, text=True).strip()
        return out or "unknown"
    except Exception:
        return "unknown"


def build_bundle(data_root: Path, *, strip_cli_only: bool = False) -> dict:
    cards_dir = data_root / "cards"
    index = json.loads((cards_dir / "index.json").read_text(encoding="utf-8"))
    cards = []
    for cid in index["cards"]:
        c = json.loads((cards_dir / f"{cid}.json").read_text(encoding="utf-8"))
        if strip_cli_only:
            c = dict(c)
            cleaned_projects = []
            for p in c.get("projects", []):
                pc = dict(p)
                pc.pop("unlocks_commands", None)
                cleaned_projects.append(pc)
            c["projects"] = cleaned_projects
        cards.append(c)
    sha = _git_sha(data_root)
    return {
        "$comment": f"Generated from cngpu/cngpu-data@{sha} — DO NOT EDIT DIRECTLY. Submit card/project PRs to https://github.com/cngpu/cngpu-data.",
        "cards": cards,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Compile cards/*.json into a single cards.json bundle.")
    ap.add_argument("--data-root", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--strip-cli-only", action="store_true", help="Omit CLI-only fields like unlocks_commands")
    args = ap.parse_args()
    bundle = build_bundle(args.data_root.resolve(), strip_cli_only=args.strip_cli_only)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(bundle['cards'])} cards to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
