import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from src.pvars import expand_paths, extract_declarations, extract_references, main, scan_text


class ExtractionTest(unittest.TestCase):
    def test_extracts_references_with_positions(self):
        text = '''Write for {product}.
Then use {tone}.'''
        refs = extract_references(text)
        self.assertEqual([ref.name for ref in refs], ['product', 'tone'])
        self.assertEqual(refs[0].line, 1)
        self.assertEqual(refs[1].line, 2)

    def test_ignores_escaped_braces(self):
        text = 'Use ' + chr(92) + '{literal} and {real}.'
        refs = extract_references(text)
        self.assertEqual([ref.name for ref in refs], ['real'])

    def test_reads_vars_block(self):
        text = '''```vars
product
tone, style
```
Body'''
        self.assertEqual(extract_declarations(text), ('product', 'tone'))

    def test_vars_block_is_not_scanned_for_references(self):
        text = '''```vars
product
```
Use {product}.'''
        refs = extract_references(text)
        self.assertEqual(len(refs), 1)
        self.assertEqual(refs[0].name, 'product')


class ScanModelTest(unittest.TestCase):
    def test_reports_unused_and_missing(self):
        text = '''```vars
product
tone
```
Write for {product} in {voice}.'''
        scan = scan_text(Path('prompt.md'), text)
        self.assertEqual(scan.unused, ('tone',))
        self.assertEqual(scan.missing, ('voice',))
        self.assertFalse(scan.ok)

    def test_clean_scan_is_ok(self):
        text = '''```vars
product
```
Write for {product}.'''
        scan = scan_text(Path('prompt.md'), text)
        self.assertTrue(scan.ok)
        self.assertEqual(scan.unused, ())
        self.assertEqual(scan.missing, ())


class CliTest(unittest.TestCase):
    def test_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            prompt = Path(tmp) / 'prompt.md'
            prompt.write_text('''```vars
product
```
Use {product}.
''', encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(prompt), '--json'])
        self.assertEqual(code, 0)
        self.assertIn('true', output.getvalue())

    def test_expand_paths_accepts_globs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.md').write_text('A', encoding='utf-8')
            (root / 'b.md').write_text('B', encoding='utf-8')
            paths = expand_paths([str(root / '*.md')])
        self.assertEqual(len(paths), 2)


if __name__ == '__main__':
    unittest.main()
