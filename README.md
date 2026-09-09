# prompt-var-scan

`pvars` scans markdown prompt files for template variables written as `{name}`. It reports declared names that never appear in the prompt body and referenced names that were not declared in a `vars` block.

## Quick start

```sh
python -m src.pvars prompts/*.md --strict
```

A prompt file can declare variables in a fenced block and use them in the body:

````markdown
# Checkout prompt

```vars
product
tone
```

Write a {tone} note for {product}.
````

The declaration block is removed before reference scanning, so declarations do not count as uses.

Sample output for a file with an unused declaration and an undeclared reference:

```text
prompts/checkout.md: issue
  unused: tone
  missing: voice
```

## Options

| Flag | Meaning |
| --- | --- |
| `--strict` | Return exit code 1 when any file has unused or missing variables. |
| `--json` | Emit a JSON array with per-file declarations, references, and status. |

Exit codes:

- `0` means every scanned file is consistent.
- `1` means `--strict` was set and at least one file has an issue.
- `2` means no input files matched the supplied patterns.

## Output format

The text report starts with one status line per file. Indented lines list unused declarations and missing references. The JSON form keeps line and column positions for each reference.

## Project layout

- `src/pvars.py` contains the dataclass model, scanner, renderer, and CLI.
- `tests/test_pvars.py` covers extraction, declaration handling, and strict mode.
- `pyproject.toml` exposes the `pvars` console script.

## Development

Run the test suite from the repository root:

```sh
python -m unittest discover -s tests -v
```

## Limitations

The scanner is intentionally lexical. It does not parse markdown structure beyond fenced `vars` blocks, and it treats every `{name}` sequence outside those blocks as a reference. Escaped braces are ignored.

Released under the MIT license.
