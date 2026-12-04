"""Schema 1 -> 2: adopt layout.json. The source observations become the source-checks node.

The tracked tree moves through the transition's data_moves (git mv). This module rewrites the
values that name companion paths, so they still dereference after the move:
- every evidence reference recorded in a source check points at the file's new home;
- in config/registry.json, a read route's helper arguments (scripts/ -> config/helpers/), its
  runbook (runbooks/ -> notes/runbooks/) and a credential path in notes (secrets/ ->
  secrets/sources/). No other configuration value changes and no default is written.
Values are otherwise kept; no observation is added or dropped. Machine-local files move in
0002_local.py.
"""
import re

OLD = "data/registry-observations.json"
NEW = "data/source-checks.json"
REGISTRY = "config/registry.json"

# Old companion prefix -> new prefix, longest first so a nested prefix wins.
PREFIXES = (
    ("data/deliverables/maintenance/", "data/reports/"),
    ("data/deliverables/research/", "data/reports/"),
    ("data/credential-backups/", "secrets/snapshots/"),
    ("data/browser-runtime/", "data/probes/browser-runtime/"),
    ("data/library-runs/", "data/probes/library-runs/"),
    ("data/browser-reads/", "data/probes/browser-reads/"),
    ("data/accounts/inventory.json", "data/account-inventory.json"),
    ("data/accounts/", "data/evidence/"),
)


def repath(value):
    if isinstance(value, str):
        for old, new in PREFIXES:
            value = value.replace(old, new)
        return value
    if isinstance(value, list):
        return [repath(v) for v in value]
    if isinstance(value, dict):
        return {k: repath(v) for k, v in value.items()}
    return value


def registry(value):
    for tool in value.get("tools") or []:
        route = tool.get("read_route")
        if isinstance(route, dict):
            route["args"] = [re.sub(r"^scripts/", "config/helpers/", a) if isinstance(a, str) else a
                             for a in route.get("args") or []]
            if isinstance(route.get("runbook"), str):
                route["runbook"] = re.sub(r"^runbooks/", "notes/runbooks/", route["runbook"])
        if isinstance(tool.get("notes"), str):
            tool["notes"] = re.sub(r"(?<![A-Za-z0-9_./-])secrets/(?!sources/)", "secrets/sources/", tool["notes"])
    return value


def migrate(tree, ctx):
    observed = tree.pop(OLD, None)
    if observed is not None:
        tree[NEW] = repath(observed)
    if isinstance(tree.get(REGISTRY), dict):
        tree[REGISTRY] = registry(tree[REGISTRY])
    return tree
