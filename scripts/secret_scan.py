#!/usr/bin/env python3
"""Scan repository content for likely credentials without printing their values.

Examples:
    python3 scripts/secret_scan.py --staged
    python3 scripts/secret_scan.py --tracked
    python3 scripts/secret_scan.py --history
"""
from __future__ import annotations

import argparse
import math
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]

# Prefixes that are issued as credentials by common providers. Deliberately
# conservative: an unrelated public identifier should not be reported.
PREFIX_PATTERNS = (
    ("provider-api-key", re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9._-]{12,}")),
    ("github-token", re.compile(r"(?<![A-Za-z0-9])gh[pousr]_[A-Za-z0-9]{20,}")),
    ("github-token", re.compile(r"(?<![A-Za-z0-9])github_pat_[A-Za-z0-9_]{20,}")),
    ("google-api-key", re.compile(r"(?<![A-Za-z0-9])AIza[0-9A-Za-z_-]{30,}")),
    ("slack-token", re.compile(r"(?<![A-Za-z0-9])xox[baprs]-[A-Za-z0-9-]{16,}")),
    ("aws-access-key", re.compile(r"(?<![A-Z0-9])AKIA[0-9A-Z]{16}(?![A-Z0-9])")),
    ("huggingface-token", re.compile(r"(?<![A-Za-z0-9])hf_[A-Za-z0-9]{20,}")),
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("bearer-token", re.compile(r"(?i)\bBearer[ \t]+[A-Za-z0-9._~+/=-]{20,}")),
    ("url-credentials", re.compile(r"https?://[^/\s:@]+:[^/\s@]+@")),
)

ASSIGNMENT = re.compile(
    r"""(?ix)
    (?P<keyquote>["']?)\b(?P<key>
        api[_-]?key|access[_-]?token|auth[_-]?token|bot[_-]?token|
        context[_-]?token|pushplus[_-]?token|xsec[_-]?token|secret|password
    )\b(?P=keyquote)
    \s*[:=]\s*
    (?P<quote>["']?)(?P<value>[^\s"'`,;]{12,})(?P=quote)
    """
)

PLACEHOLDER_HINTS = (
    "example",
    "placeholder",
    "replace",
    "redacted",
    "your_",
    "your-",
    "<",
    ">",
    "${",
    "{",
    "}",
    "...",
    "xxxx",
)


@dataclass(frozen=True)
class Finding:
    location: str
    category: str
    length: int = 0
    entropy: float = 0.0

    def render(self, metadata: bool = False) -> str:
        suffix = f" [len={self.length}, entropy={self.entropy:.2f}]" if metadata else ""
        return f"{self.location}: {self.category}{suffix}"


def entropy(value: str) -> float:
    if not value:
        return 0.0
    counts = {char: value.count(char) for char in set(value)}
    size = len(value)
    return -sum((count / size) * math.log2(count / size) for count in counts.values())


def likely_literal(value: str) -> bool:
    lowered = value.lower()
    if any(hint in lowered for hint in PLACEHOLDER_HINTS):
        return False
    if any(char in value for char in "()[]{}$"):
        return False
    if value.startswith(("http://", "https://")):
        return False
    # Ordinary words, paths and prose do not have enough character diversity.
    return len(value) >= 20 and entropy(value) >= 3.0


def scan_text(text: str, location: str) -> list[Finding]:
    findings: list[Finding] = []
    for line_number, line in enumerate(text.splitlines(), 1):
        where = f"{location}:{line_number}"
        covered: list[tuple[int, int]] = []
        for category, pattern in PREFIX_PATTERNS:
            for match in pattern.finditer(line):
                start, end = match.span()
                if any(start < old_end and end > old_start for old_start, old_end in covered):
                    continue
                value = match.group(0)
                if category not in {"private-key", "url-credentials"} and any(
                    hint in value.lower() for hint in PLACEHOLDER_HINTS
                ):
                    continue
                covered.append((start, end))
                findings.append(Finding(where, category, len(value), entropy(value)))
        for match in ASSIGNMENT.finditer(line):
            value = match.group("value")
            start, end = match.span("value")
            if any(start < old_end and end > old_start for old_start, old_end in covered):
                continue
            if not likely_literal(value):
                continue
            category = match.group("key").lower().replace("-", "_")
            findings.append(Finding(where, f"literal-{category}", len(value), entropy(value)))
    return findings


def git(*args: str) -> str:
    return subprocess.check_output(
        ["git", "-c", "core.quotePath=false", *args],
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def tracked_files(staged: bool = False) -> list[Path]:
    output = git("diff", "--cached", "--name-only", "--diff-filter=ACMR") if staged else git("ls-files")
    return [ROOT / name for name in output.splitlines() if name and (ROOT / name).is_file()]


def scan_paths(paths: Iterable[Path]) -> list[Finding]:
    findings: list[Finding] = []
    for path in paths:
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in data[:8192]:
            continue
        findings.extend(scan_text(data.decode("utf-8", errors="replace"), str(path.relative_to(ROOT))))
    return findings


def scan_history() -> list[Finding]:
    """Scan added lines from all commits without ever displaying their contents."""
    patch = git("log", "--all", "-p", "--no-color", "--unified=0", "--format=COMMIT %H")
    findings: list[Finding] = []
    commit = "unknown"
    path = "unknown"
    new_line = 0
    for line in patch.splitlines():
        if line.startswith("COMMIT "):
            commit = line.split(" ", 1)[1][:12]
        elif line.startswith("+++ b/"):
            path = line[6:]
        elif line.startswith("@@ "):
            match = re.search(r"\+(\d+)", line)
            new_line = int(match.group(1)) if match else 0
        elif line.startswith("+") and not line.startswith("+++"):
            location = f"history:{commit}:{path}:{new_line}"
            for finding in scan_text(line[1:], location):
                findings.append(finding)
            new_line += 1
        elif line.startswith(" "):
            new_line += 1
    return findings


def redact_text(text: str) -> tuple[str, int]:
    """Replace confirmed secret spans with stable placeholders."""
    ranges: list[tuple[int, int]] = []
    for _, pattern in PREFIX_PATTERNS:
        ranges.extend(match.span() for match in pattern.finditer(text))
    for match in ASSIGNMENT.finditer(text):
        if likely_literal(match.group("value")):
            ranges.append(match.span("value"))
    if not ranges:
        return text, 0
    merged: list[list[int]] = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    redacted = text
    for start, end in reversed(merged):
        redacted = redacted[:start] + "<REDACTED>" + redacted[end:]
    return redacted, len(merged)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true", help="只扫描暂存区")
    mode.add_argument("--tracked", action="store_true", help="扫描当前已跟踪文件（默认）")
    mode.add_argument("--history", action="store_true", help="扫描所有提交新增过的内容")
    mode.add_argument("--file", action="append", default=[], help="扫描指定文件，可重复")
    parser.add_argument("--metadata", action="store_true", help="仅补充长度和熵，不显示原值")
    parser.add_argument("--redact-file", help="只改写一个已确认命中的本机文件，并用占位符替换")
    parser.add_argument("--write", action="store_true", help="与 --redact-file 联用，确认写入")
    args = parser.parse_args()

    if args.redact_file:
        if args.staged or args.tracked or args.history or args.file:
            parser.error("--redact-file 不能与其他扫描模式同时使用")
        target = (ROOT / args.redact_file).resolve()
        try:
            target.relative_to(ROOT.resolve())
        except ValueError:
            parser.error("只能处理仓库内的文件")
        value = target.read_text(encoding="utf-8")
        redacted, count = redact_text(value)
        if args.write and count:
            target.write_text(redacted, encoding="utf-8")
        action = "已脱敏" if args.write else "预计脱敏"
        print(f"{action} {count} 处：{target.relative_to(ROOT)}")
        return 0

    if args.history:
        findings = scan_history()
    else:
        paths = [ROOT / name for name in args.file] if args.file else tracked_files(args.staged)
        findings = scan_paths(paths)

    if not findings:
        print("未发现高可信度凭据。")
        return 0
    for finding in findings:
        print(finding.render(args.metadata))
    print(f"共发现 {len(findings)} 处。请先脱敏并轮换已暴露凭据，再提交或推送。", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
