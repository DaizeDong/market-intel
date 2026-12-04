#!/usr/bin/env python3
"""
feedback-bump.py — Step -1 of refresh-protocol + cleanup auto-bump executor.

This script implements two pieces of the refresh-protocol (skills/market-intel/
reference/refresh-protocol.md):

    1. Step -1 (Procedure full sweep): consume every machine lane under
       the companion observations lanes since the last refresh, bucket entries by `outcome`, and emit the structured
       report that drives the rest of the sweep:
         - hot_domains (Discovery budget x2)
         - forced_recheck_slugs
         - auto_bump_slugs
         - top_priority (user_correction != null — highest weight)
         - by_outcome counts
         - price_pressure per domain (for P2 D-PRICE wave detection)

    2. Cleanup pass §8 "Auto-advance ## Last verified": for every slug that
       carries documentation-scoped outcome=verified with an evidence reference, advance its
       reference/tools/<slug>.md `## Last verified: YYYY-MM` line to the month
       of the most recent documentation check. A successful capability call alone
       does not re-verify pricing, installation, or the other claims in a tool document.

When to run:
    Step -1 of EVERY refresh sweep, before Horizon scan.
    Default window: 30 days. For first run / catch-up, pass --since with a
    90-day window per the protocol.

Usage:
    # report-only (default), 30-day window
    python skills/market-intel/scripts/feedback-bump.py

    # 90-day catch-up window, dump JSON
    python skills/market-intel/scripts/feedback-bump.py --since 2026-03-16 --out

    # actually mutate tool docs (cleanup pass auto-bump)
    python skills/market-intel/scripts/feedback-bump.py --mode bump --since 2026-03-16

Exit codes:
    0 — clean sweep (no hot domains, no P2 trigger)
    1 — hot_domains non-empty (this sweep needs extra attention)
    2 — P2 trigger fires (>=3 distinct D-PRICE domains in window)
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path


# --- paths -----------------------------------------------------------------

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config_paths
from live_run_contract import VALID_OUTCOMES, REVIEW_OUTCOMES, documentation_verified
from document_io import DocumentError, read_document, replace_document
import private_inventory

REPO_ROOT = Path(__file__).resolve().parents[3]
TOOLS_DIR = REPO_ROOT / "skills" / "market-intel" / "reference" / "tools"

SKILL = "market-intel"


def live_runs_path() -> list[Path] | None:
    """The live-run ledger, in the PRIVATE store. None when this skill is uninitialized.

    live-runs.jsonl records what happened during REAL research runs, which means it records what
    the operator was actually researching. It used to be git-tracked here; a public repo therefore
    accumulated their domains of interest and their findings, one line per run, forever. So it is
    DATA (see .dataclass.json) and it resolves outside the repo, with no in-repo fallback.

    A READER may degrade gracefully: "no ledger" is not an error, it is an uninitialized tool, and
    a sweep with no live-run feedback is simply a sweep with no live-run feedback. The WRITER
    (incident_helper.py) must NOT degrade -- silently dropping a real observation, or worse,
    falling back to a path inside the repo, is the whole bug this boundary exists to close.

    The ledger is the layout's observations node, one lane per machine (`<machine id>.jsonl`);
    the reader merges all. None means no companion.
    """
    lay = config_paths.layout()
    if lay.companion_root(required=False) is None:
        return None
    return sorted(path for path, _params in lay.entries("observations"))

LAST_VERIFIED_RE = re.compile(r"^(## Last verified:\s*)(\d{4}-\d{2})\s*$", re.MULTILINE)


def reconfigure_stdout_utf8() -> None:
    """Make stdout UTF-8 on Windows so unicode in detail fields doesn't blow up."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # py3.7+
    except Exception:
        sys.stdout = io.TextIOWrapper(
            sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True
        )


# --- jsonl loader ----------------------------------------------------------

def timestamp_utc(value: str) -> datetime:
    """Interpret legacy date-only/naive values as UTC and normalize offsets."""
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    try:
        return stamp.astimezone(timezone.utc)
    except OverflowError as exc:
        raise ValueError("timestamp is outside the supported UTC range") from exc


def load_live_runs(lanes: list[Path], since: str) -> list[dict]:
    """Read every observations lane, tolerate UTF-8 BOM, and filter by ts >= since.

    Malformed lines become explicit unknown events. A damaged ledger must not
    produce an empty, clean report or expose raw values in an error message.
    """
    if not lanes:
        print("WARN: no live-run lanes found in the observations node", file=sys.stderr)
        return []

    entries: list[dict] = []
    boundary = timestamp_utc(since)
    for lane in lanes:
        entries.extend(_load_lane(lane, since, boundary))
    return entries


def _load_lane(path: Path, since: str, boundary) -> list[dict]:
    entries: list[dict] = []
    # utf-8-sig swallows a BOM if present; plain utf-8 lines pass through unchanged.
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        for lineno, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if not isinstance(obj, dict) or any(not isinstance(obj.get(k), str)
                        for k in ('ts', 'domain', 'source', 'outcome')):
                    raise ValueError('invalid record shape')
                stamp = timestamp_utc(obj['ts'])
            except (ValueError, TypeError):
                obj = {'ts': since, 'source': '', 'domain': '', 'outcome': 'invalid_record',
                       'detail': f'Ledger lane {path.stem} line {lineno} needs review'}
                print(f"WARN: ledger lane {path.stem} line {lineno} is invalid; recorded for review",
                      file=sys.stderr)
                entries.append(obj)
                continue
            if stamp >= boundary:
                entries.append(obj)
    return entries


# --- slug extraction -------------------------------------------------------

# Listing the tools dir is the source of truth for valid slugs; cache it.
_TOOL_SLUGS_CACHE: list[str] | None = None


def _known_tool_slugs() -> list[str]:
    """Return all valid tool-doc basenames (without .md) under reference/tools/.

    Includes .core.md variants stripped to bare slug.
    """
    global _TOOL_SLUGS_CACHE
    if _TOOL_SLUGS_CACHE is not None:
        return _TOOL_SLUGS_CACHE
    slugs: list[str] = []
    if TOOLS_DIR.exists():
        for p in TOOLS_DIR.glob("*.md"):
            name = p.stem
            if name.endswith(".core"):
                name = name[: -len(".core")]
            slugs.append(name)
    _TOOL_SLUGS_CACHE = sorted(set(slugs))
    return _TOOL_SLUGS_CACHE


def extract_slug(source: str) -> str | None:
    """Pull a tool slug out of a `source` field.

    `source` is free-form, but writers typically use one of:
        - `shard/<slug>`
        - `d60/<slug>`
        - `tools/<slug>`
        - `<slug>` (bare; matches tools/<slug>.md or tools/<slug>-mcp.md etc.)
        - `<slug>-<qualifier>` (e.g. `buffer-turnstile`, `apollo-onboarding`,
          `ebay-developer-approval`)

    Returns None when no plausible slug could be recovered. Caller should
    surface this list for writer-side correction.
    """
    if not source:
        return None

    s = source.strip()
    # strip recognised path-like prefixes
    for prefix in ("shard/", "d60/", "tools/", "reference/tools/"):
        if s.startswith(prefix):
            s = s[len(prefix):]
            break

    # take only the first path segment if any slashes remain
    s = s.split("/")[0].strip()

    if not s:
        return None

    # normalise: lowercase, replace spaces with hyphens
    norm = s.lower().replace(" ", "-")

    known = _known_tool_slugs()
    if not known:
        # No tools dir to match against, return the normalised form best-effort.
        return norm

    # 1) exact match
    if norm in known:
        return norm

    # 2) prefix match, try peeling trailing `-qualifier` segments one at a time
    #    e.g. `apollo-onboarding` -> `apollo`, `buffer-turnstile` -> `buffer`,
    #    `ebay-developer-approval` -> `ebay-developer` -> `ebay`.
    parts = norm.split("-")
    for cut in range(len(parts) - 1, 0, -1):
        candidate = "-".join(parts[:cut])
        if candidate in known:
            return candidate

    # 3) suffix tolerance, `attio` matches `attio-mcp`, `hubspot` -> `hubspot-mcp`,
    #    `ebay` -> `ebay-api`.
    for slug in known:
        if slug.startswith(norm + "-") or slug.startswith(norm + "."):
            return slug

    # 4) substring fallback, unique match wins, ambiguous drops to None
    hits = [slug for slug in known if norm in slug]
    if len(hits) == 1:
        return hits[0]

    return None


# --- bucketing -------------------------------------------------------------

def bucket_entries(entries: list[dict]) -> dict:
    """Bucket entries by outcome and derive the Step -1 sets per protocol table.

    Returns a dict containing all fields the report will emit, plus an
    `unresolved_sources` list (sources we couldn't extract a slug from — useful
    for fixing the writer side).
    """
    by_outcome: Counter[str] = Counter()
    hot_domains: set[str] = set()
    forced_recheck: set[str] = set()
    # auto_bump_slugs is a {slug: latest_ts} dict so we can pick the most
    # recent verified date as the bump target (defensible later).
    auto_bump_slugs: dict[str, str] = {}
    top_priority: list[dict] = []
    open_questions: list[dict] = []
    price_pressure: Counter[str] = Counter()
    unresolved_sources: list[dict] = []
    unknown_outcomes: list[dict] = []
    verification_observations: list[dict] = []
    timestamp_issues: list[dict] = []
    latest_instants: dict[str, datetime] = {}
    now = datetime.now(timezone.utc)

    for e in entries:
        outcome = e.get("outcome") or ""
        domain = e.get("domain") or ""
        source = e.get("source") or ""
        ts = e.get("ts") or ""
        user_correction = e.get("user_correction")

        by_outcome[outcome] += 1
        try:
            stamp = timestamp_utc(ts)
            time_issue = "future_timestamp" if stamp > now else None
        except (ValueError, TypeError, AttributeError):
            stamp = None
            time_issue = "invalid_timestamp"
        if time_issue:
            timestamp_issues.append({"ts": ts, "source": source, "outcome": outcome,
                                     "reason": time_issue})
            if domain:
                hot_domains.add(domain)

        # user_correction always wins (highest priority signal)
        if user_correction is not None or outcome == "user_correction":
            top_priority.append(
                {
                    "ts": ts,
                    "domain": domain,
                    "source": source,
                    "user_correction": user_correction if user_correction is not None else e.get("detail", ""),
                }
            )

        slug = extract_slug(source)
        if outcome not in VALID_OUTCOMES:
            unknown_outcomes.append({"ts": ts, "source": source, "outcome": outcome})
            if domain:
                hot_domains.add(domain)
        if slug is None and source and outcome in {"dead", "verified", "price_mismatch"}:
            # only flag unresolved when slug extraction actually matters for this outcome
            unresolved_sources.append({"ts": ts, "source": source, "outcome": outcome})

        if outcome == "dead":
            if domain:
                hot_domains.add(domain)
            if slug:
                forced_recheck.add(slug)
        elif outcome == "barrier_found":
            if domain:
                hot_domains.add(domain)
                price_pressure[domain] += 1
        elif outcome in REVIEW_OUTCOMES:
            if domain:
                hot_domains.add(domain)
            open_questions.append(
                {
                    "ts": ts,
                    "domain": domain,
                    "source": source,
                    "outcome": outcome,
                    "detail": e.get("detail", ""),
                }
            )
        elif outcome == "price_mismatch":
            if slug:
                forced_recheck.add(slug)
        elif outcome == "verified":
            verification_observations.append({"ts": ts, "source": source,
                "capability": e.get("capability"), "verification_scope": e.get("verification_scope"),
                "evidence_ref": e.get("evidence_ref")})
            if slug and documentation_verified(e) and time_issue is None:
                # keep the latest ts for this slug
                prev = latest_instants.get(slug)
                if prev is None or stamp > prev:
                    auto_bump_slugs[slug] = ts
                    latest_instants[slug] = stamp

    return {
        "by_outcome": dict(by_outcome),
        "hot_domains": sorted(hot_domains),
        "forced_recheck_slugs": sorted(forced_recheck),
        "auto_bump_slugs": auto_bump_slugs,  # dict {slug: ts}
        "top_priority": top_priority,
        "open_questions": open_questions,
        "price_pressure": dict(price_pressure),
        "unresolved_sources": unresolved_sources,
        "unknown_outcomes": unknown_outcomes,
        "verification_observations": verification_observations,
        "timestamp_issues": timestamp_issues,
    }


# --- report ----------------------------------------------------------------

def build_report(buckets: dict, since: str, total: int) -> dict:
    """Assemble the JSON-shaped Step -1 report."""
    return {
        "since": since,
        "total_entries": total,
        "hot_domains": buckets["hot_domains"],
        "forced_recheck_slugs": buckets["forced_recheck_slugs"],
        "auto_bump_slugs": sorted(buckets["auto_bump_slugs"].keys()),
        "auto_bump_detail": buckets["auto_bump_slugs"],  # {slug: ts}
        "top_priority": buckets["top_priority"],
        "open_questions": buckets["open_questions"],
        "by_outcome": buckets["by_outcome"],
        "price_pressure": buckets["price_pressure"],
        "unresolved_sources": buckets["unresolved_sources"],
        "unknown_outcomes": buckets["unknown_outcomes"],
        "verification_observations": buckets["verification_observations"],
        "timestamp_issues": buckets["timestamp_issues"],
    }


def print_report(report: dict) -> None:
    """Pretty-print the report to stdout."""
    print("=" * 72)
    print("Step -1 — live-runs feedback report")
    print(f"  Window: since {report['since']}")
    print(f"  Total entries: {report['total_entries']}")
    print("=" * 72)

    print("\nBy outcome:")
    if not report["by_outcome"]:
        print("  (no entries)")
    for k, v in sorted(report["by_outcome"].items(), key=lambda kv: -kv[1]):
        print(f"  {k:20s} {v}")

    print(f"\nHot domains (Discovery budget x2): {len(report['hot_domains'])}")
    for d in report["hot_domains"]:
        print(f"  - {d}")

    print(f"\nForced recheck slugs: {len(report['forced_recheck_slugs'])}")
    for s in report["forced_recheck_slugs"]:
        print(f"  - {s}")

    print(f"\nAuto-bump candidates (documentation scope with evidence): {len(report['auto_bump_slugs'])}")
    for s in report["auto_bump_slugs"]:
        ts = report["auto_bump_detail"].get(s, "?")
        print(f"  - {s} (latest verified ts: {ts})")

    print(f"\nTop priority (user_correction != null): {len(report['top_priority'])}")
    for tp in report["top_priority"]:
        print(f"  - {tp['ts']} {tp['domain']}/{tp['source']} -> {tp['user_correction']!r}")

    print(f"\nPrice pressure per domain (D-PRICE-like barriers): "
          f"{len(report['price_pressure'])}")
    for d, n in sorted(report["price_pressure"].items(), key=lambda kv: -kv[1]):
        print(f"  - {d}: {n}")

    if report["unresolved_sources"]:
        print(f"\nUnresolved source fields (writer-side fix needed): "
              f"{len(report['unresolved_sources'])}")
        for u in report["unresolved_sources"]:
            print(f"  - {u['ts']} [{u['outcome']}] {u['source']!r}")
    if report["unknown_outcomes"]:
        print(f"\nWARN: {len(report['unknown_outcomes'])} unknown outcome(s); review writer contract")
    if report["timestamp_issues"]:
        print(f"\nWARN: {len(report['timestamp_issues'])} future or invalid timestamp(s); review required")


# --- p2 trigger ------------------------------------------------------------

def check_p2_trigger(price_pressure: dict, since: str) -> bool:
    """Return True if >=3 distinct domains show D-PRICE-like barriers.

    Per refresh-protocol Step -1 table: the 3rd D-PRICE wave in the window is
    the trigger to consider the `transport: brokerage` tier.
    """
    if sum(1 for n in price_pressure.values() if n >= 1) >= 3:
        print("")
        print(
            "WARNING: P2 trigger active: 3rd D-PRICE wave detected in window "
            f"since {since} — consider the brokerage tier in domains/web-scraping.md"
        )
        return True
    return False


# --- bump mode -------------------------------------------------------------

def _resolve_doc_path(slug: str) -> Path | None:
    """Find tools/<slug>.md or tools/<slug>.core.md (in that order)."""
    bare = TOOLS_DIR / f"{slug}.md"
    if os.path.lexists(bare):
        return bare
    core = TOOLS_DIR / f"{slug}.core.md"
    if os.path.lexists(core):
        return core
    return None


def bump_last_verified(auto_bump: dict[str, str]) -> list[dict]:
    """Advance `## Last verified: YYYY-MM` for each slug to its latest verified ts month.

    Skips a doc when the existing date is already >= the target month (time is
    monotone — never roll backwards). Reads BOM-tolerantly, writes plain UTF-8.

    Returns a list of {slug, path, old, new, status} records.
    """
    results: list[dict] = []
    now = datetime.now(timezone.utc)
    for slug, ts in sorted(auto_bump.items()):
        try:
            stamp = timestamp_utc(ts)
            eligible = stamp <= now
        except (ValueError, TypeError, AttributeError):
            eligible = False
        if not eligible:
            results.append({"slug": slug, "path": None, "old": None, "new": None,
                            "status": "review_required"})
            continue
        target_month = stamp.strftime("%Y-%m")
        doc = _resolve_doc_path(slug)
        if doc is None:
            results.append(
                {"slug": slug, "path": None, "old": None, "new": target_month,
                 "status": "not_found"}
            )
            continue

        text, expected = read_document(doc, TOOLS_DIR)
        m = LAST_VERIFIED_RE.search(text)
        if not m:
            results.append(
                {"slug": slug, "path": str(doc), "old": None, "new": target_month,
                 "status": "no_marker"}
            )
            continue

        old_month = m.group(2)
        if old_month >= target_month:
            results.append(
                {"slug": slug, "path": str(doc), "old": old_month, "new": old_month,
                 "status": "already_current"}
            )
            continue

        new_text = LAST_VERIFIED_RE.sub(
            lambda mm, nm=target_month: f"{mm.group(1)}{nm}", text, count=1
        )
        replace_document(doc, TOOLS_DIR, new_text, expected)
        results.append(
            {"slug": slug, "path": str(doc), "old": old_month, "new": target_month,
             "status": "bumped"}
        )

    return results


def print_bump_results(results: list[dict]) -> None:
    """Pretty-print the bump table."""
    print("\n" + "=" * 72)
    print("Auto-bump results")
    print("=" * 72)
    if not results:
        print("  (no auto-bump candidates)")
        return
    width = max((len(r["slug"]) for r in results), default=10)
    for r in results:
        old = r["old"] or "----"
        new = r["new"] or "----"
        print(f"  {r['slug']:{width}s}  {old} -> {new}  [{r['status']}]")
    n_bumped = sum(1 for r in results if r["status"] == "bumped")
    print(f"\n  Bumped: {n_bumped}/{len(results)}")


# --- main ------------------------------------------------------------------

def default_since() -> str:
    """30 days ago in YYYY-MM-DD."""
    return (datetime.now(timezone.utc).date() - timedelta(days=30)).isoformat()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """CLI definition."""
    p = argparse.ArgumentParser(
        description="Step -1 + cleanup auto-bump for the market-intel refresh sweep.",
    )
    p.add_argument(
        "--since",
        default=default_since(),
        help="YYYY-MM-DD lower bound (inclusive) on ts. Default: 30 days ago.",
    )
    p.add_argument(
        "--mode",
        choices=("report", "bump"),
        default="report",
        help="report (default) just prints; bump modifies tools/<slug>.md.",
    )
    p.add_argument(
        "--out",
        nargs="?",
        const="",
        default=None,
        help="Save the JSON report: alone, to the machine-local feedback node; with a path, there.",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point. Returns the process exit code."""
    reconfigure_stdout_utf8()
    args = parse_args(argv)

    # validate --since format early so a typo doesn't silently match nothing
    try:
        datetime.strptime(args.since, "%Y-%m-%d")
    except ValueError:
        print(f"ERROR: --since must be YYYY-MM-DD, got {args.since!r}", file=sys.stderr)
        return 64

    destination = None
    if args.out is not None:
        try:
            destination = private_inventory.resolve_destination("feedback", path=args.out or None)
        except private_inventory.InventoryError as exc:
            print(f"ERROR: report destination refused: {exc}", file=sys.stderr)
            return 2
    try:
        lr = live_runs_path()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"ERROR: feedback configuration refused: {exc}", file=sys.stderr)
        return 2
    if lr is None:
        print("market-intel is uninitialized: no private data dir, so there is no live-run ledger")
        print("to consume. That is the correct state for a freshly cloned public skill -- it ships")
        print("as a tool, not as somebody's research history. Point it at your own store:")
        print("    Initialize a versioned PRIVATE companion (reference/companion-config-repo.md), then")
        print("    select it with MARKET_INTEL_CONFIG.")
        print("The shape is in skills/market-intel/reference/live-runs.jsonl.example.")
        print("\nStep -1 skipped: no feedback ledger is initialized.")
        return 0

    entries = load_live_runs(lr, args.since)
    buckets = bucket_entries(entries)
    report = build_report(buckets, args.since, len(entries))

    print_report(report)
    p2 = check_p2_trigger(buckets["price_pressure"], args.since)

    if args.mode == "bump":
        try:
            results = bump_last_verified(buckets["auto_bump_slugs"])
        except DocumentError as exc:
            print(f"ERROR: document edit refused: {exc}", file=sys.stderr)
            return 2
        print_bump_results(results)
        report["bump_results"] = results

    if args.out is not None:
        try:
            saved = private_inventory.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                                 "feedback", destination)
        except private_inventory.InventoryError as exc:
            print(f"ERROR: report persistence failed: {exc}", file=sys.stderr)
            return 2
        print(f"\nReport written; node {saved.where}")

    # exit-code policy:
    #   2 if P2 trigger fires (highest priority signal)
    #   1 if hot_domains non-empty
    #   0 otherwise
    if p2:
        return 2
    if report["hot_domains"] or report["unknown_outcomes"] or report["timestamp_issues"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
