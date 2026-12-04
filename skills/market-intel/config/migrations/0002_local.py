"""Schema 1 -> 2, machine-local step: move the files Git does not carry into the layout v2 tree.

`config_cli.py migrate --apply` moves every tracked file. Ignored files (credential projections,
encrypted session snapshots, caches and helper logs) exist only on the machine that wrote them,
so each machine runs this step once, after it pulled or applied the migration:

    python skills/market-intel/config/migrations/0002_local.py            # plan
    python skills/market-intel/config/migrations/0002_local.py --apply    # move, byte for byte

Moves are verified by SHA-256 and print names and sizes only, never a value. A destination that
already holds different bytes stops the step. Caches go to the machine-local root and are
otherwise losable. The snapshot receipt's absolute pointer is rewritten to the new folder.
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "skills" / "market-intel" / "scripts"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plan(companion, local):
    """[(source, destination)] for every machine-local file still at a schema 1 path."""
    steps = []
    secrets = companion / "secrets"
    for p in sorted(secrets.glob("*")):
        if p.is_file() and p.suffix in (".env", ".json"):
            steps.append((p, secrets / "sources" / p.name))
    old = companion / "data" / "credential-backups"
    for p in sorted(old.glob("*")) if old.is_dir() else []:
        if p.is_file():
            steps.append((p, secrets / "snapshots" / p.name))
    for name, target in (("gh-api-cache.json", "github.json"), ("l0-cache.json", "links.json")):
        p = companion / "data" / "cache" / name
        if p.is_file():
            steps.append((p, local / "cache" / target))
    reads = companion / "data" / "browser-reads"
    for p in sorted(reads.rglob("*")) if reads.is_dir() else []:
        if p.is_file():
            steps.append((p, companion / "data" / "probes" / "browser-reads" / p.relative_to(reads)))
    log = companion / "metrics" / "config-bridge.audit.jsonl"
    if log.is_file():
        steps.append((log, companion / "data" / "setup-log.jsonl"))
    return steps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--config-dir", help="the companion root (default: the layout's resolution)")
    args = ap.parse_args(argv)
    try:
        from fleet_guards.runtime import layout
    except ImportError:
        print('fleet_guards is not installed; run: pip install -e "$(git config --get fleet.guards)"', file=sys.stderr)
        return 2
    lay = layout(source_root=REPO, companion=args.config_dir)
    companion, local = Path(lay.companion_root()), Path(lay.local_root())
    print("companion %s\nlocal root %s" % (companion, local))
    steps = plan(companion, local)
    stop = 0
    for src, dst in steps:
        state = "move"
        if dst.exists():
            state = "done (same bytes)" if sha(dst) == sha(src) else "STOP (destination differs)"
            stop += state.startswith("STOP")
        print("  %-22s %s -> %s (%d bytes)" % (state, src.relative_to(companion).as_posix(),
                                              dst.relative_to(companion).as_posix() if dst.is_relative_to(companion)
                                              else "<local>/" + dst.relative_to(local).as_posix(), src.stat().st_size))
    if stop:
        print("stopped: %d destination(s) hold different bytes; resolve them, then rerun" % stop)
        return 1
    if not args.apply:
        print("%d step(s); dry run, rerun with --apply" % len(steps))
        return 0
    old_snapshots, new_snapshots = companion / "data" / "credential-backups", companion / "secrets" / "snapshots"
    for src, dst in steps:
        digest = sha(src)
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        if sha(dst) != digest:
            print("STOP: %s did not copy byte for byte" % dst.name, file=sys.stderr)
            return 1
        src.unlink()
    receipt = new_snapshots / "latest.json"
    if receipt.is_file():
        value = json.loads(receipt.read_text(encoding="utf-8"))
        ref = value.get("snapshot_ref")
        if ref and Path(ref).parent.resolve() == old_snapshots.resolve():
            value["snapshot_ref"] = str(new_snapshots / Path(ref).name)
            receipt.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print("  rewrote the snapshot receipt pointer to the snapshots folder")
    for d in (old_snapshots, companion / "data" / "cache", companion / "data" / "browser-reads",
              companion / "metrics", companion / ".staging", companion / "data" / "inventory"):
        if d.is_dir():
            for sub in sorted((p for p in d.rglob("*") if p.is_dir()), key=lambda p: -len(p.parts)):
                if not any(sub.iterdir()):
                    sub.rmdir()
            if not any(d.iterdir()):
                d.rmdir()
    print("%d file(s) moved" % len(steps))
    return 0


if __name__ == "__main__":
    sys.exit(main())
