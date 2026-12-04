#!/usr/bin/env python3
"""The market-intel verify step: is the selected companion ready to use?

It loads the configuration through skill_config.py (stamp, stored schema, defaults, effective
schema and the declared cross-field checks), then checks what a schema cannot see: every
installed source has its config/sources/<slug>/ templates with an mcpServers object, the companion
ignores its credential projections (secrets/sources/), and config/registry.json names no absolute path. It never opens a
credential, never calls a provider and prints no value; provider access is verified in the
session that uses the source (reference/host-capabilities.md).

Usage: python verify_config.py [--config-dir <companion>]
Exit 0 READY, 1 NOT READY, 2 when the configuration cannot be loaded.
"""
import argparse
import fnmatch
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skill_config  # noqa: E402

ABSOLUTE = ("C:\\", "C:/", "/home/", "/Users/", "/root/")


def template_problems(root, tools):
    """Missing or malformed per-source templates for installed entries, by list index."""
    problems = []
    for index, tool in enumerate(tools):
        if not tool["installed"]:
            continue
        directory = os.path.join(root, "config", "sources", tool["slug"])
        for filename in ("claude.json.template", "env.template"):
            if not os.path.isfile(os.path.join(directory, filename)):
                problems.append("tools[%d] needs config/sources/<slug>/%s" % (index, filename))
        template = os.path.join(directory, "claude.json.template")
        if os.path.isfile(template):
            try:
                with open(template, encoding="utf-8-sig") as stream:
                    payload = json.load(stream)
                if not isinstance(payload, dict) or not isinstance(payload.get("mcpServers"), dict):
                    problems.append("tools[%d] claude.json.template needs an mcpServers object" % index)
            except (OSError, ValueError):
                problems.append("tools[%d] claude.json.template must be readable JSON" % index)
    return problems


def ignores_secrets(root):
    """True when .gitignore keeps the credential projections (secrets/sources/) out of history."""
    path = os.path.join(root, ".gitignore")
    if not os.path.isfile(path):
        return False
    with open(path, encoding="utf-8", errors="replace") as stream:
        rules = [line.strip() for line in stream if line.strip() and not line.startswith("#")]
    probe = "secrets/sources/example.env"
    ignored = False
    for rule in rules:
        negate = rule.startswith("!")
        pattern = (rule[1:] if negate else rule).lstrip("/")
        if fnmatch.fnmatch(probe, pattern) or fnmatch.fnmatch(probe, pattern.rstrip("/") + "/*") \
                or fnmatch.fnmatch("example.env", pattern):
            ignored = not negate
    return ignored


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config-dir", default=None, help="the companion root; taken on trust")
    a = ap.parse_args(argv)
    try:
        cfg = skill_config.load_config(__file__, config_dir=a.config_dir)
    except skill_config.Uninitialized as exc:
        print("NOT READY: %s" % exc)
        return 1
    except skill_config.ConfigProblem as exc:
        print("NOT READY (%s): %s" % (type(exc).__name__, exc))
        return 2
    root = str(cfg.root)
    tools = skill_config.thaw(cfg.get("registry", "/tools"))
    print("market-intel configuration at %s (%s), schema %d" % (root, cfg.source, cfg.skill.version))
    print("-" * 60)
    results = [("configuration loads and validates", True, "")]
    installed = sum(1 for t in tools if t["installed"])
    results.append(("at least one installed source", installed > 0,
                    "configure an entry with installed=true" if not installed else ""))
    problems = template_problems(root, tools)
    results.append(("templates for installed sources", not problems, "; ".join(problems)))
    results.append((".gitignore keeps secrets/sources/ out of history", ignores_secrets(root),
                    "regenerate the companion .gitignore: companion_readme.py <market-intel> <companion>"))
    registry = os.path.join(root, "config", "registry.json")
    text = open(registry, encoding="utf-8", errors="replace").read() if os.path.isfile(registry) else ""
    results.append(("config/registry.json names no absolute path", not any(s in text for s in ABSOLUTE),
                    "use paths relative to the companion or ~"))
    failed = 0
    for name, ok, detail in results:
        failed += not ok
        print("  [%s] %s%s" % ("PASS" if ok else "FAIL", name, "  -> " + detail if detail and not ok else ""))
    print("-" * 60)
    print("%d of %d sources installed" % (installed, len(tools)))
    if failed:
        print("NOT READY: %d check(s) failed." % failed)
        return 1
    print("READY: provider access is not probed; verify the selected operation in the session.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
