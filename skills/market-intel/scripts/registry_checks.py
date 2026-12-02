"""Cross-field checks on the configured registry, run by the config loader (x-config checks)."""


def unique_slugs(view):
    """Each tools[] slug names one tools/<slug>/ directory, so a repeated slug is an error."""
    seen, repeated = set(), 0
    for tool in (view.get("registry") or {}).get("tools") or ():
        slug = tool.get("slug")
        if slug in seen:
            repeated += 1
        seen.add(slug)
    if repeated:
        return ["config/registry.json /tools/*/slug: must be unique (%d repeated)" % repeated]
    return []
