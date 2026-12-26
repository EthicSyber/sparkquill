"""SparkQuill's math: exact numbers, expressions, solving with steps, calculus, matrices, statistics and more.

* :func:`run` works out one line and returns a :class:`Result`: ``run("solve(x^2 = 2)").text``
* :func:`expr` makes an :class:`Expr` you can calculate with: ``expr("2x") + 1``
* :func:`check_answer` marks a typed answer as math
* :func:`to_mathml` and :func:`to_plain` show a formula

Everything here has a mirror in ``web/assets/js/core/math/``. Every error is a :class:`~sparkquill.errors.MathError`.
"""
from .answer import FORMS, check_answer
from .expr import Expr, expr, same_value
from .tex import to_mathml, to_plain
from .tools import TOOLS, Result, run

__all__ = ["Expr", "FORMS", "Result", "TOOLS", "check_answer", "expr", "run", "same_value", "to_mathml", "to_plain"]
