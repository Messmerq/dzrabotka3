"""Translate the variant 17 configuration language into XML."""
import argparse
import sys
from pathlib import Path

from language import TranslationError, evaluate
from xml_writer import render_xml


def main(argv=None):
    """Read input, translate it, and write XML only after success."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-i', '--input', required=True, help='input file')
    parser.add_argument('-o', '--output', required=True, help='output XML file')
    args = parser.parse_args(argv)
    try:
        source = Path(args.input).read_text(encoding='utf-8')
        result = render_xml(evaluate(source))
        Path(args.output).write_text(result, encoding='utf-8')
    except (OSError, UnicodeError, TranslationError) as error:
        print(f'Ошибка: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
