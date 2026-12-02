"""Parse the configuration language with Lark and evaluate its values."""
import ast
import operator
import sys
from decimal import Decimal, DivisionByZero, InvalidOperation
from pathlib import Path

from lark import Lark, Transformer, v_args
from lark.exceptions import LarkError, VisitError

GRAMMAR = Path(__file__).with_name('grammar.lark')
PARSER = Lark(GRAMMAR.read_text(encoding='utf-8'), parser='lalr')


class TranslationError(ValueError):
    """An invalid program or an error during constant evaluation."""


@v_args(inline=True)
class Evaluator(Transformer):
    """Evaluate parse-tree nodes and retain declarations in source order."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def binary(self, token):
        """Convert a binary literal to a decimal number."""
        return Decimal(int(token, 2))

    def decimal(self, token):
        """Convert an expression-only decimal integer."""
        return Decimal(str(token))

    def string(self, token):
        """Decode the supported quoted string escapes."""
        return ast.literal_eval(str(token))

    def array(self, *values):
        """Create a possibly nested array."""
        return list(values)

    def declaration(self, name, value):
        """Declare a constant once and include it in the document."""
        name = str(name)
        if name in self.constants:
            raise TranslationError(f'повторное объявление: {name}')
        self.constants[name] = value
        return ('constant', name, value)

    def output(self, value):
        """Represent a standalone value."""
        return ('value', None, value)

    def start(self, *statements):
        """Return evaluated declarations and standalone values."""
        return list(statements)

    def evaluated(self, value):
        """Return the result of a constant expression."""
        return value

    def reference(self, name):
        """Look up an earlier constant."""
        name = str(name)
        if name not in self.constants:
            raise TranslationError(f'неизвестная константа: {name}')
        return self.constants[name]

    def add(self, left, right):
        """Add two numeric operands."""
        return numeric_operation(operator.add, left, right)

    def subtract(self, left, right):
        """Subtract the second numeric operand from the first."""
        return numeric_operation(operator.sub, left, right)

    def multiply(self, left, right):
        """Multiply two numeric operands."""
        return numeric_operation(operator.mul, left, right)

    def divide(self, left, right):
        """Divide two numbers and report division by zero."""
        return numeric_operation(operator.truediv, left, right)

    def negate(self, value):
        """Apply unary minus to a number."""
        return numeric_operation(operator.neg, value)

    def positive(self, value):
        """Apply unary plus to a number."""
        return numeric_operation(operator.pos, value)

    def absolute(self, value):
        """Evaluate abs on a number."""
        return numeric_operation(abs, value)

    def print_value(self, value):
        """Print the value to stderr and return it for the expression."""
        print(format_value(value), file=sys.stderr)
        return value


def numeric_operation(operation, *values):
    """Validate operands and perform an arithmetic operation."""
    if any(not isinstance(value, Decimal) for value in values):
        raise TranslationError('арифметика требует числовых операндов')
    try:
        return operation(*values)
    except (DivisionByZero, InvalidOperation, ZeroDivisionError) as error:
        message = 'недопустимая арифметическая операция'
        raise TranslationError(message) from error


def format_value(value):
    """Format numbers without binary notation or unnecessary zeros."""
    if isinstance(value, Decimal):
        return format(value, 'f')
    return str(value)


def evaluate(text):
    """Parse and evaluate a complete source, reporting useful failures."""
    try:
        return Evaluator().transform(PARSER.parse(text))
    except VisitError as error:
        if isinstance(error.orig_exc, TranslationError):
            raise error.orig_exc from error
        raise
    except LarkError as error:
        raise TranslationError(f'ошибка синтаксиса: {error}') from error
