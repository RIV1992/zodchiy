#!/usr/bin/env python3
"""Check this repository's structure, relative Markdown links, and core budget.

Uses only the Python standard library. Does not evaluate design quality or
replace human review of public content.
"""

import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "skills/zodchiy"
CORE_WORD_LIMIT = 702
PROJECT_FILES = (
    "README.md", "README.ru.md", "LICENSE", "CHANGELOG.md", "CONTRIBUTING.md",
    "docs/installation.md", "docs/development.md", "docs/evaluation.md",
)
PACKAGE_FILES = (
    "SKILL.md", "agents/openai.yaml",
    "references/workspaces.md",
    "references/explanation.md",
    "references/reading.md",
    "references/visual-direction.md",
    "references/learning.md",
    "references/catalog.md",
    "references/air-constructivism.md",
    "references/presence-gouache.md",
    "references/material-presence.md",
    "data/profiles.json",
)


def contrast(first, second):
    def luminance(color):
        channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                  for c in channels]
        return sum(c * weight for c, weight in zip(linear, (0.2126, 0.7152, 0.0722)))

    bright, dark = sorted((luminance(first), luminance(second)), reverse=True)
    return (bright + 0.05) / (dark + 0.05)


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"Duplicate profile key: {key}")
        result[key] = value
    return result


def validate_profiles(content):
    """Validate the authored light-profile contract, not a rendered interface."""
    errors = []
    checks = 0
    try:
        data = json.loads(content, object_pairs_hook=unique_keys)
        if type(data["schema_version"]) is not int or data["schema_version"] != 1:
            raise ValueError("Unsupported profile schema")
        required_roles = {"canvas", "surface", "surfaceMuted", "ink", "inkMuted",
                          "border", "subtleBorder", "accent", "accentInk", "accentSoft", "focus"}

        def color(value):
            if not isinstance(value, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
                raise ValueError(f"Invalid sRGB HEX: {value!r}")

        def pair(label, foreground, background, minimum):
            nonlocal checks
            checks += 1
            ratio = contrast(foreground, background)
            if ratio < minimum:
                errors.append(f"{label}: {ratio:.3f}:1 below {minimum}:1")

        if set(data["themes"]) != {"open", "clear", "warm", "balanced", "focused"}:
            raise ValueError("Unexpected theme IDs")
        actions = data["actions"]
        if set(actions) != {"primaryBackground", "primaryForeground", "secondaryBackground",
                            "secondaryForeground", "secondaryBorder", "selectedBackground",
                            "selectedForeground", "link", "linkDecoration"}:
            raise ValueError("Incomplete or unexpected action roles")
        for name, theme in data["themes"].items():
            tokens = theme["tokens"]
            if theme["mode"] != "light" or set(tokens) != required_roles:
                raise ValueError(f"Incomplete light profile: {name}")
            for value in tokens.values():
                color(value)
            for foreground in ("ink", "inkMuted"):
                for background in ("canvas", "surface", "surfaceMuted"):
                    pair(f"{name}.{foreground}/{background}", tokens[foreground], tokens[background], 4.5)
            for foreground, background in (("accentInk", "accent"), ("ink", "accentSoft")):
                pair(f"{name}.{foreground}/{background}", tokens[foreground], tokens[background], 4.5)
            for background in ("canvas", "surface", "surfaceMuted"):
                pair(f"{name}.border/{background}", tokens["border"], tokens[background], 3)
            pair(f"{name}.focus/surface", tokens["focus"], tokens["surface"], 3)
            colors = {}
            for action, value in actions.items():
                if action == "linkDecoration":
                    if value != "underline":
                        raise ValueError("Text links must preserve their underline")
                elif not (isinstance(value, str) and value.startswith("{") and
                          value.endswith("}") and value[1:-1] in tokens):
                    raise ValueError(f"Unknown role alias: {action}={value!r}")
                else:
                    colors[action] = tokens[value[1:-1]]
            # A valid token name alone does not ensure legible action text.
            for action in ("primary", "secondary", "selected"):
                pair(f"{name}.{action}", colors[action + "Foreground"],
                     colors[action + "Background"], 4.5)
            pair(f"{name}.secondaryBorder", colors["secondaryBorder"], colors["secondaryBackground"], 3)
            for background in ("canvas", "surface", "surfaceMuted"):
                pair(f"{name}.link/{background}", colors["link"], tokens[background], 4.5)
        if set(data["semantics"]) != {"error", "success", "warning", "info"}:
            raise ValueError("Incomplete semantic roles")
        for name, state in data["semantics"].items():
            color(state["foreground"])
            color(state["background"])
            pair(name, state["foreground"], state["background"], 4.5)
        type_profiles = data["typography"]
        if set(type_profiles) != {"mp-noto", "editorial-golos-literata"}:
            raise ValueError("Unexpected typography profiles")
        for profile in type_profiles.values():
            for role in ("sans", "serif"):
                families = profile["families"][role]
                if not isinstance(families, list) or not families or not all(isinstance(f, str) and f for f in families):
                    raise ValueError(f"Invalid font families: {role}")
        if set(type_profiles["mp-noto"]["roles"]) != {"title", "section", "block", "body", "ui", "metadata", "quote"}:
            raise ValueError("Incomplete typography role scale")

        def positive(record, field):
            value = record[field]
            if type(value) not in (int, float) or not 0 < value < math.inf:
                raise ValueError(f"Expected a positive finite {field}")
            return value

        scale = type_profiles["mp-noto"]
        positive(scale, "referenceRootPx")
        viewport = scale["fluidViewportPx"]
        if positive(viewport, "min") >= positive(viewport, "max"):
            raise ValueError("Invalid viewport range")
        for role, spec in scale["roles"].items():
            positive(spec, "lineHeight")
            if role in {"title", "section", "quote"}:
                if positive(spec, "minPx") > positive(spec, "maxPx"):
                    raise ValueError(f"Invalid size range: {role}")
            else:
                positive(spec, "sizePx")
        if not type_profiles["editorial-golos-literata"]["scale_policy"]:
            raise ValueError("Editorial typography needs a project scale policy")
        image = data["image_palettes"]["air-print"]
        if image["kind"] != "image-only" or set(image["colors"]) != {"blue", "terracotta", "paper"}:
            raise ValueError("Invalid print image palette")
        for value in image["colors"].values():
            color(value)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        errors.append(f"Profiles: {error}")
    return errors, checks


def check_markdown(path, content, root, links=None):
    errors = []
    # Ignore code examples in the Markdown subset used by this package.
    prose = re.sub(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", "", content,
                   flags=re.MULTILINE | re.DOTALL)
    prose = re.sub(r"(`+)[^`\n]*?\1", "", prose)
    for target in re.findall(r"\[[^\]]*\]\(([^\s)]+)\)", prose):
        url = urlsplit(target)
        if url.scheme in ("https", "http", "mailto") or target.startswith("#"):
            continue
        local = Path(unquote(url.path))
        resolved = (path.parent / local).resolve()
        if (url.scheme or url.netloc or local.is_absolute() or
                not resolved.is_relative_to(root) or not resolved.exists()):
            errors.append(f"Broken local link in {path.relative_to(root)}: {target}")
        elif links is not None:
            links.add(resolved.relative_to(root).as_posix())
    if re.search(r"libfile_[A-Za-z0-9]|sediment://|sandbox:/|/workspace/|/root/\.codex/", content):
        errors.append(f"Internal file reference in {path.relative_to(root)}")
    return errors


def validate_package(root, expected_digest=None):
    if root.name != "zodchiy" or root.is_symlink() or not root.is_dir():
        return ["Expected a real directory named zodchiy"]
    root = root.resolve()
    expected = set(PACKAGE_FILES)
    expected.update(str(Path(name).parent) for name in PACKAGE_FILES if "/" in name)
    entries = {path.relative_to(root).as_posix(): path for path in root.rglob("*")}
    errors = [f"Missing package entry: {name}" for name in sorted(expected - entries.keys())]
    for name, path in entries.items():
        if name not in expected or path.is_symlink():
            errors.append(f"Unexpected package entry or symlink: {name}")
        elif not (path.is_file() if name in PACKAGE_FILES else path.is_dir()):
            errors.append(f"Wrong entry type: {name}")
    if errors:
        return errors

    digest = hashlib.sha256()
    texts, links = {}, {}
    for name in sorted(PACKAGE_FILES):
        raw = entries[name].read_bytes()
        digest.update(name.encode() + b"\0" + hashlib.sha256(raw).digest())
        content = texts[name] = raw.decode("utf-8").replace("\r\n", "\n")
        if not content.strip():
            errors.append(f"Empty file: {name}")
        if name.endswith(".md"):
            links[name] = set()
            errors.extend(check_markdown(entries[name], content, root, links[name]))

    reachable = set()
    pending = {"SKILL.md"}
    while pending:
        source = pending.pop()
        reachable.add(source)
        pending.update(links.get(source, set()) - reachable)
    for name in sorted(set(PACKAGE_FILES) - reachable - {"agents/openai.yaml"}):
        errors.append(f"Unreachable from SKILL.md: {name}")

    core = texts["SKILL.md"]
    words = len(core.split())
    print(f"Core: {words}/{CORE_WORD_LIMIT} whitespace-separated words")
    if words > CORE_WORD_LIMIT:
        errors.append("Core exceeds the agreed word budget")
    # Local profile: literal, single-line quoted text, no escapes or extra keys.
    header = re.match(r'\A---\nname: zodchiy\ndescription: "([^"\\\n]*)"\n---\n', core)
    if not header or not header[1].strip() or len(header[1]) > 1024:
        errors.append("Expected a quoted description of 1–1024 characters in frontmatter")

    profile_errors, checks = validate_profiles(texts["data/profiles.json"])
    errors.extend(profile_errors)
    print(f"Profiles: {checks} specified opaque color pairs checked")
    if expected_digest is not None and digest.hexdigest() != expected_digest:
        errors.append(f"Package SHA-256 mismatch: {digest.hexdigest()}")
    if not errors:
        print(f"Package SHA-256: {digest.hexdigest()}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, help="check only this standalone zodchiy directory")
    parser.add_argument("--expect-sha256", help="reject changes to the reviewed package")
    args = parser.parse_args()
    try:
        errors = validate_package(args.package or PACKAGE, args.expect_sha256)
        if args.package is None:
            for relative in PROJECT_FILES:
                path = ROOT / relative
                if not path.is_file() or not path.read_text(encoding="utf-8").strip():
                    errors.append(f"Missing or empty file: {relative}")
            for path in sorted(ROOT.rglob("*.md")):
                if ".git" not in path.parts and not path.is_relative_to(PACKAGE):
                    errors.extend(check_markdown(path, path.read_text(encoding="utf-8"), ROOT))
    except (OSError, ValueError) as error:
        errors = [str(error)]
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors))
        return 1
    print("Package checks passed. This is not a design-quality evaluation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
