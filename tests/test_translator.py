"""Tests for syntax, evaluation, XML and command-line behaviour."""
import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as element_tree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from language import TranslationError, evaluate
from xml_writer import render_xml


class TranslatorTests(unittest.TestCase):
    """Cover valid constructs and representative failures."""

    def test_literals_arrays_and_xml_escaping(self):
        source = 'global a = (0b10, "A & B", (0B11, "текст"))'
        root = element_tree.fromstring(render_xml(evaluate(source)))
        self.assertEqual(root.find('.//number').text, '2')
        self.assertEqual(root.find('.//string').text, 'A & B')
        inner = root.findall('.//array')[1]
        self.assertEqual(inner.find('.//number').text, '3')

    def test_arithmetic_precedence_and_constants(self):
        src = 'global a = 0b101 global b = @{(a + 1) * 0b10 - 0b10 / 0b10}'
        values = evaluate(src)
        self.assertEqual(values[-1][2], Decimal('11'))

    def test_abs_print_and_unary(self):
        output = io.StringIO()
        with contextlib.redirect_stderr(output):
            value = evaluate('@{print(abs(-0b11) + +1)}')[0][2]
        self.assertEqual(value, Decimal('4'))
        self.assertEqual(output.getvalue(), '4\n')

    def test_constant_may_hold_array_or_string(self):
        result = evaluate('global a = ("one", 0b1) @{a}')
        self.assertEqual(result[-1][2], ['one', Decimal('1')])

    def test_invalid_inputs(self):
        cases = ['global x = 0b2', 'global X = 0b1', 'global x = (0b1',
                 'global x = "unterminated', '@{missing + 1}',
                 'global x = 0b1 global x = 0b10', '@{1 / 0}',
                 'global a = "x" @{a * 2}', 'global x = 123']
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaises(TranslationError):
                    evaluate(source)

    def test_examples_are_valid_xml(self):
        for path in (ROOT / 'examples').glob('*.conf'):
            with self.subTest(path=path.name):
                with contextlib.redirect_stderr(io.StringIO()):
                    xml = render_xml(evaluate(path.read_text(encoding='utf-8')))
                self.assertEqual(element_tree.fromstring(xml).tag, 'config')

    def test_cli_writes_xml_and_preserves_output_on_error(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source.conf'
            output = Path(directory) / 'output.xml'
            source.write_text('global x = 0b11', encoding='utf-8')
            command = [sys.executable, str(ROOT / 'src/main.py'),
                       '-i', str(source), '-o', str(output)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            number = element_tree.parse(output).find('.//number')
            self.assertEqual(number.text, '3')
            source.write_text('global x = 0b2', encoding='utf-8')
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('синтаксиса', result.stderr)
            number = element_tree.parse(output).find('.//number')
            self.assertEqual(number.text, '3')


if __name__ == '__main__':
    unittest.main()
