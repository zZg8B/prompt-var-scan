'''Prompt variable scanner for markdown prompt files.'''

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

BACKSLASH = chr(92)
VAR_RE = re.compile('(?<!' + re.escape(BACKSLASH) + ')' + re.escape('{') + '([A-Za-z_][A-Za-z0-9_]*)' + re.escape('}'))
FENCE_RE = re.compile('^(```|~~~) *vars *$')


@dataclass(frozen=True)
class VariableRef:
    name: str
    line: int
    column: int


@dataclass(frozen=True)
class PromptScan:
    path: Path
    declared: tuple[str, ...] = field(default_factory=tuple)
    referenced: tuple[VariableRef, ...] = field(default_factory=tuple)

    @property
    def unused(self) -> tuple[str, ...]:
        used = {ref.name for ref in self.referenced}
        return tuple(name for name in self.declared if name not in used)

    @property
    def missing(self) -> tuple[str, ...]:
        declared = set(self.declared)
        seen: list[str] = []
        for ref in self.referenced:
            if ref.name not in declared and ref.name not in seen:
                seen.append(ref.name)
        return tuple(seen)

    @property
    def ok(self) -> bool:
        return not self.unused and not self.missing


def extract_declarations(text: str) -> tuple[str, ...]:
    names: list[str] = []
    inside = False
    fence = ''
    for raw in text.splitlines():
        line = raw.strip()
        if not inside:
            match = FENCE_RE.match(line)
            if match:
                inside = True
                fence = match.group(1)
            continue
        if line.startswith(fence):
            inside = False
            fence = ''
            continue
        if not line or line.startswith('#'):
            continue
        name = line.split()[0].rstrip(',')
        if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) and name not in names:
            names.append(name)
    return tuple(names)


def _mask_declaration_blocks(text: str) -> list[str]:
    masked: list[str] = []
    inside = False
    fence = ''
    for raw in text.splitlines():
        line = raw.strip()
        if not inside:
            match = FENCE_RE.match(line)
            if match:
                inside = True
                fence = match.group(1)
                masked.append('')
            else:
                masked.append(raw)
            continue
        if line.startswith(fence):
            inside = False
            fence = ''
        masked.append('')
    return masked


def extract_references(text: str) -> tuple[VariableRef, ...]:
    refs: list[VariableRef] = []
    for line_no, line in enumerate(_mask_declaration_blocks(text), start=1):
        for match in VAR_RE.finditer(line):
            refs.append(VariableRef(match.group(1), line_no, match.start() + 1))
    return tuple(refs)


def scan_text(path: Path, text: str) -> PromptScan:
    return PromptScan(path=path, declared=extract_declarations(text), referenced=extract_references(text))


def expand_paths(patterns: Sequence[str]) -> list[Path]:
    paths: list[Path] = []
    for pattern in patterns:
        candidate = Path(pattern)
        if any(ch in pattern for ch in '*?['):
            paths.extend(sorted(candidate.parent.glob(candidate.name)))
        else:
            paths.append(candidate)
    return [path for path in paths if path.is_file()]


def scan_paths(paths: Iterable[Path]) -> list[PromptScan]:
    scans: list[PromptScan] = []
    for path in paths:
        scans.append(scan_text(path, path.read_text(encoding='utf-8')))
    return scans


def _scan_payload(scan: PromptScan) -> dict[str, object]:
    return {
        'path': str(scan.path),
        'declared': list(scan.declared),
        'referenced': [{'name': ref.name, 'line': ref.line, 'column': ref.column} for ref in scan.referenced],
        'unused': list(scan.unused),
        'missing': list(scan.missing),
        'ok': scan.ok,
    }


def render_text(scans: Sequence[PromptScan]) -> str:
    lines: list[str] = []
    for scan in scans:
        status = 'ok' if scan.ok else 'issue'
        lines.append(f'{scan.path}: {status}')
        if scan.unused:
            lines.append('  unused: ' + ', '.join(scan.unused))
        if scan.missing:
            lines.append('  missing: ' + ', '.join(scan.missing))
    return chr(10).join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='pvars', description='Scan markdown prompts for template variables.')
    parser.add_argument('paths', nargs='+', help='prompt files or glob patterns')
    parser.add_argument('--strict', action='store_true', help='exit 1 when issues are found')
    parser.add_argument('--json', action='store_true', dest='as_json', help='emit machine-readable JSON')
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    paths = expand_paths(args.paths)
    if not paths:
        print('pvars: no prompt files matched', file=sys.stderr)
        return 2
    scans = scan_paths(paths)
    if args.as_json:
        print(json.dumps([_scan_payload(scan) for scan in scans], indent=2))
    else:
        print(render_text(scans))
    if args.strict and any(not scan.ok for scan in scans):
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
