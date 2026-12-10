#!/usr/bin/env python3
"""Pure-stdlib validator for cngpu-data (cards, errata, capabilities, guards, baselines).

Run locally or in CI:
    python3 scripts/validate.py
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path
import re
import sys

CARD_KEYS = {"id", "vendor", "vendorEn", "model", "arch", "projects", "upstream"}
UPSTREAM_KEYS = {"name", "repo", "summary", "scope"}
PROJECT_REQUIRED = {"name", "repo", "maintainers", "status", "summary", "scope"}
PROJECT_KEYS = PROJECT_REQUIRED | {"verifiedAt", "frameworks", "highlights", "links", "unlocks_commands"}
STATUSES = {"verified", "wip"}

ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REPO_RE = re.compile(r"^https://(github\.com|gitee\.com|gitcode\.com)/[\w.-]+/[\w.-]+/?$")
GH_USER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

ERRATA_REQUIRED = ("id", "arch", "sdk", "title", "tags", "root_cause", "fix", "evidence", "source_repo", "verified_by", "probe", "apply")
CAP_REQUIRED = ("id", "card", "title", "name", "kind", "type", "summary", "source_repo", "verified_by")
GUARD_REQUIRED = ("id", "card", "capability_id", "title", "impl", "metric", "unit", "baseline_value", "min_value")
VERIFIED_BY_VALUES = {"local-hw", "upstream-reported"}
PROBE_KINDS = {"static", "micro", "none"}
VERDICTS = {"present", "absent", "skipped", "inconclusive"}


def _nonempty_str(v) -> bool:
    return isinstance(v, str) and v.strip() != ""


def main(root_arg: str | None = None) -> int:
    root = Path(root_arg).resolve() if root_arg else Path(__file__).resolve().parent.parent
    errors: list[str] = []

    def err(where: str, msg: str) -> None:
        errors.append(f"{where}: {msg}")

    def str_list(v, where: str, field: str, required: bool = False, max_len: int | None = None) -> None:
        if v is None:
            if required:
                err(where, f"missing {field}")
            return
        if not isinstance(v, list) or not all(_nonempty_str(x) for x in v):
            err(where, f"{field} must be a list of non-empty strings")
            return
        if required and not v:
            err(where, f"{field} must have at least 1 item")
        if max_len and len(v) > max_len:
            err(where, f"{field} allows at most {max_len} items (got {len(v)})")

    cards_dir = root / "cards"
    index_path = cards_dir / "index.json"
    if not index_path.is_file():
        print(f"::error::Missing {index_path}")
        return 1

    try:
        index_data = json.loads(index_path.read_text(encoding="utf-8"))
        index_ids = index_data.get("cards")
        if not isinstance(index_ids, list) or not all(_nonempty_str(x) for x in index_ids):
            raise ValueError("cards/index.json must contain non-empty list `cards`")
    except Exception as exc:
        print(f"::error::Failed to parse {index_path}: {exc}")
        return 1

    card_files = sorted(p for p in cards_dir.glob("*.json") if p.name != "index.json")
    file_ids = [p.stem for p in card_files]
    if len(set(index_ids)) != len(index_ids):
        err("cards/index.json", "duplicate card IDs in index")
    if set(index_ids) != set(file_ids):
        missing_in_index = sorted(set(file_ids) - set(index_ids))
        missing_files = sorted(set(index_ids) - set(file_ids))
        if missing_in_index:
            err("cards/index.json", f"missing card file(s) from index: {missing_in_index}")
        if missing_files:
            err("cards/index.json", f"indexed card file(s) missing on disk: {missing_files}")

    today = datetime.date.today()
    seen_ids: set[str] = set()
    n_projects = 0
    n_upstream = 0
    n_lit = 0

    for cid in index_ids:
        cpath = cards_dir / f"{cid}.json"
        if not cpath.is_file():
            continue
        where = f"cards/{cid}.json"
        try:
            c = json.loads(cpath.read_text(encoding="utf-8"))
        except Exception as exc:
            err(where, f"invalid JSON: {exc}")
            continue
        if not isinstance(c, dict):
            err(where, "must be a JSON object")
            continue
        if c.get("id") != cid:
            err(where, f"id {c.get('id')!r} does not match filename stem {cid!r}")
        for k in sorted(set(c) - CARD_KEYS):
            err(where, f"unknown key {k!r}")
        for k in ("vendor", "vendorEn", "model", "arch"):
            if not _nonempty_str(c.get(k)):
                err(where, f"missing {k}")
        if not ID_RE.match(cid):
            err(where, "id must match ^[a-z0-9]+(-[a-z0-9]+)*$")
        elif cid in seen_ids:
            err(where, "duplicate card id")
        else:
            seen_ids.add(cid)

        upstream = c.get("upstream")
        if upstream is not None:
            if not isinstance(upstream, list):
                err(where, "upstream must be a list")
                upstream = []
            if len(upstream) > 16:
                err(where, f"upstream allows at most 16 items (got {len(upstream)})")
            seen_up: set[str] = set()
            for j, u in enumerate(upstream):
                uw = f"{where} / upstream[{j}]"
                if not isinstance(u, dict):
                    err(uw, "must be an object")
                    continue
                for k in sorted(set(u) - UPSTREAM_KEYS):
                    err(uw, f"unknown key {k!r}")
                for k in ("name", "repo", "summary"):
                    if not _nonempty_str(u.get(k)):
                        err(uw, f"missing {k}")
                repo = u.get("repo")
                if isinstance(repo, str):
                    if not REPO_RE.match(repo):
                        err(uw, "repo must be https://github.com|gitee.com|gitcode.com/<owner>/<repo>")
                    elif repo.rstrip("/").lower() in seen_up:
                        err(uw, "duplicate upstream repo")
                    else:
                        seen_up.add(repo.rstrip("/").lower())
                summary = u.get("summary")
                if _nonempty_str(summary) and not 10 <= len(summary) <= 160:
                    err(uw, f"summary must be 10-160 chars (got {len(summary)})")
                str_list(u.get("scope"), uw, "scope", max_len=6)
            n_upstream += len(upstream)

        projects = c.get("projects")
        if not isinstance(projects, list):
            err(where, "projects must be a list")
            continue
        seen_repos: set[str] = set()
        for j, p in enumerate(projects):
            pw = f"{where} / projects[{j}]"
            if not isinstance(p, dict):
                err(pw, "must be an object")
                continue
            if _nonempty_str(p.get("name")):
                pw = f"{where} / {p['name']}"
            for k in sorted(set(p) - PROJECT_KEYS):
                err(pw, f"unknown key {k!r}")
            for k in sorted(PROJECT_REQUIRED - set(p)):
                err(pw, f"missing {k}")
            repo = p.get("repo")
            if repo is not None:
                if not isinstance(repo, str) or not REPO_RE.match(repo):
                    err(pw, "repo must be https://github.com|gitee.com|gitcode.com/<owner>/<repo>")
                elif repo.rstrip("/").lower() in seen_repos:
                    err(pw, "duplicate project repo on same card")
                else:
                    seen_repos.add(repo.rstrip("/").lower())
            if "maintainers" in p:
                str_list(p.get("maintainers"), pw, "maintainers", required=True)
                for m in p.get("maintainers") or []:
                    if isinstance(m, str) and not GH_USER_RE.match(m):
                        err(pw, f"invalid GitHub username {m!r}")
            status = p.get("status")
            if status is not None and status not in STATUSES:
                err(pw, f"status must be one of {sorted(STATUSES)}")
            va = p.get("verifiedAt")
            if status == "verified":
                if not isinstance(va, str) or not DATE_RE.match(va):
                    err(pw, "verified project requires verifiedAt (YYYY-MM-DD)")
                else:
                    try:
                        d = datetime.date.fromisoformat(va)
                        if d > today + datetime.timedelta(days=1):
                            err(pw, "verifiedAt cannot be in the future")
                    except ValueError:
                        err(pw, f"invalid verifiedAt date {va!r}")
            elif va is not None:
                err(pw, "only verified projects may set verifiedAt")
            summary = p.get("summary")
            if summary is not None:
                if not _nonempty_str(summary):
                    err(pw, "summary cannot be empty")
                elif not 10 <= len(summary) <= 160:
                    err(pw, f"summary must be 10-160 chars (got {len(summary)})")
            if "scope" in p:
                str_list(p.get("scope"), pw, "scope", required=True, max_len=10)
            str_list(p.get("frameworks"), pw, "frameworks", max_len=12)
            str_list(p.get("highlights"), pw, "highlights", max_len=8)
            str_list(p.get("unlocks_commands"), pw, "unlocks_commands", max_len=12)
            links = p.get("links")
            if links is not None:
                if not isinstance(links, list):
                    err(pw, "links must be a list")
                else:
                    for k, lnk in enumerate(links):
                        if not (
                            isinstance(lnk, dict)
                            and set(lnk) == {"label", "url"}
                            and _nonempty_str(lnk["label"])
                            and isinstance(lnk["url"], str)
                            and lnk["url"].startswith("https://")
                        ):
                            err(pw, f"links[{k}] must be {{label, url(https://...)}}")
        n_projects += len(projects)
        if any(p.get("status") == "verified" for p in projects):
            n_lit += 1

    # Validate per-card subdirs: errata.json, capabilities.json, guards.json
    n_errata = 0
    n_caps = 0
    n_guards = 0
    for sub in sorted(p for p in cards_dir.iterdir() if p.is_dir()):
        cid = sub.name
        if cid not in seen_ids:
            err(f"cards/{cid}", "directory does not correspond to a registered card in cards/index.json")

        ep = sub / "errata.json"
        if ep.is_file():
            try:
                edata = json.loads(ep.read_text(encoding="utf-8"))
                entries = edata.get("entries", [])
                if not isinstance(entries, list):
                    err(str(ep), "entries must be a list")
                seen_eids: set[str] = set()
                for e in entries:
                    ew = f"cards/{cid}/errata.json ({e.get('id', '?')})"
                    for req in ERRATA_REQUIRED:
                        if req not in e:
                            err(ew, f"missing {req}")
                    eid = e.get("id")
                    if not _nonempty_str(eid):
                        err(ew, "empty id")
                    elif eid in seen_eids:
                        err(ew, "duplicate errata id")
                    else:
                        seen_eids.add(eid)
                    if e.get("verified_by") not in VERIFIED_BY_VALUES:
                        err(ew, f"verified_by must be one of {sorted(VERIFIED_BY_VALUES)}")
                    probe = e.get("probe")
                    if not isinstance(probe, dict) or probe.get("kind") not in PROBE_KINDS:
                        err(ew, f"probe.kind must be one of {sorted(PROBE_KINDS)}")
                    n_errata += 1
            except Exception as exc:
                err(f"cards/{cid}/errata.json", f"parse error: {exc}")

        cp = sub / "capabilities.json"
        if cp.is_file():
            try:
                cdata = json.loads(cp.read_text(encoding="utf-8"))
                caps = cdata.get("capabilities", [])
                seen_cids: set[str] = set()
                for cap in caps:
                    cw = f"cards/{cid}/capabilities.json ({cap.get('id', '?')})"
                    for req in CAP_REQUIRED:
                        if not _nonempty_str(cap.get(req)):
                            err(cw, f"missing or empty {req}")
                    if cap.get("card") != cid:
                        err(cw, f"card {cap.get('card')!r} != directory {cid!r}")
                    if cap.get("title") != cap.get("name"):
                        err(cw, "title and name must match")
                    if cap.get("verified_by") not in VERIFIED_BY_VALUES:
                        err(cw, f"verified_by must be one of {sorted(VERIFIED_BY_VALUES)}")
                    str_list(cap.get("tasks"), cw, "tasks", required=True)
                    cap_id = cap.get("id")
                    if cap_id in seen_cids:
                        err(cw, "duplicate capability id")
                    elif isinstance(cap_id, str):
                        seen_cids.add(cap_id)
                    n_caps += 1
            except Exception as exc:
                err(f"cards/{cid}/capabilities.json", f"parse error: {exc}")

        gp = sub / "guards.json"
        if gp.is_file():
            try:
                gdata = json.loads(gp.read_text(encoding="utf-8"))
                guards = gdata.get("guards", [])
                seen_gids: set[str] = set()
                for g in guards:
                    gw = f"cards/{cid}/guards.json ({g.get('id', '?')})"
                    for req in GUARD_REQUIRED:
                        if req not in g or g[req] is None or (isinstance(g[req], str) and not g[req].strip()):
                            err(gw, f"missing or empty {req}")
                    if g.get("card") != cid:
                        err(gw, f"card {g.get('card')!r} != directory {cid!r}")
                    gid = g.get("id")
                    if gid in seen_gids:
                        err(gw, "duplicate guard id")
                    elif isinstance(gid, str):
                        seen_gids.add(gid)
                    n_guards += 1
            except Exception as exc:
                err(f"cards/{cid}/guards.json", f"parse error: {exc}")

    # Validate baselines/<card>/<sdk>-<date>-<contributor>.json
    n_baselines = 0
    bdir = root / "baselines"
    if bdir.is_dir():
        for card_bdir in sorted(p for p in bdir.iterdir() if p.is_dir()):
            cid = card_bdir.name
            if cid not in seen_ids:
                err(f"baselines/{cid}", "card id not found in cards/index.json")
            for bf in sorted(card_bdir.glob("*.json")):
                bw = f"baselines/{cid}/{bf.name}"
                try:
                    bd = json.loads(bf.read_text(encoding="utf-8"))
                    if bd.get("schema_version") != "cngpu-selftest/v1":
                        err(bw, "schema_version must be cngpu-selftest/v1")
                    if not isinstance(bd.get("environment"), dict):
                        err(bw, "missing environment object")
                    results = bd.get("results")
                    if not isinstance(results, list) or not results:
                        err(bw, "missing non-empty results list")
                    else:
                        for r in results:
                            if r.get("verdict") not in VERDICTS:
                                err(bw, f"invalid verdict {r.get('verdict')!r}")
                    n_baselines += 1
                except Exception as exc:
                    err(bw, f"parse error: {exc}")

    if errors:
        for msg in errors:
            print(f"::error::{msg}")
        print(f"\nFAILED: {len(errors)} validation error(s).")
        return 1

    print(
        f"OK: {len(seen_ids)} cards ({n_lit} lit, {n_projects} projects, {n_upstream} upstream), "
        f"{n_errata} errata, {n_caps} capabilities, {n_guards} guards, {n_baselines} baseline(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else None))
