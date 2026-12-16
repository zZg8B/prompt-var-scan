import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from src.pvars import main


class StrictReportingTest(unittest.TestCase):
    def test_missing_reference_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            prompt = Path(tmp) / 'prompt.md'
            prompt.write_text('''```vars
product
```
Use {voice}.
''', encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(prompt), '--strict'])
        self.assertEqual(code, 1)
        self.assertIn('missing: voice', output.getvalue())

    def test_clean_file_returns_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            prompt = Path(tmp) / 'prompt.md'
            prompt.write_text('''```vars
product
```
Use {product}.
''', encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(prompt), '--strict'])
        self.assertEqual(code, 0)
        self.assertIn('ok', output.getvalue())


if __name__ == '__main__':
    unittest.main()
