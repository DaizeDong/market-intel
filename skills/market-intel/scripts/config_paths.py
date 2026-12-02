"""Bind shared companion discovery to this skill's supported runtime layout."""
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKILL = "market-intel"


@lru_cache(maxsize=1)
def resolver():
    try:
        from fleet_guards.runtime import companion_resolver
    except ImportError as exc:
        raise RuntimeError(
            'fleet_guards is not installed; install it: pip install -e "$(git config --get fleet.guards)"'
        ) from exc
    return companion_resolver(source_root=ROOT)


def companion_root(override=None):
    """The configuration root: an explicit path, else the shared resolver's order (or None).

    The order is --config-dir, MARKET_INTEL_CONFIG, MARKET_INTEL_DATA_DIR when it ends in data,
    then the proven sibling market-intel-config (CONFIG.md)."""
    found = resolver().resolve_config_root(SKILL, explicit=override)
    return None if found is None else Path(found[0]).resolve()


def data_directory():
    """Real-run output lives at <companion>/data, the companion found by the DATA resolver."""
    root = resolver().resolve_companion_root(SKILL)
    return None if root is None else Path(root).resolve() / "data"
