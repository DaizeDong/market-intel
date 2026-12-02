"""Schema 0 -> 1: split the legacy root registry.json into configuration and observations.

Configuration (what the owner chose) goes to config/registry.json in the shape of
config.schema.json. Observations (health, dated capability checks, repair notes and the
registry-level summary) go to the DATA file data/registry-observations.json, keyed by slug.
The legacy envelope (schema_version, spec, spec_url) is retired; the stamp replaces it.

Two values are reshaped, never dropped: a domain written as "name (remark)" keeps the name and
moves the remark into notes, and a per-entry comment is folded into notes. Keys this module
does not know stay in the configuration, so the stored-schema check names them and the
migration refuses until the owner decides where they belong.
"""
import re

LEGACY = "registry.json"
CONFIG = "config/registry.json"
OBSERVATIONS = "data/registry-observations.json"

CONFIG_ORDER = ("slug", "installed", "matrix_slug", "matrix_origin", "domain", "tier", "transport",
                "transports", "mcp_server_name", "read_route", "ban_risk", "model_tier",
                "deprecation_code", "replacement_for", "expires", "rotate_after", "credential_ref",
                "evidence_url", "notes")
OBSERVED = ("health_last", "health_checked", "health_last_is_legacy", "checks", "repair_observation",
            "repair_observation_history", "browser_repair_observation")
ENVELOPE_DATA = ("generated", "machine", "comment", "summary", "pending_registrations",
                 "evidence_schema_version")
RETIRED = ("schema_version", "spec", "spec_url")
DOMAIN_REMARK = re.compile(r"^([a-z0-9]+(?:-[a-z0-9]+)*)\s+\((.+)\)$")


def _note(entry, text):
    entry["notes"] = "%s %s" % (entry["notes"], text) if entry.get("notes") else text


def split_tool(tool):
    """(configuration entry, observations) for one legacy tools[] entry."""
    config, observed, rest = {}, {}, dict(tool)
    for key in OBSERVED:
        if key in rest:
            observed[key] = rest.pop(key)
    comment = rest.pop("comment", None)
    domain = rest.get("domain")
    remark = DOMAIN_REMARK.match(domain) if isinstance(domain, str) else None
    if remark:
        rest["domain"] = remark.group(1)
    for key in CONFIG_ORDER:
        if key in rest:
            config[key] = rest.pop(key)
    config.update(rest)  # unknown keys stay visible to the stored-schema check
    if remark:
        _note(config, "(%s)" % remark.group(2))
    if comment:
        _note(config, comment)
    return config, observed


def migrate(tree, ctx):
    legacy = tree.pop(LEGACY, None)
    if legacy is None:
        return tree
    if not isinstance(legacy, dict):
        legacy = {"tools": legacy}
    envelope = {k: v for k, v in legacy.items() if k not in ("tools", *RETIRED)}
    tools, observed = [], {}
    for tool in legacy.get("tools") or []:
        config, seen = split_tool(tool)
        tools.append(config)
        if seen:
            observed[config.get("slug")] = seen
    configuration = {k: v for k, v in envelope.items() if k not in ENVELOPE_DATA}
    configuration["tools"] = tools
    tree[CONFIG] = configuration
    previous = tree.get(OBSERVATIONS) or {}
    data = {"schema_version": 1}
    data.update({k: envelope[k] for k in ENVELOPE_DATA if k in envelope})
    data.update({k: v for k, v in previous.items() if k not in ("schema_version", "tools")})
    merged = dict(previous.get("tools") or {})
    for slug, seen in observed.items():
        merged[slug] = dict(seen, **merged.get(slug, {}))
    data["tools"] = merged
    tree[OBSERVATIONS] = data
    return tree
