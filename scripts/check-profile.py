#!/usr/bin/env python3
"""Deterministic $0 validator for siso-os/.github profile/README.md.

Checks:
  1. Line-count budget (<= 140 lines by default).
  2. Zero stale/retired links or 7-pillar copy.
  3. Zero private leaks (local paths, Tailscale CGNAT IPs, .ts.net hosts,
     loopback/LAN URLs, secret token prefixes, optional external deny terms).
  4. Zero deprecated/blocked GitHub README media syntax.
  5. Every referenced local relative asset exists in the repository.
  6. Every Markdown/HTML table link is a well-formed HTTPS URL.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Iterable, Sequence
from urllib.parse import urlparse

MAX_LINES_DEFAULT = 140
SELF_RAW_PREFIX_RE = re.compile(
    r"^https://raw\.githubusercontent\.com/siso-os/\.github/(?:main|HEAD)/(.+)$"
)

STALE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("retired business-os subdomain", re.compile(r"business-os\.sisolabs\.space", re.IGNORECASE)),
    (
        "retired pages preview URL",
        re.compile(r"business-os-kit\.siso-show\.pages\.dev", re.IGNORECASE),
    ),
    ("retired agent-base path", re.compile(r"\bagent-base\b", re.IGNORECASE)),
    ("stale 7-pillar copy", re.compile(r"\b(?:7|seven)[\s-]+pillars?\b", re.IGNORECASE)),
    ("stale seven-parts copy", re.compile(r"\b(?:7|seven)[\s-]+parts\b", re.IGNORECASE)),
)

LEAK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("local macOS path (/Users/)", re.compile(r"(?<![A-Za-z0-9_])/Users/")),
    ("local Linux home path (/home/)", re.compile(r"(?<![A-Za-z0-9_])/home/[A-Za-z0-9._-]+/")),
    ("local Windows path (C:\\Users\\)", re.compile(r"[A-Za-z]:\\Users\\")),
    ("Tailnet domain (.ts.net)", re.compile(r"\.ts\.net\b", re.IGNORECASE)),
    (
        "loopback or private LAN URL",
        re.compile(
            r"https?://(?:localhost|127\.0\.0\.1|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3})(?::\d+)?\b",
            re.IGNORECASE,
        ),
    ),
    (
        "secret token prefix",
        re.compile(
            r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-(?:ant|proj)-[A-Za-z0-9_-]{16,}|xox[baprs]-[A-Za-z0-9-]{16,}|AKIA[0-9A-Z]{16})\b"
        ),
    ),
)

# RFC 6598 Tailscale CGNAT /10 range (first octet 100, second octet 64..127)
TAILSCALE_IP_RE = re.compile(
    r"(?<![0-9.])(100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.(\d{1,3})\.(\d{1,3}))(?![0-9]|\.[0-9])"
)

MEDIA_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "deprecated GitHub theme fragment (#gh-dark/light-mode-only)",
        re.compile(r"#gh-(?:dark|light)-mode-only\b", re.IGNORECASE),
    ),
    (
        "raw <video> tag (stripped by GitHub sanitizer)",
        re.compile(r"<video\b", re.IGNORECASE),
    ),
)

MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]*)\)")
HTML_ATTR_RE = re.compile(r"""\b(?:href|src)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)
HTML_SRCSET_RE = re.compile(r"""\bsrcset\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)
MD_TABLE_SEP_RE = re.compile(r"^\|[\s:|-]+\|$")
VALID_HOST_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$")
FENCE_RE = re.compile(r"^\s*(```+|~~~+)")


def _clean_md_target(raw: str) -> str:
    """Extract the URL/path portion from a Markdown link target."""
    target = raw.strip()
    if target.startswith("<") and ">" in target:
        return target[1 : target.index(">")].strip()
    # Strip optional title: `url "title"` or `url 'title'`
    for quote in ('"', "'"):
        idx = target.find(f" {quote}")
        if idx != -1:
            target = target[:idx].strip()
    return target


def _extract_srcset_urls(raw: str) -> list[str]:
    urls: list[str] = []
    for entry in raw.split(","):
        candidate = entry.strip()
        if not candidate:
            continue
        urls.append(candidate.split()[0])
    return urls


def _extract_line_targets(line: str) -> list[str]:
    targets: list[str] = []
    for m in MD_LINK_RE.finditer(line):
        targets.append(_clean_md_target(m.group(1)))
    for m in HTML_ATTR_RE.finditer(line):
        val = m.group(1) if m.group(1) is not None else m.group(2)
        targets.append(val.strip())
    for m in HTML_SRCSET_RE.finditer(line):
        val = m.group(1) if m.group(1) is not None else m.group(2)
        targets.extend(_extract_srcset_urls(val))
    return targets


def is_well_formed_https_url(url: str) -> bool:
    if not url or any(ch.isspace() for ch in url) or "<" in url or ">" in url:
        return False
    parsed = urlparse(url)
    if parsed.scheme != "https":
        return False
    if parsed.username is not None or parsed.password is not None:
        return False
    host = parsed.hostname
    if not host or not VALID_HOST_RE.match(host):
        return False
    try:
        _ = parsed.port
    except ValueError:
        return False
    return True


def _load_private_deny_terms(
    extra_terms: Sequence[str] | None = None,
    deny_file: Path | None = None,
) -> list[str]:
    terms: list[str] = []
    if extra_terms:
        terms.extend(t.strip() for t in extra_terms if t and t.strip())

    env_terms = os.environ.get("SISO_PRIVATE_DENY_TERMS", "")
    if env_terms:
        for part in re.split(r"[\n,]+", env_terms):
            cleaned = part.strip()
            if cleaned:
                terms.append(cleaned)

    resolved_file = deny_file
    if resolved_file is None:
        env_file = os.environ.get("SISO_OSS_DENY_FILE", "").strip()
        if env_file:
            resolved_file = Path(env_file)

    if resolved_file is not None and resolved_file.is_file():
        for raw_line in resolved_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if line and not line.startswith("#"):
                terms.append(line)

    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for term in terms:
        key = term.casefold()
        if key not in seen:
            seen.add(key)
            unique.append(term)
    return unique


def _compile_deny_regex(term: str) -> re.Pattern[str]:
    escaped = re.escape(term)
    prefix = r"\b" if term[0].isalnum() else ""
    suffix = r"\b" if term[-1].isalnum() else ""
    return re.compile(f"{prefix}{escaped}{suffix}", re.IGNORECASE)


def _check_local_asset(target: str, readme_path: Path, repo_root: Path, lineno: int) -> str | None:
    stripped = target.split("#", 1)[0].split("?", 1)[0].strip()
    if not stripped:
        return f"line {lineno}: empty link or asset target"

    root_resolved = repo_root.resolve()
    if stripped.startswith("/"):
        candidate = (root_resolved / stripped.lstrip("/")).resolve()
    else:
        candidate = (readme_path.parent.resolve() / stripped).resolve()

    try:
        candidate.relative_to(root_resolved)
    except ValueError:
        return f"line {lineno}: local asset escapes repository root: {target}"

    if not candidate.is_file():
        return f"line {lineno}: referenced local asset does not exist: {target}"
    return None


def check_profile(
    readme_path: Path,
    repo_root: Path | None = None,
    *,
    max_lines: int = MAX_LINES_DEFAULT,
    private_terms: Sequence[str] | None = None,
    deny_file: Path | None = None,
) -> list[str]:
    errors: list[str] = []
    if not readme_path.is_file():
        return [f"missing profile README: {readme_path}"]

    root = repo_root if repo_root is not None else readme_path.resolve().parent.parent
    text = readme_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    if not lines:
        return [f"profile README is empty: {readme_path}"]

    if len(lines) > max_lines:
        errors.append(f"line budget exceeded: {len(lines)} lines > {max_lines} max")

    deny_regexes = [
        _compile_deny_regex(term) for term in _load_private_deny_terms(private_terms, deny_file)
    ]

    in_fence = False
    fence_char = ""
    in_html_table = False

    for lineno, line in enumerate(lines, start=1):
        # Track fenced code blocks for link/table parsing, but ALWAYS scan leaks/stale terms everywhere.
        fence_match = FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
            elif marker[0] == fence_char:
                in_fence = False
                fence_char = ""

        for label, pattern in STALE_PATTERNS:
            if pattern.search(line):
                errors.append(f"line {lineno}: stale content detected ({label})")

        for label, pattern in LEAK_PATTERNS:
            if pattern.search(line):
                errors.append(f"line {lineno}: private leak detected ({label})")

        for ip_match in TAILSCALE_IP_RE.finditer(line):
            oct3, oct4 = int(ip_match.group(2)), int(ip_match.group(3))
            if oct3 <= 255 and oct4 <= 255:
                errors.append(
                    f"line {lineno}: private leak detected (Tailscale CGNAT IP {ip_match.group(1)})"
                )

        for deny_re in deny_regexes:
            if deny_re.search(line):
                errors.append(f"line {lineno}: private deny-list term matched")

        for label, pattern in MEDIA_PATTERNS:
            if pattern.search(line):
                errors.append(f"line {lineno}: disallowed media syntax ({label})")

        if in_fence:
            continue

        lower_line = line.lower()
        if "<table" in lower_line:
            in_html_table = True

        stripped_line = line.strip()
        is_md_table_row = stripped_line.startswith("|") and not MD_TABLE_SEP_RE.match(stripped_line)
        is_table_line = is_md_table_row or in_html_table

        targets = _extract_line_targets(line)
        for target in targets:
            if not target:
                errors.append(f"line {lineno}: empty link target")
                continue

            if is_table_line:
                if not is_well_formed_https_url(target):
                    errors.append(f"line {lineno}: table link must be well-formed HTTPS: {target}")
                    continue

            if target.startswith("#") or target.startswith("mailto:"):
                continue

            if target.startswith("http://"):
                errors.append(f"line {lineno}: insecure http:// URL not allowed: {target}")
                continue

            if target.startswith("https://"):
                if not is_well_formed_https_url(target):
                    errors.append(f"line {lineno}: malformed HTTPS URL: {target}")
                    continue
                self_raw = SELF_RAW_PREFIX_RE.match(target)
                if self_raw:
                    rel = self_raw.group(1).split("#", 1)[0].split("?", 1)[0]
                    if not (root.resolve() / rel).is_file():
                        errors.append(
                            f"line {lineno}: self-repo raw URL points to missing file: {rel}"
                        )
                continue

            asset_err = _check_local_asset(target, readme_path, root, lineno)
            if asset_err:
                errors.append(asset_err)

        if "</table>" in lower_line:
            in_html_table = False

    return errors


def _format_summary(readme_path: Path, line_count: int, max_lines: int) -> str:
    return f"OK: {readme_path} ({line_count}/{max_lines} lines, 0 violations)"


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate siso-os/.github profile/README.md")
    parser.add_argument(
        "readme",
        nargs="?",
        default="profile/README.md",
        help="Path to profile README (default: profile/README.md)",
    )
    parser.add_argument(
        "--repo-root",
        default=None,
        help="Repository root directory (default: inferred from script location)",
    )
    parser.add_argument(
        "--max-lines",
        type=int,
        default=MAX_LINES_DEFAULT,
        help=f"Maximum allowed line count (default: {MAX_LINES_DEFAULT})",
    )
    parser.add_argument(
        "--deny-file",
        default=None,
        help="Optional path to external newline-separated private deny-list file",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    readme_path = Path(args.readme)
    repo_root = (
        Path(args.repo_root)
        if args.repo_root is not None
        else Path(__file__).resolve().parent.parent
    )
    deny_file = Path(args.deny_file) if args.deny_file else None

    errors = check_profile(
        readme_path,
        repo_root=repo_root,
        max_lines=args.max_lines,
        deny_file=deny_file,
    )
    if errors:
        print(f"FAIL: {readme_path} ({len(errors)} violation(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    line_count = len(readme_path.read_text(encoding="utf-8").splitlines())
    print(_format_summary(readme_path, line_count, args.max_lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
