"""Bind shared companion discovery and the companion layout (layout.json) to this skill."""
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKILL = "market-intel"
INSTALL = 'fleet_guards is not installed; install it: pip install -e "$(git config --get fleet.guards)"'


@lru_cache(maxsize=1)
def resolver():
    try:
        from fleet_guards.runtime import companion_resolver
    except ImportError as exc:
        raise RuntimeError(INSTALL) from exc
    return companion_resolver(source_root=ROOT)


@lru_cache(maxsize=1)
def layout():
    """The compiled layout.json: code names an address and the tree decides where it lives."""
    try:
        from fleet_guards.runtime import layout as compile_layout
    except ImportError as exc:
        raise RuntimeError(INSTALL) from exc
    return compile_layout(source_root=ROOT)


def companion_root(override=None):
    """The configuration root: an explicit path, else the shared resolver's order (or None).

    The order is --config-dir, MARKET_INTEL_CONFIG, then the proven sibling market-intel-config
    (CONFIG.md)."""
    found = resolver().resolve_config_root(SKILL, explicit=override)
    return None if found is None else Path(found[0]).resolve()
