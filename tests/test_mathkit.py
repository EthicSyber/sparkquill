"""The math core. tests/js/math.test.mjs checks that the JavaScript one agrees (tests/fixtures/math.json)."""
import cmath
import datetime
import itertools
import json
import math
import random
import re
import statistics
import time
from collections import Counter
from fractions import Fraction
from functools import lru_cache

import pytest

from sparkquill.cli import run as cli
from sparkquill.engine import QuizSession
from sparkquill.errors import ErrorCode, GraphError, MathDomainError, MathError, MathUnsolvedError, QuizStateError, SparkQuillError
from sparkquill.generate import DOORS, KINDS, SERIES_ENDS, SHAPES as DATA_SHAPES, TOPICS, build_question, generate_deck
from sparkquill.matching import FORM_NOTES, QUESTION_MODES, judge
from sparkquill.mathkit import FORMS, TOOLS, check_answer, expr, run, same_value, to_plain
from sparkquill.mathkit.answer import answer_problem
from sparkquill.mathkit.graph import parse_graph
from sparkquill.models import Deck

from .test_math_lessons import fits, moved, slope
from .test_sequence_lessons import plain, total
from .test_trigonometry_lessons import plain as line_of

# Each answer was worked out by hand or taken from a table, not from the code.
FACTS = [
    ("1/2 + 1/3", "5/6"), ("0.1 + 0.2", "3/10"), ("sqrt(72)", "6sqrt(2)"), ("20! / 18!", "380"), ("base(255, 16)", "FF"),
    ("2x + 3 = 11", "x = 4"), ("x^2 - 5x + 6 = 0", "x = 2 or x = 3"), ("-2x + 1 < 7", "x > -3"), ("2x + y = 5, x - y = 1", "x = 2, y = 1"),
    ("3(x - 2) = 3x", "no solution"), ("factor(x^4 - 1)", "(x - 1)*(x + 1)*(x^2 + 1)"), ("expand((x + 1)^3)", "x^3 + 3x^2 + 3x + 1"),
    ("dist((0, 0), (3, 4))", "5"), ("sin(pi/6)", "1/2"), ("e^(i*pi)", "-1"), ("(1 + i)^2", "2i"),
    ("diff(x^3)", "3x^2"), ("integrate(x^2, x, 0, 3)", "9"), ("limit(sin(x)/x, x, 0)", "1"), ("sum(1/2^n, n, 1, inf)", "1"),
    ("integrate(1/(1 + x^2), x, -inf, inf)", "pi"), ("det([[1, 2], [3, 4]])", "-2"), ("cross([1, 0, 0], [0, 1, 0])", "[0, 0, 1]"),
    ("mean(1, 2, 3, 4)", "5/2"), ("comb(5, 2)", "10"), ("primefactors(360)", "2^3*3^2*5"), ("modinv(3, 11)", "4"), ("totient(36)", "12"),
    ("crt([2, 3, 2], [3, 5, 7])", "23"), ("fibonacci(10)", "55"), ("order(2, 7)", "3"),
    ("-3 <= 2x + 1 < 7", "-2 <= x < 3"), ("7 > 1 - 2x >= -3", "-3 < x <= 2"), ("2x < 6 or x - 1 >= 5", "x < 3 or x >= 6"),
    ("x < 4 and x > 6", "no solution"), ("2x + 1 > 3 or x < 5", "all real numbers"), ("|2x + 1| < 7", "-4 < x < 3"), ("2x <= 2x", "all real numbers"),
    ("|2x - 1| = |x + 4|", "x = -1 or x = 5"), ("|x - 1| = 2x", "x = 1/3"), ("|x| + |x - 2| = 6", "x = -2 or x = 4"),
    ("2x - 3y <= 6", "y >= 2x/3 - 2"), ("solve(2x - 3y <= 6, x)", "x <= 3y/2 + 3"), ("1 < 2 < 3", "true"), ("3 < 2 or 1 = 1", "true"),
    ("4^x = 8", "x = 3/2"), ("2^(2x - 1) = 8^x", "x = -1"), ("(2/3)^x = 27/8", "x = -3"), ("2^x = 4*2^x", "no solution"), ("x^(3/2)", "x*sqrt(x)"),
    ("scientific(0.00042)", "4.2*10^(-4)"), ("degree(3x^4 - x + 2)", "4"), ("degree(x^2*y + x)", "3"), ("coefficients(3x^4 - x + 2)", "[3, 0, 0, -1, 2]"), ("(x + 2)(x + 3) = x^2 + 16", "x = 2"),
    ("vertex(-x^2 + 2x + 3)", "[1, 4]"), ("discriminant(2x^2 - 4x - 1)", "24"), ("zeros(x^2 - 4x + 13)", "x = 2 - 3i or x = 2 + 3i"), ("zeros(x^4 = 16)", "x = -2 or x = 2 or x = -2i or x = 2i"),
    ("asymptotes((x^2 - 9)/(x^2 + 5x + 6))", "x = -2, y = 1"), ("asymptotes((x^2 + 1)/(x - 1))", "x = 1, y = x + 1"), ("asymptotes(x^2)", "none"),
    ("solve(x^(2/3) - x^(1/3) - 2 = 0)", "x = -1 or x = 8"), ("log2(8)", "3"), ("log_3(81)", "4"), ("log(8)/log(2)", "3"), ("splitlogs(ln(x^2/y))", "2ln(x) - ln(y)"), ("joinlogs(2ln(x) - ln(y))", "ln(x^2/y)"),
    ("solve(2^(x + 1) = 3^x)", "x = ln(2)/ln(3/2)"), ("solve(4^x - 5*2^x + 4 = 0)", "x = 0 or x = 2"), ("solve(log(x) + log(x - 3) < 1)", "3 < x < 5"),
    ("asymptotes(3*0.5^x - 4)", "y = -4"), ("asymptotes(ln(4 - 2x))", "x = 2"), ("zeros(x^4 + 4)", "x = -1 - i or x = -1 + i or x = 1 - i or x = 1 + i"), ("sqrt(-12)", "2i*sqrt(3)"), ("isqrt(3)", "i*sqrt(3)"), ("discriminant(a*x^2 + b*x + c)", "b^2 - 4a*c"), ("square(x^2 + 2x + 5 = 0)", "no solution"),
    ("extremes(x^4 - x^2 + x)", "[-0.8846461771]"),
    ("f(x) = 2x + 1, f(3)", "7"), ("f(x) = x^2, g(x) = x + 1; f(g(2))", "9"), ("f(x) = x^2, g(x) = x + 1, g(f(2))", "5"), ("f(x) = 2x + 1, f(x) = 7", "x = 3"), ("f(x) = 2x + 1, f^-1(7)", "3"),
    ("domain((x^2 - 4)/(x - 2))", "x != 2"), ("domain(sqrt(x - 2)/(x - 5))", "2 <= x < 5 or x > 5"), ("domain(1/(x^2 + 1))", "all real numbers"), ("domain(sqrt(-1 - x^2))", "no solution"),
    ("parity(x^3 - 4x)", "odd"), ("parity(|x| + 1)", "even"), ("parity(x^2 + x)", "neither"), ("rate(x^2, 1, 4)", "5"), ("f(x) = x^2, (f(x + h) - f(x))/h", "h + 2x"), ("inverse(sqrt(x - 1))", "x^2 + 1"),
    ("scientific(-320000)", "-3.2*10^5"), ("4.2x10^3", "4200"),
    ("sum(k, k, 1, n)", "n(n + 1)/2"), ("sum(k^2, k, 1, n)", "n(n + 1)(2n + 1)/6"), ("sum(k^3, k, 1, n)", "n^2*(n + 1)^2/4"), ("sum(2k - 1, k, 1, n)", "n^2"),
    ("sum(3*2^(k - 1), k, 1, n)", "3*2^n - 3"), ("sum(k, k, 1, 10^9)", "500000000500000000"), ("sum(9/10^k, k, 1, inf)", "1"), ("sum(x^k, k, 0, inf)", "1/(1 - x)"),
    ("sequence(2, 5, 8, 11)", "3n - 1"), ("sequence(3, 6, 12)", "3*2^(n - 1)"), ("sequence(1, 4, 9, 16)", "n^2"), ("sequence(1, 3, 7, 15)", "2^n - 1"), ("sequence(1, -2, 3, -4)", "n*(-1)^(n + 1)"),
    ("sequence(1/2, 2/3, 3/4)", "n/(n + 1)"), ("sequence(1, 1, 2, 3, 5)", "[8, 13, 21]"), ("sequence(5, 5, 5)", "5"), ("terms(n^2, n, 3, 5)", "[9, 16, 25]"),
    ("iterate(2a + 1, a, 1, 4)", "[1, 3, 7, 15]"), ("iterate(a + b, [a, b], [1, 1], 6)", "[1, 1, 2, 3, 5, 8]"), ("iterate(a + n, a, 1, 5)", "[1, 3, 6, 10, 15]"), ("sin(30 deg)", "1/2"), ("cos((20 + 40)deg)", "1/2"), ("90 degrees", "pi/2"), ("degrees(pi)", "180"), ("2 degree(x^3)", "6"), ("sin(15°)", "sqrt(6)/4 - sqrt(2)/4"), ("tan(75°)", "2 + sqrt(3)"), ("asin((sqrt(6) - sqrt(2))/4)", "pi/12"), ("expandtrig(sin(x + y))", "cos(x)*sin(y) + cos(y)*sin(x)"), ("expandtrig(tan(2x))", "2tan(x)/(1 - tan(x)^2)"),
    ("expandtrig(sin(x + pi/3))", "sqrt(3)*cos(x)/2 + sin(x)/2"), ("jointrig(cos(x)^4)", "cos(2x)/2 + cos(4x)/8 + 3/8"), ("jointrig(sin(x)cos(y) + cos(x)sin(y))", "sin(x + y)"), ("verify(tan(x)^2 + 1 = sec(x)^2)", "true"),
    ("verify(tan(x/2) = sin(x)/(1 + cos(x)))", "true"), ("verify(sin(2x) = 2sin(x))", "false"), ("verify((x + 1)^2 = x^2 + 1)", "false"), ("onewave(3sin(x) + 4cos(x))", "5sin(x + atan(4/3))"), ("onewave(-sin(2x) + cos(2x))", "sqrt(2)*sin(2x + 3pi/4)"),
    ("solve(sin(2x) = cos(x))", "x = 2pi*n + pi/6 or x = pi*n + pi/2 or x = 2pi*n + 5pi/6"), ("solve(3sin(x) + 4cos(x) = 2)", "x = 2pi*n + asin(2/5) - atan(4/3) or x = 2pi*n + pi - asin(2/5) - atan(4/3)"), ("solve(sin(5x) = cos(2x))", "x = 2pi*n/7 + pi/14 or x = 2pi*n/3 + pi/6"), ("solve(1 + cos(x) = sin(x))", "x = 2pi*n + pi/2 or x = 2pi*n + pi"), ("solve(tan(x) = cot(x))", "x = pi*n/2 + pi/4"), ("solve(sec(x) + tan(x) = 1)", "x = 2pi*n"), ("solve(sin(x) = 1/2, 0 <= x < 2pi)", "x = pi/6 or x = 5pi/6"), ("solve(sin(x°) = 1/2, 0 <= x < 360)", "x = 30 or x = 150"), ("solve(3cos(pi/6*t) + 5 = 6.5, 0 <= t < 24)", "t = 2 or t = 10 or t = 14 or t = 22"), ("solve(x^2 = 4, 0 <= x < 5)", "x = 2"), ("solve(2sin(x) > 1)", "2pi*n + pi/6 < x < 2pi*n + 5pi/6"), ("solve(tan(x) < 1)", "pi*n - pi/2 < x < pi*n + pi/4"), ("solve(tan(x) >= 1, 0 <= x < 2pi)", "pi/4 <= x < pi/2 or 5pi/4 <= x < 3pi/2"), ("solve(sin(x) >= -1)", "all real numbers"), ("solve(sin(x) <= -1)", "x = 2pi*n + 3pi/2"), ("solve(sin(2x) < cos(x), 0 <= x <= 2pi)", "0 <= x < pi/6 or pi/2 < x < 5pi/6 or 3pi/2 < x <= 2pi"), ("sin(acos(3/5))", "4/5"), ("cos(asin(x))", "sqrt(1 - x^2)"), ("cos(asin(3/5) + acos(5/13))", "-16/65"), ("cos(2asin(x))", "1 - 2x^2"),
    ("solve(sin(2x) = 2sin(x)cos(x))", "all real numbers"), ("solve(sin(x + pi) = -sin(x))", "all real numbers"), ("simplify(sec(x)^2 - tan(x)^2)", "1"), ("simplify(sin(2x)/sin(x))", "2cos(x)"), ("wave(3sin(2x - pi/2) + 1)", "3sin(2(x - pi/4)) + 1"), ("wave(1 - 2sin(3 - x))", "2sin(x - 3) + 1"), ("wave(sin(x)/cos(x))", "tan(x)"), ("amplitude(-4cos(x) + 1)", "4"), ("midline(2sin(x) - 5)", "y = -5"),
    ("period(sin(x/2) + cos(x/3))", "12pi"), ("period(tan(3x))", "pi/3"), ("period(sin(x) + sin(pi*x))", "none"), ("period(cos(2pi*x))", "1"), ("asymptotes(tan(2x - pi/3))", "x = pi*n/2 + 5pi/12"), ("asymptotes(sec(x) + 1)", "x = pi*n + pi/2"),
    ("asymptotes(csc(pi*n))", "n = k"), ("asymptotes(5sin(x))", "none"), ("unitcircle(210°)", "[-sqrt(3)/2, -1/2]"), ("unitcircle(-pi/2)", "[0, -1]"), ("coterminal(765°)", "pi/4"), ("coterminal(-10)", "4pi - 10"), ("quadrant(200°)", "3"), ("quadrant(-1)", "4"), ("quadrant(540°)", "none"),
    ("reference(135°)", "pi/4"), ("reference(6)", "2pi - 6"), ("reference(-270°)", "pi/2"), ("simplify(sin(pi - x))", "sin(x)"), ("simplify(cos(x + pi/2))", "-sin(x)"), ("simplify(tan(x + 3pi))", "tan(x)"),
    ("simplify(sin(x + pi)^2 + cos(-x)^2)", "1"), ("pascal(4)", "[1, 4, 6, 4, 1]"),
    ("triangle(5, 6, 7)", "6sqrt(6)"), ("triangle(a = 5, b = 8, C = 60°)", "[5, 8, 7]"), ("triangle(C = 120°, b = 3, a = 5)", "[5, 3, 7]"), ("triangle(a = 10, A = 30°, B = 45°)", "[10, 10sqrt(2), 5sqrt(2) + 5sqrt(6)]"), ("triangle(a = 7, b = 5sqrt(3), A = 30°)", "[[7, 5sqrt(3), 13], [7, 5sqrt(3), 2]]"),
    ("triangle(a = 4, b = 8, A = 30°)", "[4, 8, 4sqrt(3)]"), ("triangle(a = 13, b = 14, c = 15)", "84"), ("circumradius(3, 4, 5)", "5/2"), ("inradius(13, 14, 15)", "4"),
    ("polar(-2sqrt(3) + 2i)", "[4, 5pi/6]"), ("polar([-1, 1])", "[sqrt(2), 3pi/4]"), ("frompolar(2, 60°)", "[1, sqrt(3)]"), ("frompolar(-3, pi/2)", "[0, -3]"), ("demoivre(1 + i, 10)", "32i"), ("demoivre(sqrt(3) + i, 6)", "-64"),
    ("roots(8i, 3)", "z = sqrt(3) + i or z = -sqrt(3) + i or z = -2i"), ("roots(3 + 4i, 2)", "z = 2 + i or z = -2 - i"), ("solve(z^2 = 3 + 4i)", "z = 2 + i or z = -2 - i"), ("2i*w = 4", "w = -2i"), ("zeros(z^2 - 2i)", "z = 1 + i or z = -1 - i"),
    ("|[3, 4]|", "5"), ("dot([2, 3], [-3, 2])", "0"), ("unit([3, 4])", "[3/5, 4/5]"), ("proj([3, 4], [1, 1])", "[7/2, 7/2]"),
    ("circle(x^2 + y^2 - 6x + 4y = 12)", "(x - 3)^2 + (y + 2)^2 = 25"), ("conic(4x^2 + 9y^2 = 36)", "x^2/9 + y^2/4 = 1"), ("conic((0, 3), y = -3, 1)", "x^2 = 12y"), ("conic((1, 0), x = 4, 1/2)", "x^2/4 + y^2/3 = 1"),
    ("det([[1, 2, 3], [0, 1, 4], [5, 6, 0]])", "1"), ("inv([[2, 1], [5, 3]])", "[[3, -1], [-5, 2]]"), ("inverse([[1, 0, 2], [0, 1, 0], [1, 0, 3]])", "[[3, 0, -2], [0, 1, 0], [-1, 0, 1]]"), ("matmul([[1, 2], [3, 4]], [[2, 0], [1, 5]])", "[[4, 10], [10, 20]]"),
    ("matmul([[1, 2], [3, 4]], [5, 6])", "[17, 39]"), ("augmented(y - 2x = 1, x = 4)", "[[-2, 1, 1], [1, 0, 4]]"), ("gauss(x + y + z = 6, 2x - y + z = 3, x + 2y - z = 2)", "x = 1, y = 2, z = 3"), ("gauss(x + y = 1, x + y = 2)", "no solution"),
    ("cramer(2x + y = 5, x - 3y = -1)", "x = 2, y = 1"), ("apart((x + 7)/(x^2 - x - 6))", "2/(x - 3) - 1/(x + 2)"), ("apart((2x + 3)/(x + 1)^2)", "2/(x + 1) + 1/(x + 1)^2"),
    ("apart((3x^2 + 2x - 1)/((x - 1)(x^2 + 1)))", "2/(x - 1) + (x + 3)/(x^2 + 1)"), ("apart(x^3/(x^2 - 4))", "x + 2/(x - 2) + 2/(x + 2)"), ("apart((x + 1)/(x^2 + x))", "1/x"),
    ("limit((x^2 - 4)/(x - 2), x, 2)", "4"), ("limit((sqrt(x + 9) - 3)/x, x, 0)", "1/6"), ("limit((x + 1)/(x - 2), x, 2, left)", "-inf"), ("limit((3x^2 - 5x + 1)/(6x^2 + 7), x, -inf)", "1/2"),
    ("limit(((x + h)^2 - x^2)/h, h, 0)", "2x"), ("limit(x^2/e^x, x, inf)", "0"), ("limit((x^2 - a^2)/(x - a), x, a)", "2a"), ("limit(sqrt(4x^2 + 1)/x, x, -inf)", "-2"), ("near((x^2 - 4)/(x - 2), 2)", "4"), ("near((2x + 1)/x, inf)", "2"),
    ("bisect(x^2 - 1, 0, 2)", "1"), ("bisect(x^3 - x - 1, 1, 2, 3)", "21/16"), ("diffquotient(x^3 - 2x)", "3x^2 - 2"), ("diffquotient(sqrt(x))", "1/(2sqrt(x))"), ("diffquotient(1/(x + 1), 2)", "-1/9"),
    ("rectangles(x^2, 0, 3, 6)", "91/8"), ("rectangles(x^2, 0, 3, 3, middle)", "35/4"), ("rectangles(x^2, 0, 3, n)", "9(n + 1)(2n + 1)/(2n^2)"), ("rectangles(4 - x^2, -2, 2, 4)", "10"),
    ("climbs(x^3 - 3x)", "x < -1 or x > 1"), ("climbs(ln(x))", "x > 0"), ("climbs(8ln(x) - x^2)", "0 < x < 2"), ("climbs(1/x)", "nowhere"), ("bends(x^3 - 6x^2 + 9x + 1)", "[2]"), ("bends(x^4)", "none"), ("extremes(x^2 - 8ln(x))", "[2]"),
    ("extremes(x^3 - 3x, -3, 2)", "[-18, 2]"), ("extremes(abs(sin(x)), 1, 4)", "[0, 1]"), ("extremes(abs(x^2 - 2x), 1, 6)", "[0, 24]"), ("extremes(cbrt(x)^2, -1, 8)", "[0, 4]"), ("meanvalue(x^2, 1, 5)", "x = 3"), ("meanvalue(3x, 0, 1)", "0 < x < 1"),
    ("linearize(sqrt(x), 4, 4.1)", "81/40"), ("linearize(sin(x), 0)", "x"), ("newton(x^2 - 2, 1)", "1.414213562"), ("newton(cos(x) = x, 1)", "0.7390851332"), ("lhopital((1 - cos(x))/x^2, x, 0)", "1/2"), ("lhopital(x*ln(x), x, 0, right)", "0"),
    ("lhopital((1 + 1/x)^x, x, inf)", "e"), ("limit(x*sin(1/x), x, inf)", "1"), ("solve(diff(x*e^x) = 0)", "x = -1"), ("solve(2x*ln(x) + x = 0)", "x = 1/sqrt(e)"), ("solve(abs(x^2 - 2x) = 3)", "x = -1 or x = 3"), ("solve(abs(x^3 - x) = 0)", "x = -1 or x = 0 or x = 1"),
    ("solve(ln(x^2 - 2x) = 0)", "x = 1 - sqrt(2) or x = 1 + sqrt(2)"), ("solve(cbrt(x^2 - 2x) = 2)", "x = -2 or x = 4"), ("factor(x^2*e^x + x*e^x)", "x*e^x*(x + 1)"),
    ("integrate(1/(x^2 - 1))", "ln(abs(x - 1))/2 - ln(abs(x + 1))/2 + C"), ("integrate(x^3*sqrt(x^2 + 1))", "(x^2 + 1)^(5/2)/5 - (x^2 + 1)^(3/2)/3 + C"), ("integrate(abs(x^2 - 4x + 3), 0, 4)", "4"), ("integrate(sqrt(4 - x^2), -2, 2)", "2pi"),
    ("integrate(x^2, 3, 0)", "-9"), ("usub(2x*cos(x^2), x^2)", "sin(x^2) + C"), ("usub(2x*sqrt(x^2 + 5), x^2 + 5, 0, 2)", "18 - 10sqrt(5)/3"), ("areabetween(x + 2, x^2)", "9/2"), ("areabetween(x^3, x)", "1/2"),
    ("areabetween(sin(x), cos(x), 0, pi)", "2sqrt(2)"), ("avgvalue(x^2, 0, 3)", "3"), ("fromslope(2x, 1, 5)", "x^2 + 4"), ("fromslope(1/x, 1, 2)", "ln(abs(x)) + 2"), ("diffint(cos(t^3), t, 0, x^2)", "2x*cos(x^6)"), ("diffint(e^(t^2), t, x, 4)", "-e^(x^2)"),
    ("either(1/4, 1/13, 1/52)", "4/13"), ("given(0.36, 0.45)", "4/5"), ("bayes(0.01, 0.9, 0.05)", "2/13"), ("atleastone(1/6, 4)", "671/1296"), ("perm(8, 3)", "336"), ("rearrange(4, 4, 2, 1)", "34650"),
    ("draws(3, 10, 4, 1)", "1/2"), ("expected([1, 2, 3, 4, 5, 6], [1/6, 1/6, 1/6, 1/6, 1/6, 1/6])", "7/2"), ("expvar([1, 7], [1/2, 1/2])", "9"), ("expsd([1, 7], [1/2, 1/2])", "3"),
    ("binompdf(3, 7/10, 2)", "441/1000"), ("binomcdf(5, 1/2, 3)", "13/16"), ("binombetween(4, 1/2, 1, 3)", "7/8"), ("geompdf(1/6, 3)", "25/216"), ("geomcdf(1/6, 4)", "671/1296"), ("binomial(5, 4/5)", "4"),
    ("norminv(1/2, 170, 8)", "170"),
    ("use([[3, 2], [2, 1], [1, 3]], [4, 5])", "[22, 13, 19]"), ("sends([[1, 1], [1, -1]], [[3, 1], [1, 5]])", "[[2, 1], [3, -2]]"), ("turn(90°)", "[[0, -1], [1, 0]]"), ("turn(180°, x)", "[[1, 0, 0], [0, -1, 0], [0, 0, -1]]"),
    ("shadow([2, 1])", "[[4/5, 2/5], [2/5, 1/5]]"), ("mirror([1, 1])", "[[0, 1], [1, 0]]"), ("shift([5, -2])", "[[1, 0, 5], [0, 1, -2], [0, 0, 1]]"), ("lu([[2, 1], [6, 8]])", "[[[1, 0], [3, 1]], [[2, 1], [0, 5]]]"),
    ("nullspace([[1, 2, 1, 4], [1, 2, 2, 7]])", "[[-2, 1, 0, 0], [-1, 0, -3, 1]]"), ("nullspace([[1, 2], [3, 4]])", "[]"), ("nullity([[1, 2, 3], [2, 4, 6]])", "2"), ("colspace([[1, 2, 0], [2, 4, 1], [3, 6, 1]])", "[[1, 2, 3], [0, 1, 1]]"),
    ("rowspace([[1, 2, 0], [2, 4, 1], [3, 6, 1]])", "[[1, 2, 0], [0, 0, 1]]"), ("basis([1, 2], [2, 4], [0, 1])", "[[1, 2], [0, 1]]"), ("coords([5, 8], [[1, 1], [1, -1]])", "[13/2, -3/2]"), ("coords([1, 0, 1], [[1, 0, 0], [0, 1, 0]])", "none"), ("inbasis([[4, 1], [2, 3]], [[1, 1], [1, -2]])", "[[5, 0], [0, 2]]"),
    ("cr([[1, 2, 3], [2, 4, 6]])", "[[[1], [2]], [[1, 2, 3]]]"), ("interpolate([1, 2], [2, 5], [3, 10])", "x^2 + 1"), ("interpolate([0, 1], [1, 2], [2, 3])", "x + 1"),
    ("eigen([[4, 1], [2, 3]])", "[2, 5]"), ("eigen([[0, -1], [1, 0]])", "none"), ("diagonalize([[4, 1], [2, 3]])", "[[1, 1], [-2, 1]], [[2, 0], [0, 5]]"), ("matpower([[4, 1], [2, 3]], n)", "[[2^n/3 + 2*5^n/3, 5^n/3 - 2^n/3], [2*5^n/3 - 2*2^n/3, 2*2^n/3 + 5^n/3]]"), ("matpower([[2, 1], [0, 2]], k)", "[[2^k, k*2^(k - 1)], [0, 2^k]]"), ("matpower([[2, 1], [1, 2]], 5)", "[[122, 121], [121, 122]]"), ("steady([[0.9, 0.2], [0.1, 0.8]])", "[2/3, 1/3]"), ("dsystem([[1, 2], [2, 1]], [3, 1])", "[1/e^t + 2e^(3t), 2e^(3t) - 1/e^t]"), ("dsystem([[0, -1], [1, 0]], [1, 0])", "[cos(t), sin(t)]"), ("dsystem([[2, 1], [0, 2]], [1, 3])", "[e^(2t)(3t + 1), 3e^(2t)]"), ("spectral([[2, 1], [1, 2]])", "[[sqrt(2)/2, sqrt(2)/2], [-sqrt(2)/2, sqrt(2)/2]], [[1, 0], [0, 3]]"), ("quadform(5x^2 + 4x*y + 2y^2)", "[[5, 2], [2, 2]]"), ("svd([[3, 0], [4, 5]])", "[[sqrt(10)/10, 3sqrt(10)/10], [3sqrt(10)/10, -sqrt(10)/10]], [[3sqrt(5), 0], [0, sqrt(5)]], [[sqrt(2)/2, sqrt(2)/2], [sqrt(2)/2, -sqrt(2)/2]]"), ("lowrank([[3, 0], [4, 5]], 1)", "[[3/2, 3/2], [9/2, 9/2]]"), ("pca([1, 1], [2, 3], [3, 2], [4, 4])", "[[sqrt(2)/2, sqrt(2)/2], [sqrt(2)/2, -sqrt(2)/2]]"),
    ("straighten([1, 1, 0], [2, 0, 1], [4, 0, -1])", "[[1, 1, 0], [1, -1, 1], [1, -1, -2]]"), ("straighten([1, 2], [3, 6])", "[[1, 2]]"), ("orthonormal([3, 4], [1, 0])", "[[3/5, 4/5], [4/5, -3/5]]"), ("perp([1, 0, 2], [0, 1, -3])", "[[-2, 3, 1]]"), ("perp([1, 0], [0, 1])", "[]"),
    ("onto([4, 0, -1], [[1, 1, 0], [1, -1, 1]])", "[3, 1, 1]"), ("onto([1, 0], [[1, 0], [1, 1]])", "[1, 0]"), ("projector([1, 2])", "[[1/5, 2/5], [2/5, 4/5]]"), ("flip([1, -2])", "[[3/5, 4/5], [4/5, -3/5]]"), ("qr([[4, 11], [3, 2]])", "[[[4/5, 3/5], [3/5, -4/5]], [[5, 10], [0, 5]]]"),
    ("leastsquares([[1, 0], [1, 1], [1, 2]], [1, 0, 5])", "[0, 2]"), ("shortest([[1, 2, 2]], [9])", "[1, 2, 2]"), ("shortest([[1, 2], [2, 4]], [1, 1])", "[3/25, 6/25]"), ("polyfit(1, [0, 2], [1, 2], [2, 5])", "3x/2 + 3/2"), ("polyfit(2, [-2, 4], [-1, -1], [0, 1], [1, 5], [2, 6])", "x^2 + x + 1"),
    ("polyfit(0, [1, 4], [2, 6])", "5"),
    ("det([[1, 2, 1, 0], [2, 5, 3, 1], [0, 1, 3, 2], [1, 2, 3, 4]])", "6"), ("det([[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])", "-1"),
    ("combine([2, -1], [[1, 2], [3, 0]])", "[-1, 4]"), ("weights([8, 9], [[2, 1], [1, 3]])", "[3, 2]"), ("weights([1, 2, 3], [[1, 1, 1], [2, 2, 2]])", "none"), ("independent([1, 2, 3], [4, 5, 6], [7, 8, 9])", "false"), ("independent([1, 2])", "true"),
    ("relation([3, 8, 0], [0, 0, 2], [1, 0, 2], [0, 2, 1])", "[1, 5, -3, -4]"), ("relation([1, 0], [0, 1])", "none"), ("cosine([1, 2, 2], [2, 1, 2])", "8/9"), ("rank([[1, 2], [2, 4]])", "1"),
    ("linreg([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])", "y = 3x/5 + 11/5"), ("cov([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])", "3/2"), ("rsquared([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])", "3/5"), ("spearman([1, 2, 3], [5, 9, 100])", "1"), ("slopetest([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])", "0.124027"),
    ("binomtest(16, 20, 1/2)", "0.011818"), ("ztest(496, 500, 12, 36)", "0.0455"), ("fisher(4, 0, 0, 4)", "1/35"), ("shuffle([5, 9, 8], [4, 6, 2])", "1/5"), ("chisqtable([[30, 20], [15, 35]])", "0.002569"), ("testsize(2, 6, 0.8)", "71"),
    ("meanerror(8, 16)", "2"), ("properror(1/2, 100)", "1/20"), ("meansize(1, 4)", "62"), ("propsize(3/100)", "1068"), ("recapture(100, 80, 16)", "500"), ("tanks(60, 4)", "74"), ("zinterval(498, 4, 25)", "[496.432, 499.568]"),
    ("mean(2, 3, 5, 6, 9)", "5"), ("mean(1/2, 1/3, 2/3)", "1/2"), ("median(11, 2, 8, 5, 17, 6)", "7"), ("range(7, -5, 12, 0, -9, 3)", "21"), ("iqr(1, 3, 4, 7, 9, 10, 15)", "7"),
    ("wmean([90, 80, 70], [20, 30, 50])", "77"), ("geomean(2, 8)", "4"), ("harmean(60, 40)", "48"), ("percentile([11, 14, 15, 19, 22, 26, 31, 38], 70)", "26"), ("zscore(82, 70, 8)", "3/2"),
    ("pvar(3, 7, 8, 14)", "31/2"), ("pstdev(2, 4, 4, 4, 5, 5, 7, 9)", "2"), ("var(5, 9, 10, 12)", "26/3"), ("stdev(4, 8, 12)", "4"),
    ("y' = 2y, y(0) = 3", "y = 3e^(2x)"), ("dy/dx = -x/y, y(0) = 5", "y = sqrt(25 - x^2)"), ("y' = y^2, y(0) = 1", "y = 1/(1 - x)"), ("y' + y = x, y(0) = 0", "y = x - 1 + e^(-x)"), ("x*y' + y = x^2, y(1) = 2", "y = x^2/3 + 5/(3x)"),
    ("P' = 0.4P*(1 - P/500), P(0) = 50", "P = 500/(1 + 9e^(-2t/5))"), ("y'' - y' - 6y = 0, y(0) = 1, y'(0) = 8", "y = 2e^(3x) - e^(-2x)"), ("y'' + 9y = 0, y(0) = 2, y'(0) = 3", "y = 2cos(3x) + sin(3x)"), ("y'' + 4y = 4cos(2x), y(0) = 0, y'(0) = 0", "y = x*sin(2x)"),
    ("issolution(y = 5/x, x*y' + y = 0)", "true"), ("issolution(y = x^2, y' = 2y)", "false"), ("euler(y' = x + y, y(0) = 1, 1, 4)", "2.8828125"), ("f(x) = x^3; f'(2)", "12"),
    ("limit(n!/n^n, n, inf)", "0"), ("limit(2^n/n^5, n, inf)", "inf"), ("limit(-n!, n, inf)", "-inf"), ("limit((-2)^n/n!, n, inf)", "0"), ("converges(1/n^2)", "converges"), ("converges(1/n)", "diverges"), ("converges((-1)^n/n)", "converges"), ("converges(n!/n^n)", "converges"), ("converges(1/(n*ln(n)), n, 2)", "diverges"), ("converges(1/(n*ln(n)^2), n, 2)", "converges"),
    ("interval((x-2)^n/(n*3^n), n, x)", "-1 <= x < 5"), ("interval(x^n/n!, n, x)", "all real numbers"), ("interval(n!*x^n, n, x)", "x = 0"), ("partialsums(1/n^2, n, 1, 3)", "49/36"),
    ("sum(1/n^2, n, 1, inf)", "pi^2/6"), ("sum(1/(n*(n+1)), n, 1, inf)", "1"), ("sum((-1)^n/(2n+1), n, 0, inf)", "pi/4"), ("sum(n^2/n!, n, 0, inf)", "2e"), ("sum(x^n/n, n, 1, inf)", "-ln(1 - x)"), ("sum(n/2^n, n, 1, inf)", "2"),
    ("taylor(cos(x), 0, 4)", "x^4/24 - x^2/2 + 1"), ("taylorerror(sin(x), 0, 5, 1)", "0.0001957"), ("powerseries(x*e^(-x^2))", "sum((-1)^k*x^(2k + 1)/k!, k, 0, inf)"), ("e^(i*pi/3)", "1/2 + i*sqrt(3)/2"),
    ("byparts(x^2*ln(x), ln(x))", "x^3*ln(x)/3 - x^3/9 + C"), ("byparts(x*cos(x), x, 0, pi)", "-2"), ("trapezoid(x^2, 0, 3, 6)", "73/8"), ("simpson(e^(-x^2), 0, 1, 4)", "0.7468553798"), ("volume(sqrt(x), 0, 4)", "8pi"), ("volume(x, x^2)", "2pi/15"),
    ("shells(x^2, 0, 2)", "8pi"), ("arclength(cosh(x), 0, 1)", "sinh(1)"), ("arclength(cos(t), sin(t), 0, 2pi)", "2pi"), ("surface(x, 0, 1)", "sqrt(2)*pi"), ("centroid(x^2, 0, 2)", "(3/2, 6/5)"), ("polararea(1 + cos(t), 0, 2pi)", "3pi/2"),
    ("integrate(1/(x*ln(x)^2), e, inf)", "1"), ("integrate(x*(x - ln(x)))", "x^3/3 - x^2*ln(x)/2 + x^2/4 + C"), ("integrate(tan(x)^4)", "x + tan(x)^3/3 - tan(x) + C"), ("limit(1/ln(x), x, inf)", "0"), ("sinh(-1)", "-sinh(1)"),
    ("diff(x^2*sin(x))", "x^2*cos(x) + 2x*sin(x)"), ("diff((x^2 + 1)^5)", "10x*(x^2 + 1)^4"), ("diff((2x + 1)/(x - 3))", "-7/(x - 3)^2"), ("diff(e^(-x^2))", "-2x*e^(-x^2)"), ("diff(x^5, x, 3)", "60x^2"), ("diff(sqrt(x))", "1/(2sqrt(x))"),
    ("diff(ln(x^2 + 1))", "2x/(x^2 + 1)"), ("diff(2^x)", "2^x*ln(2)"), ("diff(atan(3x))", "3/(9x^2 + 1)"), ("logdiff(x^x)", "x^x*(ln(x) + 1)"), ("implicit(x^2 + y^2 = 25)", "-x/y"), ("implicit(x^2 + y^2 = 25, (3, 4))", "-3/4"),
    ("implicit(x^3 + y^3 = 6x*y, (3, 3))", "-1"), ("tangent(x^2, 3)", "y = 6x - 9"), ("tangent(x^2 + y^2 = 25, (3, 4))", "y = 25/4 - 3x/4"), ("tangent(x^2 + y^2 = 25, (5, 0))", "x = 5"), ("normal(x^2, 1)", "y = 3/2 - x/2"),
    ("normal(x^2, 0)", "x = 0"), ("normal(x^2 + y^2 = 25, (3, 4))", "y = 4x/3"),
    ("eliminate(x = 2t + 1, y = t^2)", "y = (x - 1)^2/4"), ("eliminate(x = 2 + 3cos(t), y = 3sin(t) - 1)", "(x - 2)^2 + (y + 1)^2 = 9"), ("eliminate(x = t^2, y = 2t)", "x = y^2/4"), ("eliminate(x = cos(t), y = cos(2t))", "y = 2x^2 - 1"),
    ("plane((1, 0, 0), (0, 2, 0), (0, 0, 3))", "6x + 3y + 2z = 6"), ("plane((2, 1, 3), [4, 5, 2])", "4x + 5y + 2z = 19"), ("sphere(x^2 + y^2 + z^2 - 2x + 4z = 4)", "(x - 1)^2 + y^2 + (z + 2)^2 = 9"), ("sphere((0, 0, 1), 2)", "x^2 + y^2 + (z - 1)^2 = 4"),
    ("dist((5, 4, 6), 2x + 2y + z = 9)", "5"), ("dist((3, 5), 3x + 4y = 4)", "5"), ("dist((1, 2), y = 2x)", "0"), ("line((1, 2, 3), (3, 2, 7))", "x = 2t + 1, y = 2, z = 4t + 3"), ("area((1, 0, 0), (0, 2, 0), (0, 0, 2))", "sqrt(6)"),
    ("asymptotes(x^2/9 - y^2/16 = 1)", "y = 4x/3 and y = -4x/3"), ("conic(x^2 + y^2 = -1)", "no points"),
    ("limit((-1/2)^n, n, inf)", "0"), ("gcd(12,180)", "12"), ("mean(100,200,300)", "200"), ("mean(1,000, 2,000)", "1500"), ("log(1,000)", "3"), ("[1,200]", "[1, 200]"), ("isprime(1,009)", "true"),
]


@pytest.mark.parametrize("line,answer", FACTS)
def test_known_answers(line, answer):
    found = run(line).text
    assert found == answer or "[" not in answer and same_value(expr(found), expr(answer))


@pytest.mark.parametrize("tool", TOOLS, ids=lambda t: t.name)
def test_every_example_works(tool):
    result = run(tool.example).to_dict()
    assert result["text"] and result["tex"]
    assert to_plain(result["tex"]) and to_plain(result["typed"])


@pytest.mark.parametrize("line", ["", "2 +", "(1", "1/0", "foo(2)", "solve()", "[1, 2] + 3", "999999!", "10^10^10", "ln(0)", "x" * 5000, "\x00", "((" * 500])
def test_every_failure_is_a_sparkquill_error(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and caught.value.code.value.startswith("SQ_MATH")


@pytest.mark.parametrize("line,words", [("conic(x^3 + y = 1)", "isn't an equation of degree 2"), ("conic((0, 1), y = 1)", "can't lie on the directrix"), ("asymptotes(x^2 + y^2 = 1)", "")])
def test_what_is_no_conic_section(line, words):
    if not words:
        assert run(line).text == "none"
        return
    with pytest.raises(MathError) as caught:
        run(line)
    assert words in str(caught.value)


@pytest.mark.parametrize("line,where", [("4x^2 + 9y^2 - 16x + 18y = 11", (3, 2)), ("5x^2 + 4x*y + 8y^2 = 36", (3, 2)), ("x^2/9 + y^2/25 = 1", (5, 3))])
def test_every_point_of_an_ellipse_has_the_same_sum_of_distances(line, where):
    rows = dict(run(f"conic({line})").table["rows"])
    points = {name: [tuple(float(run(f"decimal({part})").text) for part in point[1:-1].split(", ")) for point in rows[name].split(" and ")] for name in ("vertices", "co-vertices", "foci")}
    for point in points["vertices"] + points["co-vertices"]:
        assert math.isclose(sum(math.dist(point, focus) for focus in points["foci"]), 2 * where[0], abs_tol=1e-6)


def test_a_fraction_is_taken_apart():
    assert [check_answer(a, "2/(x - 1) + 3/(x + 1)", "split") for a in ("3/(1 + x) + 2/(x - 1)", "(5x - 1)/(x^2 - 1)", "2/(x - 1)")] == ["right", "form", "wrong"]
    assert [check_answer(a, "1 - 5/(x + 5)", "split") for a in ("-5/(x + 5) + 1", "x/(x + 5)")] == ["right", "form"]


def test_row_moves_are_told():
    said = [s for s, _ in run("gauss(x + y = 3, 2x + y = 4)").steps]
    assert said == ["One row for each equation. The columns are x, y and the right side.", "Subtract 2 times row 1 from row 2.", "Divide row 2 by -1.", "Subtract row 2 from row 1."]
    assert run("gauss(x + y = 1, x + y = 3)").steps[-1][0] == "Row 2 says 0 = 2, and that is never true."
    assert run("gauss(a + b + c = 3)").text == "a = -b - c + 3"
    assert run("gauss(x + y + z = 1, x = y)").note == "There are endlessly many solutions: z can be any number."


@pytest.mark.parametrize("line,words", [("gauss(x^2 = 4)", "first degree"), ("gauss(x*y = 4, x = 1)", "first degree"), ("gauss(3 = 3)", "no letter"), ("gauss(x + 1)", "needs equations"), ("cramer(x + y = 1)", "as many equations as letters"),
                                        ("cramer(x + y = 1, x + y = 2)", "determinant is 0"), ("inv([[1, 2], [2, 4]])", "no inverse"), ("det([[1, 2, 3]])", "square matrix"), ("matmul([[1, 2]], [[1, 2]])", "can't be multiplied"), ("apart(x/y)", "one letter"),
                                        ("apart(sin(x)/x)", "polynomials"), ("apart(1/(x + 1)^11)", "at most degree 10")])
def test_what_is_wrong_with_a_system(line, words):
    with pytest.raises(MathError) as caught:
        run(line)
    assert words in str(caught.value)


def test_a_limit_is_told_step_by_step():
    said = [step for step, _ in run("limit((x^2 - 4)/(x - 2), x, 2)").steps]
    assert len(said) == 4 and "0/0" in said[0]
    assert run("near(abs(x)/x, 0)").note == "There is no limit: from the left it goes to -1, and from the right it goes to 1."
    assert run("rectangles(x^2, 0, 3, n)").note == "As n grows without end, this goes to 9, the exact area."
    assert run("bisect(x^2 - 2, 1, 2)").note == "If the graph has no gap, a zero is between 1.40625 and 1.4375."


def test_a_derivative_names_its_rules():
    said = " ".join(step for step, _ in run("diff(x^2*sin(3x))").steps)
    assert said.index("Product rule") < said.index("v = sin(3x), so v' = 3cos(3x)")
    assert "Chain rule" in " ".join(step for step, _ in run("diff((x^2 + 1)^5)").steps)
    assert "Quotient rule" in " ".join(step for step, _ in run("diff((x + 1)/(x^2 + 3))").steps)
    assert "factor y'" in run("implicit(x^2 + y^2 = 25)").steps[0][0]
    assert "logarithm of both sides" in run("logdiff(x^x)").steps[0][0]


@pytest.mark.parametrize("line,words", [("implicit(x^2 + y^2 = 25, (3, 5))", "isn't on this curve"), ("implicit(x^2 + y^2 = 25, (5, 0))", "goes straight up"), ("implicit(x^2 = y^2, (0, 0))", "no single direction"),
                                        ("implicit(x + y = y + 3)", "no y left"), ("implicit(x^2 + 1)", "needs an equation"), ("logdiff(x + 1)", "a product, a quotient or a power"), ("diff(x, x, 21)", "From 1 to 20")])
def test_what_has_no_slope(line, words):
    with pytest.raises(MathError) as caught:
        run(line)
    assert words in str(caught.value) and isinstance(caught.value, SparkQuillError)


@pytest.mark.parametrize("line,words", [("extremes(1/x, -1, 1)", "no value at x = 0"), ("extremes(tan(x), 1, 2pi)", "no value at x = pi/2"), ("extremes(sqrt(x^2 - 1), -2, 2)", "no value at x = 0"), ("extremes(x^2, 3, 3)", "have to be different"),
                                        ("extremes(a*x^2, 1, 2)", "value of a is not known"), ("extremes(sin(x))", "Give two ends"), ("extremes(5)", "level everywhere"), ("meanvalue(abs(x), -1, 2)", "No place in between"), ("linearize(abs(x), 0)", "no tangent"),
                                        ("newton(x^2 - 4x + 1, 2)", "is level"), ("newton(x^2 - 2, 1, 99)", "from 1 to 50"), ("lhopital((x + 3)/(x + 1), x, 0)", "the rule doesn't fit")])
def test_what_a_curve_cannot_do(line, words):
    with pytest.raises(MathError) as caught:
        run(line)
    assert words in str(caught.value) and isinstance(caught.value, SparkQuillError)


@pytest.mark.parametrize("line,words", [("integrate(1/x^2, -1, 1)", "no value somewhere between"), ("integrate(e^(-x^2))", "can't find this integral"), ("usub(cos(x^2), x^2)", "still an x left"), ("usub(x, 3)", "something with x in it"),
                                        ("areabetween(x, x + 1)", "Give the two ends"), ("avgvalue(1/x, -1, 1)", "no value somewhere between"), ("avgvalue(x, 2, 2)", "have to be different"), ("fromslope(1/x, 0, 2)", "logarithm of 0"),
                                        ("solve(atan(x^2 + 1)*ln(sin(x)) = cos(x))", "no exact method")])
def test_what_an_integral_cannot_do(line, words):
    with pytest.raises(MathError) as caught:
        run(line)
    assert words in str(caught.value) and isinstance(caught.value, SparkQuillError)


@pytest.mark.parametrize("line", ["combine([1], [[1, 2], [3, 4]])", "combine([1, 2], [[1, 2], [3]])", "combine(1, 2)", "weights([1, 2], [[1, 2, 3]])", "weights([a, 1], [[1, 2]])", "independent(1, 2)", "independent([a, 1], [1, 2])", "relation([1, 2], [3])", "cosine([1, 0], [0, 0])",
                                  "cosine([1, 2], [1, 2, 3])", f"independent([{', '.join('1' * 12)}])"])
def test_what_vectors_cannot_do(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and str(caught.value).endswith(".")


def test_mixes_come_with_steps_and_a_reason():
    assert run("weights([5, 1, 7], [[1, 1, 2], [1, -1, 0]])").steps[-1][0] == "Row 3 says 0 = 1, and that is never true."
    assert "endlessly many" in run("weights([3, 3], [[1, 1], [2, 2]])").note
    assert run("independent([1, 1], [0, 0])").note == "Vector 2 is the zero vector." and run("independent([1, 1], [2, 2])").note == "Vector 2 is a mix of the ones before it."
    assert "vector 3 is 2 times vector 1 plus 3 times vector 2." in run("relation([1, 0], [0, 1], [2, 3])").steps[-2][0]
    assert "other relations" in run("relation([1, 2], [2, 4], [3, 6])").note
    assert run("relation([1/2, 1/3], [3/2, 1])").text == "[3, -1]" and run("relation([[1, 2], [2, 4]])").text == "[2, -1]"
    for line in ("combine([2, -1], [[1, 2], [3, 0]])", "cosine([1, 2], [3, 4])", "rank([[1, 2], [3, 5]])"):
        assert len(run(line).steps) >= 2, line


@pytest.mark.parametrize("line", ["use([[1, 2]], [1])", "use([1, 2], [1, 2])", "sends([[1, 2], [2, 4]], [[1, 0], [0, 1]])", "sends([[1, 2, 3]], [[1]])", "sends([[1, 0], [0, 1]], [[1, 2]])", "sends([[a, 1], [0, 1]], [[1, 2], [3, 4]])", "turn(90°, w)", "turn([1, 2])", "shadow([0, 0])", "mirror([0, 0])", "shift(3)",
                                  "lu([[1, 2, 3], [4, 5, 6]])"])
def test_what_machines_cannot_do(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and str(caught.value).endswith(".")


def test_machines_come_with_steps_and_a_reason():
    assert "order 2, 1." in run("lu([[0, 1], [1, 0]])").note and run("lu([[1, 2], [3, 4]])").note == "L times U is the matrix."
    for line in ("use([[1, 2], [3, 4]], [5, 6])", "sends([[1, 1], [1, -1]], [[3, 1], [1, 5]])", "turn(30°)", "mirror([2, 1])", "shadow([2, 1])", "shift([1, 2])", "lu([[1, 2], [3, 4]])", "det([[1, 2, 1, 0], [2, 5, 3, 1], [0, 1, 3, 2], [1, 2, 3, 4]])"):
        assert run(line).steps, line


@pytest.mark.parametrize("line", ["nullspace([1, 2])", "basis([1, 2], [1, 2, 3])", "basis([a, 1], [2, 3])", "coords([1, 2], [[1, 2], [2, 4]])", "coords([1, 2, 3], [[1, 2], [0, 1]])", "inbasis([[1, 2, 3], [4, 5, 6]], [[1, 1], [1, -1]])",
                                  "inbasis([[1, 2], [3, 4]], [[1, 2], [2, 4]])", "inbasis([[1, 2], [3, 4]], [[1, 0, 0], [0, 1, 0], [0, 0, 1]])", "cr([[0, 0]])", "interpolate([1, 2], [1, 3])", "interpolate([1, 2, 3])", "interpolate([a, 2], [1, 3])"])
def test_what_bases_cannot_do(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and str(caught.value).endswith(".")


def test_bases_come_with_steps_and_a_reason():
    for line, note in {"nullspace([[1, 2], [3, 4]])": "Only the zero vector is sent to zero.", "colspace([[0, 0]])": "Only the zero vector can come out.", "rowspace([[0, 0]])": "All rows are zero.", "basis([1, 2], [2, 4], [0, 1])": "You can leave out vector 2.",
                       "basis([1, 2], [0, 1])": "All of them are needed.", "cr([[1, 2, 3, 4, 5], [2, 4, 6, 8, 10], [3, 6, 9, 12, 15]])": "That's 8 numbers instead of 15.", "coords([4, 7], [[2, 1], [-1, 2]])": "These numbers belong to the basis vectors, in the same order.",
                       "interpolate([0, 1], [1, 2], [2, 3])": "3 points would allow the degree 2, but a lower one is enough here.", "nullity([[1, 2]])": "", "inbasis([[4, 1], [2, 3]], [[1, 1], [1, -2]])": ""}.items():
        found = run(line)
        assert found.steps and found.note == note, line


@pytest.mark.parametrize("line", ["eigen([1, 2])", "eigen([[1, 2]])", "diagonalize([[1, 1], [0, 1]])", "diagonalize([[0, -1], [1, 0]])", "diagonalize([[1, 2, 3], [4, 5, 6], [7, 8, 10]])", "matpower([[1, 2], [3, 4]], 1/2)", "matpower([[a, 0], [0, 1]], n)", "matpower([[1, 2], [3, 4]], [1, 2])", "powermethod([[1, 1], [1, 1]], [1, -1])", "powermethod([[1, 1], [1, 1]], [1, 2], 0)", "powermethod([[1, 1], [1, 1]], [1, 2], 500)", "powermethod([[1, 1], [1, 1]], [1, 2, 3])", "steady([[0.9, 0.1], [0.2, 0.8]])", "steady([[1, 0], [0, 1]])", "steady([[2, 0], [-1, 1]])", "dsystem([[1, 2], [2, 1]], [1])", "spectral([[1, 2], [3, 4]])", "quadform(x^2 + y)", "quadform(3)", "quadform(a*x^2)", "svd([[0, 0]])", "lowrank([[1, 2], [2, 3]], 0)", "pca([1, 1])", "pca([1, 1], [1, 1])", "pca([1, 1], [1, 1, 2])"])
def test_stretches_that_cannot_be(line):
    with pytest.raises(MathError):
        run(line)


@pytest.mark.parametrize("line,note", [("eigen([[0, -1], [1, 0]])", "This matrix has no real eigenvalues. The complex ones are i and -i."), ("eigen([[1, -2, 0], [2, 1, 0], [0, 0, 3]])", "It also has the complex eigenvalues 1 + 2i and 1 - 2i."), ("steady([[0, 1], [1, 0]])", "From other starts the shares go round and round, and never settle down."), ("matpower([[0, 1], [0, 0]], n)", "This holds from the second power on."), ("matpower([[1, 2], [2, 4]], n)", "One eigenvalue is 0, so this holds from the first power on."), ("dsystem([[0, 1], [0, 0]], [1, 0])", "It never moves."), ("dsystem([[-1, 0], [1, 0]], [1, 0])", "It settles down, but not at zero."), ("quadform(x^2 + 4x*y + y^2)", "It's positive in some directions and negative in others: a saddle."), ("quadform(x^2 + 2x*y + y^2)", "It's never negative, but it's 0 along a whole direction."), ("quadform(-x^2 - y^2)", "It's negative everywhere except at 0."), ("lowrank([[3, 0], [4, 5]], 1)", "It keeps 90% of the sum of all squares. The squares of the gaps add up to 5."), ("lowrank([[1, 2], [2, 4]], 1)", "The rank of this matrix is 1, so nothing changes."), ("pca([1, 1], [2, 3], [3, 2], [4, 4])", "The first direction holds 90% of the spread.")])
def test_what_is_said_about_stretches(line, note):
    assert run(line).note == note


def test_decimals_when_there_is_no_simple_form():
    assert run("spectral([[2, 1], [1, 1]])").text == "[[0.525731, 0.850651], [-0.850651, 0.525731]], [[0.381966, 0], [0, 2.61803]]"
    assert "decimals" in run("svd([[1, 1], [0, 1]])").steps[1][0]
    found = run("eigen([[1, 2, 3], [4, 5, 6], [7, 8, 10]])")
    assert found.text == "[-0.9057401795, 0.1982468634, 16.70749332]" and "rounded" in found.note
    grown = run("powermethod([[2, 0], [0, 1]], [1, 1], 30)")
    assert float(grown.value) == pytest.approx(2) and "settled down. It" in grown.note and len(grown.table["rows"]) == 11


@pytest.mark.parametrize("line", ["straighten([1, 2], [1, 2, 3])", "orthonormal([a, 1])", "perp([1, 2], [1])", "onto([1, 2, 3], [[1, 1]])", "onto([1, 2], [1, 2])", "projector([0, 0])", "flip([0, 0])", "qr([[1, 2], [2, 4]])", "qr([1, 2])",
                                  "leastsquares([[1, 2], [2, 4]], [1, 1])", "leastsquares([[1, 0], [0, 1]], [1, 2, 3])", "shortest([[a, 1]], [2])", "polyfit(2, [0, 1], [1, 2])", "polyfit(1/2, [0, 1])", "polyfit(1, [a, 1], [2, 3])", "polyfit(1, [1, 2, 3], [4, 5, 6])"])
def test_what_right_angles_cannot_do(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and str(caught.value).endswith(".")


def test_a_short_tool_name_without_a_bracket_is_letters():
    """Before 2.64.0, ``lu`` and ``cr`` couldn't be used as a product of two letters."""
    assert run("pq + qr - q*r").text == "p*q" and run("2lu/l").text == "2u" and run("cr = 6, r = 2").text and run("lux/(l*u)").text == "x"
    assert run("qr([[3, 1], [4, 3]])").text.startswith("[[[") and run("lu ([[5]])").text == "[[[1]], [[5]]]"


def test_right_angles_come_with_steps_and_a_reason():
    for line, note in {"straighten([1, 2], [3, 6])": "1 vector left out, because of the others.", "straighten([0, 0])": "They're all zero, so their span is only the zero vector.", "perp([1, 0], [0, 1])": "Only the zero vector is perpendicular to all of them.",
                       "onto([4, 0, -1], [[1, 1, 0], [1, -1, 1]])": "The distance is sqrt(6).", "onto([4, 2], [[2, 1]])": "The vector is in the span already.", "leastsquares([[1, 0], [1, 1], [1, 2]], [1, 0, 5])": "There's no exact answer. The best one is off by sqrt(6).",
                       "leastsquares([[1, 2], [3, 4]], [5, 6])": "This answer is exact.", "polyfit(1, [0, 2], [1, 2], [2, 5])": "The squares of the gaps add up to 3/2.", "qr([[3, 1], [4, 3]])": "Q times R is the matrix.", "projector([1, 2])": "", "flip([1, 1, 1])": "", "orthonormal([3, 4])": ""}.items():
        found = run(line)
        assert found.steps and found.note == note, line


@pytest.mark.parametrize("line", ["linreg([1, 1], [2, 3])", "linreg([1], [2])", "corr([1, 2], [3, 3])", "cov([1, 2], [1])", "predict([1, 2], [3, 4], x)", "spearman([1, 1], [2, 3])", "slopetest([1, 2], [2, 3])", "slopetest([1, 2, 3], [2, 3, 4])", "slopeinterval([1, 2, 3], [2, 3, 5], 2)",
                                  "forecast([1, 2, 3], [2, 3, 5], 1, 95)", "expreg([1, 2], [0, 2])", "expreg([1, 1], [2, 3])", "powreg([-1, 2], [1, 2])", "residuals([a, 2], [1, 2])"])
def test_what_two_lists_cannot_do(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and str(caught.value).endswith((".", "?"))


def test_tools_for_two_lists_show_their_steps():
    lists = "[1, 2, 3, 4, 5], [2, 4, 5, 4, 5]"
    for name in ("linreg", "corr", "cov", "rsquared", "residuals", "spearman", "slopetest", "slopeinterval", "expreg", "powreg"):
        assert len(run(f"{name}({lists})").steps) >= 2, name
    for name in ("predict", "forecast"):
        assert "outside your data" in run(f"{name}({lists}, 9)").note and "outside your data" not in run(f"{name}({lists}, 3)").note
    assert run(f"predict({lists}, 0)").text == "11/5" and run(f"linreg({lists})").table["rows"][0] == ["1", "2", "2.8", "-0.8"]


@pytest.mark.parametrize("line", ["binomtest(3, 2, 1/2)", "binomtest(3, 5, 1)", "proptest(5, 4, 1/2)", "proptest(1, 2, 3, 2)", "ztest(1, 2, 0, 4)", "ttest([1])", "ttest([1, 1, 1], 2)", "ttest([1, 1], [2, 2])", "fisher(-1, 2, 3, 4)", "fisher(0, 0, 3, 4)", "shuffle([1, 2], [3, 4], 5)",
                                  "chisqfit([3])", "chisqfit([1.5, 2])", "chisqfit([3, 4], [1, 0])", "chisqtable([[1, 2]])", "chisqtable([[0, 2], [0, 3]])", "testpower(0, 1, 2)", "testsize(2, 6, 2)", "chisqinv(1, 3)"])
def test_what_tests_cannot_do(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and str(caught.value).endswith((".", "?"))


def test_tests_show_their_steps_and_every_side():
    for line in ("binomtest(16, 20, 1/2)", "proptest(170, 200, 0.9)", "proptest(120, 200, 90, 180)", "ztest(496, 500, 12, 36)", "ztest(54, 8, 100, 50, 8, 100)", "ttest([12, 15, 11, 14, 13], 11)", "ttest([12, 15, 14, 17], [9, 11, 12, 10])", "ttest(52, 50, 5, 16)", "fisher(7, 3, 2, 8)", "shuffle([5, 9, 8], [4, 6, 2])"):
        found = run(line)
        sides = {row[0]: float(row[1]) for row in found.table["rows"]}
        assert found.steps and set(sides) == {"more", "less", "different"} and min(sides["more"], sides["less"]) <= sides["different"] + 1e-6 and sides["more"] + sides["less"] >= 1 - 1e-5, line
    for line in ("chisqfit([8, 12, 9, 11, 6, 14])", "chisqtable([[30, 20], [15, 35]])", "testpower(2, 6, 36)", "testsize(2, 6, 0.8)"):
        assert run(line).steps, line


@pytest.mark.parametrize("line", ["meanerror(8, 0)", "properror(2, 600)", "zinterval(498, 4, 25, 2)", "tinterval([12])", "propinterval(5, 3)", "wilson(1, 0)", "propdiff(120, 200, 90)", "meansize(0, 4)", "propsize(2)", "tinv(1, 4)", "recapture(100, 80, 0)", "tanks(3, 4)", "bootstrap([3], 1000, 1)"])
def test_what_samples_cannot_do(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and str(caught.value).endswith((".", "?"))


def test_estimates_show_their_steps():
    for line in ("meanerror(8, 16)", "properror(0.4, 600)", "zinterval(498, 4, 25)", "tinterval([12, 15, 11, 14, 13])", "tinterval(40, 10, 25)", "propinterval(540, 1000)", "wilson(9, 10)", "meandiff(52, 10, 100, 48, 12, 64)", "propdiff(120, 200, 90, 200)",
                 "meansize(1, 4)", "propsize(0.03)", "recapture(100, 80, 16)", "tanks(60, 4)", "bootstrap([3, 5, 6, 8, 8, 9], 1000, 1)"):
        assert run(line).steps, line


@pytest.mark.parametrize("line", ["binomial(3, 2)", "binomial(101, 1/2)", "binomial(5/2, 1/2)", "binombetween(10, 1/2, 6, 3)", "geompdf(1/6, 0)", "geomcdf(3/2, 4)", "poissoncdf(-1, 2)", "expcdf(0, 5)", "normcdf(1, 0, 0)", "normbetween(2, 1)", "norminv(1)"])
def test_what_distributions_cannot_do(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and str(caught.value).endswith((".", "?"))


def test_distributions_show_their_steps():
    for line in ("binomial(5, 0.8)", "binompdf(5, 0.8, 3)", "binomcdf(10, 0.25, 4)", "binombetween(10, 0.25, 5, 10)", "geompdf(1/6, 3)", "geomcdf(1/6, 4)", "poissonpdf(3, 8)", "poissoncdf(3, 2)", "expcdf(10, 5)",
                 "normcdf(180, 170, 8)", "normbetween(162, 178, 170, 8)", "norminv(0.95, 170, 8)"):
        assert run(line).steps, line
    assert len(run("binomial(5, 0.8)").table["rows"]) == 6


@pytest.mark.parametrize("line", ["given(1/2, 0)", "given(1/2, 1/3)", "bayes(0, 1, 0)", "either(2, 0, 0)", "expected([1, 2], [1/2])", "expected([1, 2], [1/2, 1/3])", "dice(0)", "rearrange(-1)",
                                  "draws(5, 4, 1, 1)", "birthday(0)", "tries(1/2, 0)", "atleastone(3/2, 2)"])
def test_what_chance_cannot_do(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and str(caught.value).endswith((".", "?"))


def test_chance_shows_its_steps():
    for line in ("bayes(0.01, 0.9, 0.05)", "atleastone(1/6, 4)", "comb(10, 4)", "draws(3, 10, 4, 1)", "expsd([1, 7], [1/2, 1/2])", "either(1/4, 1/13, 1/52)"):
        assert len(run(line).steps) >= 2, line
    assert run("perm(8, 3)").steps
    assert len(run("dice(2)").table["rows"]) == 11


def test_the_same_luck_gives_the_same_game():
    first, again, other = (run(f"tries(1/6, 5000, {luck})").table["rows"] for luck in (7, 7, 8))
    assert first == again != other


@pytest.mark.parametrize("line", ["stdev(4)", "zscore(1, 2, 0)", "wmean([1, 2], [1])", "wmean([1, 2], [0, 0])", "wmean([1, 2], [-1, 2])", "geomean(1, -2)", "harmean(1, 0)", "percentile([1, 2], 101)", "bins([1, 2], 0)", "bins([1, 1000000], 1)"])
def test_what_a_list_cannot_do(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and str(caught.value).endswith((".", "?"))


def test_a_list_shows_its_steps():
    said = run("pstdev(2, 4, 4, 4, 5, 5, 7, 9)").steps
    assert len(said) >= 3 and run("pstdev(2, 4, 4, 4, 5, 5, 7, 9)").to_dict()["table"]["rows"]
    assert "order" in run("median(9, 2, 7)").steps[0][0].lower()
    assert run("outliers(12, 14, 15, 15, 17, 18, 21, 40)").text == "{40}"


@pytest.mark.parametrize("line,words", [("y' = sin(x*y)", "can't solve this equation"), ("y''' = y", "not with higher derivatives"), ("y(0) = 3, y' = y", "The equation comes first"), ("rests(y' = x*y)", "can't rest"), ("diff(y')", "can't read a derivative such as y'"),
                                        ("euler(y' = y, 1, 3)", "euler got 3 values")])
def test_what_an_equation_with_derivatives_cannot_do(line, words):
    with pytest.raises(MathError) as caught:
        run(line)
    assert words in str(caught.value) and isinstance(caught.value, SparkQuillError)


@pytest.mark.parametrize("line,word", [("y' = 2x*y", "Everything with y goes to the left"), ("y' + y = x", "The helpful factor"), ("y' + y = y^2*e^x", "v = 1/y"), ("y'' - 5y' + 6y = 0", "Try e^(r*x)"), ("x^2*y'' - 2y = 0", "so try x^r")])
def test_a_differential_equation_names_its_method(line, word):
    assert any(word in say for say, _ in run(line).steps)


@pytest.mark.parametrize("line,words", [("sum(1/n, n, 1, inf)", "This series has no sum"), ("sum(1/n^3, n, 1, inf)", "knows no exact sum"), ("converges(x^n)", "interval(x^n/n, n, x)"), ("converges(1/(n^2-4))", "The term for n = 2 has no value"),
                                        ("converges(sin(n)/n)", "can't tell"), ("interval(n, n, x)", "terms of a power series"), ("partialsums(n, n, 1, 500)", "from 1 to 200"), ("powerseries(e^x*sin(x))", "can't find the pattern"),
                                        ("taylorerror(a*x, 0, 1, 1)", "Only x can be a letter")])
def test_what_a_series_cannot_do(line, words):
    with pytest.raises(MathError) as caught:
        run(line)
    assert words in str(caught.value) and isinstance(caught.value, SparkQuillError)


@pytest.mark.parametrize("line,word", [("converges(1/n)", "p-series"), ("converges(n/(n+1))", "They would have to go to 0"), ("converges(n^2/2^n)", "The ratio test"), ("converges((n/(2n+1))^n)", "The root test"), ("converges((-1)^n/n)", "The signs take turns"),
                                       ("converges(1/(n*ln(n)), n, 2)", "with an area"), ("converges((2/3)^n)", "geometric"), ("converges((2n+1)/(n^3+4))", "divided by 1/n^2")])
def test_a_series_names_the_test_that_decides(line, word):
    assert any(word in step[0] for step in run(line).steps)


@pytest.mark.parametrize("line,words", [("byparts(ln(x), 1, e)", "both limits or none"), ("simpson(x^3, 0, 2, 3)", "even number of pieces"), ("volume(1/x, 1, inf)", "not infinity"), ("surface(x, -1, 1)", "crosses the x-axis"),
                                        ("integrate(1/x, 1, inf)", "grows without end")])
def test_what_a_measure_cannot_do(line, words):
    with pytest.raises(MathError) as caught:
        run(line)
    assert words in str(caught.value) and isinstance(caught.value, SparkQuillError)


def test_an_integral_nobody_can_solve_does_not_take_forever():
    start = time.monotonic()
    for line in ("integrate(sin(x^2)*e^x/(x + ln(x)))", "integrate(sqrt(sin(x))*ln(cos(x)))", "integrate(cos(1/x)*sin(1/x))"):
        with pytest.raises(MathError):
            run(line)
    assert time.monotonic() - start < 10


def test_the_shape_of_a_curve_is_told_in_a_table():
    assert run("climbs(x^3 - 3x)").to_dict()["table"]["rows"] == [["x < -1", "above 0", "climbs"], ["-1 < x < 1", "below 0", "falls"], ["x > 1", "above 0", "climbs"]]
    assert run("climbs(ln(x))").to_dict()["table"]["rows"] == [["x > 0", "above 0", "climbs"]]  # there's no curve left of 0
    assert run("bends(x^3 - 3x)").note == "Inflection point: (0, 0)."
    assert run("extremes(x^3 - 3x, -3, 2)").note == "The smallest value is -18, at x = -3. The largest is 2, at x = -1 and 2."
    assert "don't get any smaller" in run("newton(x^3 - 2x + 2, 0)").note and "have settled" in run("newton(x^2 - 2, 1)").note
    assert "negative number under a root" in run("solve(sin(x^2) = 0)").note and run("solve(sin(x) = 1/2)").note == "n is any whole number."


def test_a_long_derivative_does_not_take_forever():
    assert "tan" in run("diff(cos((3x - 2)*tan(1 - x^2)))").text


@pytest.mark.parametrize("line,words", [("limit((x + 1)/(x - 2), x, 2)", "from the left it falls without end, and from the right it grows"), ("limit(floor(x), x, 2)", "to 1, and from the right it goes to 2"), ("limit(1/x, x, 0, up)", "left or right"),
                                        ("limit(sin(1/x), x, 0, right)", "up and down without end"), ("bisect(x^2 + 1, 0, 2)", "same sign"), ("diffquotient(abs(x), 0)", "no slope at x = 0"),
                                        ("rectangles(1/x, 1, 2, n)", "needs a polynomial"), ("rectangles(1/x, 0, 1, 4, left)", "divide by zero")])
def test_what_is_wrong_with_a_limit(line, words):
    with pytest.raises(MathError) as caught:
        run(line)
    assert words in str(caught.value)


def test_only_a_part_of_the_curve_is_drawn():
    for line, words in (("x = sqrt(t), y = t - 4", "x is never below 0"), ("x = 3 - t^2, y = t^2", "x is never above 3"), ("x = 2e^t + 1, y = e^(2t)", "x is always above 1"), ("x = 1 + 2cos(t), y = cos(t)", "x from -1 to 3"), ("x = t, y = t^2", "")):
        note = run(f"eliminate({line})").note
        assert words in note and bool(note) == bool(words)


@pytest.mark.parametrize("line,words", [("eliminate(x = 2t, y = a)", "the same letter"), ("eliminate(x = 2t, x = t)", "one equation for x and one for y"), ("eliminate(x = t - sin(t), y = 1 - cos(t))", "can't get rid of"), ("plane((1, 1, 1), (2, 2, 2), (3, 3, 3))", "on one line"),
                                        ("plane((1, 2, 3), [0, 0, 0])", "no direction"), ("plane(x*y = z)", "only be multiplied by a number"), ("plane((1, 2), (3, 4), (5, 6))", "three coordinates"), ("sphere(x^2 + y^2 = z)", "no sphere"), ("sphere((1, 2, 3), 0)", "above 0"),
                                        ("line((1, 2, 3), (1, 2, 3))", "Two different points"), ("dist((1, 2, 3, 4), x = 1)", "two coordinates")])
def test_what_is_wrong_in_space(line, words):
    with pytest.raises(MathError) as caught:
        run(line)
    assert words in str(caught.value)


def test_two_curves_meet_in_every_point():
    assert run("solve(x^2 + y^2 = 25, x^2/50 + y^2/12.5 = 1)").text.count("x =") == 4
    assert run("solve(x*y = 12, x^2 + y^2 = 25)").text.count("x =") == 4
    assert run("solve(y = x + 10, x^2 + y^2 = 1)").text == "no solution"


def test_large_terms_that_cancel_do_not_lose_a_solution():
    assert run("solve(6y^2 - 4/y^2 + 32 = 0)").text.count("y =") == 2


@pytest.mark.parametrize("line,words", [("triangle(0.1, 0.2, 0.3)", "longer than the third"), ("triangle(a = 3, b = 8, A = 30°)", "sine of B would be 1.3333333"), ("triangle(a = 5, b = 5, A = 90°)", "must be the longest side"),
                                        ("triangle(A = 50°, B = 60°, C = 70°)", "only give the shape"), ("triangle(a = 5, b = 7, C = 60)", "Did you mean C = 60°"), ("triangle(A = 50°, B = 140°, c = 7)", "less than 180°"),
                                        ("triangle(a = 5, a = 7, C = 60°)", "given twice"), ("triangle(5, 7, C = 60°)", "Name them"), ("triangle(a = -5, b = 7, C = 60°)", "longer than 0")])
def test_no_such_triangle(line, words):
    with pytest.raises(MathError) as caught:
        run(line)
    assert words in str(caught.value)


def test_every_part_of_a_triangle_is_found():
    found = run("triangle(a = 6, b = 8, A = 35°)").table
    assert found["head"] == ["part", "first triangle", "second triangle"]
    for k in (1, 2):
        part = {row[0]: float(row[k].rstrip("°")) for row in found["rows"]}
        assert part["A"] + part["B"] + part["C"] == pytest.approx(180)
        ratios = [part[side] / math.sin(math.radians(part[side.upper()])) for side in "abc"]
        assert ratios == pytest.approx([ratios[0]] * 3, rel=1e-6) and part["area"] == pytest.approx(math.prod(part[side] for side in "abc") / (2 * ratios[0]), rel=1e-6)


def test_all_roots_are_there_and_right():
    for number, k in ((8j, 3), (3 + 4j, 2), (1 + 2j, 5), (-7 - 2j, 4), (1 + 0j, 24)):
        rows = run(f"roots({number.real:g} + {number.imag:g}i, {k})").table["rows"]
        found = [complex(root.replace(" ", "").replace("i", "j")) for _, root in rows]
        assert len(found) == k and all(abs(z**k - number) < 1e-5 for z in found)
        assert [cmath.phase(z / cmath.rect(1, math.radians(float(angle.rstrip("°"))))) for z, (angle, _) in zip(found, rows)] == pytest.approx([0] * k, abs=1e-6)


@pytest.mark.parametrize("line", ["(z - 1)^2 = 2i", "sin(z) = i", "1/z = i", "z^2 = a*i"])
def test_an_equation_with_i_says_what_solve_can_take(line):
    with pytest.raises(MathError) as caught:
        run(line)
    assert "one power of one letter" in str(caught.value) and "roots(3 + 4i, 2)" in caught.value.hint


def test_polar_curves_in_graphs():
    graph = parse_graph('alt: A heart.\ngrid: polar\nr = 1 + cos(t) "heart"\ndashed r = t/2 for t in 0..3pi')
    assert graph["polar"] and graph["equal"] and [i["kind"] for i in graph["items"]] == ["curve", "curve"]
    with pytest.raises(MathError) as caught:
        parse_graph("alt: x\ngrid: round\nr = q")
    assert [i["path"] for i in caught.value.issues][:2] == ["line 2", "line 3"]


def test_forms():
    assert check_answer("2/4", "1/2") == "right"
    assert check_answer("2/4", "1/2", "simplest") == "form"
    assert check_answer("(x+1)(x+2)", "x^2+3x+2", "expanded") == "form"
    assert judge("3.14", ["pi"], tolerance=0.01) == "right"
    assert set(FORM_NOTES) == set(FORMS) - {"any"} and "math" in QUESTION_MODES


def test_an_antiderivative_needs_its_constant():
    for typed, found in (("F(x) = x^3 + c", "right"), ("y = x^3 - 2 + k", "right"), ("x^3", "form"), ("x^3 + 5", "form"), ("x^3 + C*x", "wrong"), ("3x^2 + C", "wrong"), ("C", "wrong")):
        assert check_answer(typed, "x^3 + C", "general") == found, typed
    assert check_answer("ln|5x| + C", "ln(abs(x)) + C", "general") == check_answer("-cos(x)^2 + C", "sin(x)^2 + C", "general") == "right"
    assert answer_problem("x^3 + C", "general") is None and answer_problem("x^3", "general") == "needs + C"


def test_a_shape_can_do_without_a_grid_and_mark_its_sides():
    graph = parse_graph("alt: A shape.\ngrid: none\npoint A = (0, 0)\npoint B = (4, 0)\nray A B\nequal 2 A B\nparallel A B\nangle 3 A B (4, 3)")
    assert graph["bare"] and graph["equal"]
    assert [(i["kind"], i.get("count")) for i in graph["items"][2:]] == [("ray", None), ("equal", 2), ("parallel", 1), ("angle", 3)]
    with pytest.raises(GraphError) as caught:
        parse_graph("alt: x\ngrid: thin\nequal 4 (0, 0) (1, 1)")
    assert [i["path"] for i in caught.value.issues] == ["line 2", "line 3", "graph"]


def test_a_line_can_be_dashed():
    items = parse_graph('alt: A box.\ndashed segment (0, 0) (1, 1) "r"\ndashed curve (t, t^2) for t in 0..1\nsegment (0, 0) (1, 0)')["items"]
    assert [(i["kind"], i["label"], i.get("dashed", False)) for i in items] == [("segment", "r", True), ("curve", "", True), ("segment", "", False)]
    with pytest.raises(GraphError, match="can't be drawn"):
        parse_graph("alt: x\ndashed point (0, 0)")


def test_a_point_can_be_hollow():
    items = parse_graph('alt: A jump.\nhollow point (0, 1)\npoint (0, 2)\nhollow point A = (1, 1) "end"')["items"]
    assert [(i["kind"], i["label"], i.get("hollow", False)) for i in items] == [("point", "", True), ("point", "", False), ("point", "end", True)]
    with pytest.raises(GraphError, match="can't be drawn"):
        parse_graph("alt: x\nhollow line (0, 0) (1, 1)")


@pytest.mark.parametrize("line,words", [
    ("f(x) = 2x, g(3)", "Nothing says what g does"), ("f(x) = f(x) + 1", "by itself"), ("f(x) = x^2, f^-1(4)", "no inverse function"), ("f(x) = sqrt(x), f^-1(-3)", "never gives -3"),
    ("f(x) = x, f(1, 2)", "one value"), ("rate(x, 2, 2)", "different"), ("domain(x + y)", "one letter"), ("domain(tan(x))", "domain of tan"),
    ("f(x) = " + "+".join(["x"] * 60) + ", g(x) = " + "+".join(["f(x)"] * 60) + ", h(x) = " + "+".join(["g(x)"] * 60) + ", h(1)", "too long"),
])
def test_functions_say_what_is_wrong(line, words):
    with pytest.raises(MathError, match=words):
        run(line)


def test_a_function_shows_what_was_put_in():
    result = run("f(x) = x^2 + 1, f(3)")
    assert result.steps[0][0] == "Put in what the function does." and result.to_dict()["steps"][0]["text"] == "3^2 + 1"
    assert result.to_dict()["typed"] == "f\\left(x\\right) = x^{2} + 1,\\; f\\left(3\\right)"
    assert "x >= 0" in run("inverse(sqrt(x))").note and "f(3)" in run("f(x) = 2x").note


def test_the_name_of_a_function_is_not_part_of_an_answer():
    assert check_answer("f(x) = 2x + 1", "2x + 1") == "right" and check_answer("f^-1(x) = 2x", "2x") == "right"
    assert check_answer("f(x) = 2x + 1", "2x") == "wrong"


def test_a_graph_says_what_is_wrong_and_where():
    with pytest.raises(GraphError) as caught:
        parse_graph("y = q\nfoo")
    assert [i["path"] for i in caught.value.issues] == ["line 1", "line 2", "alt", "graph"]


def test_steps_start_from_what_was_typed():
    text = [str(words) for words, _ in run("|x - 3| = 5").steps]
    assert text[0].startswith("What is inside is either the number or its opposite.")
    assert "all three parts" in run("-3 <= 2x + 1 < 7").steps[0][0]


def test_a_number_line_has_ends_that_count_and_ends_that_do_not():
    parts = parse_graph("alt: A line.\nnumber line: -5..5\nmark -1 <= x < 3 or x > 4")["items"][0]["parts"]
    assert [(p["lowIn"], p["highIn"], p["high"] is None) for p in parts] == [(True, False, False), (False, False, True)]
    with pytest.raises(GraphError, match="number line"):
        parse_graph("alt: A line.\nmark x > 2")


def test_a_line_that_starts_with_a_minus_sign_works_in_the_terminal(capsys):
    assert cli(["math", "-2x + 1 >= 9"]) == 0 and "x <= -4" in capsys.readouterr().out
    assert cli(["math", "--json", "-3 + 1"]) == 0 and '"-2"' in capsys.readouterr().out


QUESTION = {"id": "q", "type": "command", "prompt": "Simplify $`\\frac{2}{4}`$.", "accept": ["1/2"], "match": "math", "form": "simplest"}


def session(**options):
    return QuizSession.create(Deck.from_dict({"schema": "sparkquill.deck/1", "id": "m", "title": "M", "questions": [QUESTION]}), **options)


def test_an_answer_that_is_not_finished_goes_back_to_the_player():
    quiz = session()
    for typed, message in (("1/", None), ("2/4", FORM_NOTES["simplest"])):
        with pytest.raises(QuizStateError) as caught:
            quiz.answer(typed)
        assert caught.value.code is ErrorCode.QUIZ_ANSWER_INVALID and message in (None, caught.value.message)
    assert quiz.answer("0.5").correct if judge("0.5", ["1/2"], "simplest") == "right" else quiz.answer("1/2").correct
    assert not session(exam_minutes=5).answer("2/4").correct


# --- generated questions -------------------------------------------------------

MATH_KINDS = [k for k, v in KINDS.items() if v.topic in {t.id for t in TOPICS if t.tag == "math"}]


def typed(text):
    """A choice or prompt formula the way someone would type it."""
    tex = re.search(r"\$`(.*?)`\$", text, re.S)[1]
    for a, b in ((r"\text{ or }", " or "), (r"\\", ","), ("\\ ", " "), (r"\le", "<="), (r"\ge", ">="), (r"\cdot", "*"), (r"\div", "/"), (r"\pi", "pi"), (r"\%", "%"),
                 (r"\begin{cases}", ""), (r"\end{cases}", "")):
        tex = tex.replace(a, b)
    tex = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"((\1)/(\2))", tex)
    tex = re.sub(r"\\(log|ln)(?:_\{?(\d+)\}?)?", lambda k: f" {k[1]}{'_' + k[2] if k[2] else ''} ", tex)
    tex = re.sub(r"\^\{([^{}]*[a-z][^{}]*)\}", r"^(\1)", tex)
    return re.sub(r"\^\{(-?\d+)\}", r"^\1", re.sub(r"\\sqrt\{([^{}]+)\}", r"sqrt(\1)", tex)).strip()


def angle_of(prompt: str) -> int:
    """The size asked for, worked out from the words of the question alone."""
    sizes = [int(n) for n in re.findall(r"(\d+)°", prompt)]
    if sides := re.search(r"regular polygon with (\d+) sides", prompt):
        return 360 // int(sides[1]) if "exterior" in prompt else 180 - 360 // int(sides[1])
    if "inscribed" in prompt:
        return sizes[0] // 2 if prompt.startswith("An arc") else 2 * sizes[0]
    if "cut off arcs" in prompt:
        return (sizes[0] + sizes[1] * (1 if "inside" in prompt else -1)) // 2
    if "lie on a circle" in prompt:
        return 180 - sizes[0]
    if "isosceles" in prompt:
        return 180 - 2 * sizes[0] if "base angle of" in prompt else (180 - sizes[0]) // 2
    if "exterior angle of" in prompt:
        return sizes[0] - sizes[1]
    if "exterior angle at" in prompt:
        return sum(sizes)
    if any(words in prompt for words in ("opposite it", "corresponding", "alternate interior")):
        return sizes[0]
    whole = 90 if "complementary" in prompt else 360 if "full turn" in prompt else 180
    return whole - sum(sizes)


def typed_point(choice: dict) -> tuple[str, str]:
    return tuple(typed(choice["text"])[1:-1].split(", "))


def size_of(prompt: str, n: list[int]) -> str:
    """An area, a surface or a volume."""
    a, b, c = (n + [0, 0])[:3]
    turn = re.search(r"(\d+)°", prompt)
    rules = {"A triangle": f"{a} * {b} / 2", "A trapezoid": f"({a} + {b}) / 2 * {c}", "A kite": f"{a} * {b} / 2", "A rhombus": f"{a} * {b} / 2",
             "A circle": f"pi * ({a}{' / 2' if 'diameter' in prompt else ''})^2", "A sector": f"pi * {a}^2 * {turn[1] if turn else 0} / 360",
             "A box": f"2 * ({a} * {b} + {a} * {c} + {b} * {c})" if "surface" in prompt else f"{a} * {b} * {c}",
             "A cylinder": f"pi * {a}^2 * {b}", "A cone": f"pi * {a}^2 * {b} / 3", "A sphere": f"4 * pi * {a}^2" if "surface" in prompt else f"4/3 * pi * {a}^3"}
    return rules[" ".join(prompt.split()[:2])]


def length_of(prompt: str) -> str:
    """The length or ratio asked for in a right triangle, worked out from the words of the question alone."""
    n = [int(x) for x in re.findall(r"-?\d+(?!°|\d)", prompt)]
    if "How large" in prompt:
        return size_of(prompt, n)
    if "Leave pi" in prompt:
        turn = re.search(r"(\d+)°", prompt)
        return f"2 * pi * {n[0]} * {turn[1] if turn else 180}/360"
    if "tangent from" in prompt:
        return f"sqrt({n[1]}^2 - {n[0]}^2)"
    if "chords of a circle cross" in prompt:
        return f"{n[0]} * {n[1]} / {n[2]}"
    if "How long is the chord" in prompt:
        return f"2 * sqrt({n[0]}^2 - {n[1]}^2)"
    if "How long is the radius" in prompt:
        return f"sqrt(({n[0]}/2)^2 + {n[1]}^2)"
    if "How far" in prompt:
        return f"sqrt(({n[2]} - ({n[0]}))^2 + ({n[3]} - ({n[1]}))^2)"
    if "How long is the hypotenuse" in prompt:
        return f"sqrt({n[0]}^2 + {n[0]}^2)" if "45°" in prompt else f"sqrt({n[0]}^2 + {n[1]}^2)"
    if "The hypotenuse of" in prompt:
        return f"sqrt({n[0]}^2 - {n[1]}^2)"
    if "altitude" in prompt:
        return f"sqrt({n[0]} * {n[1]})"
    if "30°" in prompt:
        return f"{n[0]} * tan(60°)"
    a, b, c = n[:3]
    assert n[3] == a and a * a + b * b == c * c
    return f"{a}/{c}" if "sine" in prompt and "cosine" not in prompt else f"{b}/{c}" if "cosine" in prompt else f"{a}/{b}"


def next_or_total(kind: str, prompt: str) -> str:
    """The answer to a question about a row of numbers, from the math tools."""
    tex = re.findall(r"\$`(.+?)`\$", prompt)[-1]
    if kind == "sq-recursive":
        start, rule = tex.split(r"\quad")
        rule = rule.split("=")[1].replace("a_{n-1}", "a")
        return run(f"iterate({rule}, a, {start.split('=')[1].strip(', ')}, 4)").text.strip("[]").split(", ")[-1]
    if kind in ("sq-sigma", "sq-ends", "sq-factor", "sq-endless", "sq-choose"):
        return run(total(plain(tex))).text
    rule = run(f"sequence({tex.removesuffix(', ' + chr(92) + 'dots')})").text
    place = 5 if kind == "sq-next" else re.search(r"place (\d+)\?", prompt)
    if kind == "sq-rule":
        return rule
    return run(f"subs({rule}, n = {place if place == 5 else place[1]})").text


def wave_answer(kind: str, prompt: str) -> str:
    """The answer to a question about waves, from the math tools."""
    asked = re.findall(r"\$`(.+?)`\$", prompt)[-1]
    if kind == "wv-middle":
        low, high = (int(s) for s in asked.split(r"\le y \le"))
        return run(f"({high} - ({low}))/2" if "amplitude" in prompt else f"({high} + {low})/2").text
    if kind == "wv-read":
        (x, high), (to, low) = (map(int, p.split(",")) for p in re.findall(r"\(([^)]*)\)", asked))
        return f"y = ({high} - ({low}))/2*cos(2pi/(2*({to} - {x}))*(x - {x})) + ({high} + {low})/2"
    if kind == "wv-factor":
        return run(f"2pi/({line_of(asked)})").text
    line = line_of(asked.split(r", \quad")[0]).split("=", 1)[1]
    if kind == "wv-height":
        word = re.search("amplitude|highest|lowest", prompt)[0]
        return dict(run(f"wave({line})").table["rows"])[word]
    if kind == "wv-shift":
        shift, side = dict(run(f"wave({line})").table["rows"])["shift"].split(" to the ")
        assert side in prompt
        return shift
    if kind == "wv-value":
        return run(f"subs({line}, t = {asked.split('=')[-1]})").text
    if kind == "wv-tone":
        return run(f"1/period({line})").text
    if "asymptote" in prompt:
        return run(f"subs({run(f'asymptotes({line})').text.split('=')[1]}, n = 0)").text
    return run(f"period({line})").text


def identity_answer(kind: str, prompt: str) -> str:
    """The answer to a question about identities, from the math tools."""
    from .test_trigonometry_lessons import plain  # reads sin^2 3x, too
    asked = re.findall(r"\$`(.+?)`\$", prompt)
    if kind == "id-beats":
        low, high = map(int, re.findall(r"\d+", asked[-1]))
        return str(high - low)
    if kind == "id-tangent":
        a, b = re.findall(r"\d+", asked[-1])
        return run(f"expandtrig(tan(atan({a}) {'+' if '+' in asked[0] else '-'} atan({b})))").text
    if kind in ("id-double", "id-double-sine"):
        name, size = re.match(r"\\(\w+) \\theta = (.+)", asked[-1]).groups()
        size = plain(size)
        if kind == "id-double":
            return run(f"1 - 2*({size})^2" if name == "sin" else f"2*({size})^2 - 1").text
        left = re.search(r"the (\w+) quadrant", prompt)[1] in ("second", "third")
        return run(f"2*({size})*{'-' if left else ''}sqrt(1 - ({size})^2)").text
    line = plain(asked[-1])
    if kind == "id-height":
        word = re.search("amplitude|highest|lowest", prompt)[0]
        return dict(run(f"wave({line.split('=', 1)[1]})").table["rows"])[word]
    return line


def equation_answer(kind: str, prompt: str) -> str:
    """The answer to a question about trigonometric equations, from the math tools."""
    from .test_trigonometry_lessons import plain
    asked = [plain(f) for f in re.findall(r"\$`(.+?)`\$", prompt)]
    line = asked[-1]
    if kind == "te-back":
        return run(f"degrees({line})").text
    if kind in ("te-inverse", "te-triangle"):
        return run(line).text
    if kind == "te-reach":
        return run(f"amplitude({line.split('=')[0]})").text
    if kind == "te-time":
        level = re.search(r"than (\d+) meters", prompt)[1]
        depth = line.split("=")[1]
        ends = [float(run(f"decimal({p.split('=')[1]})").text) for p in run(f"solve({depth} = {level}, 0 <= t < 24)").text.split(" or ")]
        middle = float(run(f"decimal(subs({depth}, t = {(ends[0] + ends[1]) / 2}))").text)
        period = float(run(f"decimal(period({depth}))").text)
        return str(round(ends[1] - ends[0] if middle > float(level) else period - ends[1] + ends[0]))
    found = run(f"solve({line})" if kind == "te-all" else f"solve({line}, 0 <= x < 2pi)").text
    if kind == "te-count":
        return "0" if found == "no solution" else str(found.count("="))
    return found


def vector_answer(kind: str, prompt: str) -> str:
    """The answer to a question about vectors, worked out in another way than the generator does."""
    from .test_trigonometry_lessons import plain
    maths = [plain(m) for m in re.findall(r"`(.+?)`", prompt)]
    numbers = [int(n) for n in re.findall(r"-?\d+", " ".join(maths))]
    around = lambda z: str(round(math.degrees(cmath.phase(z))) % 360)  # noqa: E731
    if kind == "vec-between":
        return run(f"[{numbers[2]}, {numbers[3]}] - [{numbers[0]}, {numbers[1]}]").text.replace("[", "(").replace("]", ")")
    if kind == "vec-mix":
        return run(re.sub(r"\((.+?, .+?)\)", r"[\1]", maths[0])).text.replace("[", "(").replace("]", ")")
    if kind == "vec-length":
        return str(math.hypot(*numbers)).removesuffix(".0")
    if kind == "vec-dot":
        return run(f"dot([{numbers[0]}, {numbers[1]}], [{numbers[2]}, {numbers[3]}])").text
    if kind == "vec-right":
        a, c, d = numbers
        return run(f"solve(({a})*({c}) + k*({d}) = 0)").text.removeprefix("k = ")
    if kind == "vec-angle":
        p, q, third = (int(n) for n in re.findall(r"-?\d+", prompt))
        return str(round(p * q * math.cos(math.radians(third)))) if "What is their" in prompt else str(round(math.degrees(math.acos(third / (p * q)))))
    if kind == "vec-parts":
        return run(f"frompolar({numbers[0]}, {numbers[1]}°)").text.replace("[", "(").replace("]", ")")
    if kind == "vec-direction":
        return around(complex(*(float(run(f"decimal({part})").text) for part in maths[0][1:-1].split(", "))))
    if kind == "vec-names":
        return around(cmath.rect(numbers[0], math.radians(numbers[1])))
    if kind == "vec-curve":
        rule = maths[0].split("=")[1].replace("w", "t")
        far = [float(run(f"decimal(({rule.replace('t', f'({k}*pi/180)')}))").text) for k in range(0, 360, 5)]
        if "greatest" in prompt or "radius" in prompt:
            return str(round(max(map(abs, far)) / (2 if "radius" in prompt else 1)))
        fold = numbers[-1]  # tips of the petals: r is as large as it gets, in either direction
        tips = [math.radians((180 * k if "cos" in rule else 90 * (2 * k + 1)) / fold) for k in range(4 * fold)]
        wave = math.cos if "cos" in rule else math.sin
        return str(len({(round(math.cos(t) * wave(fold * t), 6) + 0.0, round(math.sin(t) * wave(fold * t), 6) + 0.0) for t in tips}))
    if kind == "vec-turns":
        angles = [cmath.rect(1, math.radians(int(d))) for d in re.findall(r"(\d+)°", prompt)]
        if len(angles) == 4:
            return around(angles[0] * angles[1] if "zw" in maths else angles[0] / angles[1])
        return around(angles[0] ** int(maths[-1].split("^")[1]))
    if kind == "vec-power":
        return run(maths[0].replace("{", "").replace("}", "")).text
    if "neighbors" in prompt:
        return str(360 // int(re.search(r"\^\{(\d+)\}", prompt)[1]))
    return run(f"solve({maths[0]})").text


def triangle_answer(kind: str, prompt: str) -> str:
    """The answer to a question about any triangle, from the math tools. An angle comes without its sign."""
    from .test_trigonometry_lessons import plain
    parts = re.findall(r"\b([abcABC] = \d+°?)", prompt)
    numbers = re.findall(r"\d+", prompt)
    if kind == "tri-sine-of":
        return run(f"{plain(re.findall(r'`(.+?)`', prompt)[1]).split('=')[1]}*{numbers[1]}/{numbers[0]}").text
    if kind == "tri-heron":
        return run(f"triangle({', '.join(numbers)})").text
    if kind == "tri-circle":
        return run(f"{numbers[0]}/(2sin({numbers[1]}°))" if prompt.startswith("A side") else f"2*{numbers[0]}*sin({numbers[1]}°)").text
    if kind == "tri-bearing":
        first, *second = map(int, numbers)
        return str(180 - (second[0] - first) % 360 if second else (first + 180) % 360)
    if kind == "tri-course":
        a, first, b, second = map(int, numbers)
        return run(f"dist((0, 0), ({a}sin({first}°) + {b}sin({second}°), {a}cos({first}°) + {b}cos({second}°)))").decimal or run(f"triangle(a = {a}, b = {b}, C = {180 - (second - first) % 360}°)").text.strip("[]").split(", ")[2]
    if kind == "tri-frame":
        a, b, e = map(int, numbers)
        return run(f"sqrt(2({a}^2 + {b}^2) - {e}^2)").text
    try:
        found = run(f"triangle({', '.join(parts)})")
    except MathError:
        return "0"
    rows = {row[0]: row[1:] for row in found.table["rows"]}
    if kind == "tri-count":
        return str(len(rows["a"]))
    if kind == "tri-angle":
        return rows["C"][0].rstrip("°")
    if kind == "tri-cosine":
        return run(f"round(cos({rows['C'][0]}), 6)").text
    if kind == "tri-area":
        return rows["area"][0]
    return found.text.strip("[]").split(", ")["abc".index(re.search(r"How long is ([abc])", prompt)[1])]


def value_text(tex: str) -> str:
    """A choice as a typed answer."""
    text = tex.strip("$`")
    if "matrix" in text:
        from .texmath import value
        return str([[round(v) for v in r] for r in value(text)])
    return re.sub(r"\\frac\{(.+?)\}\{(.+?)\}", r"(\1)/(\2)", text)


def matrix_answer(kind: str, prompt: str) -> str:
    """The answer to a question about systems and matrices, from the math tools."""
    from .test_trigonometry_lessons import plain
    from .texmath import value
    maths = re.findall(r"`(.+?)`", prompt)
    grids = [str([[round(v) for v in r] for r in value(m)]) for m in re.findall(r"\\begin\{bmatrix\}.*?\\end\{bmatrix\}", prompt)]
    ending = lambda text: f"({', '.join(e.split(' = ')[1] for e in text.split(', '))})"  # noqa: E731
    if kind == "mat-stairs":
        rows = [", ".join(map(str, r)) for r in json.loads(grids[0])]
        return ending(run("gauss(" + ", ".join("{}x + {}y + {}z = {}".format(*r.split(", ")) for r in rows) + ")").text)
    if kind == "mat-three":
        return ending(run(f"gauss({', '.join(map(plain, maths))})").text)
    if kind == "mat-free":
        times = value(maths[2].split("=")[1]) / value(maths[1].split("=")[1])
        return f"{times * (value(maths[1].split('=')[0], {'x': 0, 'y': 1})):g}"
    if kind == "mat-add":
        return run(f"{maths[0][0]}*{grids[0]} + {grids[1]}").text
    if kind == "mat-times":
        return run(f"matmul({grids[0]}, {grids[1]})").text
    if kind == "mat-move":
        return run(f"matmul({grids[0]}, {plain(maths[1]).replace('(', '[').replace(')', ']')})").text.replace("[", "(").replace("]", ")")
    if kind == "mat-build":
        moves = {"x-axis": lambda x, y: (x, -y), "y-axis": lambda x, y: (-x, y), "y = x": lambda x, y: (y, x), "90° counter": lambda x, y: (-y, x), "90° clock": lambda x, y: (y, -x), "180°": lambda x, y: (-x, -y)}
        move, k = next(m for name, m in moves.items() if name in prompt), int(re.search(r"by (\d+) in all", prompt)[1])
        (a, c), (b, d) = move(1, 0), move(0, 1)
        return str([[k * a, k * b], [k * c, k * d]])
    if kind in ("mat-det", "mat-det-three"):
        return run(f"det({[[round(v) for v in r] for r in value(maths[0].replace('vmatrix', 'bmatrix'))]})").text
    if kind == "mat-area":
        return run(f"abs(det({grids[0]}))*{re.search(r'the area (.+?)[.]', prompt)[1]}").text
    if kind == "mat-inverse":
        return run(f"inv({grids[0]})").text
    if kind == "mat-steady":
        leave, come = re.findall(r"(\d+)%", prompt)
        return run(f"gauss({leave}s = {come}r, r + s = 1)").text.split("s = ")[1]
    top, bottom = re.fullmatch(r"\\frac\{(.+?)\}\{(.+)\}", maths[0]).groups()
    return run(f"apart(({top})/({bottom.replace('x(', 'x*(')}))").text


def limit_answer(kind: str, prompt: str) -> str:
    """The answer to a question about limits, slopes and areas, from the math tools."""
    from .test_trigonometry_lessons import plain
    maths = re.findall(r"`(.+?)`", prompt)
    if prompt.startswith("What is this limit?"):
        place, side, body = re.fullmatch(r"\\lim_\{x \\to (.+?)(?:\^([+-]))?\} (.+)", maths[-1]).groups()
        side = {"+": ", right", "-": ", left"}.get(side, "")
        return run(f"limit({plain(body)}, x, {place.replace(chr(92) + 'infty', 'inf')}{side})").text
    if kind == "lim-meet":
        place = maths[1].split(" = ")[1]
        return run(f"solve(subs({plain(maths[0])}, x = {place}) = ({place})^2 + k)").text.split(" = ")[1]
    rule = plain(maths[-1].split(" = ")[1])
    if kind == "lim-quotient":
        return run(f"expand((({rule.replace('x', '(x + h)')}) - ({rule}))/h)").text
    if kind == "lim-rate":
        rule, seconds = plain(maths[1].split(" = ")[1]), re.search(r"exactly (\d+)", prompt)[1]
        return run(f"diffquotient({rule.replace('t', 'x')}, {seconds})").text
    if kind == "lim-tangent":
        return run(f"tangent({rule}, {maths[0].split(' = ')[1]})").text
    if kind == "lim-area":
        strips, side = re.search(r"cut into (\d+) .* at the (\w+) ends", prompt).groups()
        return run(f"rectangles({rule}, 0, {strips}, {strips}, {side})").text
    return run(f"diffquotient({rule})").text


def integral_answer(kind: str, prompt: str) -> str:
    """The answer to a question about integrals, from the math tools."""
    from .test_trigonometry_lessons import plain
    maths = re.findall(r"`(.+?)`", prompt)
    numbers = [int(n) for n in re.findall(r"\d+", re.sub(r"\$`.+?`\$", "", prompt))]

    def line(tex: str) -> str:
        tex = re.sub(r"e\^\{([^{}]+)\}", r"e^(\1)", tex).replace(r"\ln|x|", "ln(abs(x))")
        return re.sub(r"\|(.+?)\|", r"abs(\1)", plain(tex))

    def integral(tex: str) -> tuple:
        """What's between the sign and the dx, the letter, and the limits."""
        ends, inside, letter = re.search(r"\\int(_\{.+?\}\^\{(?:[^{}]|\{.*?\})+\})? (.+?) \\, d([xt])", tex).groups()
        return (line(inside), letter, *(re.match(r"_\{(.+)\}\^\{(.+)\}$", ends).groups() if ends else ()))

    if kind == "int-fall":
        height, speed = numbers[:2]
        return run(f"solve({height} + {speed}t - 5t^2 = 0)").text.split(" = ")[-1]
    if kind == "int-start":
        slope, start = (part.split(" = ") for part in maths[1].split(r", \qquad "))
        rule = run(f"fromslope({slope[1]}, {start[0][2:-1]}, {start[1]})").text
        return run(f"subs({rule}, x = {maths[0][2:-1]})").text
    if kind == "int-strips":
        side = "left" if "left end" in prompt else "right"
        return run(f"rectangles({maths[0].split(' = ')[1]}, 0, {numbers[1]}, {numbers[1]}, {side})").text
    if kind in ("int-cut", "int-multiple"):  # any function with these integrals will do, so take one that is level in each part
        given = [(integral(part)[2:], int(part.split(" = ")[1])) for part in maths[1].split(r", \qquad ")]
        inside, _, low, high = integral(maths[0])
        if kind == "int-multiple":
            (a, b), size = given[0]
            return run(f"integrate({inside.replace('f(x)', f'*({size}/({b} - ({a})))')}, {low}, {high})").text
        (_, first), (_, both) = given
        return str(both - first if int(low) < int(high) else first - both)
    if kind == "int-area":
        return run(f"areabetween({', '.join(part.split(' = ')[1] for part in maths[0].split(', ' + chr(92) + 'qquad '))})").text
    if kind == "int-average":
        return run(f"avgvalue({maths[0].split(' = ')[1]}, 0, {numbers[1]})").text
    if kind == "int-tank":
        return run(f"{numbers[0]} + integrate({maths[0].split(' = ')[1]}, t, 0, {numbers[1]})").text
    if kind == "int-walk":
        rule = maths[2].split(" = ")[1]
        return run(f"integrate({f'abs({rule})' if 'altogether' in prompt else rule}, t, 0, {maths[1].split(' = ')[1]})").text
    inside, letter, *ends = integral(maths[0])
    return run(f"{'diffint' if kind == 'int-edge' else 'integrate'}({', '.join([inside, letter, *ends])})").text


def measure_answer(kind: str, prompt: str) -> str:
    """The answer to a question about more ways to integrate, from the math tools."""
    from .test_trigonometry_lessons import plain
    maths = re.findall(r"`(.+?)`", prompt)
    words = re.sub(r"\$`.+?`\$", "", prompt)
    numbers = [int(n) for n in re.findall(r"\d+", words)]

    def line(tex: str) -> str:
        tex = re.sub(r"\^\{([^{}]+)\}", r"^(\1)", tex).replace(r"\infty", "inf").replace(r"\theta", "t")
        return plain(tex)

    if maths and maths[0].startswith(r"\int"):
        ends, inside = re.search(r"\\int(_\{.+?\}\^\{(?:[^{}]|\{.*?\})+\})? ?(.+?) \\, dx", maths[0]).groups()
        limits = re.match(r"_\{(.+)\}\^\{(.+)\}$", ends).groups() if ends else ()
        return run(f"integrate({', '.join(map(line, (inside, *limits)))})").text
    if kind == "itg-trapezoid":
        width, *heights = numbers
        return run(" + ".join(f"{width}*({a} + {b})/2" for a, b in zip(heights, heights[1:]))).text
    if kind == "itg-simpson":  # the area under the parabola through three points, twice
        h, x = numbers[:5], numbers[5:]
        parts = ((h[k:k + 3], x[k:k + 3]) for k in (0, 2))
        curve = " + ".join(f"integrate({' + '.join(f'{y[i]}*(x - {p[i - 1]})*(x - {p[i - 2]})/(({p[i]} - {p[i - 1]})*({p[i]} - {p[i - 2]}))' for i in range(3))}, {p[0]}, {p[2]})" for y, p in parts)
        return run(curve).text
    if kind == "itg-spring":
        force, by, low, high = numbers
        return run(f"integrate({force}*x/{by}, {low}, {high})").text
    if kind == "itg-rope":
        size, weight, *load = numbers
        return run(f"integrate({weight}*x + {sum(load)}, 0, {size})").text
    rules = [line(part.split(" = ")[-1]) for part in maths[-1].split(r", \qquad ")]
    if kind == "itg-slice":
        return run(f"integrate(({rules[0]})*({rules[1]}), 0, {maths[1].split(' = ')[1]})").text
    if kind in ("itg-disc", "itg-shell"):
        return run(f"{'volume' if kind == 'itg-disc' else 'shells'}({rules[0]}, {numbers[0]}, {numbers[1]})").text
    if kind == "itg-ring":
        return run(f"volume({rules[0]}, {rules[1]})").text
    if kind == "itg-long":
        return run(f"arclength({rules[0]}, {maths[0].split(' = ')[1]}, {maths[1].split(' = ')[1]})").text
    if kind == "itg-balance":
        return run(f"centroid({rules[0]}, 0, {numbers[1]})").text.strip("()").split(", ")[0]
    leaf = re.search(r"(sin|cos)\((\d)t\)", rules[0]) if "leaf" in prompt else None
    ends = "0, 2pi" if not leaf else f"0, pi/{leaf[2]}" if leaf[1] == "sin" else f"-pi/(2*{leaf[2]}), pi/(2*{leaf[2]})"
    return run(f"polararea({rules[0]}, {ends})").text


def chance_answer(kind: str, prompt: str) -> Fraction | float:
    """The answer to a question about chance, found by listing all results."""
    said, given = re.sub(r"\$`.+?`\$", "", prompt), re.findall(r"\$`(.+?)`\$", prompt)[-1]
    shares = [Fraction(int(a), int(b)) for a, b in re.findall(r"\\frac\{(\d+)\}\{(\d+)\}", given)]
    n = [float(v) if "." in v else int(v) for v in re.findall(r"\d+(?:\.\d+)?", re.sub(r"\\frac\{\d+\}\{\d+\}|box \d", "", given))]
    words = [int(v) for v in re.findall(r"\d+", said)]

    def share(results, good) -> Fraction:
        results = list(results)
        return Fraction(sum(map(bool, map(good, results))), len(results))

    if kind == "cha-sum":
        return share(itertools.product(range(1, 7), repeat=2), lambda r: sum(r) == n[0])
    if kind == "cha-bag":
        return share("r" * n[0] + "b" * n[1] + "g" * n[2], lambda c: (c == "r") != ("isn't" in said))
    if kind in ("cha-or", "cha-given"):  # 600 cases: the first ones have both, then only A, then only B
        a, b, both = (int(600 * v) for v in shares)
        cases = [(True, True)] * both + [(True, False)] * (a - both) + [(False, True)] * (b - both)
        cases += [(False, False)] * (600 - len(cases))
        return share(cases, any) if kind == "cha-or" else share([c for c in cases if c[1]], all)
    if kind == "cha-neither":
        soccer, chess = set(range(n[0])), set(range(n[0] - n[2], n[0] - n[2] + n[1]))
        return len(set(range(words[0])) - soccer - chess)
    if kind == "cha-both":
        return share(itertools.product(range(shares[0].denominator), range(shares[1].denominator)), lambda r: r[0] < shares[0].numerator and r[1] < shares[1].numerator)
    if kind == "cha-once":
        return share(itertools.product(range(shares[0].denominator), repeat=words[0]), lambda r: min(r) < shares[0].numerator)
    if kind == "cha-pair":
        return share(itertools.permutations("r" * n[0] + "b" * n[1], 2), lambda r: r[0] != r[1] if "each color" in said else r == ("r", "r"))
    if kind == "cha-turn":
        marbles = [(box, i < red) for box, red in enumerate(n) for i in range(words[0])]
        return share([m for m in marbles if m[1]], lambda m: m[0] == 0)
    if kind == "cha-orders":
        return sum(1 for _ in itertools.permutations(range(n[0])))
    if kind == "cha-places":
        return sum(1 for _ in itertools.permutations(range(n[0]), 3 if "third" in said else 2))
    if kind == "cha-team":
        return sum(1 for _ in itertools.combinations(range(n[0]), words[0]))
    if kind == "cha-letters":
        word = re.search(r"[A-Z]{3,}", given)[0]
        return len(set(itertools.permutations(word)))
    if kind == "cha-heads":
        return share(itertools.product("HT", repeat=words[0]), lambda r: r.count("H") == n[0])
    if kind == "cha-draws":
        return share(itertools.combinations("a" * n[0] + "p" * n[1], words[0]), lambda r: r.count("a") == words[1])
    if kind == "cha-expect":
        return sum(v * p for v, p in zip(n[::2], n[1::2], strict=True))
    if kind == "cha-game":
        return words[1] * shares[0] - words[0]
    if kind == "cha-often":
        return words[0] * shares[0]
    if kind == "cha-var":  # the same share of a list, for Python's own statistics
        size = math.lcm(*(v.denominator for v in shares))
        return statistics.pvariance([v for v, p in zip(n, shares, strict=True) for _ in range(int(p * size))])
    if kind == "cha-spread":  # X and Y are each one of two values, equally often
        a, b = n
        sign = 1 if "+" in prompt else -1
        return statistics.pstdev([x + sign * y for x in (-a, a) for y in (-b, b)])
    assert kind == "cha-average", kind
    return n[0] / math.sqrt(words[0])


def check_chance(kind: str, q: dict, find=None) -> None:
    from .texmath import value
    right = float((find or chance_answer)(kind, q["prompt"]))
    sizes = {c["id"]: value(c["text"].strip("$`")) for c in q["choices"]}
    assert len({round(v, 9) for v in sizes.values()}) == 4, q
    assert [k for k, v in sizes.items() if abs(v - right) < 1e-9] == [q["answer"]], (q, right)


def distribution_answer(kind: str, prompt: str) -> Fraction | float:
    """The answer to a question about a distribution: all results are listed, areas are counted in thin strips, and Python's own bell curve helps with bells."""
    said, given = re.sub(r"\$`.+?`\$", "", prompt), re.findall(r"\$`(.+?)`\$", prompt)[-1]
    n, words = ([Fraction(v) for v in re.findall(r"-?\d+(?:\.\d+)?", text)] for text in (re.sub(r"\\frac\{\d+\}\{\d+\}", "", given), said))
    hit = re.search(r"\\frac\{(\d+)\}\{(\d+)\}", given)
    a, b = map(int, hit.groups()) if hit else (0, 1)
    bell = statistics.NormalDist()

    def share(tries: int, good) -> Fraction:
        """Each try is one of b fields, and the first a of them are hits."""
        results = [[field < a for field in r] for r in itertools.product(range(b), repeat=tries)]
        return Fraction(sum(map(good, results)), len(results))

    if kind == "dis-rest":
        return 1 - sum(n[1::2])
    if kind == "dis-most":
        k = words[-1]
        return sum(p for v, p in zip(n[::2], n[1::2], strict=True) if (v >= k if "least" in said else v <= k))
    if kind == "dis-between":
        assert words == [n[0] + 1, n[2]]
        return n[3] - n[1]
    if kind == "dis-exact":
        return share(int(words[0]), lambda r: sum(r) == words[1])
    if kind == "dis-few":
        return share(int(words[0]), lambda r: sum(r) <= 1)
    if kind == "dis-sd":
        return math.sqrt(n[0] * (n[1] - n[1] ** 2))
    if kind == "dis-find":
        return n[0] / n[1]
    if kind == "dis-try":
        return share(int(words[0]), lambda r: r == [False] * (len(r) - 1) + [True])
    if kind == "dis-by":
        return share(int(words[0]), any)
    if kind == "dis-wait":  # long enough that nobody waits any more
        return round(math.fsum(k * float(n[0]) * float(1 - n[0]) ** (k - 1) for k in range(1, 5000)), 6)
    if kind == "dis-rate":
        return n[0] * words[0] / words[1]
    if kind == "dis-events":
        chances = [math.exp(-float(n[0]) + k * math.log(n[0]) - math.lgamma(k + 1)) for k in range(600)]
        return round(math.sqrt(math.fsum((k - float(n[0])) ** 2 * p for k, p in enumerate(chances))), 9)
    if kind == "dis-flat":
        low, high = (int(v) for v in words[:2])
        return Fraction(sum(n[0] <= v < n[1] for v in range(low, high)), high - low)
    if kind == "dis-height":
        return 1 / (n[1] - n[0])
    if kind == "dis-falling":  # strips of the width 1, whose middle height counts
        low, wide = int(n[0]), int(words[1])
        heights = [wide - v - Fraction(1, 2) for v in range(wide)]
        return sum(heights[low:]) / sum(heights)
    if kind == "dis-rule":
        bell = statistics.NormalDist(*map(float, words[:2]))
        ends = [bell.cdf(float(v)) for v in n]
        exact = 100 * (ends[1] - ends[0] if len(n) == 2 else 1 - ends[0] if ">" in given else ends[0])
        return min((68, 95, 16, 2.5, 84, 97.5), key=lambda v: abs(v - exact))
    if kind == "dis-areas":
        z, left = float(n[0]), n[1]
        assert abs(bell.cdf(z) - left) < 0.00006
        return 2 * left - 1 if "< Z <" in given else 1 - left
    if kind == "dis-border":
        exact = bell.inv_cdf(float(words[-1]) / 100) * float(n[1]) + float(n[0])
        z = Fraction(re.search(r"z = ([\d.]+)", prompt)[1])
        found = n[0] + (z if words[-1] > 50 else -z) * n[1]
        assert abs(exact - found) < n[1] / 100
        return found
    if kind == "dis-total":
        return math.sqrt(sum(n[1] ** 2 for _ in range(int(words[0]))))
    if kind == "dis-load":
        parts = int(words[0])
        return float(words[1] - parts * n[0]) / math.sqrt(parts * n[1] ** 2)
    assert kind == "dis-half", kind
    good = [k for k in range(200) if {"at least": k >= n[0], "more than": k > n[0], "at most": k <= n[0], "fewer than": k < n[0]}[re.search("at least|more than|at most|fewer than", given)[0]]]
    return min(good) - 0.5 if "begin" in said else max(good) + 0.5


def sample_answer(kind: str, prompt: str) -> Fraction | float:
    """The answer to a question about samples, found another way than in the question: by trying sizes one after the other, or by going back from the answer."""
    ask, tex = prompt.split("\n\n")
    words, n = ([Fraction(v) for v in re.findall(r"-?\d+(?:\.\d+)?", re.sub(r"SE_\d", "SE", text))] for text in (ask, tex))

    def first(good) -> int:
        return next(k for k in range(1, 100_000) if good(k))

    def gap_error() -> float:
        return math.sqrt(sum(float(v) ** 2 for v in n))

    if kind == "sam-scale":
        return first(lambda k: k * n[0] == n[1] * words[0])
    if kind == "sam-strata":  # deal out the places one by one, each to the group that is further behind
        got = [0, 0]
        for _ in range(int(words[0])):
            got[min((0, 1), key=lambda g: got[g] / n[g])] += 1
        return got[0]
    if kind == "sam-weight":  # 100 people under 60 and older ones
        young, sixty, old = map(int, words)
        assert young + old == 100 and sixty == n[0]
        return (young * n[1] + old * n[2]) / 100
    if kind == "sam-means":
        return Fraction(sum(sum(d) for d in itertools.combinations(n, 2)), 6 * 2)
    if kind == "sam-error":
        return math.sqrt(sum((float(n[0]) / float(n[1])) ** 2 for _ in range(int(n[1]))))
    if kind == "sam-values":
        return first(lambda k: float(n[0]) / math.sqrt(k) <= float(n[1]) + 1e-9)
    if kind == "sam-factor":
        sd = float(words[0]) * math.sqrt(n[0])
        return first(lambda k: sd / math.sqrt(k) <= float(words[1]) + 1e-9)
    if kind == "sam-share":  # one answer is 1 or 0
        yes, all_ = int(n[0] * 100), int(n[1])
        return statistics.pstdev([1] * yes + [0] * (100 - yes)) / math.sqrt(all_)
    if kind == "sam-margin":
        return 1.96 * math.sqrt(n[0] ** 2 / n[1])
    if kind == "sam-end":
        return n[0] + (-1 if "begin" in ask else 1) * Fraction("1.96") * n[1]
    if kind == "sam-middle":
        middle = n[0] + (n[1] - n[0]) / 2
        return middle if "mean of the sample" in ask else n[1] - middle
    if kind == "sam-thumb":
        return 100 / math.sqrt(n[0]) if "What margin" in ask else first(lambda k: 100 / math.sqrt(k) <= float(n[0]) + 1e-9)
    if kind == "sam-need":
        return first(lambda k: 2 * float(n[0]) / math.sqrt(k) <= float(n[1]) + 1e-9)
    if kind == "sam-miss":
        return words[0] - words[0] * n[0] / 100
    if kind == "sam-small":
        df, t = int(words[0]), float(words[2])
        assert df == n[1] - 1 and abs(float(run(f"tcdf({t}, {df})").text) - 0.975) < 0.0001
        return t * math.sqrt(n[0] ** 2 / n[1])
    if kind == "sam-gap":
        return gap_error()
    if kind == "sam-apart":
        return float(words[0] - words[1]) - 2 * gap_error()
    if kind == "sam-three":  # with this chance, it stays away with about 5%
        assert abs(float(1 - 3 / n[0]) ** int(n[0]) - 0.05) < 0.022
        return 3 / n[0]
    if kind == "sam-two":
        hits, tries = map(int, n)
        return statistics.fmean([1] * hits + [0] * (tries - hits) + [1, 1, 0, 0])
    if kind == "sam-fish":  # as many as make the share of marked ones the same
        return first(lambda k: k * n[1] == words[0] * n[0])
    if kind == "sam-tanks":  # right on average, over all samples of a small world
        return n[0] + (n[0] - words[-1]) / words[-1]
    assert kind == "sam-cut", kind
    inside = n[0] * words[0] / 100
    return (n[0] - inside) / 2


def hypothesis_answer(kind: str, prompt: str) -> Fraction | float:
    """The answer to a question about tests, found another way than in the question: by listing all ways, by adding up single people, or by trying numbers one after the other."""
    ask, tex = prompt.split("\n\n")
    words, n = ([Fraction(v) for v in re.findall(r"-?\d+(?:\.\d+)?", re.sub(r"SE_\d", "SE", text))] for text in (ask, tex))

    def share(kinds: int, tries: int, good) -> Fraction:
        """Each try has as many results as there are kinds, and 0 is a hit."""
        results = [*itertools.product(range(kinds), repeat=tries)]
        return Fraction(sum(good(r.count(0)) for r in results), len(results))

    def left_over(values) -> int:
        """How many of these numbers you may choose freely, if their total is fixed."""
        return len(range(1, int(values)))

    if kind == "tst-guess":
        return share(int(n[1]), int(n[0]), lambda hits: hits == n[0])
    if kind == "tst-most":
        return share(2, int(n[0]), lambda hits: hits >= n[1])
    if kind == "tst-sign":
        return share(2, int(n[0]), lambda hits: hits in (0, n[0]))
    if kind == "tst-deal":
        everybody = range(int(sum(n)))
        ways = [*itertools.combinations(everybody, int(n[0]))]
        return Fraction(sum(min(w) >= n[1] for w in ways), len(ways))
    if kind == "tst-both":  # over the bell curve itself
        bell, p = statistics.NormalDist(), float(n[0])
        z = bell.inv_cdf(p if "for one side" in ask else p / 2)
        return round(bell.cdf(z) + (1 - bell.cdf(-z) if "for one side" in ask else 0), 9)
    if kind == "tst-alarms":
        return sum(n[1] for _ in range(int(n[0])))
    if kind == "tst-share-line":
        return next(Fraction(k, 1000) for k in range(1, 1000) if Fraction(k, 1000) * n[1] == n[0])
    if kind == "tst-wrong":
        ideas = [True] * int(words[1]) + [False] * int(words[0] - words[1])
        found = sum(n[0] for good in ideas if good)
        alarms = sum(n[1] for good in ideas if not good)
        return alarms / (found + alarms)
    if kind == "tst-miss":
        return words[0] - words[0] * n[0]
    if kind == "tst-mean":
        return float(n[0] - words[0]) / math.sqrt(sum((n[1] / n[2]) ** 2 for _ in range(int(n[2]))))
    if kind == "tst-share":  # the spread of single people, 1 for yes and 0 for no
        yes = int(words[0] * 100)
        return float(n[0] - words[0]) * math.sqrt(n[1]) / statistics.pstdev([1] * yes + [0] * (100 - yes))
    if kind == "tst-pooled":
        return Fraction(sum(int(hits) for hits in n[::2]), sum(map(int, n[1::2])))
    if kind == "tst-two":
        return float(words[0] - words[1]) / math.hypot(*n)
    if kind == "tst-free":
        return left_over(n[0])
    if kind == "tst-pairs":
        return statistics.fmean(n[4:]) - statistics.fmean(n[:4])
    if kind == "tst-line":
        side = 1 if "above" in ask else -1
        return next(m for m in itertools.count(int(words[0]), side) if abs(m - words[0]) >= 2 * math.sqrt(n[0] ** 2 / n[1]) - 1e-9)
    if kind == "tst-fit":  # multiplied out: the squares of the counts, divided by what you expect, less all of them
        wanted = Fraction(sum(n), len(n))
        return sum(v * v for v in n) / wanted - sum(n)
    if kind == "tst-field":  # every row gets the same share of the column
        return n[0] * n[1] / words[0]
    if kind == "tst-table":
        return left_over(n[0]) * left_over(n[1])
    if kind == "tst-part":
        return n[0] ** 2 / n[1] - 2 * n[0] + n[1]
    if kind == "tst-effect":
        return (words[1] - words[2]) / n[0]
    assert kind == "tst-size", kind
    return next(k for k in range(1, 100_000) if n[0] * n[0] * k >= 9 * n[1] * n[1])


def span_answer(kind: str, prompt: str):
    """The answer to a question about mixing vectors: by trying all small numbers, by measuring, or by following the picture."""
    from .texmath import is_near, value
    parts = re.findall(r"\$`(.+?)`\$", prompt)
    rows = [tuple(map(int, m.split(", "))) for m in re.findall(r"\((-?\d+(?:, -?\d+)+)\)", prompt)]
    n = [int(v) for v in re.findall(r"(?<![\w^])-?\d+", re.sub(r"\([^()]*\)|\$`.*?`\$", "", prompt))]
    small = range(-9, 10)
    if kind == "lin-mix":
        return value(parts[0])
    if kind == "lin-solve":
        return next(x for x in itertools.product(small, repeat=2) if is_near(value(parts[0].split("=")[0], {"x>": x}), rows[1]))
    if kind == "lin-way":
        a, b = rows
        assert len(a) == 3
        return tuple(next(d for d in range(-20, 21) if p + d == q) for p, q in zip(a, b))
    if kind == "lin-parallel":
        (a, b), u = map(int, re.search(r"\((-?\d+), (-?\d+), k\)", prompt).groups()), rows[0]
        assert a * u[1] == b * u[0]
        return next(k for k in range(-99, 100) if k * u[0] == a * u[2])  # no cross product left
    if kind == "lin-mean":
        return tuple(statistics.mean(c) for c in zip(*rows))
    if kind in ("lin-weights", "lin-relation"):
        u, v, goal = rows
        found = [(a, b) for a in small for b in small if all(a * p + b * q == g for p, q, g in zip(u, v, goal))]
        assert len(found) == 1, prompt
        return found[0]
    if kind == "lin-stairs":
        one, two, three, goal = rows
        return next(w for w in itertools.product(range(-5, 6), repeat=3) if all(sum(c * v[i] for c, v in zip(w, (one, two, three))) == goal[i] for i in range(3)))
    if kind == "lin-packs":
        return sum([rows[0][1]] * n[0] + [rows[1][1]] * n[1])
    if kind == "lin-react":
        atoms = lambda m: Counter({a: int(k or 1) for a, k in re.findall(r"([A-Z][a-z]?)(\d*)", m)})  # noqa: E731
        plain = [re.sub(r"\\text|[{}_]", "", p) for p in parts]
        wanted, given, line = plain
        sides = [[m.strip() for m in side.split("+")] for side in line.split(r"\to")]
        names = [*sides[0], *sides[1]]
        counts = next(c for total in range(3, 40) for c in itertools.product(range(1, 9), repeat=len(names)) if sum(c) == total and all(
            sum(k * atoms(m)[a] * (1 if i < len(sides[0]) else -1) for i, (k, m) in enumerate(zip(c, names))) == 0 for a in {a for m in names for a in atoms(m)}))
        return Fraction(n[0] * counts[names.index(wanted)], counts[names.index(given)])
    if kind == "lin-dimension":
        (a, b, c), pairs = rows, itertools.combinations(rows, 2)
        across = lambda u, v: (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])  # noqa: E731
        return 3 if sum(p * q for p, q in zip(across(a, b), c)) else 2 if any(any(across(*p)) for p in pairs) else 1
    if kind == "lin-inside":
        a, b = map(int, re.search(r"\((-?\d+), (-?\d+), k\)", prompt).groups())
        u, v = rows
        return next(k for k in range(-99, 100) if [a * p + b * q for p, q in zip(u, v)] == [a, b, k])
    if kind == "lin-free":
        return len(range(n[1], n[0]))
    if kind == "lin-most":
        return sorted(n)[0]
    if kind == "lin-norm":
        return math.dist(rows[0], (0,) * 4)
    if kind == "lin-distance":
        return math.dist(*rows)
    if kind == "lin-dot":
        return value(parts[0])
    if kind == "lin-perpendicular":
        *u, v = (tuple(m.split(", ")) for m in re.findall(r"\(([^()]*)\)", prompt))
        return next(k for k in range(-99, 100) if sum((k if p == "k" else int(p)) * int(q) for p, q in zip(u[0], v)) == 0)
    if kind == "lin-cosine":
        u, v = rows
        a, b, c = math.hypot(*u), math.hypot(*v), math.dist(u, v)  # the law of cosines
        return (a * a + b * b - c * c) / (2 * a * b)
    if kind == "lin-limits":
        p, q = n
        angles = [math.radians(d) for d in range(181)]
        sizes = [p * q * math.cos(w) for w in angles] if "dot product" in prompt else [math.sqrt(max(0.0, p * p + q * q + 2 * p * q * math.cos(w))) for w in angles]
        return min(sizes) if re.search("smallest|least", prompt) else max(sizes)
    if kind == "lin-sphere":
        size, line = int(parts[0].split("=")[1]), parts[1]
        u = [int(re.search(rf"(\d*){x}", line)[1] or 1) for x in "xyz"]
        at = [p * math.sqrt(size) / math.hypot(*u) for p in u]  # the point where the plane touches
        assert math.isclose(math.hypot(*at) ** 2, size)
        return sum(p * q for p, q in zip(u, at))
    if kind == "lin-part":
        t = value(parts[2])
        return tuple((1 - t) * p + t * q for p, q in zip(*rows))
    if kind == "lin-center":  # two thirds of the way from a corner to the middle of the other side
        a, b, c = rows
        return tuple(p + 2 / 3 * ((q + r) / 2 - p) for p, q, r in zip(a, b, c))
    if kind == "lin-curve":  # three times halfway, as de Casteljau did it
        half = lambda p, q: tuple((x + y) / 2 for x, y in zip(p, q))  # noqa: E731
        a, b, c = rows
        return half(half(a, b), half(b, c))
    if kind == "lin-flow":
        return next(x for x in range(2000) if n[0] + n[1] == n[2] + x)
    if kind == "lin-family":
        t = int(parts[1].split("=")[1])
        return value(parts[0], {"t": t})
    raise AssertionError(f"no way to check {kind}")


def check_span(kind: str, q: dict, asked: dict, solve=span_answer) -> None:
    from .texmath import Grid, is_near, value
    right = solve(kind, q["prompt"])
    sizes = {c["id"]: value(c["text"].strip("$`")) for c in q["choices"]}
    assert [k for k, v in sizes.items() if is_near(v, right)] == [q["answer"]], (q, right)
    assert not any(is_near(v, w) for v, w in itertools.combinations(sizes.values(), 2)), q
    typed = asked["accept"][0]
    said = Grid(map(tuple, json.loads(typed))) if typed.startswith("[") else value(re.sub(r"(-?\d+)/(\d+)", r"\\frac{\1}{\2}", typed))
    assert is_near(said, right), (asked, right)


def machine_answer(kind: str, prompt: str):
    """The answer to a question about matrices as machines: by asking where vectors land, by trying numbers, or with an example."""
    from .texmath import Grid, value
    grids = [value(m) for m in re.findall(r"\\begin\{bmatrix\}[^k]*?\\end\{bmatrix\}", prompt)]
    rows = [tuple(map(int, m.split(", "))) for m in re.findall(r"\((-?\d+(?:, -?\d+)+)\)", prompt)]
    parts = re.findall(r"\$`(.+?)`\$", prompt)
    n = [int(v) for v in re.findall(r"(?<![\w.^])\d+(?!\w|\.\d)", re.sub(r"\$`.*?`\$", "", prompt))]
    units = lambda size: [tuple(int(i == j) for i in range(size)) for j in range(size)]  # noqa: E731
    use = lambda m, v: tuple(x for x, in m.times(v))  # noqa: E731
    tried = lambda good, most=99: next(k for k in range(-most, most + 1) if good(k))  # noqa: E731
    if kind == "mac-feed":
        return use(grids[0], rows[0])
    if kind == "mac-size":
        return len(units(n[1])[0]) if "goes in" in prompt else len([(0,) * n[1]] * n[0])
    if kind == "mac-rule":
        return value(parts[-1], {"T": lambda v: v, "u>": rows[0], "v>": rows[1]})
    if kind in ("mac-land", "mac-other"):
        one, there, two, then = rows
        return Grid(next((a, b) for a in range(-30, 31) for b in range(-30, 31) if a * one[0] + b * one[1] == there[i] and a * two[0] + b * two[1] == then[i]) for i in (0, 1))
    if kind == "mac-shadow":
        u, a = rows
        return min((tuple(k * p for p in a) for k in range(-9, 10)), key=lambda p: math.dist(p, u))
    if kind == "mac-mirror":
        u, a = rows
        return next(p for p in itertools.product(range(-20, 21), repeat=2) if p != u and all(math.isclose(math.dist(p, q), math.dist(u, q)) for q in ((0, 0), a)))
    if kind == "mac-shear":
        return value(parts[0])[0][1]
    if kind == "mac-chain":
        return Grid(zip(*(use(grids[1], use(grids[0], e)) for e in units(2))))
    if kind == "mac-chain-size":
        assert n[1] == n[2]
        return n[3], n[0]
    if kind == "mac-across":
        p = [v for v, in grids[1]]
        return tuple(sum(a * b for a, b in zip(use(grids[0], e), p)) for e in units(3))
    if kind == "mac-symmetric":
        return tried(lambda k: (m := value(parts[1], {"k": k}))[0][1] == m[1][0])
    if kind == "mac-move":
        often, start, end = re.search(r"(?:(\d) times )?row (\d) (?:to|from) row (\d)", prompt).groups()
        m = [list(e) for e in units(2)]
        m[int(end) - 1][int(start) - 1] = int(often or 1) * (1 if "adds" in prompt else -1)
        return Grid(map(tuple, m))
    if kind == "mac-split":
        return grids[0].det() / grids[0][0][0]
    if kind == "mac-triangles":
        return next(x for x in itertools.product(range(-5, 6), repeat=2) if use(grids[0], use(grids[1], x)) == tuple(v for v, in grids[2]))
    if kind == "mac-flat":
        return tried(lambda k: value(parts[1], {"k": k}).det() == 0)
    if kind == "mac-back":
        (a, b), (c, d) = grids[0].inverse()
        p, q = (v for v, in grids[1])
        return (p * d - b * q) / (a * d - b * c), (a * q - p * c) / (a * d - b * c)
    if kind == "mac-product":
        p, q = (int(v.split("=")[1]) for v in parts[:2])
        return value(parts[2], {"A": Grid([(p, 0), (1, 1)]), "B": Grid([(1, 2), (0, q)])})
    if kind == "mac-stretch":
        m = units(n[0])
        return value(parts[2], {"A": Grid([tuple(int(parts[1].split("=")[1]) * v for v in m[0]), *m[1:]])})
    if kind == "mac-rows":
        times, often = int(re.search(r"one row by (\d)", prompt)[1]), int(re.search(r"add (\d)", prompt)[1])
        one, two = (int(parts[0].split("=")[1]) * times, 0), (0, 1)
        two = tuple(q + often * p for p, q in zip(one, two))
        for _ in range(1 if "once" in prompt else n[-1]):
            one, two = two, one
        return Grid([one, two]).det()
    if kind == "mac-four":
        return value(parts[0])
    if kind == "mac-slide":
        return use(grids[0], (*rows[0], 1))[:2]
    if kind == "mac-around":
        start, hub = (complex(*v) for v in rows)
        end = hub + (start - hub) * 1j ** (int(re.search(r"(\d+)°", prompt)[1]) // 90)
        return end.real, end.imag
    if kind == "mac-screen":  # walk along the ray from the point to the eye
        (x, y, z), d = rows[0], n[0]
        return next((x * t / 60, y * t / 60) for t in range(61) if z * t == d * 60)
    if kind == "mac-last":
        *p, w = rows[0]
        return tuple(Fraction(v, w) for v in p)
    if kind == "mac-network":
        start, end = (int(v) - 1 for v in re.search(r"from (\d) to (\d) with", prompt).groups())
        return sum(1 for r, k in zip(grids[0], range(4)) if grids[0][start][k] and r[end])
    if kind == "mac-factory":
        return tuple(p - q for p, q in zip(rows[0], use(grids[0], rows[0])))
    if kind == "mac-make":
        share = float(re.search(r"0\.\d", prompt)[0])
        return tried(lambda k: math.isclose(k - k * share, n[-1]), 999)
    if kind == "mac-bend":
        add, x = rows
        return tuple(v if v > 0 else 0 for v in (p + q for p, q in zip(use(grids[0], x), add)))
    raise AssertionError(f"no way to check {kind}")


def check_machine(kind: str, q: dict, asked: dict) -> None:
    check_span(kind, q, asked, machine_answer)


def basis_answer(kind: str, prompt: str):
    """The answer to a question about spaces and bases: by trying numbers, by counting, or with an example."""
    from .texmath import Grid, value
    grids = [value(m) for m in re.findall(r"\\begin\{bmatrix\}[^k]*?\\end\{bmatrix\}", prompt)]
    rows = [tuple(map(int, m.split(", "))) for m in re.findall(r"\((-?\d+(?:, -?\d+)+)\)", prompt)]
    parts = re.findall(r"\$`(.+?)`\$", prompt)
    n = [int(v) for v in re.findall(r"(?<![\w.^])-?\d+(?!\w|\.\d)", re.sub(r"\$`.*?`\$", "", prompt))]
    dot = lambda u, v: sum(a * b for a, b in zip(u, v))  # noqa: E731
    mix = lambda c, vs: tuple(dot(c, column) for column in zip(*vs))  # noqa: E731
    tried = lambda good, most=200: next(k for k in range(-most, most + 1) if good(k))  # noqa: E731

    def spread(vs) -> int:
        """How many of the vectors are independent: the size of the largest part that isn't flat."""
        size = lambda some: Grid([tuple(dot(u, v) for v in some) for u in some]).det()  # noqa: E731
        return max((k for k in range(1, len(vs) + 1) for some in itertools.combinations(vs, k) if abs(size(some)) > 1e-6), default=0)

    def weights(goal, vs, most=60) -> tuple:
        return next(c for c in itertools.product(range(-most, most + 1), repeat=len(vs)) if mix(c, vs) == goal)

    def seen(goal, one, two) -> tuple:
        """Coordinates in a basis of the plane, from areas."""
        area = lambda u, v: u[0] * v[1] - u[1] * v[0]  # noqa: E731
        return Fraction(int(area(goal, two)), int(area(one, two))), Fraction(int(area(one, goal)), int(area(one, two)))

    if kind == "bas-lost":
        return next((a, b, 1) for a, b in itertools.product(range(-9, 10), repeat=2) if all(dot(r, (a, b, 1)) == 0 for r in grids[0]))
    if kind == "bas-gone":
        a, b, c = grids[0][0]
        return tried(lambda k: dot((a, b, c), value(parts[2], {"k": k})) == 0)
    if kind == "bas-solutions":
        p, v = rows
        return next(s for c in range(-9, 10) if (s := tuple(a + c * b for a, b in zip(p, v)))[0] == n[0])
    if kind == "bas-reach":
        return tried(lambda k: abs(Grid([(*r, g) for r, g in zip(grids[0], value(parts[1], {"k": k}))]).det()) < 1e-6)
    if kind == "bas-rank-one":
        return tried(lambda k: spread(value(parts[1], {"k": k})) == 1)
    if kind == "bas-free":
        return len(grids[0][0]) - spread(grids[0])
    if kind == "bas-rooms":  # an example with this rank
        (high, wide, r), name = n[:3], prompt.split(" of the ")[1]
        m = [tuple(int(i == j < r) for j in range(wide)) for i in range(high)]
        m = m if "A^T" not in name and "column" not in name else list(zip(*m))
        return len(m[0]) - spread(m) if name.startswith("nullspace") else spread(m)
    if kind == "bas-flat":
        return tried(lambda k: spread([value(p, {"k": k}) for p in parts[1:]]) == 1)
    if kind == "bas-plane":
        return tried(lambda k: value(parts[2].split("=")[0], dict(zip("xyz", value(parts[1], {"k": k})))) == 0)
    if kind == "bas-keep":
        return spread(rows)
    if kind == "bas-count":
        if "polynomials" in prompt:  # the values at enough places say everything about a polynomial
            powers = [tuple(x ** k for x in range(-7, 8)) for k in range(n[0] + 1)]
            return len(powers) - ("that are 0" in prompt)
        size = (n[0], n[-1])
        free = {(min(i, j), max(i, j)) if "symmetric" in prompt else (i, j) for i in range(size[0]) for j in range(size[1]) if "diagonal" not in prompt or i == j}
        return len(free)
    if kind == "bas-balance":
        return tried(lambda k: k + n[2] == n[1])
    if kind == "bas-least":
        return min(n[2] - r for r in range(min(n[0], n[2]) + 1))
    if kind == "bas-coords":
        return seen(*rows)
    if kind == "bas-usual":
        return next(v for v in itertools.product(range(-50, 51), repeat=2) if seen(v, *rows[:2]) == rows[2])
    if kind == "bas-stairs":
        return weights(rows[0], rows[1:], 6)
    if kind == "bas-dictionary":
        return Grid(zip(*(seen(e, *rows) for e in ((1, 0), (0, 1)))))
    if kind == "bas-translate":
        return seen(mix(rows[4], rows[:2]), *rows[2:4])
    if kind == "bas-same":
        return Grid(zip(*(seen(mix(v, list(zip(*grids[0]))), *rows) for v in rows)))
    if kind == "bas-trace":
        return tried(lambda k: value(parts[1], {"k": k}).det() == round(grids[0].det()))
    if kind == "bas-powers":
        at = seen(rows[2], *rows[:2])
        for _ in range(n[-1]):
            at = at[0] * n[0], at[1] * n[1]
        return mix(at, rows[:2])
    if kind == "bas-numbers":  # the values far out show the numbers in front, one after the other
        p, out = lambda x: round(value(parts[0], {"x": x})), []
        rest = p(1000)
        for _ in range(4):
            digit = (rest + 500) % 1000 - 500
            out.append(digit)
            rest = (rest - digit) // 1000
        return tuple(out)
    if kind == "bas-near":
        p = lambda x: value(parts[0], {"x": x})  # noqa: E731
        return p(1), (p(2) - p(0)) / 2, (p(2) - 2 * p(1) + p(0)) / 2
    if kind == "bas-slope":
        p, h = lambda x: sum(c * x ** k for k, c in enumerate(rows[0])), Fraction(1, 2)
        slope = lambda x: (8 * (p(x + h) - p(x - h)) - (p(x + 2 * h) - p(x - 2 * h))) / (12 * h)  # exact up to the degree 4  # noqa: E731
        low, middle, high = slope(-1), slope(0), slope(1)
        return middle, (high - low) / 2, (high + low) / 2 - middle, 0
    if kind == "bas-parabola":
        return next(a for a in range(-9, 10) for b in range(-20, 21) if all(a * x * x + b * x + rows[0][1] == y for x, y in rows))
    if kind == "bas-secret":
        (a, b), (c, d) = rows
        return b - Fraction(d - b, c - a) * a
    if kind == "bas-magic":  # fill in the rest of the square from the lines
        if "top row of" in prompt:
            return Fraction(sum(rows[0]), 3)
        if "bottom right" in prompt:
            middle, corner = n[-2:]
            return 3 * middle - middle - corner
        return 3 * n[-1] - n[-3] - n[-2]
    if kind == "bas-heal":
        word = [int(d) for d in re.search(r"\*\*(\d+)\*\*", prompt)[1]]
        fine = lambda w: all(sum(w[k - 1] for k in places) % 2 == 0 for places in ((4, 5, 6, 7), (2, 3, 6, 7), (1, 3, 5, 7)))  # noqa: E731
        return next(k for k in range(1, 8) if fine([d ^ (j == k - 1) for j, d in enumerate(word)]))
    if kind == "bas-thin":
        high, wide, r = n[:3]
        return sum(high for _ in range(r)) + sum(wide for _ in range(r))
    raise AssertionError(f"nothing checks {kind} yet")


def check_basis(kind: str, q: dict, asked: dict) -> None:
    check_span(kind, q, asked, basis_answer)


def perpendicular_answer(kind: str, prompt: str):
    """The answer to a question about right angles: the point is found by trying, with nothing but the dot product, and the best answer by comparing."""
    from .texmath import Grid, value
    grids = [value(m) for m in re.findall(r"\\begin\{bmatrix\}[^k]*?\\end\{bmatrix\}", prompt)]
    rows = [tuple(map(int, m.split(", "))) for m in re.findall(r"\((-?\d+(?:, -?\d+)+)\)", prompt)]
    parts = re.findall(r"\$`(.+?)`\$", prompt)
    n = [int(v) for v in re.findall(r"(?<![\w.^])-?\d+(?!\w|\.\d)", re.sub(r"\$`.*?`\$", "", prompt))]
    dot = lambda u, v: sum(a * b for a, b in zip(u, v, strict=True))  # noqa: E731
    mix = lambda c, vs: tuple(dot(c, column) for column in zip(*vs))  # noqa: E731
    less = lambda u, v, t=1: tuple(a - t * b for a, b in zip(u, v, strict=True))  # noqa: E731
    tried = lambda good, most=200: next(k for k in range(-most, most + 1) if good(k))  # noqa: E731
    units = lambda size: [tuple(int(i == j) for i in range(size)) for j in range(size)]  # noqa: E731
    long = lambda v: dot(v, v)  # the square of the length  # noqa: E731

    def weights(goal, vs, most=9) -> tuple:
        return next(c for c in itertools.product(range(-most, most + 1), repeat=len(vs)) if mix(c, vs) == goal)

    def nearest(w, *vs) -> tuple:
        """The point of the span from where the way to ``w`` is perpendicular to every direction."""
        return next(p for c in itertools.product(range(-9, 10), repeat=len(vs)) if not any(dot(less(w, p := mix(c, vs)), v) for v in vs))

    def best(gaps, *ranges) -> tuple:
        return min(itertools.product(*ranges), key=lambda c: long(gaps(*c)))

    def under(f, low: float, high: float) -> float:
        steps = 2000
        h = (high - low) / steps
        return h / 3 * sum((1 if k in (0, steps) else 4 if k % 2 else 2) * f(low + k * h) for k in range(steps + 1))

    if kind == "prp-angle":
        return tried(lambda k: dot(value(parts[1], {"k": k}), value(parts[2])) == 0)
    if kind == "prp-coords":
        return weights(rows[0], rows[1:])
    if kind == "prp-one":
        return weights(rows[3], rows[:3], 4)[("first", "second", "third").index(re.search(r"\*\*(\w+)\*\*", prompt)[1])]
    if kind == "prp-long":
        return math.hypot(*value(parts[-1], dict(zip(("u>", "v>", "w>"), units(3)))))
    if kind == "prp-nearest":
        return nearest(rows[1], rows[0])
    if kind == "prp-nearest-space":
        return nearest(rows[0], rows[1])
    if kind == "prp-distance":
        w, a = rows
        return abs(w[0] * a[1] - w[1] * a[0]) / math.hypot(*a)
    if kind == "prp-beside":
        start, a, w = rows
        return mix((1, 1), (start, nearest(less(w, start), a)))
    if kind == "prp-plane":
        return nearest(rows[2], *rows[:2])
    if kind == "prp-from-plane":
        height = lambda v: round(value(parts[0].split("=")[0], dict(zip("xyz", v))))  # noqa: E731
        out = tuple(height(e) for e in units(3))
        return next(p for s in range(-9, 10) if height(p := less(rows[0], out, s)) == 0)
    if kind == "prp-left":
        u, w = rows
        return next(p for t in range(-9, 10) if dot(p := less(w, u, t), u) == 0)
    if kind == "prp-third":
        (a, b, c), (d, e, f), w = rows
        out = b * f - c * e, c * d - a * f, a * e - b * d
        return tuple(Fraction(dot(w, out), long(out)) * x for x in out)
    if kind == "prp-missing":
        def keeps(k: int) -> bool:
            p, q = zip(*value(parts[1], {"k": k}))
            return max(abs(dot(p, q)), abs(long(p) - 1), abs(long(q) - 1)) < 1e-9
        return tried(keeps, 20)
    if kind == "prp-undo":
        m, h = value(parts[0]).inverse(), int(re.search(r"\d\}\{(\d+)", parts[1])[1])
        return Grid(tuple(h * x for x in r) for r in m)
    if kind == "prp-keeps":  # with a machine that swaps the places and a few signs
        q = [(-v[-1], *v[:-1]) for v in rows]
        return math.hypot(*q[0]) if len(q) == 1 else dot(*q)
    if kind == "prp-triangle":  # Q is gone in A^T A = R^T R
        u, v = zip(*grids[0])
        a = math.sqrt(long(u))
        return Grid(((a, dot(u, v) / a), (0, math.sqrt(long(v) - (dot(u, v) / a) ** 2))))
    if kind == "prp-solve":
        return next(c for c in itertools.product(range(-6, 7), repeat=2) if tuple(x for x, in grids[0].times(c)) == rows[0])
    if kind == "prp-volume":
        return grids[0].det()
    if kind == "prp-mean":
        return best(lambda x: tuple(v - x for v in n[:4]), range(200))[0]
    if kind == "prp-scale":
        a, b, c = n
        return best(lambda x, y: (a - x, b - y, c - x - y), range(a - 9, a + 10), range(b - 9, b + 10))
    if kind == "prp-products":
        return Grid(zip(*grids[0])).times(grids[0])
    if kind == "prp-goal":
        return tuple(sum(row[j] * b for row, b in zip(grids[0], rows[0])) for j in (0, 1))
    if kind == "prp-line":
        return best(lambda c, m: tuple(y - c - m * x for x, y in rows), range(-12, 13), range(-12, 13))
    if kind == "prp-gaps":
        return long([y - value(parts[0].split("=")[1], {"x": x}) for x, y in rows])
    if kind == "prp-origin":
        return best(lambda m: tuple(y - m * x for x, y in rows), range(-20, 21))[0]
    if kind == "prp-shortest":
        left, right = parts[1].split("=")
        a, b, c = (round(value(left, dict(zip("xyz", e)))) for e in units(3))
        ways = (((int(right) - b * y - c * z) / a, y, z) for y in range(-12, 13) for z in range(-12, 13))
        return min(ways, key=long)
    if kind == "prp-waste":
        return next(p for t in range(-9, 10) if dot(p := less(rows[0], rows[1], t), rows[1]) == 0)
    if kind == "prp-towers":
        towers = value(parts[0]), value(parts[1]), value(parts[2])
        return next(p for p in itertools.product(range(25), repeat=2) if [long(less(p, t)) for t in towers] == n)
    if kind == "prp-projector":
        a, size = rows[0], long(rows[0])
        return Grid(tuple(Fraction(dot(e, a), size) * x * size for x in a) for e in units(2))
    if kind == "prp-complement":
        high, r = n
        return ([1] * r + [0] * (high - r)).count(0)
    if kind == "prp-flip":  # as long as before, and the way there goes along the arrow
        v, w = rows
        return next(p for t in range(-9, 10) if t and long(p := less(w, v, t)) == long(w))
    if kind == "prp-aim":
        return rows[0][0] - math.hypot(*rows[0]), *rows[0][1:]
    if kind == "prp-functions":
        return tried(lambda k: abs(under(lambda x: value(parts[2], {"x": x, "k": k}), -1, 1)) < 1e-9, 20)
    if kind == "prp-waves":  # 60 places around the circle are enough for these waves
        f, g = parts[2:4]
        places = [2 * math.pi * k / 60 for k in range(60)]
        return round(sum(value(f, {"x": x}) * value(g, {"x": x}) for x in places) / 30, 9)
    if kind == "prp-blocks":
        return next(c for c in itertools.product(range(4, 10), *[range(-2, 3)] * 3) if mix(c, rows[1:]) == rows[0])
    if kind == "prp-dots":
        return mix(rows[0], rows[1:])
    if kind == "prp-error":
        return long(less(mix(rows[0], rows[1:]), mix(rows[0][:2], rows[1:3])))
    raise AssertionError(f"nothing checks {kind} yet")


def check_perpendicular(kind: str, q: dict, asked: dict) -> None:
    check_span(kind, q, asked, perpendicular_answer)


def eigen_answer(kind: str, prompt: str):
    """The answer to a question about eigenvalues: by using the matrix and looking what happens, by many small steps, or by trying numbers."""
    from .texmath import Grid, value
    grids = [value(m) for m in re.findall(r"\\begin\{bmatrix\}[^k]*?\\end\{bmatrix\}", prompt)]
    rows = [tuple(map(int, m.split(", "))) for m in re.findall(r"\((-?\d+(?:, -?\d+)+)\)", prompt)]
    parts = re.findall(r"\$`(.+?)`\$", prompt)
    n = [int(v) for v in re.findall(r"(?<![\w.^])-?\d+(?!\w|\.\d)", re.sub(r"\$`.*?`\$", "", prompt))]
    dot = lambda u, v: sum(a * b for a, b in zip(u, v, strict=True))  # noqa: E731
    mix = lambda c, vs: tuple(dot(c, column) for column in zip(*vs))  # noqa: E731
    use = lambda m, v: tuple(dot(r, v) for r in m)  # noqa: E731
    without = lambda m, k: Grid(tuple(x - k * (i == j) for j, x in enumerate(r)) for i, r in enumerate(m))  # noqa: E731
    own = lambda m: [k for k in range(-60, 61) if without(m, k).det() == 0]  # noqa: E731
    first = lambda good, *ranges: next(c for c in itertools.product(*ranges) if good(*c))  # noqa: E731
    circle = [(math.cos(k * math.pi / 720), math.sin(k * math.pi / 720)) for k in range(1440)]

    def doing(u, p, v, q) -> Grid:
        """The matrix with whole numbers that stretches ``u`` by ``p`` and ``v`` by ``q``: each row is found by trying."""
        line = lambda i: first(lambda a, b: a * u[0] + b * u[1] == p * u[i] and a * v[0] + b * v[1] == q * v[i], range(-200, 201), range(-200, 201))  # noqa: E731
        return Grid((line(0), line(1)))

    def halfway(good, low: float, high: float) -> float:
        for _ in range(60):
            middle = (low + high) / 2
            low, high = (middle, high) if good(middle) else (low, middle)
        return round(low, 9)

    if kind == "eig-own":
        return first(lambda k: use(grids[0], rows[0]) == tuple(k * x for x in rows[0]), range(-9, 10))[0]
    if kind in ("eig-mix", "eig-steps"):
        u, v = rows[:2]
        w = rows[2]
        c = first(lambda a, b: mix((a, b), (u, v)) == w, range(-9, 10), range(-9, 10))
        many = int(re.search(r"A\^(\d)", prompt)[1]) if kind == "eig-steps" else 1
        for _ in range(many):
            c = tuple(a * k for a, k in zip(c, n[:2]))
        return mix(c, (u, v))
    if kind == "eig-poly":  # the values at 0 and 1 are enough
        c, at_one = without(grids[0], 0).det(), without(grids[0], 1).det()
        return at_one - 1 - c, c
    if kind in ("eig-larger", "eig-triangle", "eig-spring"):
        return max(own(grids[0]))
    if kind == "eig-other":
        return next(k for k in own(grids[0]) if k != n[-1])
    if kind == "eig-sum":
        return first(lambda k: k * (n[2] - k) == n[3] and 2 * k >= n[2], range(-60, 61))[0]
    if kind == "eig-second":
        x = int(re.search(r"\((-?\d+), y\)", prompt)[1])
        return first(lambda y: use(grids[0], (x, y)) == (n[0] * x, n[0] * y), range(-30, 31))[0]
    if kind == "eig-rebuild":
        return doing(rows[0], n[0], rows[1], n[1])
    if kind == "eig-det":
        a, b, c = n[-3:]
        return Grid(((a, 5, 7), (0, b, 2), (0, 0, c))).det()
    if kind == "eig-again":
        k, many = int(re.search(r"= (-?\d+)\\vec", prompt)[1]), int(re.search(r"A\^(\d)", prompt)[1])
        return Grid(((k, 3), (0, 1))).power(many)[0][0]
    if kind == "eig-sequence":  # far out, each number is nearly this factor times the one before, or it cancels exactly
        rule = parts[0].split("=")[1]
        good = [k for k in range(-9, 10) if k and k * k == value(rule.replace("a_{n-1}", "p").replace("a_n", "q"), {"q": k, "p": 1})]
        return max(good)
    if kind == "eig-weights":
        form = next(p for p in parts if "c " in p).split("=", 1)[1]
        starts = [int(p.split("=")[1]) for p in parts if re.match(r"a_[01] = ", p)]
        return first(lambda c, d: all(value(form, {"c": c, "d": d, "n": k}) == s for k, s in enumerate(starts)), range(-9, 10), range(-9, 10))
    if kind == "eig-settle":
        whole, a, b = n[:3]
        at = float(whole)
        for _ in range(2000):
            at += (whole - at) * b / 100 - at * a / 100
        return round(at, 6)
    if kind == "eig-left":  # two towns with different starts: how much closer are they one day later?
        a, b = (Fraction(v, 100) for v in n[:2])
        x, y = (at - a * at + b * (1 - at) for at in (Fraction(1), Fraction(0)))
        return (x - y) * 100
    if kind == "eig-day":
        a, b, x, y = n[:4]
        return x - Fraction(a * x, 100) + Fraction(b * y, 100), y + Fraction(a * x, 100) - Fraction(b * y, 100)
    if kind == "eig-votes":
        a, m, b, k = n[:4]
        return Fraction(a, m) + Fraction(b, k)
    if kind == "eig-stretch":
        return math.hypot(*use(grids[0], (1, 0)))
    if kind == "eig-complex":
        total, product = n[2:4]
        return first(lambda a, b: (a + b * 1j) + (a - b * 1j) == total and (a + b * 1j) * (a - b * 1j) == product, range(-20, 21), range(1, 20))
    if kind == "eig-swing":
        pull = use(grids[0], (1, 1))
        assert pull[0] == pull[1]
        return math.sqrt(pull[0])
    if kind == "eig-shrink":  # what's left of the rest after many steps, one step compared with the next
        values = [Fraction(v) for v in n[:3]]
        rest = lambda k: sum(abs(v / max(values, key=abs)) ** k for v in values) - 1  # noqa: E731
        return float(rest(61) / rest(60))
    if kind == "eig-target":
        change = value(parts[-2].replace("A", "0").replace("I", "e"), {"e": 1}) if re.search(r"\dI", parts[-2]) else (1 if "+" in parts[-2] else -1)
        weights = {k: 1.0 for k in n[:3]}
        for _ in range(3000):
            weights = {k: w * abs(k + change) for k, w in weights.items()}
            top = max(weights.values())
            weights = {k: w / top for k, w in weights.items()}
        return max(weights, key=weights.get)
    if kind == "eig-partner":
        x = int(re.search(r"\((-?\d+), k\)", prompt)[1])
        return first(lambda k: dot(rows[0], (x, k)) == 0, range(-99, 100))[0]
    if kind == "eig-symmetric":
        return doing((1, 1), n[0], (1, -1), n[1])
    if kind == "eig-form":  # the values at (1, 0), (0, 1) and (1, 1)
        a, c, both = (value(parts[0], {"x": x, "y": y}) for x, y in ((1, 0), (0, 1), (1, 1)))
        return Grid(((a, (both - a - c) / 2), ((both - a - c) / 2, c)))
    if kind == "eig-value":
        return dot(rows[0], use(grids[0], rows[0]))
    if kind == "eig-most":
        heights = [value(parts[0], {"x": x, "y": y}) for x, y in circle]
        return round(max(heights) if "largest" in prompt else min(heights), 9)
    if kind == "eig-floor":
        a, c = (round(value(parts[1], {"x": x, "y": y, "k": 0})) for x, y in ((1, 0), (0, 1)))
        return first(lambda k: Grid(((2 * a, k), (k, 2 * c))).det() == 0, range(1, 200))[0]
    if kind == "eig-axis":
        left, right = parts[0].split("=")
        return halfway(lambda v: value(left, {"u": 0, "v": v}) < int(right), 0, 50)
    if kind in ("eig-sigma", "eig-condition"):  # the longest and the shortest way to the ellipse
        far = [math.hypot(*use(grids[0], p)) for p in circle] + [math.hypot(*c) for c in zip(*grids[0])]
        return round(max(far) if kind == "eig-sigma" else max(far) / min(far), 9)
    if kind in ("eig-squares", "eig-gap", "eig-share"):
        sizes = n[:4] if kind == "eig-gap" else n
        kept = n[-1] if kind == "eig-gap" else 1
        total = Grid(tuple(s * (i == j) for j in range(len(sizes))) for i, s in enumerate(sizes))
        squares = [x * x for r in total for x in r]
        if kind == "eig-share":
            return Fraction(100 * max(squares), sum(squares))
        return sum(sorted(squares, reverse=True)[kept if kind == "eig-gap" else 0:])
    if kind == "eig-pieces":
        high, wide, k = n[:3]
        return sum(high + wide + 1 for _ in range(k))
    if kind == "eig-piece":
        return Grid(tuple(a * b for b in rows[1]) for a in rows[0])
    if kind == "eig-covariance":
        xs, ys = zip(*rows[:3])
        return Grid(((statistics.variance(xs), statistics.covariance(xs, ys)), (statistics.covariance(xs, ys), statistics.variance(ys))))
    if kind == "eig-widest":
        spread = [dot(p, use(grids[0], p)) for p in circle]
        return round(100 * max(spread) / (max(spread) + min(spread)), 9)
    raise AssertionError(f"nothing checks {kind} yet")


def check_eigen(kind: str, q: dict, asked: dict) -> None:
    check_span(kind, q, asked, eigen_answer)


def test_the_logic_tools_agree_with_plain_truth_tables():
    """Random statements, worked out again by ``texlogic``, which knows nothing about the tools."""
    from .texlogic import column, holds, rows, typed
    pick = random.Random(66)
    column_of = {"true": [True] * 16, "false": [False] * 16, "no solution": [False] * 16}

    def some(depth: int) -> str:
        if not depth:
            return pick.choice(["p", "q", "r", "s", "not p", "not q"])
        sign = pick.choice(["and", "or", "->", "<->", "not"])
        return f"not ({some(depth - 1)})" if sign == "not" else f"({some(depth - 1)}) {sign} ({some(depth - 1)})"

    def full(text: str) -> list[bool]:
        return column_of.get(text) or column(typed(text), "pqrs")
    for _ in range(60):
        a, b, c = some(2), some(2), some(1)
        first, second = full(a), full(b)
        assert full(run(f"negate({a})").text) == [not v for v in first], a
        for tool in ("minimize", "dnf", "cnf", "truth"):
            assert full(run(f"{tool}({a})").text) == first, (tool, a)
        assert len(run(f"minimize({a})").text) <= len(run(f"dnf({a})").text)
        assert full(run(f"satisfy({a}, {b})").text) == [x and y for x, y in zip(first, second)], (a, b)
        assert run(f"equiv({a}, {b})").text == str(first == second).lower(), (a, b)
        left = [row for row in rows("pqrs") if holds(typed(a), row) and holds(typed(b), row)]
        assert run(f"follows([{a}, {b}], {c})").text == str(all(holds(typed(c), row) for row in left)).lower(), (a, b, c)


@pytest.mark.parametrize("line,note", [("truth(p and not p)", "It is never true (a contradiction)."), ("truth(p or not p)", "It is always true (a tautology)."), ("truth(p -> q)", "It is true in 3 of 4 rows."),
                                       ("equiv(p -> q, q -> p)", "They differ if p is true and q is false."), ("follows([p, not p], q)", "The premises are never true together, so anything follows from them."),
                                       ("forall(n^2 > n, n, 0, 9)", "It's false for n = 0 and 1. One counterexample is enough."), ("forall(n^2 >= n, n, 0, 9)", "It's true for all 10 values. To know it for all numbers, you'd need a proof."),
                                       ("exists(n^2 = 7, n, 0, 9)", "It's false for all 10 values."), ("forall(n > 3, n, 5, 1)", "There is nothing to try, so no number breaks it."),
                                       ("induction(k^2, k, 1, n^2)", "It fails for n = 2: the sum is 5, and the formula gives 4."), ("satisfy(p and not p)", "No row makes it true.")])
def test_logic_tools_say_what_it_means(line, note):
    assert run(line).to_dict()["note"] == note


def test_a_truth_table_has_a_column_for_each_part():
    table = run("not p and (p or q)").to_dict()["table"]
    assert table["head"] == ["p", "q", "not p", "p or q", "not p and (p or q)"] and table["rows"][2] == ["F", "T", "T", "T", "T"]


@pytest.mark.parametrize("term,start,formula,works", [("2k - 1", 1, "n^2", True), ("k", 1, "n(n + 1)/2", True), ("k^3", 1, "(n(n + 1)/2)^2", True), ("k*k!", 1, "(n + 1)! - 1", True), ("2^k", 0, "2^(n + 1) - 1", True), ("k", 1, "n^2", False), ("k^2", 1, "n(n + 1)(2n + 1)/5", False)])
def test_induction_agrees_with_adding(term, start, formula, works):
    from .texmath import value
    tex = lambda t: t.replace("*", r"\cdot ").replace("^(n + 1)", "^{n + 1}").replace(")/2", r") \cdot 0.5").replace(")/5", r") \cdot 0.2")  # noqa: E731
    sums = itertools.accumulate(value(tex(term), {"k": k}) for k in range(start, start + 6))
    assert all(abs(s - value(tex(formula), {"n": n})) < 1e-9 for n, s in zip(range(start, 99), sums)) == works
    assert run(f"induction({term}, k, {start}, {formula})").text == str(works).lower()


@pytest.mark.parametrize("line,word", [("equiv(p, e)", "take other ones"), ("negate(2x + 1)", "needs a statement"), ("minimize(p and q and r and s and a)", "at most 4 letters"), ("forall(n + 1, n, 1, 2)", "true or false for each number"),
                                       ("forall(n > 0, n, 1, 9999)", "At most 5000"), ("forall(n > 0, 3, 1, 2)", "needs a letter"), ("induction(k, k, 1, k^2)", "one letter for the last number")])
def test_logic_tools_say_what_went_wrong(line, word):
    with pytest.raises(MathError, match=word):
        run(line)


def check_counting(kind: str, q: dict, asked: dict | None) -> None:
    """A counting question, checked by going through all the cases one by one."""
    from itertools import combinations, combinations_with_replacement, permutations, product
    prompt, choices = q["prompt"], {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    n = [int(v) for v in re.findall(r"\d+", prompt)]

    def rows(size: int, places: int):
        return product(range(size), repeat=places)

    def side_by_side(row, first) -> int:
        return sum(a in first and b in first for a, b in zip(row, row[1:], strict=False))

    def splits(members: list) -> list:
        """All the ways to split the members into groups."""
        if not members:
            return [[]]
        found = []
        for split in splits(members[1:]):
            found.append([[members[0]], *split])
            found += [[*split[:i], [members[0], *split[i]], *split[i + 1:]] for i in range(len(split))]
        return found

    def sums(left: int, most: int) -> list:
        return [()] if not left else [(k, *rest) for k in range(min(left, most), 0, -1) for rest in sums(left - k, k)]

    def solve() -> int:
        if kind == "cnt-menu":
            return len(list(product(range(n[0]), range(n[1]), range(n[2]))))
        if kind == "cnt-shelf":
            return len(list(product(range(n[0]), range(n[1])))) if "one novel and one comic" in prompt else len([*range(n[0]), *range(n[1])])
        if kind == "cnt-code":
            return sum(len(set(row)) == n[0] or "twice" not in prompt for row in rows(n[2], n[0]))
        if kind == "cnt-roads":
            return len(list(product(range(n[0]), range(n[1])))) + n[2]
        if kind == "cnt-rest":
            return sum(n[3] in row for row in rows(n[2] + 1, n[0]))
        if kind == "cnt-apart":
            return sum(not side_by_side(row, {0, 1}) for row in permutations(range(n[0])))
        if kind == "cnt-order":
            return sum(1 for _ in permutations(range(n[0])))
        if kind == "cnt-podium":
            return sum(1 for _ in permutations(range(n[0]), 3 if "treasurer" in prompt else 2))
        if kind in ("cnt-glue", "cnt-gaps"):
            cats, want = set(range(n[0])), n[0] - 1 if kind == "cnt-glue" else 0
            return sum(side_by_side(row, cats) == want for row in permutations(range(n[0] + n[1])))
        if kind == "cnt-word":
            letters, words = re.search(r"letters of ([A-Z]+)\?", prompt)[1], {""}
            for _ in letters:
                words = {w + c for w in words for c in letters if w.count(c) < letters.count(c)}
            return len(words)
        if kind == "cnt-round":
            seen = set()
            for row in permutations(range(1, n[0])):
                row = (0, *row)
                seen.add(min(row, (0, *row[:0:-1])) if "ring" in prompt else row)
            return len(seen)
        if kind == "cnt-partners":
            def pair(people: tuple) -> int:
                return 1 if not people else sum(pair(people[1:i] + people[i + 1:]) for i in range(1, len(people)))
            return pair(tuple(range(n[0])))
        if kind == "cnt-team":
            return sum(1 for _ in combinations(range(n[1]), n[0]))
        if kind == "cnt-ones":
            return sum(sum(row) == n[3] for row in rows(2, n[0]))
        if kind == "cnt-city":
            (a, b), through = n[:2], tuple(n[2:]) or (0, 0)
            ways = [row for row in rows(2, a + b) if sum(row) == b]
            return sum(sum(row[:sum(through)]) == through[1] for row in ways)
        if kind == "cnt-committee":
            return sum(1 for _ in product(combinations(range(n[1]), n[0]), combinations(range(n[3]), n[2])))
        if kind == "cnt-one-teacher":
            return sum(min(team) < n[1] for team in combinations(range(n[1] + n[2]), n[0]))
        if kind == "cnt-two-above":
            top, under = map(int, re.search(r"What is .*binom\{(\d+)\}\{(\d+)\}", prompt).groups())
            return sum(1 for _ in combinations(range(top), under))
        if kind == "cnt-front":
            power = int((re.search(r"x\^(\d+)", prompt) or [0, 1])[1])
            c, times = map(int, re.search(r"\(x \+ (\d+)\)\^(\d+)", prompt).groups())
            return sum(math.prod(c for take in row if not take) for row in rows(2, times) if sum(row) == power)
        if kind == "cnt-shakes":
            assert n[0] > n[1] and n[0] * n[1] % 2 == 0
            return len({frozenset((i, (i + j) % n[0])) for i in range(n[0]) for j in range(1, n[1] // 2 + 1)}
                       | ({frozenset((i, (i + n[0] // 2) % n[0])) for i in range(n[0])} if n[1] % 2 else set()))
        if kind == "cnt-scoops":
            return sum(1 for _ in combinations_with_replacement(range(n[0]), n[1]))
        if kind == "cnt-equation":
            letters = len(set(re.findall(r"[xyzw]", re.search(r"`(.+?)`", prompt)[1])))
            return sum(sum(row) == n[1] and min(row) >= n[0] for row in rows(n[1] + 1, letters))
        if kind == "cnt-socks":
            most = max(sum(row) for row in rows(n[1], n[0])) if n[0] < 6 else n[0] * (n[1] - 1)
            return most + 1
        if kind == "cnt-fullest":
            return next(k for k in range(1, n[0] + 1) if k * n[1] >= n[0])
        if kind == "cnt-hats":
            want = 0 if "nobody" in prompt else 1 if "one person" in prompt else 2
            return sum(sum(i == v for i, v in enumerate(row)) == want for row in permutations(range(n[0])))
        if kind == "cnt-nobody-empty":
            return sum(len(set(row)) == n[1] for row in rows(n[1], n[0]))
        if kind == "cnt-groups":
            few, joins = [sum(len(split) == k for split in splits([*range(n[0])])) for k in (n[1], n[3])]
            assert (few, joins) == (n[2], n[4]) and n[5:] == [n[0] + 1, n[3]], prompt
            return sum(len(split) == n[6] for split in splits([*range(n[5])]))
        if kind == "cnt-sums":
            found = sums(n[0], n[0])
            if "doesn't count" not in prompt:
                found = [row for split in found for row in set(permutations(split))]
            return sum("sum of whole" in prompt or len(row) == n[1] for row in found)
        if kind == "cnt-follow":
            back = re.search(r"= (\d*)a_\{n-1\} \+ (\d*)a_\{n-2\}", prompt)
            p, r = (int(v or 1) for v in back.groups())
            row = [int(v) for v in re.findall(r"a_[01] = (\d+)", prompt)]
            last = int(re.search(r"What is \$`a_(\d)", prompt)[1])
            while len(row) <= last:
                row.append(p * row[-1] + r * row[-2])
            return row[last]
        if kind == "cnt-stairs":
            return climb(n[0], n[1:])
        if kind == "cnt-coins":
            return sum(sum(k * c for k, c in zip(row, n[1:], strict=True)) == n[0] for row in product(*(range(n[0] // c + 1) for c in n[1:])))
        if kind == "cnt-bowl":
            power = int(re.search(r"x\^(\d+)`", prompt)[1])
            a, b = (len(part.split("+")) for part in re.findall(r"\((1 [^)]*)\)", prompt))
            return sum(i + j == power for i in range(a) for j in range(b))
        if kind == "cnt-growth":
            p, minus, r = re.search(r"= (\d*)a_\{n-1\} ([+-]) (\d*)a_\{n-2\}", prompt).groups()
            p, r = int(p or 1), int(r or 1) * (-1 if minus == "-" else 1)
            return max(x for x in range(-50, 51) if x * x == p * x + r)
        assert kind == "cnt-match", kind
        pairs = n[0] - (2 if "polygon" in prompt else 1 if "product" in prompt else 0)
        return sum(sum(row) == pairs and all(2 * sum(row[:i]) >= i for i in range(2 * pairs)) for row in rows(2, 2 * pairs))

    def climb(stairs: int, steps: list) -> int:
        return 1 if not stairs else sum(climb(stairs - s, steps) for s in steps if s <= stairs)

    if kind == "cnt-formula":
        p, minus = (int(v) for v in re.search(r"= (\d+)a_\{n-1\} - (\d+)a", prompt).groups())
        row = [int(v) for v in re.findall(r"a_[01] = (\d+)", prompt)]
        while len(row) < 8:
            row.append(p * row[-1] - minus * row[-2])
        fits = [k for k, tex in choices.items() if all(eval(tex.replace(r"\cdot", "*").replace("^", "**"), {"n": i}) == v for i, v in enumerate(row))]
        assert fits == [q["answer"]], (prompt, choices)
        assert asked and all(eval(asked["accept"][0].replace("^", "**"), {"n": i}) == v for i, v in enumerate(row))
        return
    right = solve()
    assert [k for k, tex in choices.items() if int(tex) == right] == [q["answer"]], (prompt, right, choices)
    assert asked and int(asked["accept"][0]) == right, (asked, right)


@lru_cache
def round_trips(n: int) -> int:
    """All the round trips through n towns, one by one."""
    from itertools import permutations
    return len({min(row, row[::-1]) for row in permutations(range(1, n))})


@lru_cache
def most_lines(n: int, girth: int) -> int:
    """The most lines without crossings: every face has at least ``girth`` of them, and V - E + F = 2."""
    return max(e for e in range(n - 1, 3 * n) if girth * (2 - n + e) <= 2 * e)


def check_networks(kind: str, q: dict, asked: dict | None) -> None:
    """A question about a network, checked by trying everything, without the network tools."""
    from itertools import combinations, permutations, product
    prompt, choices = q["prompt"], {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    n = [int(v) for v in re.findall(r"\d+", prompt)]
    found = [(a, b, int(w or 1)) for a, b, w in re.findall(r"\(([a-g]), ([a-g])(?:, (\d+))?\)", prompt)]
    size = {(a, b): w for a, b, w in found} | {(b, a): w for a, b, w in found if kind != "net-flow"}
    last = re.search(r"dots a to ([a-g])", prompt)
    dots = "abcdefg"[:ord(last[1]) - 96] if last else "abcdef"
    if "graph" in q:
        drawn = dict(re.findall(r'point \((.+?)\) "(\w)"', q["graph"]))
        assert len(re.findall("segment|vector", q["graph"])) == (len(found) or len(re.findall(r"\b[1-4] [a-d]\b", prompt)))
        if kind not in ("net-pairs", "net-flow"):
            segments = re.findall(r"segment \((.+?)\) \((.+?)\)", q["graph"])
            assert sorted((drawn[a], drawn[b]) for a, b in segments) == sorted((a, b) for a, b, _ in found), prompt

    def ways(start: str, end: str, seen: str = ""):
        """Every way from one dot to another that doesn't come back to a dot."""
        if start == end:
            yield seen + end
        elif start not in seen:
            for a, b in size:
                if a == start:
                    yield from ways(b, end, seen + start)

    def joined(lines, among=None) -> int:
        """The number of parts, with these lines."""
        part = {d: d for d in among or dots}
        for a, b, *_ in lines:
            part = {d: part[a] if p == part[b] else p for d, p in part.items()}
        return len(set(part.values()))

    def fewest_colors(names, lines) -> int:
        def fits(given: dict, k: int) -> bool:
            if len(given) == len(names):
                return True
            now = names[len(given)]
            taken = {given[b] for b in given if (now, b) in lines or (b, now) in lines}
            return any(c not in taken and fits({**given, now: c}, k) for c in range(min(k, len(set(given.values())) + 1)))
        return next(k for k in range(1, len(names) + 1) if fits({}, k))

    def solve() -> int:
        if kind == "net-lines":
            assert max(n) < len(n)
            return sum(n) // 2
        if kind == "net-degree":
            return sum(a == prompt[-2] for a, _ in size)
        if kind == "net-regular":
            # A ring in which everybody is linked to the nearest ones, and across if the degree is odd.
            lines = {frozenset((i, (i + j) % n[0])) for i in range(n[0]) for j in [*range(1, n[1] // 2 + 1), *([n[0] // 2] if n[1] % 2 else [])]}
            assert all(sum(i in line for line in lines) == n[1] for i in range(n[0])), prompt
            return len(lines)
        if kind == "net-missing":
            return len(list(combinations(range(n[0]), 2))[n[1]:])
        if kind == "net-family":
            letter, first = re.search(r"`([KCPQ])_\{?(\d+)", prompt).groups()
            first = int(first)
            if letter == "Q":
                return sum(bin(a ^ b).count("1") == 1 for a, b in combinations(range(2**first), 2))
            if len(n) == 2:
                return len(list(product(range(n[0]), range(n[1]))))
            return len({"K": [*combinations(range(first), 2)], "C": range(first), "P": range(first)[1:]}[letter])
        if kind == "net-matrix":
            matrix = [[0] * n[0] for _ in range(n[0])]
            for a, b in list(combinations(range(n[0]), 2))[:n[1]]:
                matrix[a][b] = matrix[b][a] = 1
            return sum(row.count(n[2]) for row in matrix)
        if kind == "net-walks":
            a, b = re.search(r"from (\w) to (\w)\?", prompt).groups()
            return sum(all(pair in size for pair in zip((a, *mid), (*mid, b), strict=True)) for mid in product(dots, repeat=n[0] - 1))
        if kind == "net-far":
            return min(len(way) for way in ways("a", re.search(r"is (\w) away", prompt)[1])) - 1
        if kind == "net-parts":
            return joined(found)
        if kind == "net-bridges":
            return sum(joined([line for line in found if line != out]) > joined(found) for out in found)
        if kind == "net-least":
            lines, among = [(i, i + 1) for i in range(n[0] - 1)], range(n[0])
            if "connected" in prompt:
                return next(k for k in range(n[0]) if joined(lines[:k], among) == 1)
            return joined(lines[:n[1]], among)
        if kind == "net-repair":
            left, lines = n[0], 0
            while left > (0 if "comes back" in prompt else 2):
                left, lines = left - 2, lines + 1
            return lines
        if kind == "net-trips":
            return round_trips(n[0])
        if kind == "net-tree":
            lines = [(i // 2, i) for i in range(1, n[0])]
            assert joined(lines, range(n[0])) == 1
            if "degrees" in prompt:
                return sum(sum(d in line for line in lines) for d in range(n[0]))
            return len(lines) - (n[1] - 1 if len(n) > 1 else 0)
        if kind == "net-leaves":
            # The inner dots in a row; what's left of each degree goes to leaves.
            return sum(d - (2 if 0 < i < len(n) - 1 else 1) for i, d in enumerate(n))
        if kind == "net-cayley":
            if n[0] > 5:
                # Every tree has one code of n - 2 names (Prüfer).
                return sum(1 for _ in product(range(n[0]), repeat=n[0] - 2))
            return sum(joined(some, range(n[0])) == 1 for some in combinations([*combinations(range(n[0]), 2)], n[0] - 1))
        if kind == "net-cheapest":
            return min(sum(w for *_, w in some) for some in combinations(found, 5) if joined(some) == 1)
        if kind == "net-route":
            return min(sum(size[pair] for pair in zip(way, way[1:], strict=False)) for way in ways("a", "f"))
        if kind == "net-flow":
            sides = [{"a", *some} for k in range(5) for some in combinations("bcde", k)]
            return min(sum(w for (a, b), w in size.items() if a in side and b not in side) for side in sides)
        if kind == "net-sides":
            return max(a * (n[0] - a) for a in range(n[0]))
        if kind == "net-colors":
            return fewest_colors(dots, size)
        if kind == "net-chi":
            many = n[0]
            ring = {(i, (i + 1) % many) for i in range(many)}
            if "wheel" in prompt:
                return fewest_colors(range(many + 1), ring | {(i, many) for i in range(many)})
            if "tree" in prompt:
                return fewest_colors(range(many), {(i // 2, i) for i in range(1, many)})
            if "K_" in prompt:
                sides = len(n) == 2
                return fewest_colors(range(sum(n)), {(a, b) for a, b in combinations(range(sum(n)), 2) if not sides or a < many <= b})
            return fewest_colors(range(many), ring)
        if kind == "net-pairs":
            can = set(re.findall(r"\b([1-4]) ([a-d])\b", prompt))
            return max(sum(pair in can for pair in zip("1234", jobs, strict=True)) for jobs in permutations("abcd"))
        if kind == "net-faces":
            v, e, f = (int(m[1]) if (m := re.search(rf"(\d+) {word}", prompt)) else None for word in ("dots", "lines", "faces"))
            # Start with a path, which has one face. Each new line cuts a face in two.
            return e - v + 2 if f is None else v - 1 + f - 1 if e is None else e - (f - 1) + 1
        assert kind == "net-room", kind
        return most_lines(n[0], 4 if "bipartite" in prompt else 3)

    if kind == "net-stroke":
        degrees = [sum(a == d for a, _ in size) for d in dots]
        odd = sum(d % 2 for d in degrees)
        assert joined(found) == 1

        def stroke(at: str, left: frozenset) -> set:
            if not left:
                return {at}
            return {end for line in left if at in line[:2] for end in stroke(line[1] if line[0] == at else line[0], left - {line})}
        ends = {(start, end) for start in dots for end in stroke(start, frozenset(found))}
        want = "No, too many" if not ends else "Yes, and you" if any(a == b for a, b in ends) else "Yes, but you"
        assert (odd > 2) == (not ends)
        assert choices[q["answer"]].startswith(want), prompt
        return
    right = solve()
    assert [k for k, tex in choices.items() if int(tex) == right] == [q["answer"]], (prompt, right, choices)
    assert asked and int(asked["accept"][0]) == right, (asked, right)
    if kind == "net-colors":
        teams = re.findall(r"\{(.+?)\}", q["explanation"].split(". ")[0])
        assert sorted(d for t in teams for d in t.split(", ")) == list(dots) and len(teams) == right
        assert not any(pair in size for t in teams for pair in permutations(t.split(", "), 2))


def check_whole_numbers(kind: str, q: dict, asked: dict | None) -> None:
    """A question about whole numbers, checked by trying one number after the other."""
    prompt, choices = q["prompt"], {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    n = [int(v) for v in re.findall(r"\d+", prompt)]

    def common(a: int, b: int) -> int:
        return max(d for d in range(1, a + b) if a % d == b % d == 0)

    def splits(v: int) -> list[int]:
        return [d for d in range(1, v + 1) if v % d == 0]

    def first(fits, start: int = 0) -> int:
        return next(x for x in range(start, 10_000) if fits(x))

    def solve() -> int:
        if kind in ("whl-rest", "whl-product", "whl-power", "whl-fermat"):
            numbers, by = n[kind == "whl-fermat":-1], n[-1]
            return (numbers[0] if kind == "whl-rest" else numbers[0] * numbers[1] if kind == "whl-product" else numbers[0] ** numbers[1]) % by
        if kind == "whl-below":
            return first(lambda r: (n[0] + r) % n[1] == 0)
        if kind == "whl-digit":
            shown = re.search(r"In ([\d?]+),", prompt)[1]
            found = [d for d in range(10) if int(shown.replace("?", str(d))) % 9 == 0]
            assert len(found) == 1, prompt
            return found[0]
        if kind == "whl-smaller":
            rests = {v % n[2] for v in range(n[0], 2000, n[1])}
            assert len(rests) == 1, prompt
            return rests.pop()
        if kind == "whl-from":
            return int(str(n[0]), n[1])
        if kind == "whl-to":
            return first(lambda v: set(str(v)) <= set("0123456789"[:n[1]]) and int(str(v), n[1]) == n[0]) if n[1] > 2 else int(f"{n[0]:b}")
        if kind == "whl-hex":
            return int(re.search(r"\\text\{(\w+)\}", prompt)[1], 16)
        if kind == "whl-gcd":
            return common(*n)
        if kind == "whl-lcm":
            return first(lambda s: s % n[0] == s % n[1] == 0, 1)
        if kind == "whl-other":
            found = [b for b in splits(n[1]) if common(n[2], b) == n[0] and first(lambda s, b=b: s % n[2] == s % b == 0, 1) == n[1]]
            assert len(found) == 1, prompt
            return found[0]
        if kind == "whl-mix":
            return first(lambda x: any(n[0] * x + n[1] * y == 1 for y in range(-200, 1)))
        if kind == "whl-pay":
            return sum(n[0] * x + n[1] * y == n[2] for x in range(n[2]) for y in range(n[2] // n[1] + 1))
        if kind == "whl-largest":
            return max(d for d in splits(n[0]) if len(splits(d)) == 2)
        if kind == "whl-exponent":
            return first(lambda k: n[0] % n[1] ** (k + 1) > 0)
        if kind == "whl-divisors":
            return len(splits(n[0]))
        if kind == "whl-sum":
            return sum(splits(n[0]))
        if kind == "whl-square":
            return first(lambda k: math.isqrt(n[0] * k) ** 2 == n[0] * k, 1)
        if kind == "whl-zeros":
            written = str(math.factorial(n[0]))
            return len(written) - len(written.rstrip("0"))
        if kind == "whl-last":
            return int(str(n[0] ** n[1] % 1000)[-1])
        if kind == "whl-inverse":
            return first(lambda x: n[0] * x % n[1] == 1)
        if kind == "whl-solve":
            return first(lambda x: (n[0] * x - n[1]) % n[2] == 0)
        if kind == "whl-many":
            return sum((n[0] * x - n[1]) % n[2] == 0 for x in range(n[2]))
        if kind == "whl-clocks":
            return first(lambda x: x % n[1] == n[0] and x % n[3] == n[2])
        if kind == "whl-check":
            code = re.search(r"\d{12}", prompt)[0]
            return first(lambda d: sum(int(c) * w for c, w in zip(code + str(d), [1, 3] * 6 + [1], strict=True)) % 10 == 0)
        assert kind == "whl-phi", kind
        return sum(common(k, n[0]) == 1 for k in range(1, n[0] + 1))

    if kind == "whl-day":
        week = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        now = next(d for d in week if f"Today is {d}" in prompt)
        assert choices[q["answer"]] == (week[week.index(now):] + week[:week.index(now)])[n[0] % 7]
        return
    if kind == "whl-prime":
        assert [k for k, v in choices.items() if len(splits(int(v))) == 2] == [q["answer"]]
        return
    right = solve()
    assert [k for k, v in choices.items() if int(v) == right] == [q["answer"]], (prompt, right)
    for said in re.findall(r"\$`([^`]+)`\$", q["explanation"]):  # the calculations in the explanation are right, too
        sides = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"((\1)/(\2))", said.split(r"\equiv")[-1]).replace(r"\cdot", "*").replace("^", "**").split(" = ")
        values = [eval(re.sub(r"\*\*\{(\d+)\}", r"**\1", side)) for side in sides if re.fullmatch(r"[\d+*/(). {}-]+", side)]
        assert not values or max(values) - min(values) < 1e-6, (prompt, said)
    if asked:
        for typed in [str(right), str(right + 1)]:
            assert (check_answer(typed, asked["accept"][0], asked.get("form", "any")) == "right") == (typed == str(right)), (prompt, typed)


def check_percent(kind: str, q: dict, asked: dict | None) -> None:
    """A question about ratios and percentages: everything is worked out again from the prompt alone."""
    F = Fraction
    prompt, choices = q["prompt"], {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    plain = prompt.replace("$`", "").replace("`$", "")
    n = [F(v) for v in re.findall(r"-?\d+(?:\.\d+)?", plain)]

    def worth(tex: str) -> Fraction:
        if ":" in tex:
            return F(*map(int, tex.split(":")))
        if found := re.fullmatch(r"\\frac\{(\d+)\}\{(\d+)\}", tex):
            return F(int(found[1]), int(found[2]))
        return F(tex.removesuffix(r"\%")) / (100 if tex.endswith("%") else 1)

    values = {k: worth(v) for k, v in choices.items()}
    right = values[q["answer"]]
    if kind == "pct-same":
        assert [k for k, v in values.items() if v == worth(plain.split("same as ")[1].rstrip("?"))] == [q["answer"]], prompt
        return
    assert len(set(values.values())) == 4 or ":" in choices[q["answer"]] and list(values.values()).count(right) == 1, prompt
    if kind == "pct-largest":
        assert right == max(values.values()), prompt
        return
    if ":" in choices[q["answer"]]:
        a, b = map(int, choices[q["answer"]].split(":"))
        assert math.gcd(a, b) == 1, prompt
    up = lambda p: 1 + p / 100

    def solve() -> Fraction:
        if kind in ("pct-shortest", "pct-tidy"):
            return n[0] / n[1]
        if kind == "pct-units":
            size = {"m": 100, "cm": 1, "g": 1, "kg": 1000, "km": 1000, "euro": 100, "euros": 100, "cents": 1}
            small, big = re.search(r"of \d+ (\w+) to \d+ (\w+)", plain).groups()
            return n[0] * (1 if small == "m" else size[small]) / (n[1] * size[big])
        if kind == "pct-piece":
            return n[0] / (n[0] + n[1])
        if kind == "pct-missing":
            x, y, z = n
            return z * x / y if plain.split("= ")[1].startswith("\\square") else z * y / x
        if kind == "pct-share":
            return n[0] * n[1] / (n[1] + n[2])
        if kind == "pct-other":
            return n[2] * n[1] / n[0]
        if kind == "pct-gap":
            return n[2] / (n[0] - n[1]) * (n[0] + n[1])
        if kind == "pct-three":
            return n[0] * max(n[1:]) / sum(n[1:])
        if kind == "pct-one":
            return n[1] / n[0]
        if kind == "pct-speed":
            return n[0] / n[1]
        if kind == "pct-cheaper":
            return min(n[1] / n[0], n[3] / n[2])
        if kind == "pct-seven":
            return n[1] / n[0] * n[2]
        if kind == "pct-recipe":
            return n[0] / n[1] * n[2]
        if kind in ("pct-fewer", "pct-faster"):
            return n[0] * n[1] / n[2]
        if kind == "pct-outside":
            return n[1] * n[2] / 100000
        if kind == "pct-paper":
            return n[2] * 100000 / n[1]
        if kind == "pct-hundred" or kind == "pct-which":
            return n[0] / n[1]
        if kind in ("pct-point", "pct-fraction"):
            return n[0] / 100
        if kind == "pct-back":
            return n[0]
        if kind == "pct-left":
            return 1 - n[0] / 100 - n[1] / 100
        if kind in ("pct-of", "pct-turned", "pct-small"):
            return n[0] * n[1] / 100
        if kind == "pct-tip":
            return n[0] * up(n[1])
        if kind == "pct-group":
            return n[0] / (n[0] + n[1])
        if kind == "pct-whole":
            return n[1] / n[0] * 100
        if kind == "pct-before":
            return n[1] / up(-n[0])
        if kind == "pct-change":
            return n[1] / n[0] - 1
        if kind == "pct-more":
            return n[1] * up(n[0] if "more" in prompt else -n[0])
        if kind == "pct-factor":
            return up(n[0] if "goes up" in prompt else -n[0])
        if kind == "pct-row":
            return n[0] * up(n[1]) * up(-n[2])
        if kind == "pct-together":
            one, two = (int(p) * (1 if way == "up" else -1) for way, p in re.findall(r"(up|down) by (\d+)%", plain))
            return up(F(one)) * up(F(two)) - 1
        if kind == "pct-undo":
            assert n[2] == n[1] * up(n[0] if "goes up" in prompt else -n[0])
            return abs(n[1] / n[2] - 1)
        if kind == "pct-year":
            return n[0] * n[1] / 100
        if kind == "pct-second":
            return n[0] * up(n[1]) ** 2
        if kind == "pct-rate":
            return n[0] / n[1]
        if kind == "pct-points":
            return n[1] - n[0]
        assert kind == "pct-rare", kind
        return n[0] / n[1]

    typed = asked["accept"][0]
    assert right == solve() and worth(typed.replace("%", r"\%") if "/" not in typed else r"\frac{{{}}}{{{}}}".format(*typed.split("/"))) == right, prompt


def check_negative(kind: str, q: dict, asked: dict | None) -> None:
    """A question about negative numbers: everything is worked out again from the prompt alone."""
    F = Fraction
    prompt, choices = q["prompt"], {c["id"]: c["text"] for c in q["choices"]}
    lines = re.findall(r"\$`(.+?)`\$", prompt)

    def worth(tex: str, x: int = 0) -> Fraction:
        code = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"((\1)/(\2))", tex.strip("$`")).replace("^", "**").replace("{", "(").replace("}", ")")
        code = re.sub(r"\|(.+?)\|", r"abs(\1)", re.sub(r"(\d)x", r"\1*x", code.replace(r"\times", "*").replace(r"\div", "/")))
        return F(eval(re.sub(r"\d+(\.\d+)?", r"F('\g<0>')", code), {"__builtins__": {}, "F": F, "abs": abs, "x": F(x)}))

    values = {k: worth(v) for k, v in choices.items()}
    right = values[q["answer"]]
    n = [int(v) for v in re.findall(r"-?\d+", prompt.replace("$`", "").replace("`$", ""))]
    if kind == "neg-which":
        assert [k for k, v in values.items() if (v < 0) == ("negative" in prompt)] == [q["answer"]], prompt
        return
    if kind == "neg-same":
        assert [k for k, v in values.items() if v == worth(lines[0])] == [q["answer"]], prompt
        return
    assert len(set(values.values())) == 4, prompt
    if kind == "neg-largest":
        assert right == (min if "smallest" in prompt else max)(values.values()), prompt
        return
    if kind == "neg-furthest":
        assert [k for k, v in values.items() if abs(v) == max(map(abs, values.values()))] == [q["answer"]], prompt
        return

    def solve() -> int | Fraction:
        if kind == "neg-colder":
            return n[0] - n[1]
        if kind == "neg-level":
            assert n[:3] == [0, 1, -1]
            return n[3] + n[4]
        if kind == "neg-next":
            return n[0] + (1 if "after" in prompt else -1)
        if kind == "neg-middle":
            return F(n[0] + n[1], 2)
        if kind == "neg-opposite" and "opposite" in prompt:
            return -n[0]
        if kind in ("neg-missing", "neg-factor"):
            left, whole = lines[0].split("=")
            return next(x for x in range(-200, 200) if worth(left.replace(r"\square", f"({x})")) == worth(whole))
        if kind == "neg-apart":
            return abs(n[0] - n[1])
        if kind == "neg-change":
            return n[1] - n[0]
        if kind == "neg-mean":
            return F(sum(n), len(n))
        if kind == "neg-letter":
            return worth(lines[0], n[-1])
        if kind == "neg-account":
            return sum(n[:2]) - n[2]
        if kind == "neg-dive":
            assert n[1] == -n[0]
            return n[1] + n[2] - n[3]
        if kind == "neg-points":
            return n[2] * n[0] - n[3] * n[1]
        if kind == "neg-hourly":
            return F(n[2] - n[1], n[0])
        return worth(lines[0])

    assert right == solve() and worth(asked["accept"][0]) == right, prompt


def check_decimal(kind: str, q: dict, asked: dict | None) -> None:
    """A question about decimals: everything is worked out again from the prompt alone."""
    F = Fraction
    prompt, choices = q["prompt"], {c["id"]: c["text"] for c in q["choices"]}
    lines = re.findall(r"\$`(.+?)`\$", prompt)

    def worth(tex: str) -> Fraction:
        code = re.sub(r"(\d*)\\frac\{(\d+)\}\{(\d+)\}", r"(\g<1>+\2/\3)", tex.strip("$`")).replace("(+", "(").replace(r"\times", "*").replace(r"\div", "/")
        return F(eval(re.sub(r"\d+(\.\d+)?", r"F('\g<0>')", code), {"__builtins__": {}, "F": F}))

    def first(fits) -> int:
        return next(x for x in range(1, 5000) if fits(x))

    n = [F(v) for v in re.findall(r"\d+(?:\.\d+)?", re.sub(r"\$`.+?`\$", "", prompt))]
    values = {k: worth(v) for k, v in choices.items()}
    right = values[q["answer"]]
    assert len(set(values.values())) == 4, prompt
    if kind == "dcm-ends":
        assert [k for k, v in values.items() if (10 ** 9 * v).denominator == 1 if "never" not in prompt] + [k for k, v in values.items() if (10 ** 9 * v).denominator > 1 if "never" in prompt] == [q["answer"]], prompt
        return
    if kind == "dcm-largest":
        assert right == (min if "smallest" in prompt else max)(values.values()), prompt
        return

    def solve() -> int | Fraction:
        if kind == "dcm-worth":
            text = re.search(r"\d+\.\d+", prompt)[0]
            return n[0] * F(1, 10 ** (text.index(str(n[0])) - text.index(".")))
        if kind == "dcm-read":
            whole, tail = re.search(r": (\w+) point (.+)\.$", prompt).groups()
            words = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
            return F(f"{words.index(whole)}.{''.join(str(words.index(w)) for w in tail.split())}")
        if kind == "dcm-cents":
            return n[0] + n[1] / 100
        if kind == "dcm-parts":
            return n[0] * {"hundredths": 100, "thousandths": 1000}[prompt.split()[2]]
        if kind == "dcm-middle":
            return (n[0] + n[1]) / 2
        if kind == "dcm-round":
            return F(math.floor(n[0] * 10 ** n[1] + F(1, 2)), 10 ** int(n[1]))
        if kind == "dcm-ribbon":
            return first(lambda x: (x + 1) * n[1] > n[0])
        if kind == "dcm-repeat":
            shown = re.search(r"0\.(\d+)…", prompt)[1]
            group = shown[:len(shown) // 3]
            assert group * 3 == shown
            return F(int(group), 10 ** len(group) - 1)
        if kind == "dcm-change":
            return n[1] - n[0]
        if kind == "dcm-missing":
            left, whole = lines[0].split("=")
            return worth(whole) - worth(left.replace(r"\square +", ""))
        if kind == "dcm-digits":
            assert worth(lines[0].split("=")[0]) == worth(lines[0].split("=")[1])
            return worth(lines[1])
        if kind == "dcm-kilo":
            return n[0] * n[1]
        if kind == "dcm-units":
            big, small = (next(u for u in ("km", "kg", "liters", "ml", "mm", "cm", "g", "m") if u == word) for word in (re.search(r"How many (\w+) are", prompt)[1], re.search(r"(\w+)\?$", prompt)[1]))
            size = {"km": 1000, "m": 1, "cm": F(1, 100), "mm": F(1, 1000), "kg": 1000, "g": 1, "liters": 1, "ml": F(1, 1000)}
            return n[0] * size[small] / size[big]
        if kind == "dcm-fits":
            return n[1] / n[0]
        if kind == "dcm-one":
            return n[1] / n[0]
        if kind == "dcm-cheaper":
            return min(n[1] / n[0], n[3] / n[2])
        if kind == "dcm-million":
            return n[0] * {"thousand": 10 ** 3, "million": 10 ** 6, "billion": 10 ** 9}[prompt.split()[2]]
        if kind == "dcm-exponent":
            left, other = lines[0].split("=")
            base = re.match(r" ([\d.]+) \\times", other)[1]
            return first(lambda x: worth(left) == F(base) * F(10) ** (-x if "{-" in other else x))
        if kind == "dcm-minutes":
            return n[0] / 60 if prompt.startswith("How many hours") else n[0] * 60
        if kind == "dcm-trip":
            return n[0] * n[1] if "How many km does" in prompt else n[1] / n[0]
        if kind == "dcm-shop":
            return n[3] - n[0] * n[1] - n[2]
        if kind == "dcm-fuel":
            return n[0] * n[2] / n[1]
        return worth(lines[0]) if lines else n[0]

    assert right == solve(), prompt
    if kind == "dcm-same":
        assert float(n[0]) and choices[q["answer"]].strip("$`").rstrip("0") == re.search(r"[\d.]+(?=\?)", prompt)[0]
    if kind not in ("dcm-same", "dcm-ends", "dcm-largest"):
        assert worth(asked["accept"][0]) == right and ("." not in asked["accept"][0] or asked["accept"][0][-1] != "0"), prompt


def check_fraction(kind: str, q: dict, asked: dict | None) -> None:
    """A question about fractions: everything is worked out again from the prompt alone."""
    F = Fraction
    prompt, choices = q["prompt"], {c["id"]: c["text"] for c in q["choices"]}
    lines = re.findall(r"\$`(.+?)`\$", prompt)

    def worth(tex: str) -> Fraction:
        code = re.sub(r"(\d*)\\frac\{(\d+)\}\{(\d+)\}", lambda m: f"(F({m[1] or 0})+F({m[2]},{m[3]}))", tex.strip("$`"))
        return F(eval(re.sub(r"(?<![\w(,])(\d+)(?![\w,)])", r"F(\1)", code.replace(r"\times", "*").replace(r"\div", "/")), {"__builtins__": {}, "F": F}))

    def first(fits, most: int = 5000) -> int:
        return next(x for x in range(1, most) if fits(x))

    n = [int(v) for v in re.findall(r"\d+", re.sub(r"\$`.+?`\$", "", prompt))]
    values = {k: worth(v) for k, v in choices.items()}
    right = values[q["answer"]]
    assert len(set(values.values())) == 4, prompt
    if kind in ("fra-unit", "fra-larger"):
        assert right == max(values.values()) and (kind == "fra-unit" or n == [math.lcm(*(v.denominator for v in values.values()))]), prompt
        return
    if kind == "fra-digits":
        assert [k for k, v in values.items() if v % n[0] == 0] == [q["answer"]], prompt
        return
    if kind == "fra-half":
        assert [k for k, v in values.items() if (v > F(1, 2) if "more" in prompt else v < F(1, 2))] == [q["answer"]], prompt
        return

    def solve() -> int | Fraction:
        parts = [worth(line) for line in lines if r"\square" not in line]
        if kind == "fra-left":
            return 1 - n[1] * F(1, n[0])
        if kind == "fra-share":
            return F(n[1], n[0])
        if kind == "fra-wholes":
            return first(lambda x: x + 1 > parts[0])
        if kind in ("fra-top", "fra-same", "fra-below", "fra-factor"):
            left, other = lines[0].split("=")
            if kind == "fra-factor":
                return worth(other) / worth(left.replace(r"\times \square", ""))
            return first(lambda x: worth(left) == worth(other.replace(r"\square", str(x))))
        if kind == "fra-divisor":
            return max(d for d in range(1, n[0] + 1) if n[0] % d == n[1] % d == 0)
        if kind == "fra-minutes":
            return 60 * parts[0]
        if kind == "fra-common":
            return first(lambda x: all((x * p).denominator == 1 for p in parts))
        if kind == "fra-together":
            return first(lambda x: x % n[0] == x % n[1] == 0)
        if kind == "fra-of":
            return parts[0] * n[0]
        if kind == "fra-back":
            return first(lambda x: parts[0] * x == n[0])
        if kind == "fra-fits":
            return n[0] / parts[0]
        if kind == "fra-reciprocal":
            return 1 / (parts[0] if parts else F(n[0]))
        if kind == "fra-glasses":
            return first(lambda x: (x + 1) * parts[0] > n[0])
        if kind == "fra-rest":
            return n[0] * (1 - parts[0]) * (1 - parts[1])
        if kind == "fra-way":
            return first(lambda x: x - parts[0] * x == n[0])
        if kind == "fra-taps":
            return F(1, n[0]) + F(1, n[1])
        if kind == "fra-amount":
            return n[0] - parts[0] * (n[0] if "of it" in prompt else 1)
        assert len(lines) == 1, prompt
        return parts[0]

    assert right == solve(), f"{prompt}: {choices[q['answer']]}, not {solve()}"
    top, low = re.search(r"\\frac\{(\d+)\}\{(\d+)\}", choices[q["answer"]] + r"\frac{1}{1}").groups()
    assert math.gcd(int(top), int(low)) == 1, prompt
    if asked and "accept" in asked:
        assert Fraction(asked["accept"][0]) == right, prompt


def check_peaks(kind: str, q: dict, asked: dict | None) -> None:
    """A question about peaks and valleys. Level places are measured with small steps, and the best value is looked for among thousands of places."""
    from .test_peak_lessons import bend, best, circle, down, kind as kind_of, low, top
    from .test_surface_lessons import ball, far, grad
    from .texmath import value
    prompt, right = q["prompt"], q["answer"]
    lines, plain = re.findall(r"\$`(.+?)`\$", prompt), re.sub(r"\$`.+?`\$", "", prompt)
    said = [float(v) for v in re.findall(r"\d+(?:\.\d+)?", plain)]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    whole = lambda tex: tuple(float(v) for v in tex.strip("()").split(","))  # noqa: E731
    given = dict(p.strip().split(" = ") for line in lines for p in line.split(r", \quad") if p.strip().startswith("f") and "(" not in p)
    sides = [line.split("=") for line in lines]
    rule = next((s[-1] for s in sides if re.search("[xyz]", s[-1]) and (len(s) == 1 or s[0].strip() in ("z", "P", "f(x, y)"))), "")
    f = lambda *p: value(rule, {**dict(zip("xyz", p)), "e": math.e})  # noqa: E731
    near = lambda a, b, room=1e-4: all(abs(v - w) < room * (1 + abs(v)) for v, w in zip(a, b, strict=True)) if isinstance(a, tuple) else abs(a - b) < room * (1 + abs(a))  # noqa: E731
    is_level = lambda *p: max(map(abs, grad(f, *p))) < 1e-5  # noqa: E731
    end = float(sides[-1][-1]) if sides and len(sides[-1]) == 2 and not re.search("[a-z]", sides[-1][-1]) else 0
    spots = [whole(line) for line in lines if re.fullmatch(r"\([-\d, ]+\)", line)]
    least = lambda g, a=-60, b=60: low(g, a, b)  # noqa: E731
    whirl = 0, 2 * math.pi

    def quick(g):
        """The same quadratic from six of its values, because reading TeX thousands of times takes long."""
        c, r, l, u, d, m = g(0, 0), g(1, 0), g(-1, 0), g(0, 1), g(0, -1), g(1, 1)
        xx, yy = (r + l) / 2 - c, (u + d) / 2 - c
        x_, y_, xy = (r - l) / 2, (u - d) / 2, m - r - u + c
        h = lambda x, y: c + x_ * x + y_ * y + xx * x * x + yy * y * y + xy * x * y  # noqa: E731
        assert near(h(2.3, -1.7), g(2.3, -1.7)) and near(h(-3.1, 0.6), g(-3.1, 0.6))
        return h

    def flat(axis: int) -> int:
        """How often the slope along one axis is 0."""
        g = [grad(f, *((t + 0.001234, 0.3) if axis == 0 else (0.3, t + 0.001234)))[axis] for t in (k / 4 for k in range(-80, 80))]
        return sum(a * b < 0 for a, b in zip(g, g[1:]))

    points = {"pks-coupled", "pks-product", "pks-three"}
    if kind in points:
        ok = lambda t: is_level(*whole(t))  # noqa: E731
    elif kind == "pks-cubes":
        ok = lambda t: whole(t) != (0, 0) and is_level(*whole(t))  # noqa: E731
    elif kind == "pks-which":
        ok = lambda t: is_level(*whole(t)) and kind_of(f, *whole(t)) == ("A peak" if "peak" in plain else "A valley")  # noqa: E731
    elif kind == "pks-zeros":
        ok = lambda t: is_level(*whole(t)) and kind_of(f, *whole(t)) == "A valley"  # noqa: E731
    elif kind in ("pks-verdict-of", "pks-quadratic"):
        if kind == "pks-verdict-of":
            a, b, c = (float(given[k]) for k in ("f_{xx}", "f_{yy}", "f_{xy}"))
        else:
            a, b, c = (f(1, 0) - 2 * f(0, 0) + f(-1, 0)), (f(0, 1) - 2 * f(0, 0) + f(0, -1)), f(1, 1) - f(1, 0) - f(0, 1) + f(0, 0)
        turned = [a * math.cos(t / 100) ** 2 + 2 * c * math.cos(t / 100) * math.sin(t / 100) + b * math.sin(t / 100) ** 2 for t in range(315)]
        gutter = abs(a * b - c * c) < 1e-9
        ok = lambda t: t == ("The test can't tell" if gutter else "A valley" if min(turned) > 0 else "A peak" if max(turned) < 0 else "A pass")  # noqa: E731
    elif kind == "pks-diagonal":
        m = value(lines[0].split("=")[1], {"x": 1.0})
        ok = lambda t: near(value(t.split("=")[1], {"x": 1.3}), f(1.3, 1.3 * m))  # noqa: E731
    elif kind == "pks-standin":
        n = {k: float(v) for k, v in given.items()}

        def ok(t):
            g = lambda x, y: value(t, {"x": x, "y": y})  # noqa: E731
            return near((n["f"], n["f_x"], n["f_y"]), (g(0, 0), *grad(g, 0, 0))) and near((n["f_{xx}"], n["f_{yy}"], n["f_{xy}"]), (g(1, 0) - 2 * g(0, 0) + g(-1, 0), g(0, 1) - 2 * g(0, 0) + g(0, -1), g(1, 1) - g(1, 0) - g(0, 1) + g(0, 0)))
    elif kind == "pks-plane":
        f = lambda *p: value(sides[0][0], dict(zip("xyz", p)))  # noqa: E731
        ok = lambda t: abs(f(*whole(t)) - end) < 1e-9 and all(ball(*whole(t)) <= ball(*(v + k * w for v, w in zip(whole(t), way))) for k in (0.1, -0.1) for way in ((f(0, 1, 0), -f(1, 0, 0), 0), (0, f(0, 0, 1), -f(0, 1, 0))))  # noqa: E731
    elif kind == "pks-houses":
        total = lambda x, y: sum((x - a) ** 2 + (y - b) ** 2 for a, b in spots)  # noqa: E731
        ok = lambda t: total(*whole(t)) < min(total(whole(t)[0] + a, whole(t)[1] + b) for a, b in ((0.1, 0), (-0.1, 0), (0, 0.1), (0, -0.1)))  # noqa: E731
    elif kind == "pks-nearest":
        c = float(sides[0][1])
        ok = lambda t: abs(sum(whole(t)) - c) < 1e-9 and f(*whole(t)) < min(f(whole(t)[0] + k, whole(t)[1] - k) for k in (0.01, -0.01))  # noqa: E731
        rule = lines[1]
    elif kind == "pks-touch":
        r = float(sides[0][1]) ** 0.5
        rule = lines[1]
        ok = lambda t: near(far(*whole(t)), r) and near(f(*whole(t)), top(circle(quick(f), r), *whirl)[0])  # noqa: E731
    elif kind == "pks-step":
        ok = lambda t: near(whole(t), down(f, spots[0], 0.1, 1))  # noqa: E731
    elif kind == "pks-halves":
        ok = lambda t: near(whole(t), down(f, spots[0], 0.25, int(said[-1])))  # noqa: E731
    else:
        if kind == "pks-count":
            true = flat(0) * flat(1)
        elif kind == "pks-height":
            x, y = (-(f(1, 0) - f(-1, 0)) / 2 / (f(1, 0) - 2 * f(0, 0) + f(-1, 0)), -(f(0, 1) - f(0, -1)) / 2 / (f(0, 1) - 2 * f(0, 0) + f(0, -1)))
            assert is_level(x, y)
            true = f(x, y)
        elif kind == "pks-number":
            true = float(given["f_{xx}"]) * float(given["f_{yy}"]) - float(given["f_{xy}"]) ** 2
        elif kind == "pks-spot":
            true = bend(f, *spots[0])
        elif kind == "pks-border":
            g = lambda k: min(value(lines[0].split("=")[1], {"x": math.cos(t), "y": math.sin(t), "k": k}) for t in (i / 200 for i in range(315, 629)))  # noqa: E731
            true = next(k for k in range(1, 200) if g(k) < 1e-3)
        elif kind == "pks-leftover":
            left, square = lines[0].split("=")
            true = value(left, {"x": 0.0, "y": 1.0}) - value(square, {"x": 0.0, "y": 1.0, "k": 0.0})
        elif kind == "pks-lowest":
            sign = 1 if "highest" in plain else -1
            true = best(quick(f), lambda x, y: True, ((-26, 26), (-26, 26)), sign)
        elif kind == "pks-exponential":
            e_, h = (lambda x, y: value(lines[1], {"x": x, "y": y, "e": math.e})), 1e-3
            pure = lambda a, b: (e_(a * h, b * h) - 2 + e_(-a * h, -b * h)) / h / h / 2  # noqa: E731
            true = {"x^2": pure(1, 0), "y^2": pure(0, 1), "xy": pure(1, 1) - pure(1, 0) - pure(0, 1)}[lines[0]]
        elif kind == "pks-mean":
            g = quick(lambda c, _: value(lines[1], {"c": c}))
            true = least(lambda c: g(c, 0), -30, 60)[1]
        elif kind == "pks-origin":
            true = least(lambda m: sum((m * x - y) ** 2 for x, y in spots), -20, 20)[1]
        elif kind == "pks-line":
            total = quick(lambda m, b: sum((m * x + b - y) ** 2 for x, y in spots))
            m = b = 0.0
            for _ in range(200):
                m, b = m - total(m + 1, b) / 20 + total(m - 1, b) / 20, b
                b -= total(m, b + 1) / 12 - total(m, b - 1) / 12
            true = b if lines[0] == "b" else m
        elif kind == "pks-far":
            f = lambda *p: value(sides[0][0], dict(zip("xyz", p)))  # noqa: E731
            true = end / far(f(1, 0, 0), f(0, 1, 0), f(0, 0, 1))
        elif kind == "pks-share":
            true = best(lambda x, y: x * y * (said[0] - x - y), lambda x, y: x + y <= said[0], ((0, said[0]), (0, said[0])))
        elif kind == "pks-box":
            area, side = least(lambda s: s * s + 4 * said[0] / s, 0.5, 60)
            true = side if "side" in plain else said[0] / side ** 2 if "high" in plain else area
        elif kind == "pks-profit":
            true = best(quick(f), lambda x, y: True, ((0, 12), (0, 12)))
        elif kind in ("pks-corner", "pks-outside"):
            (a, b), (c, d) = spots
            true = best(quick(f), lambda x, y: a <= x <= c and b <= y <= d, ((a, c), (b, d)), -1 if "smallest" in plain else 1)
        elif kind in ("pks-dot", "pks-circle"):
            true = (least if "smallest" in plain else top)(circle(quick(f), end ** 0.5), *whirl)[0]
        elif kind == "pks-rim":
            r = float(lines[1].split(r"\le")[1]) ** 0.5
            true = max(top(circle(quick(f), r * k / 40), *whirl)[0] for k in range(41))
        elif kind in ("pks-rope", "pks-lambda"):
            g = lambda x, y: value(lines[1].split("=")[0], {"x": x, "y": y})  # noqa: E731
            c = float(lines[1].split("=")[1])
            a, b = g(1, 0), g(0, 1)
            found = lambda c: top(lambda x: x * (c - a * x) / b, 0, c)[0]  # noqa: E731
            true = found(c) if kind == "pks-rope" else (found(c + 0.01) - found(c - 0.01)) / 0.02
        elif kind == "pks-price":
            true = said[0] + float(lines[1].split("=")[1]) * said[1] * (1 if "grows" in plain else -1)
        elif kind == "pks-sphere":
            true = far(f(1, 0, 0), f(0, 1, 0), f(0, 0, 1)) * end ** 0.5
        elif kind == "pks-equations":
            true = said[1] if "multipliers" in plain else sum(said)
        elif kind == "pks-factor":
            true = down(lambda x: f(x, 0), (1.0,), said[0], 1)[0]
        else:
            assert kind == "pks-limit", kind
            true = 1 / (f(0, 1) - f(0, 0))
            assert near(down(f, (1.0, 1.0), true, 1)[1], -1.0)
        ok = lambda t: near(true, value(t))  # noqa: E731
    assert [i for i, t in choices.items() if ok(t)] == [right], (prompt, choices, right)
    if asked and "accept" in asked:
        typed = asked["accept"][0]
        assert judge(typed, asked["accept"], asked.get("form", "any")) == "right", typed


def check_volumes(kind: str, q: dict, asked: dict | None) -> None:
    """A question about double and triple integrals. The integral in the prompt is read and added up from small pieces."""
    from .test_surface_lessons import far, slope
    from .test_volume_lessons import FULL, HALF, UNIT, add_up, around, factor, in_ball
    from .texmath import value, zeros
    prompt, right = q["prompt"], q["answer"]
    lines, plain = re.findall(r"\$`(.+?)`\$", prompt), re.sub(r"\$`.+?`\$", "", prompt)
    said = [float(v) for v in re.findall(r"\d+(?:\.\d+)?", plain)]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    spots = [tuple(float(v) for v in line.strip("()").split(",")) for line in lines if re.fullmatch(r"\([-\d, ]+\)", line)]
    near = lambda a, b, room=1e-6: abs(a - b) < room * (1 + abs(a))  # noqa: E731
    at = lambda tex, **letters: value(tex, {**letters, "e": math.e})  # noqa: E731
    rule = lambda tex, names="xyz": lambda *p: at(tex.split("=")[-1], **dict(zip(names, p)))  # noqa: E731
    f = rule(lines[-1 if kind == "vol-layers" else 0], {"vol-layers": "r", "vol-can": "z"}.get(kind, "xyz")) if lines else None

    def parts(tex: str) -> tuple:
        """The limits, the function and the letters, all from the outside to the inside."""
        limits = re.findall(r"\\int_\{(.+?)\}\^\{(.+?)\} ", tex)
        body = re.sub(r"\\int_\{.+?\}\^\{.+?\} ", "", tex).split(r" \, d")
        return limits, body[0], [name[0] for name in body[1:]][::-1]

    def integral(tex: str, pieces: int = 1, **known) -> float:
        limits, body, names = parts(tex)
        border = lambda side: lambda *p: at(side, **dict(zip(names, p)))  # noqa: E731
        return add_up(lambda *p: at(body, **dict(zip(names, p)), **known), *((border(a), border(b)) for a, b in limits), pieces=pieces)

    def ends(line: str) -> tuple:
        low, _, high = line.split(r"\le")
        return value(low), value(high)

    if kind == "vol-inner":
        ok = lambda t: all(near(integral(lines[0], x=x), at(t, x=x)) for x in (1.7, -0.6))  # noqa: E731
    elif kind == "vol-border":
        ok = lambda t: at(t, x=0.0) == spots[2][1] and at(t, x=spots[1][0]) == 0  # noqa: E731
    elif kind in ("vol-swap-line", "vol-swap-curve"):
        (_, a), (low, high) = parts(lines[0])[0]
        full = max(at(side, x=float(a)) for side in (low, high))

        def border(y: float) -> float:
            """The first or the last x with a stroke that reaches the height y."""
            hit = [x for x in (float(a) * i / 4000 for i in range(4001)) if at(low, x=x) <= y <= at(high, x=x)]
            return hit[0] if "lower" in plain else hit[-1]
        ok = lambda t: all(abs(border(k * full) - at(t, y=k * full)) < 1e-3 * float(a) for k in (0.37, 0.81))  # noqa: E731
    elif kind == "vol-polar":
        ok = lambda t: all(near(f(r * math.cos(1), r * math.sin(1)), at(t, r=r)) for r in (0.7, 2.3))  # noqa: E731
    elif kind == "vol-edge":
        left, side = lines[0].split("=")

        def ok(t):
            on = [(at(t.split("=")[1], t=a) * math.cos(a), at(t.split("=")[1], t=a) * math.sin(a)) for a in (0.4, 1.1)]
            return all(near(at(left, x=x, y=y), at(side, x=x, y=y)) for x, y in on)
    elif kind == "vol-bent":
        new = [rule(line, "uv") for line in lines[:2]]
        ok = lambda t: all(near(factor(*new, *p), at(t, u=p[0], v=p[1]), 1e-4) for p in ((1.3, 0.7), (0.6, -1.9)))  # noqa: E731
    elif kind == "vol-which":
        way = ("Spherical coordinates" if re.search("ball|sphere", plain) else "Cylindrical coordinates" if re.search("solid|can ", plain)
               else "Polar coordinates" if re.search("disk|ring", plain) else "The letters x and y, with straight strokes")
        ok = lambda t: t == way  # noqa: E731
    else:
        if kind in ("vol-box", "vol-four"):
            n = 1 if kind == "vol-box" else 2
            w, h = (v / n for v in spots[1])
            true = sum(f((i + 0.5) * w, (j + 0.5) * h) * w * h for i in range(n) for j in range(n))
        elif kind in ("vol-rect", "vol-powers", "vol-zero", "vol-triangle", "vol-between", "vol-brick", "vol-disk"):
            true = integral(lines[0])
        elif kind == "vol-swap-done":
            true = integral(lines[0], pieces=2)
        elif kind == "vol-split":
            pieces = [(float(line.split("=")[1]), float(parts(line)[0][0][1])) for line in lines[:2]]
            g, h = (lambda v, total=total, end=end: 2 * total * v / end ** 2 for total, end in pieces)
            true = integral(lines[2], g=g, h=h)
        elif kind == "vol-area":
            curve, line = map(rule, lines)
            true = add_up(lambda x: line(x) - curve(x), (0, max(zeros(lambda x: line(x) - curve(x)))))
        elif kind == "vol-pyramid":
            f, end = (rule(lines[0].split("=")[0]), float(lines[0].split("=")[1]))
            p, slant = end / f(1.0, 0.0, 0.0), lambda x: (0, (end - f(x, 0.0, 0.0)) / f(0.0, 1.0, 0.0))
            true = add_up(lambda x, y: (end - f(x, y, 0.0)) / f(0.0, 0.0, 1.0), (0, p), (lambda x: 0, lambda x: slant(x)[1]), pieces=1)
        elif kind == "vol-average":
            true = said[2] / (said[0] * said[1])
        elif kind in ("vol-plane", "vol-mean-product"):
            w, h = spots[1]
            true = add_up(f, (0, w), (0, h), pieces=1) / (w * h)
        elif kind == "vol-mass":
            true = add_up(rule(lines[2]), *map(ends, lines[:2]), pieces=1)
        elif kind == "vol-corners":
            a, b, c = spots
            place = lambda i: 2 * add_up(lambda u, v: a[i] + u * (b[i] - a[i]) + v * (c[i] - a[i]), UNIT, (0, lambda u: 1 - u), pieces=1)  # noqa: E731
            ok = lambda t: all(near(place(i), float(v)) for i, v in enumerate(t.strip("()").split(",")))  # noqa: E731
        elif kind == "vol-heavy":
            density = rule(lines[2])
            true = add_up(lambda x: x * density(x), (0, spots[1][0])) / add_up(density, (0, spots[1][0]))
        elif kind == "vol-spin":
            m, r = said
            true = m * r * r if "ring" in plain else add_up(lambda s: m / (math.pi * r * r) * s * s * 2 * math.pi * s, (0, r))
        elif kind == "vol-axis":
            m, inside, d = said
            s = (inside / m) ** 0.5
            true = m / 2 * ((d - s) ** 2 + (d + s) ** 2)
        elif kind == "vol-hill":
            true = around(f, FULL, (0, max(zeros(lambda r: f(r, 0.0)))))
        elif kind == "vol-ring":
            true = around(f, FULL, ends(lines[1]))
        elif kind == "vol-slice":
            true = around(f, ends(lines[2]), ends(lines[1]))
        elif kind == "vol-bell":
            (low, _), = parts(lines[0])[0]
            true = add_up(lambda x: at(parts(lines[0])[1], x=x), (0 if low == "0" else -8, 14), pieces=60)
        elif kind == "vol-petal":
            true = add_up(lambda t: rule(lines[0], "t")(t) ** 2 / 2, tuple(value(line.split("=")[1]) for line in lines[1:]))
        elif kind == "vol-bowl":
            true = around(lambda x, y: said[-1] - f(x, y), FULL, (0, max(zeros(lambda r: f(r, 0.0) - said[-1]))))
        elif kind == "vol-can":
            true = add_up(lambda t, r, z: f(z) * r, FULL, (0, said[0]), (0, said[1]), pieces=1)
        elif kind == "vol-drill":
            ball, high = said[0], said[1] / 2
            true = add_up(lambda z: math.pi * ((ball ** 2 - z * z) - (ball ** 2 - high ** 2)), (-high, high))
        elif kind == "vol-shell":
            true = in_ball(lambda *p: 1, HALF, (said[0] if len(said) > 1 else 0, said[-1]))
        elif kind == "vol-layers":
            true = in_ball(lambda *p: f(far(*p)), HALF, (0, said[0]))
        elif kind == "vol-scoop":
            true = in_ball(lambda *p: 1, (0, value(lines[1])), (0, float(lines[0].split(r"\le")[1])))
        elif kind == "vol-far":
            true = far(*spots[0])
        elif kind == "vol-jacobian":
            true = abs(factor(*(rule(line, "uv") for line in lines), 1.3, 0.7))
        elif kind == "vol-ellipse":
            left = rule(lines[0].split(r"\le")[0])
            true = add_up(lambda t: 1 / (2 * left(math.cos(t), math.sin(t))), FULL, pieces=16)
        else:
            assert kind == "vol-undo", kind
            u, v = map(rule, lines[:2])
            true = 1 / abs(slope(u, 0, 1.3, 0.7) * slope(v, 1, 1.3, 0.7) - slope(u, 1, 1.3, 0.7) * slope(v, 0, 1.3, 0.7))
        if kind != "vol-corners":
            ok = lambda t: near(true, value(t, {"e": math.e}), 1e-5)  # noqa: E731
    assert [i for i, t in choices.items() if ok(t)] == [right], (prompt, choices, right)
    if asked and "accept" in asked:
        typed = asked["accept"][0]
        assert judge(typed, asked["accept"], asked.get("form", "any")) == "right", typed


def check_fields(kind: str, q: dict, asked: dict | None) -> None:
    """A question about curves and vector fields. The curve and the field in the prompt are read, and small pieces are added up."""
    from .test_field_lessons import along, bend, far, fits, grad, is_gradient, length, push_of, speed_of, spin, spread, walk, work
    from .texmath import value
    prompt, right = q["prompt"], q["answer"]
    lines, plain = re.findall(r"\$`(.+?)`\$", prompt), re.sub(r"\$`.+?`\$", "", prompt)
    said = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", plain)]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    spots = [tuple(float(v) for v in line.strip("()").split(",")) for line in lines if re.fullmatch(r"\([-\d, ]+\)", line)]
    times = [value(line.split("=")[1]) for line in lines if line.startswith("t = ")]
    near = lambda a, b, room=1e-5: abs(a - b) < room * (1 + abs(a))  # noqa: E731
    rule = lambda tex, names="xyz", **known: lambda *p: value(tex.split("=")[-1], {**dict(zip(names, p)), **known})  # noqa: E731

    def each(tex: str, names: str = "xyz", **known):
        """A curve or a field: one rule for each place of the list."""
        rules = [rule(part, names, **known) for part in tex[1:-1].split(", ")]
        return lambda *p: tuple(r(*p) for r in rules)

    curve = each(lines[0], "t") if lines and "t" in lines[0].replace(r"\int", "") and lines[0][0] == "(" else None
    field = each(lines[0]) if lines and re.fullmatch(r"\(.*[xy].*, .*\)", lines[0]) else None
    true = ok = None
    if kind == "fld-place":
        true = curve(times[0])
    elif kind == "fld-velocity":
        true = speed_of(curve, times[0])
    elif kind == "fld-accel":
        true = push_of(curve, times[0])
    elif kind == "fld-speed":
        true = far(*spots[0])
    elif kind == "fld-helix":
        true = far(*speed_of(curve, 0.7))
    elif kind == "fld-line":
        true = tuple(a + (b - a) / times[1] for a, b in zip(*spots))
    elif kind == "fld-square":
        ok = lambda t: abs(sum(a * b for a, b in zip(speed_of(curve, value(t)), spots[0]))) < 1e-5  # noqa: E731
    elif kind == "fld-way":
        true = length(lambda t: tuple(v * t for v in spots[0]), times)
    elif kind in ("fld-turns", "fld-cubic"):
        true = length(curve, times)
    elif kind == "fld-thread":
        n = said[0] if "times" in plain else 1
        up, around = said[-2:]
        r = around / 2 / math.pi
        true = length(lambda t: (r * math.cos(t), r * math.sin(t), up * t / (2 * math.pi * n)), (0, 2 * math.pi * n))
    elif kind == "fld-circle":
        r = value(lines[0])
        true = bend(lambda t: (r * math.cos(t), r * math.sin(t)), 0.4)
    elif kind == "fld-bend":
        true = bend(lambda x: (x, rule(lines[0])(x)), spots[0][0])
    elif kind == "fld-coil":
        true = bend(curve, 0.4)
    elif kind == "fld-side":
        radius, v = said[:2]
        true = far(*push_of(lambda t: (radius * math.cos(v * t / radius), radius * math.sin(v * t / radius)), 0))
    elif kind == "fld-along":
        v, a = spots
        true = (far(*(p + 1e-6 * s for p, s in zip(v, a))) - far(*(p - 1e-6 * s for p, s in zip(v, a)))) / 2e-6
    elif kind == "fld-wire":
        end = spots[1]
        true = along(rule(re.search(r"\((.+)\)", lines[0]).group(1)), lambda t: tuple(t * v for v in end), (0, 1))
    elif kind == "fld-arch":
        r = said[0]
        true = along(rule(re.search(r"_C (.+?) \\,", lines[0]).group(1)), lambda t: (r * math.cos(t), r * math.sin(t)), (0, math.pi))
    elif kind == "fld-mean":
        way = lambda t: tuple(a + t * (b - a) for a, b in zip(*spots))  # noqa: E731
        true = along(rule(lines[2]), way, (0, 1)) / length(way, (0, 1))
    elif kind == "fld-arrow":
        true = field(*spots[0])
    elif kind in ("fld-uphill", "fld-force"):
        true = tuple((1 if kind == "fld-uphill" else -1) * v for v in grad(rule(lines[0]), *spots[0]))
    elif kind == "fld-steady":
        true = walk(lambda x, y: spots[0], *spots[1:])
    elif kind == "fld-curved":
        true = work(field, each(lines[1], "t"), times)
    elif kind == "fld-whirl":
        r, way = said[0], -1 if " clockwise" in plain else 1
        true = work(field, lambda t: (r * math.cos(t), way * r * math.sin(t)), (0, 2 * math.pi))
    elif kind == "fld-corner":
        parts = re.fullmatch(r"\\int_C (.+?) \\, dx \+ (.+?) \\, dy", lines[0]).groups()
        true = walk(each(f"({', '.join(parts)})"), *spots)
    elif kind == "fld-loop":
        true = said[0] - said[1]
    elif kind == "fld-ends":
        f = rule(lines[0])
        a, b = spots
        winding = lambda t: (a[0] + t * (b[0] - a[0]) + math.sin(math.pi * t), a[1] + t * t * (b[1] - a[1]))  # noqa: E731
        true = work(lambda *p: grad(f, *p), winding, (0, 1))
    elif kind == "fld-which":
        ok = lambda t: is_gradient(each(t)) == "Yes"  # noqa: E731
    elif kind == "fld-match":
        ok = lambda t: is_gradient(each(lines[1], k=value(t))) == "Yes"  # noqa: E731
    elif kind in ("fld-hill", "fld-hill-space"):
        n = 2 if kind == "fld-hill" else 3
        hill = fits(field)
        ok = lambda t: all(near(hill(*p[:n]), rule(t)(*p[:n])) for p in ((0.7, 1.3, -0.4), (-1.1, 0.6, 0.9)))  # noqa: E731
    elif kind == "fld-slide":
        ok = lambda t: near(value(t) ** 2 / 2, walk(lambda x, y: (0, -10), (0, said[0]), (3, 0)))  # noqa: E731
    elif kind == "fld-spring":
        true = -walk(lambda x: (rule(lines[0])(x),), (0,), (float(lines[2].split("=")[1]),))
    elif kind in ("fld-div", "fld-div-at"):
        true = spread(field, *(spots[0] if spots else (0.7, 1.3)))
    elif kind in ("fld-curl", "fld-curl-at", "fld-wheel"):
        true = spin(field, *(spots[0] if spots else (0.7, 1.3)))
    elif kind == "fld-div-rule":
        ok = lambda t: all(near(spread(field, *p), rule(t)(*p)) for p in ((0.7, 1.3), (-1.1, 0.6)))  # noqa: E731
    elif kind == "fld-sign":
        n = value(lines[0])
        here = {"A source": lambda x, y: (x, y), "A sink": lambda x, y: (-x, -y), "A whirl that turns counterclockwise": lambda x, y: (-y, x), "A whirl that turns clockwise": lambda x, y: (y, -x)}
        ok = lambda t: (spread if "divergence" in plain else spin)(here[t], 0.7, 1.3) * n > 0.1  # noqa: E731
    else:
        raise AssertionError(f"no check for {kind}")
    if isinstance(true, tuple):
        ok = lambda t: all(near(a, b, 1e-4) for a, b in zip(true, each(t)(), strict=True))  # noqa: E731
    elif ok is None:
        ok = lambda t: near(true, value(t), 1e-4)  # noqa: E731
    assert [i for i, t in choices.items() if ok(t)] == [right], (prompt, choices, right)
    if asked and "accept" in asked:
        typed = asked["accept"][0]
        assert judge(typed, asked["accept"], asked.get("form", "any")) == "right", typed


def check_steps(kind: str, q: dict, asked: dict | None) -> None:
    """A question about motion in small steps, answered again with the methods of the lesson test, in fractions."""
    from .test_stepping_lessons import back, chaos, hop, ill, looks, mean, one, rod, speed_first, walk
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    lines, plain = re.findall(r"\$`(.+?)`\$", prompt), re.sub(r"\$`.+?`\$", "", prompt).replace("−", "-").replace(",000", "")
    v = [Fraction(x) for x in re.findall(r"(?<![\d^])-?\d+(?:\.\d+)?", plain)]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    last = lambda tex: Fraction(value(tex.split("=")[-1])).limit_denominator(10000)  # noqa: E731
    slope = lambda tex: lambda x, y: Fraction(value(tex.split("=")[-1], {"x": x, "y": y})).limit_denominator(10 ** 9)  # noqa: E731
    way = "Heun" if "Heun" in plain else "middle" if "midpoint" in plain else "RK4" if "Runge" in plain else "Euler"
    each, order = {"Heun": (2, 2), "middle": (2, 2), "RK4": (4, 4), "Euler": (1, 1)}[way]
    ok = None
    if name == "euler":
        true = one("Euler", slope(lines[0]), 0, last(lines[1]), last(lines[2]))
    elif name in ("two", "place"):
        n = 2 if name == "two" else int(v[0])
        true = one("Euler", slope(lines[0]), 0, last(lines[1]), 1, n)
    elif name == "tank":
        true = one("Euler", lambda _, y: v[1] - v[2] / 100 * y, 0, v[0], 1)
    elif name == "rest":
        ok = lambda t: v[0] == v[1] / 100 * Fraction(t)  # noqa: E731
    elif name == "count":
        ok = lambda t: v[0] + int(t) * v[2] == v[1]  # noqa: E731
    elif name == "looks":
        true = v[0] * len(looks(way, lambda _, y: y, 0, [1], 1))
        assert each == true / v[0]
    elif name == "smaller":
        true = v[1] * (v[0] / v[2]) ** order
    elif name == "heun":
        h, y = (last(lines[0]), v[2]) if lines else v[2:4]
        true = y + h * mean([1, 1], [[v[0]], [v[1]]])[0]
    elif name in ("heun-step", "middle"):
        true = one(way, slope(lines[0]), 0, last(lines[1]), int(re.search(r"y\((\d)\)", lines[2])[1]))
    elif name == "mix":
        true = mean([1, 2, 2, 1], [[s] for s in v[:4]])[0]
    elif name == "four":
        true = v[5] + v[4] * mean([1, 2, 2, 1], [[s] for s in v[:4]])[0]
    elif name == "better":  # The errors of the two runs are in the relation of the order.
        ok = lambda t: v[0] - value(t) == pytest.approx((float(v[1]) - value(t)) * 2 ** order, abs=1e-9)  # noqa: E731
    elif name == "off":
        ok = lambda t: any(float(v[0] - v[1]) + s * value(t) == pytest.approx(s * value(t) * 2 ** order, abs=1e-9) for s in (1, -1))  # noqa: E731
    elif name == "order":
        ok = (lambda t: int(t) + 1 == int(lines[0][2:])) if lines[0] != "h" else (lambda t: int(t) == v[0] + 1)  # noqa: E731
    elif name == "guess":
        s, t, h = v
        true = abs(h * mean([1, 1], [[s], [t]])[0] - h * s)
    elif name == "fit":
        ok = lambda t: float(v[1]) * (value(t) / float(v[0])) ** 2 == pytest.approx(float(v[2]))  # noqa: E731
    elif name == "letter":  # Put the answer in for the second derivative.
        left = lines[0].split("=")[0].replace("y''", "z").replace("y'", "v")
        ok = lambda t: all(abs(value(left, {"y": y, "v": w, "z": value(t, {"y": y, "v": w})})) < 1e-9 for y, w in ((1, 2), (3, -1), (-2, 5)))  # noqa: E731
    elif name == "fall":
        true = walk("Euler", lambda _, s: [s[1], v[2]], 0, [v[0], v[1]], 1, int(v[3]))[-1][0]
    elif name == "final":
        ok = lambda t: abs(value(lines[0].split("=")[1], {"v": int(t)})) < 1e-9  # noqa: E731
    elif name == "state":
        true = v[0] * 2 * (2 if "flat" in plain else 3)
    elif name == "energy":
        h, n = last(lines[0]), 2 if "two" in plain else 1
        a, b = walk("Euler", lambda _, s: [s[1], -s[0]], 0, [3, 4], h, n)[-1]
        true = (a * a + b * b) / 25
    elif name in ("first", "frog"):
        push = lambda x: slope(lines[0])(x, 0)  # noqa: E731
        true = (speed_first if name == "first" else hop)(push, last(lines[1]), last(lines[2]), last(lines[3]))[0]
    elif name == "pull":
        true = 1 / (last(lines[0]) if lines else v[0]) ** 2
    elif name == "pull-at":
        (x, y), m = (Fraction(t) for t in lines[-1].strip("()").split(", ")), value(lines[0], {"r": 1})
        r = math.hypot(x, y)
        true = -m / r ** 2 * float(x) / r if "x''" in lines[1] else m / r ** 2
    elif name == "kepler":
        ok = lambda t: float(v[0]) ** 1.5 == pytest.approx(int(t)) if "How many times as long" in plain else int(t) ** 1.5 == pytest.approx(float(v[0]))  # noqa: E731
    elif name == "string":
        ok = lambda t: (v[0] == int(t) ** 2) if "You make" in plain else (int(t) == v[0] ** 2)  # noqa: E731
    elif name == "real":
        ok = lambda t: value(t) * float(v[1]) == pytest.approx(float(v[0]))  # noqa: E731
    elif name == "factor":
        true = one("Euler", slope(lines[0]), 0, 1, last(lines[1]))
    elif name == "limit":  # A little shorter fades, and a little longer grows.
        ok = lambda t: abs(one("Euler", slope(lines[0]), 0, 1, last(t) * Fraction(99, 100))) < 1 < abs(one("Euler", slope(lines[0]), 0, 1, last(t) * Fraction(101, 100))) if value(t) > 0 else False  # noqa: E731
    elif name == "back":
        true = back(-slope(lines[0])(0, 1), 0, 1, last(lines[1]))
    elif name == "goal":
        y = last(lines[1])
        ok = lambda t: value(t) == pytest.approx(float(y) + value(lines[0].split("=")[1], {"y": value(t)}))  # noqa: E731
    elif name == "animals":
        ok = lambda t: abs(value(lines[2].split("=")[1], {"x": 7, "y": int(t)} if "The hares follow" in plain else {"x": int(t), "y": 7})) < 1e-9  # noqa: E731
    elif name == "meet":
        true = slope(lines[0])(*v)
    elif name == "spread":
        true = v[0] * v[1]
    elif name == "herd":
        r = last(lines[0])
        ok = lambda t: r * (int(t) if "turns" in plain else 100 - int(t)) == 100  # noqa: E731
    elif name == "ill":
        b, g = map(Fraction, re.findall(r"0\.\d", lines[2]))
        true = walk("Euler", ill(b, g), 0, [last(lines[3]), last(lines[4])], 1, 1)[1][1]
    elif name == "heat":
        true = rod([v[1], v[0], v[2]], last(lines[0]))[1]
    elif name == "line":
        a, b, n, k = v[:4]
        line = [a + (b - a) * j / (n + 1) for j in range(int(n) + 2)]
        true = line[int(k)]
        assert all(abs(x - y) < 1e-9 for x, y in zip(rod(line, Fraction(1, 4)), line))
    elif name == "closer":
        ok = lambda t: int(t) * Fraction(1, int(v[0])) ** (3 if "work" in plain else 2) == 1  # noqa: E731
    elif name == "chaos":
        true = chaos(v[-1])
    elif name == "time":
        digits = len(str(v[2])) - 1 if "Now" in plain else int(re.search(r"-(\d)", lines[0])[1])
        ok = lambda t: int(t) == v[1] * digits  # noqa: E731
    elif name == "which":
        best = {"The leapfrog": ("no energy", "moons"), "A backward": ("explode", "thin foil"), "Steps that": ("drifts", "in a flash"), "The Runge": ("calm air", "cools down")}
        ok = lambda t: any(t.startswith(w) and any(s in prompt for s in signs) for w, signs in best.items())  # noqa: E731
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: abs(value(t) - float(true)) < 1e-9 * max(1, abs(float(true))))
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good)
    if asked and "accept" in asked:
        assert judge(typed(f"$`{choices[q['answer']]}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def check_families(kind: str, q: dict, asked: dict | None) -> None:
    """A question about sequences of functions, answered again with large numbers, many places and thin strips."""
    from . import test_family_lessons as fa
    from . import test_strict_lessons as st
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    tex = re.findall(r"\$`(.+?)`\$", prompt)
    rule = lambda t: lambda n, x=0: float(value(t, {"n": n, "x": x}))  # noqa: E731
    exact = lambda t, **at: Fraction(value(t, at)).limit_denominator(10 ** 8)  # noqa: E731
    after = lambda t: t.split("=", 1)[1].strip()  # noqa: E731
    last = lambda t: exact(re.search(r", (.+)\]", t)[1])  # noqa: E731
    first = lambda good: (lambda t: good(int(t)) and not good(int(t) - 1))  # noqa: E731
    near = lambda v, room=1e-6: (lambda t: abs(float(value(t)) - float(v)) < room * max(1, abs(v)))  # noqa: E731
    ends, ok, true = (0, 1), None, None
    if m := re.search(r"\[(-?\d+), (-?\d+)\]", prompt):
        ends = int(m[1]), int(m[2])
    edge = [10.0 ** -k for k in (*range(1, 5), *range(20, 300, 40))]
    places = sorted({0.0, 1.0, *(i / 50 for i in range(51)), 1 / 300, 1 / 600, 1 / 1200, *edge, *(1 - x for x in edge)})

    if name in ("power", "over"):
        true = round(rule(tex[0])(10 ** 9, float(exact(after(tex[1])))), 5)
    elif name == "e":
        ok = near(math.log(rule(tex[0])(10 ** 6, float(after(tex[2])))), 1e-3)
    elif name in ("where", "slow", "from", "wave"):
        f, below, t = tex[1], float(exact(tex[2])), tex[3] if len(tex) > 3 else ""
        if name == "wave":
            f = re.sub(r"\\(sin|cos)\(nx\)", "1", re.sub(r"(\d)\\(sin|cos)\(nx\)", r"\1", f))
        at = {"where": 0, "slow": 0, "from": ends[1], "wave": 0}[name] or (float(exact(after(t))) if "=" in t else 0)
        ok = first(lambda n: rule(f)(n, at) < below * (1 - 1e-12))
    elif name in ("even", "uneven"):
        def apart(t):
            f = {r"\sqrt[n]{x}": lambda n, x: x ** (1 / n), r"\arctan(nx)": lambda n, x: math.atan(n * x)}.get(t, rule(t))
            return max(abs(f(300, x) - f(1200, x)) for x in places)
        ok = lambda t: (apart(t) < 0.1) == (name == "even")  # noqa: E731
    elif name == "line":
        f = rule(after(tex[1]))
        true = max(abs(f(0, x)) for x in range(ends[0], ends[1] + 1))
    elif name == "apart":
        true = Fraction(max(abs(Fraction(x, 2) ** 2 - Fraction(x, 2) * ends[1]) for x in range(2 * ends[1] + 1)))
    elif name == "top":
        f = rule(tex[1] if "At which" in prompt else tex[0])
        best = max((*(1 / k for k in range(1, 40)), *(k / 100 for k in range(1, 100))), key=lambda x: f(0, x))
        ok = near(best, 1e-3) if "At which" in prompt else near(f(0, best))
    elif name == "bump":
        f, n = rule(tex[0]), int(after(tex[2]))
        true = max(f(n, x / n / 4) for x in range(4 * n + 1))
    elif name == "detour":
        a, b = (int(after(t)) for t in tex[:2])
        sizes = [abs(x + y) for x in (a, -a) for y in (b, -b)]
        true = max(sizes) if "largest" in prompt else min(sizes)
    elif name == "far-power":
        true = exact(tex[0], x=last(tex[1]))
    elif name == "area":
        inside = re.search(r"\} \((.+)\)", tex[0])[1]
        high = int(re.search(r"\^\{(\d+)\}", tex[0])[1])
        ok = near(st.area(lambda x: rule(inside)(10 ** 9, x), 0, high, 20), 1e-6)
    elif name == "block":
        true = exact(tex[1], n=10) * exact(tex[2], n=10)
    elif name == "off":
        true = exact(after(tex[0])) * (ends[1] - ends[0])
    elif name == "slopes":
        slope, start = rule(tex[0].split(r"\to")[1]), int(tex[2].split(r"\to")[1])
        ok = near(start + st.area(lambda x: slope(0, x), 0, ends[1], 20))
    elif name == "corner":
        f, n = rule(tex[0]), int(after(tex[2]))
        ok = near(max(f(n, x / 50) - abs(x / 50) for x in range(-100, 101)))
    elif name == "steep":
        f, n = rule(after(tex[0])), int(re.search(r"\d+", tex[1])[0])
        ok = near((f(n, 1e-7) - f(n, -1e-7)) / 2e-7)
    elif name in ("roof", "roof-power"):
        f, n = rule(tex[1]), int(after(tex[-1]))
        spots = [ends[1], -ends[1]] if name == "roof-power" else [math.pi * k / c / n / 2 for c in range(1, 10) for k in range(-2, 3)]
        ok = near(max(abs(f(n, x)) for x in spots))
    elif name == "test":
        def works(t):
            roof = lambda n: max(abs(rule(t)(n, x / 20)) for x in range(-20, 21))  # noqa: E731
            return roof(80) < roof(20) / 10
        ok = lambda t: works(t) == ("work?" in prompt)  # noqa: E731
    elif name == "enough":
        ok = first(lambda k: k and exact(tex[2], N=k) <= exact(tex[4]))
    elif name in ("radius", "even-powers", "scaled"):
        if name == "scaled":
            inside = re.search(r"a_n \((.+)\)\^n", tex[1])[1]
            ok = near(int(re.search(r"radius (\d+)", prompt)[1]) / rule(inside)(0, 1))
        else:
            term = lambda n: value(tex[0].replace(r"\sum", ""), {"n": n, "x": 1})  # noqa: E731
            size = (float(Fraction(term(41)) / Fraction(term(40))) / (41 / 40) ** int((re.search(r"n\^(\d) ", tex[0]) or [0, 1 if r"n \cdot" in tex[0] else 0])[1]))
            ok = near(size ** (-0.5 if name == "even-powers" else -1))
    elif name == "sure":
        at = int(after(tex[1]))
        true = sum(abs(x) < abs(at) or x == at for x in range(-40, 41))
    elif name == "sum":
        x = float(exact(re.search(r"n \((.+?)\)\^", tex[0])[1]))
        ok = near(sum(n * x ** (n - ("n - 1" in tex[0])) for n in range(1, 2000)))
    elif name in ("factor", "down"):
        given, k = int(tex[-2] if "What's $`f^" in prompt else after(tex[0]) if name == "factor" else tex[3] if "integrate" in prompt else tex[2]), int(re.search(r"\^\{?\(?(\d+)", prompt)[1])
        if name == "factor":
            true = Fraction(given) * math.factorial(k) if "What's $`f^" in prompt else Fraction(given, math.factorial(k))
        else:
            k = int(re.search(r"\d+", tex[1])[0]) if "integrate" in prompt and "^" in tex[1] else 1 if "integrate" in prompt else k
            true = Fraction(given, k + 1) if "integrate" in prompt else given * k
    elif name == "law":
        a, b = (math.log(int(after(t))) for t in tex[:2])
        ok = near(math.exp({"a + b": a + b, "a - b": a - b, "2a - b": 2 * a - b}[tex[2][2:-1]]))
    elif name == "grow":
        k, m = round(value(after(tex[0]), {"f": 1})), int(tex[2][2:])
        terms = [Fraction(int(after(tex[1])))]
        for n in range(m):
            terms.append(terms[-1] * k / (n + 1))
        true = terms[m]
    elif name == "at-ln":
        ok = near(int(after(tex[1])) * math.exp(math.log(int(re.search(r"ln\((\d+)\)", tex[2])[1]))))
    elif name == "other":
        a = math.asin(exact(after(tex[0])))
        ok = near({"C(a)": math.cos(a), "S(2a)": math.sin(2 * a), "C(2a)": math.cos(2 * a)}[tex[-1]])
    elif name == "mix":
        a, b, x = int(after(tex[1])), int(after(tex[2])), float(value(tex[3][2:-1]))
        true = round(a * math.cos(x) + b * math.sin(x), 6)
    elif name == "waves":
        k, m = int(tex[0][2:]), round(value(tex[1][2:-1], {"x": 1}))
        ok = near(Fraction((-1) ** (k // 2) * m ** k, math.factorial(k)))
    elif name == "flat":
        ok = lambda t: abs(rule(t)(0, 1e-2)) < 1e-300  # noqa: E731
    elif name == "pudding":
        ok = near(fa.pudding(exact(after(tex[0]))), 1e-9)
    elif name == "rest-zigzag":
        n = int((re.search(r"first (\d)", prompt) or [0, 1])[1])
        true = sum(Fraction(1, 2 ** (k + 1)) for k in range(n, n + 60))
    elif name == "coins":
        n, x = int(re.search(r"\d+", tex[2])[0]), exact(tex[2].split("(", 1)[1][:-1])
        true = fa.coins(lambda t: t * t, n, x)
    elif name == "coins-off":
        ok = first(lambda n: n and fa.coins(lambda t: t * t, n, Fraction(1, 2)) - Fraction(1, 4) <= exact(tex[3]))
    elif name == "shrink":
        f = rule(after(tex[3]))
        ok = near((f(0, ends[1]) - f(0, ends[1] - 1e-5)) / 1e-5, 1e-4)
    elif name == "stays":
        ok = near(fa.stays(lambda x: rule(after(tex[0]))(0, x), 1.0), 1e-5)
    elif name == "rounds":
        far = int(re.search(r"most (\d+)", prompt)[1])
        ok = first(lambda n: far * exact(tex[0]) ** n < exact(tex[1]))
    elif name == "first":
        start, at = int(after(tex[1])), int(after(tex[2]))
        ok = near(start + st.area(lambda x: float(value(after(tex[0]), {"x": x, "y": start})), 0, at, 20))
    elif name == "dream":
        n, k = int((re.search(r"x\^(\d)\(", tex[0]) or [0, 1])[1]), int((re.search(r"\)\)?\^(\d)", tex[0]) or [0, 1])[1])
        ok = near(st.area(lambda u: u ** k * math.exp(-(n + 1) * u), 0, 20, 400), 1e-5)
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: abs(float(value(t)) - float(true)) < 1e-9)
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good, true)
    if asked and "accept" in asked:
        assert judge(typed(f"$`{choices[q['answer']]}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def check_strict(kind: str, q: dict, asked: dict | None) -> None:
    """A question about slopes and areas with proof, answered again with points close by and thin strips."""
    from . import test_strict_lessons as st
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    tex = re.findall(r"\$`(.+?)`\$", prompt)
    v = [int(x) for x in re.findall(r"-?\d+", prompt)]
    given = {m[0].strip(): m[1].strip() for m in (t.split("=", 1) for t in tex if "=" in t)}
    rule = lambda t, x="x": lambda at: float(value(t, {x: at}))  # noqa: E731
    exact = lambda t: Fraction(value(t)).limit_denominator(10 ** 6)  # noqa: E731
    said = lambda t: int(re.search(rf"{t} = (-?\d+)", prompt.replace("(", "<").replace(")", ">"))[1])  # noqa: E731
    ends = [int(x) for x in re.search(r"\[(-?\d+), (-?\d+)\]", prompt).groups()] if re.search(r"\[(-?\d+), (-?\d+)\]", prompt) else None
    ok = true = None

    if name == "line":
        a, b = (int(t.split("=")[1]) for t in tex[1:3])
        true = Fraction(b * b - a * a, b - a)
    elif name == "side":
        true = round(st.slope(rule(tex[0]), int(tex[1]), 1 if "right?" in prompt else -1), 5)
    elif name == "corner":
        true = round(st.slope(rule(tex[0]), 0, 1) - st.slope(rule(tex[0]), 0, -1), 5)
    elif name == "glue":
        p = int(tex[1].split("le")[1])
        m = round(st.slope(lambda x: x * x, p), 6)
        true = m if tex[3] == "a" else p * p - m * p
    elif name == "glue-down":
        p, line = int(tex[1].split("le")[1]), rule(tex[2].split("=")[1])
        true = Fraction(round(line(1) - line(0)), 2 * p)
    elif name == "rest":
        a, h = int(tex[1].split("=")[1]), exact(tex[2])
        true = (a + h) ** 2 - a * a - 2 * a * h
    elif name == "kind":
        ok = lambda t: t == st.kind_of_slope(st.with_roots(tex[0]))  # noqa: E731
    elif name == "which":
        word = re.search(r"has (an? .+?) at 0", prompt)[1]
        ok = lambda t: st.kind_of_slope(st.with_roots(t)) == word  # noqa: E731
    elif name in ("product", "quotient"):
        a, b, c, d = v[1], v[3], v[5], v[7]
        f, g = (lambda x: a + b * x), (lambda x: c + d * x)
        true = round(st.slope(lambda x: f(x) * g(x) if name == "product" else f(x) / g(x), 0), 7)
        ok = lambda t: float(value(t)) == pytest.approx(true, abs=1e-6)  # noqa: E731
    elif name == "chain":
        inside, first, right, _ = v[1], v[3], v[5], v[7]
        true = round(st.slope(lambda x: right * (inside + first * x - inside), 0), 6)
    elif name in ("inverse", "root"):
        f = rule(given["f(x)"]) if name == "inverse" else rule(tex[1])
        at = int(tex[-1])
        a = next(k for k in range(0, 60) if round(f(k)) == at)
        ok = lambda t: float(value(t)) == pytest.approx(1 / st.slope(f, a), rel=1e-6)  # noqa: E731
    elif name in ("level", "level-cubic"):
        f = rule(given["f(x)"])
        low, high = (0 if name == "level-cubic" else int(tex[1])), float(value(tex[-1]))
        assert f(low) == pytest.approx(f(high), abs=1e-9)
        ok = lambda t: low < float(value(t)) < high and abs(st.slope(f, float(value(t)))) < 1e-6  # noqa: E731
    elif name == "zeros":
        true = v[0] + 1 if "at most?" in prompt else v[0] - 1
    elif name == "zeros-twice":
        true = len(range(v[1], v[0]))
    elif name in ("mean-square", "mean-over", "mean-root"):
        a, b, f = int(tex[0]), int(tex[1]), rule(tex[2])
        average = (f(b) - f(a)) / (b - a)
        ok = lambda t: a < (c := float(value(t))) < b and (f(c + 1e-4) - f(c - 1e-4)) / 2e-4 == pytest.approx(average, rel=1e-5, abs=1e-12)  # noqa: E731
    elif name == "cauchy":
        f, g = rule(tex[1]), rule(tex[2])
        ok = lambda t: 0 < (c := float(value(t))) < ends[1] and st.slope(f, c) / st.slope(g, c) == pytest.approx(f(ends[1]) / g(ends[1]), rel=1e-6)  # noqa: E731
    elif name == "bound":
        a, y, low, high, b = v[0], v[1], v[2], v[3], v[4]
        true = y + (high if "largest" in prompt else low) * (b - a)
    elif name == "speed":
        true = Fraction(v[0] * 60, v[1])
    elif name == "same-slope":
        true = said("f<" + tex[-1][2:-1] + ">") - said("f<0>") + said("g<0>")
    elif name == "rising":
        rises = lambda k: all(value(tex[1], {"x": x / 4 + 0.01, "k": k}) >= value(tex[1], {"x": x / 4, "k": k}) for x in range(-8, 60))  # noqa: E731
        ok = lambda t: rises(int(t) + 0.05) and not rises(int(t) - 0.05)  # noqa: E731
    elif name == "whole-slopes":
        true = len(range(said("f'<0>"), said("f'<1>") + 1))
    elif name == "where":
        ok = lambda t: round(st.slope(rule(tex[0]), int(t)), 5) == int(tex[1])  # noqa: E731
    elif name in ("hospital", "trap"):
        f, at = rule(tex[0]), 1 if name == "hospital" else 0
        true = Fraction((f(at + 1e-4) + f(at - 1e-4)) / 2).limit_denominator(60)
    elif name == "in-between":
        p, x = int(re.search(r"x\^(\d)", prompt)[1]), int(given["x"])
        ok = lambda t: math.factorial(p) * exact(t) * Fraction(x) ** (p - 1) / math.factorial(p - 1) == x ** p  # noqa: E731
    elif name == "rest-bound":
        n, h = int(tex[1]), exact(tex[2].split("=")[1])
        true = h ** (n + 1) / math.factorial(n + 1)
    elif name == "sums":
        low, high = st.sums(lambda x: x * x, [int(x) for x in tex[2].split(",")])
        true = low if "lower" in prompt else high
    elif name == "gap":
        f, n = rule(tex[0]), int(tex[2])
        low, high = st.sums(lambda x: exact(str(round(f(1)))) * x, st.even(0, ends[1], n))
        true = high - low
    elif name == "pieces":
        k = round(rule(tex[0])(1))
        ok = lambda t: Fraction(k * ends[1] ** 2, int(t)) < exact(tex[2]) <= Fraction(k * ends[1] ** 2, int(t) - 1)  # noqa: E731
    elif name == "swing":
        true = (ends[1] - ends[0]) * exact(tex[2])
    elif name == "own-places":
        cuts, tags = ([int(x) for x in t.split(",")] for t in tex[1:3])
        true = sum((b - a) * t * t for a, b, t in zip(cuts, cuts[1:], tags))
    elif name == "one-point":
        ok = lambda t: exact(t) * int(tex[1]) == exact(tex[2])  # noqa: E731
    elif name == "has-area":
        ok = lambda t: not any(w in t for w in ("Dirichlet", "at the fractions", r"\frac{1}{x}", r"\sqrt{x}"))  # noqa: E731
    elif name == "log-sum":
        low, high = st.sums(lambda x: 1 / Fraction(x), list(range(ends[0], ends[1] + 1)))
        true = low if "lower" in prompt else high
    elif name == "steps":
        a, p, b, to = int(tex[1]), int(tex[2]), int(tex[3]), int(re.search(r"\^\{(\d+)\}", tex[4])[1])
        true = sum(a if x < p else b for x in range(to))
    elif name == "split":
        true = int(tex[0].split("=")[1]) - int(tex[1].split("=")[1])
    elif name == "size":
        true = int(tex[0].split("le")[1]) * (ends[1] - ends[0])
    elif name == "average":
        true = Fraction(st.area(rule(tex[0]), 0, ends[1], 50) / ends[1]).limit_denominator(9)
    elif name in ("growing", "growing-chain"):
        low, high, inside = re.search(r"\\int_\{(.+?)\}\^\{(.+?)\} \((.+)\)", tex[0]).groups()
        at = int(re.search(r"\((\d+)\)", tex[1])[1])
        end = lambda t, x: float(value(t, {"x": x}))  # noqa: E731
        true = round(st.slope(lambda x: st.area(rule(inside, "t"), end(low, x), end(high, x), 20), at), 4)
    elif name == "two-values":
        true = said(f"G<{ends[1]}>") - said(f"G<{ends[0]}>")
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: abs(float(value(t)) - float(true)) < 1e-9)
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good, true)
    if asked and "accept" in asked:
        assert judge(typed(f"$`{choices[q['answer']]}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def check_gaps(kind: str, q: dict, asked: dict | None) -> None:
    """A question about continuity, answered again by trying many places."""
    from . import test_gap_lessons as gap
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    tex = re.findall(r"\$`(.+?)`\$", prompt)
    v = [int(x) for x in re.findall(r"-?\d+", prompt)]
    near = lambda x, most=2000: Fraction(x).limit_denominator(most)  # noqa: E731
    read = lambda t: near(value(t), 20000)  # noqa: E731
    given = {m[0].strip(): m[1].strip() for m in (t.split("=", 1) for t in tex if "=" in t)}
    rule = lambda t: lambda x: float(value(t, {"x": x}))  # noqa: E731
    eps = float(value(given[r"\varepsilon"])) if r"\varepsilon" in given and name != "sign" else None
    ok = true = None

    if name in ("line-delta", "root-delta", "over-delta"):
        at = float(value(given["a"])) if "a" in given else 3.0
        size = gap.largest_delta(rule(given["f(x)"]), at, eps)
        ok = lambda t: float(value(t)) == pytest.approx(size, rel=1e-6)  # noqa: E731
    elif name == "line-reach":
        f, d = rule(given["f(x)"]), float(value(tex[1]))
        true = near(max(abs(f(3 + d * k / 50) - f(3)) for k in range(-50, 51)))
    elif name == "factor":
        a, b = v[1], v[2] if len(v) > 2 else 0
        true = max(abs(a + b + k / 10) for k in range(-10, 11))
    elif name == "square-delta":
        a = int(given["a"])
        ok = lambda t: (d := float(value(t))) < 1 and d * (2 * a + 1) == pytest.approx(eps) and gap.largest_delta(lambda x: x * x, a, eps) >= d  # noqa: E731
    elif name == "both-sides":
        true = min(read(t.split("=")[1]) for t in tex[1:3])
    elif name == "hole":
        true = round(rule(tex[0])(float(tex[1]) + 1e-6), 3)
    elif name in ("one-side", "jump-size"):
        f = lambda way: round(rule(tex[0])(way * 1e-9), 3)  # noqa: E731
        true = f(1) - f(-1) if name == "jump-size" else f(1 if "the right?" in prompt else -1)
    elif name in ("glue", "glue-factor"):
        left, right, a = tex[0].split("=")[1], tex[2].split("=")[1], int(tex[1].split("le")[1])
        ok = lambda t: float(value(left, {"x": a, "c": value(t)})) == pytest.approx(float(value(right, {"x": a})))  # noqa: E731
    elif name == "kind":
        ok = lambda t: t == gap.kind(rule(tex[0]))  # noqa: E731
    elif name == "which-gap":
        word = re.search(r"has (a .+?) at 0", prompt)[1]
        ok = lambda t: gap.kind(rule(t)) == word  # noqa: E731
    elif name in ("inside", "swings"):
        n = 10 ** 6
        x = float(value(given["x_n"], {"n": n})) if name == "inside" else 1 / math.fmod(1 / float(value(given["x_n"], {"n": 10})), 2 * math.pi) if "+" in given["x_n"] else 1 / (2 * math.pi)
        true = round(rule(given["f(x)"])(x), 3)
    elif name == "recipe":
        x, c = 1.0, int(re.search(r"x_n \+ (\d+)", prompt)[1])
        for _ in range(200):
            x = math.sqrt(x + c)
        true = round(x, 6)
    elif name == "sign":
        y = read(tex[1].split("=")[1])
        true = y - read(given[r"\varepsilon"])
    elif name == "thomae":
        true = Fraction(1, read(tex[0]).denominator)
    elif name == "thomae-count":
        n = read(tex[0]).denominator
        true = len({Fraction(p, k) for k in range(1, n + 1) for p in range(k + 1)})
    elif name == "thomae-delta":
        true = min(d for k in range(1, v[-1] + 1) for p in range(k + 1) if (d := abs(Fraction(p, k) - Fraction(1, 2))))
    elif name == "stairs":
        true = gap.stairs(Fraction(int(tex[0][2:], 3), 3 ** (len(tex[0]) - 2)))
    elif name == "set-kind":
        ok = lambda t: t == {(1, 0): "open", (0, 1): "closed", (0, 0): "neither of them"}[gap.open_closed(tex[0])[:2]]  # noqa: E731
    elif name == "compact":
        ok = lambda t: gap.open_closed(t)[1:] == (1, 1)  # noqa: E731
    elif name == "room":
        x, (a, b) = read(tex[0].split("=")[1]), (int(n) for n in re.findall(r"-?\d+", tex[1]))
        true = min(x - a, b - x)
    elif name == "pieces":
        size, w = read(tex[0]), int(re.findall(r"\d+", tex[1])[1])
        true = next(n for n in range(1, 99) if n * size > w)
    elif name == "halving":
        a, b = (Fraction(x) for x in re.findall(r"\d+", tex[1]))
        f = rule(tex[0])
        for _ in range(2):
            m = (a + b) / 2
            a, b = (m, b) if f(float(m)) <= 0 else (a, m)
        true = a if "left end" in prompt else b
    elif name == "cuts":
        w, small, true = read(tex[0]), read(tex[1]), 0
        while w >= small:
            w, true = w / 2, true + 1
    elif name == "heights":
        p, r = (int(t.split("=")[1]) for t in tex[2:4])
        true = len(range(min(p, r), max(p, r) + 1))
    elif name == "zero":
        ok = lambda t: gap.has_sure_zero(rule(t))  # noqa: E731
    elif name in ("highest", "spread"):
        f, b = rule(tex[0]), int(re.findall(r"\d+", tex[1])[1])
        ys = [f(b * k / 504) for k in range(505)]
        true = near(max(ys) - (min(ys) if name == "spread" else 0), 4)
    elif name in ("steepest", "steepest-over"):
        f, (a, b) = rule(given["f(x)"]), (int(n) for n in re.findall(r"\d+", tex[-1]))
        true = near(max(abs(f(x + 1e-6) - f(x)) / 1e-6 for x in (a, b - 1e-6)), 40)
    elif name == "one-delta":
        c = int(re.findall(r"\d+", tex[0])[1])
        ok = lambda t: (d := float(value(t))) * 2 * c == pytest.approx(eps) and abs(c ** 2 - (c - d) ** 2) < eps  # noqa: E731
    elif name == "furthest":
        size = int(given["L"])
        at, y, to = (int(x) for x in (re.search(r"f\((-?\d+)\) = (-?\d+)", prompt)[1], re.search(r"f\((-?\d+)\) = (-?\d+)", prompt)[2], re.search(r"that \$`f\((-?\d+)\)", prompt)[1]))
        true = y + (1 if "largest" in prompt else -1) * size * abs(to - at)
    elif name == "uniform":
        ok = lambda t: gap.is_uniform(*t.split(r" \text{ on } "))  # noqa: E731
    elif name == "root-all":
        true = near(eps * eps, 1000)
    elif name == "way-back":
        f, y = rule(given["f(x)"]), int(re.search(r"\((-?\d+)\)`", prompt)[1])
        true = next(k for k in range(-9, 10) if f(k) == y)
    elif name in ("stay-line", "stay-square", "stay-root"):
        g = rule(given["g(x)"])
        if name == "stay-line":
            ok = lambda t: g(float(value(t))) == pytest.approx(float(value(t)))  # noqa: E731
        if name == "stay-square":
            first, second = [k for k in range(1, 40) if g(k) == k]
            true = first if "smaller" in prompt else second
        elif name == "stay-root":
            ok = lambda t: value(t) > 0 and g(float(value(t))) == pytest.approx(float(value(t)))  # noqa: E731
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: abs(float(value(t)) - float(true)) < 1e-9)
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good, true)
    if asked and "accept" in asked:
        assert judge(typed(f"$`{choices[q['answer']]}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def check_sums(kind: str, q: dict, asked: dict | None) -> None:
    """A question about infinite sums, answered again by adding up many terms."""
    from . import test_total_lessons as add
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    tex = re.findall(r"\$`(.+?)`\$", prompt)
    v = [int(x) for x in re.findall(r"-?\d+", prompt)]
    read = lambda t: Fraction(value(t)).limit_denominator(10 ** 6)  # noqa: E731
    near = lambda x, most=400: Fraction(x).limit_denominator(most)  # noqa: E731
    rule = lambda t: lambda n: value(t, {"n": Fraction(n)})  # noqa: E731
    ok = true = None

    def series(t: str) -> tuple:
        start, body = re.fullmatch(r"\\sum_\{n=(\d)\}\^\{\\infty\} (.+)", t).groups()
        return int(start), body

    def geometric(t: str, most: int = 90) -> float:
        start, body = series(t)
        return sum(float(value(body, {"n": n})) for n in range(start, start + most))

    if name == "partial":
        true = near(sum(rule(tex[0].split("=")[1])(n) for n in range(1, v[-2] + 1)))
    elif name == "from-partials":
        true = round(float(value(tex[0].split("=")[1], {"N": 10 ** 7})))
    elif name == "back":
        s, k = tex[0].split("=")[1], int(tex[1].split("_")[1])
        true = near(value(s, {"N": k}) - value(s, {"N": k - 1}))
    elif name in ("geo", "geo-later"):
        true = near(geometric(tex[0], 330), 100)
    elif name == "square-geo":
        true = near(geometric(tex[0], 500), 100)
    elif name in ("tele", "tele-gap"):
        start, body = series(tex[0])
        c, g = (int(x) for x in re.fullmatch(r"\\frac\{(\d+)\}\{n\(n \+ (\d)\)\}", body).groups())
        true = near(add.slow(lambda n: c / (n * (n + g)), start, 2000) + c / (2000 + (g + 1) / 2), 100)
    elif name == "tele-limit":
        first, last = (int(t.replace(r"\to", "=").split("=")[1]) for t in tex[1:3])
        b = lambda n: last + Fraction(first - last, n)  # noqa: E731
        up = tex[0] == "a_n = b_{n + 1} - b_n"
        true = round(sum(b(n + 1) - b(n) if up else b(n) - b(n + 1) for n in range(1, 400)))
    elif name == "tele-partial":
        true = near(sum(rule(series(tex[0])[1])(n) for n in range(1, v[0] + 1)))
    elif name in ("fine", "bad"):
        ok = lambda t: add.settles(lambda n: add.term(t, n)) == (name == "fine")  # noqa: E731
    elif name == "border":
        top, low = re.fullmatch(r"\\frac\{(1|n|n\^\d)\}\{n\^\{?(\d?)p\}?\}", series(tex[0])[1]).groups()
        up = {"1": 0, "n": 1}.get(top) if top in ("1", "n") else int(top[2:])
        # just above it, 2^k a(2^k) shrinks, and just below it, it grows
        ok = lambda t: all((1 + up - int(low or 1) * (float(value(t)) + d) < 0) == (d > 0) for d in (1e-6, -1e-6))  # noqa: E731
    elif name == "terms":
        true = near(float(value(series(tex[0])[1], {"n": 10 ** 7})), 9)
    elif name == "blocks":
        true = next(k for k in range(99) if 1 + Fraction(k, 2) >= v[-1])
        assert all(sum(Fraction(1, n) for n in range(2 ** k // 2 + 1, 2 ** k + 1)) >= Fraction(1, 2) for k in range(1, 9))
    elif name == "condense":
        a = rule(tex[0].split("=")[1])
        true, = {near(2 * a(2 ** (k + 1)) / a(2 ** k)) for k in range(1, 6)}
    elif name == "ratio":
        a = tex[0].split("= ")[1].replace("(-1)^n ", "")
        true = near(math.exp(add.log_term(a, 10 ** 6 + 1) - add.log_term(a, 10 ** 6)), 9)
    elif name == "factorial":
        n = int(re.search(r"\{(\d+)\}\}$", tex[1])[1])
        c = int(re.search(r"\{(\d+)\^n\}", tex[0])[1])
        true = Fraction(c ** (n + 1), math.factorial(n + 1)) / Fraction(c ** n, math.factorial(n))
    elif name == "root":
        true = near(float(value(re.search(r"\\left\((.+)\\right\)", tex[0])[1], {"n": 10 ** 7})), 10)
    elif name == "largest":
        rows = [rule(t.split("=")[1]) for t in tex[:2]]
        true = near(max(float(rows[n % 2](n)) ** (1 / n) for n in range(30, 34)), 20)
    elif name == "jumpy":
        a, b = (read(t) for t in tex[1:3])
        true = near((float(a) ** 100 * float(b) ** 100) ** (1 / 200), 20)
    elif name == "ceiling":
        share = {"half": 2, "a third": 3, "a quarter": 4, "a fifth": 5}[re.search(r"at most (half|a \w+)", prompt)[1]]
        true = near(sum(int(tex[0].split("=")[1]) / share ** k for k in range(80)), 9)
    elif name == "radius":
        body = series(tex[0])[1]
        size = lambda x: add.ratio(lambda n: float(value(body, {"n": n, "x": x})))  # noqa: E731
        ok = lambda t: size(float(value(t)) * 0.94) < 1 < size(float(value(t)) * 1.06)  # noqa: E731
    elif name in ("alt-error", "alt-odd"):
        row = [abs(read(t)) for t in re.split(" [+-] ", tex[0])[:4]]
        n = int(re.search(r"first (\d+) terms", prompt)[1])
        if name == "alt-odd":
            a = lambda k: row[0] / (2 * k - 1)  # noqa: E731
        else:
            p = round(math.log2(row[1].denominator))
            a = lambda k: Fraction(1, k ** p)  # noqa: E731
        assert [a(k) for k in range(1, 5)] == row
        true = a(n + 1)
        rest = abs(sum((-1) ** k * float(a(k)) for k in range(n + 1, 4000)))
        assert true / 3 < rest < true
    elif name == "alt-terms":
        a, most = series(tex[0])[1], read(tex[1])
        true = next(n for n in range(0, 2000) if abs(value(a, {"n": n + 1})) <= float(most) + 1e-12)
    elif name in ("signs-only", "signs-free"):
        def ok(t):
            falls = add.term(t, 10 ** 8) < 1e-3 and all(add.term(t, n + 1) < add.term(t, n) for n in range(5, 40))
            return falls and add.settles(lambda n: add.term(t, n)) == (name == "signs-free")
    elif name == "piles":
        a, b = (int(x) for x in (v[-2:] if "What's" in prompt else [t.split("=")[1] for t in tex[:2]]))
        true = a - b if "What's" in prompt else next(p for p in range(99) if 2 * p == a + b)
    elif name == "greedy":
        goal, now = (Fraction(x) for x in re.findall(r"\d+\.\d+|(?<=about )\d+|(?<=goes to )\d+", prompt))
        up, down = (int(x) for x in re.search(r"used (\d+) positive and (\d+) negative", prompt).groups())
        have = sum(Fraction(1, 2 * k - 1) for k in range(1, up + 1)) - sum(Fraction(1, 2 * k) for k in range(1, down + 1))
        assert abs(have - now) <= Fraction(1, 200) + Fraction(1, 10 ** 9)
        true = Fraction(1, 2 * up + 1) if now <= goal else Fraction(-1, 2 * down + 2)
    elif name == "reorder":
        p, m = (int(x) for x in re.search(r"take (\d+) positive and (\d+) negative", prompt).groups())
        true = near(math.exp(add.shuffled(p, m)), 15)
    elif name == "cauchy":
        a, b = ([int(x) for x in re.findall(r"= (-?\d+)", t)] for t in tex[:2])
        true = add.product(a, b)[2]
    elif name == "product":
        a, b = ([float(value(series(t)[1], {"n": n})) for n in range(80)] for t in tex[:2])
        true = near(sum(add.product(a, b)), 64)
    elif name == "table":
        p, m = (int(x) for x in re.findall(r"(\d)\^[ij]", tex[0]))
        true = near(sum(1 / (p ** i * m ** j) for i in range(1, 60) for j in range(1, 60)), 64)
    elif name in ("repeat", "mixed", "name"):
        digits = re.fullmatch(r"0\.(\d+)\\dots", tex[0])[1]
        block = digits[:2] if name == "repeat" else digits[-1]
        true = near(Fraction(digits + block * 40) / 10 ** len(digits + block * 40), 100)
    elif name in ("base", "base-three"):
        digits, base = re.match(r"0\.(\d+)", tex[0])[1], 3 if name == "base-three" else int(re.search(r"base (\d)", prompt)[1])
        true = sum(Fraction(int(d), base ** k) for k, d in enumerate(digits if name == "base-three" else digits[0] * 80, 1))
        true = near(true, 27)
    elif name == "blanket":
        k = v[-1]
        if "together. The" in prompt:
            true = read(tex[0]) / 2 ** k
        else:
            true = near(sum(value(tex[1], {"k": i}) for i in range(1, k + 1)), 10 ** 4)
    elif name == "dust":
        n = int(re.search(r"after (\d) steps|in step (\d)", prompt)[0].split()[1 if "after" in prompt else 2])
        left = lambda n: sum(b - a for a, b in add.pieces(n))  # noqa: E731
        true = left(n) if "is left" in prompt else left(n - 1) - left(n)
    elif name == "cantor":
        ok = lambda t: any(a <= read(t) <= b for a, b in add.pieces(9))  # noqa: E731
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: read(t) == true)
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good, true)
    if asked and "accept" in asked:
        assert judge(typed(f"$`{choices[q['answer']]}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def check_limits(kind: str, q: dict, asked: dict | None) -> None:
    """A question about edges and limits of sequences, answered again by looking at very many terms."""
    from . import test_nearness_lessons as near
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    tex = re.findall(r"\$`(.+?)`\$", prompt)
    v = [int(x) for x in re.findall(r"-?\d+", prompt)]
    decimals = [Fraction(x) for x in re.findall(r"\d+\.\d+|\d+", " ".join(tex))]
    ok = true = None
    clean = lambda t: t.replace(r"\sqrt[n]", r"\sqrt")  # noqa: E731

    def term(t: str):
        """The rule of a sequence. Far out, floats are good enough."""
        root = r"\sqrt[n]" in t
        return lambda n: value(clean(t), {"n": n}) if not root else float(re.search(r"\{(\d+)n\}", t)[1]) ** (1 / n) * n ** (1 / n)

    exact = lambda t, x="n": lambda n: Fraction(value(t, {x: n})).limit_denominator(10 ** 7)  # noqa: E731
    read = lambda t: Fraction(value(t)).limit_denominator(10 ** 6)  # noqa: E731
    many = [*range(1, 40), 10 ** 5, 10 ** 5 + 1]
    if name in ("sup", "inf-sum"):
        low, high = min(map(exact(tex[0]), many)), max(map(exact(tex[0]), many))
        true = low if "infimum" in prompt else Fraction(round(high))
    elif name == "square":
        x = [k for k in range(-60, 60) if exact(tex[1].split("<")[0], "x")(k) < v[-1]]
        true = max(x) + 1 if "supremum" in prompt else min(x) - 1
    elif name == "max":
        ok = lambda t: exact(t)(1) == max(map(exact(t), many))  # noqa: E731
    elif name == "mirror":
        true = max(exact(tex[3], "a")(int(t)) for t in tex[1:3])
    elif name == "dense":
        true = near.between(*decimals[:2])
    elif name == "archimedes":
        true = near.first(lambda n: decimals[0] / n < decimals[1])
    elif name == "bernoulli":
        true = 1 + (decimals[0] - 1) * decimals[1]
        assert float(decimals[0]) ** float(decimals[1]) >= true
    elif name == "hole":
        true = near.better(read(tex[-1].split("=")[1]))
    elif name == "around":
        true = sum(abs(exact(tex[1].split("|")[1], "x")(x)) < v[-1] for x in range(-99, 99))
    elif name == "detour":
        true = decimals[1] + decimals[3]
    elif name == "apart":
        true = (min if "smallest" in prompt else max)(abs(v[0] - s * v[1]) for s in (1, -1))
    elif name == "product":
        a, b, p, r = decimals
        true = a * r + b * p
    elif name in ("limit", "square-limit", "wild", "squeeze"):
        rule = term(tex[1].split(r"\le")[0] if name == "squeeze" else tex[0].split(r"\infty}")[1])
        true = Fraction(rule(10 ** 7)).limit_denominator(20)
    elif name == "distance":
        ok = lambda t: all(exact(t)(n) == abs(exact(tex[0].split("=")[1])(n) - int(tex[1])) for n in (1, 2, 5, 30))  # noqa: E731
    elif name in ("place", "wobble", "power", "square-place"):
        rule, end = exact(tex[0].split("=")[-1]), 0 if name in ("power", "square-place") else int(tex[1].split("=")[-1])
        limit = read(tex[-1].split("=")[1])
        n = int(choices[q["answer"]])
        # The distances shrink all the time, so two terms are enough.
        assert all(abs(rule(k + 1) - end) < abs(rule(k) - end) for k in range(1, 4))
        assert abs(rule(n) - end) < limit and (n == 1 or abs(rule(n - 1) - end) >= limit)
        true = n
    elif name == "generous":
        left = exact(tex[1].split(r"\le")[0])
        true = near.first(lambda c: all(left(n) <= Fraction(c, n) for n in range(1, 60)))
    elif name in ("sum", "quotient"):
        a, b = (int(t.split()[-1]) for t in tex[:2])
        true = read(tex[2].replace("a_n", f"({a})").replace("b_n", f"({b})"))
    elif name == "later":
        n = [int(x) for x in re.findall(r"n = (\d+)", prompt)]
        true = min(k for k in range(1, 500) if all(k >= x for x in n))
    elif name == "exp":
        base, power = re.fullmatch(r"\((1 [+-]) \\frac\{1\}\{n\}\)\^\{(.+)\}", tex[0]).groups()
        n = 10 ** 6
        want = (1 + (1 if "+" in base else -1) / n) ** value(power, {"n": n})
        ok = lambda t: value(t) == pytest.approx(want, rel=1e-3)  # noqa: E731
    elif name in ("straight", "rooted"):
        x = float(tex[0].split("=")[1])
        for _ in range(200):
            x = float(value(tex[1].split("=")[1].replace("x_n", "x"), {"x": x}))
        true = Fraction(x).limit_denominator(200)
    elif name == "babylon":
        true = near.newton(Fraction(v[-1]), v[0])
    elif name == "halves":
        true = near.first(lambda k: Fraction(v[0], 2 ** k) < Fraction(1, v[-1]), 0)
    elif name == "growing":
        ok = lambda t: abs(term(t)(200) - term(t)(201)) < 0.2 and abs(term(t)(200) - term(t)(300)) < 0.2 and term(t)(5) < term(t)(6)  # noqa: E731
    elif name == "e-term":
        true = (1 + Fraction(1, v[-2])) ** v[-1]
        assert tex[0] == rf"(1 + \frac{{1}}{{{v[-2]}}})^{{{v[-1]}}}"
    elif name in ("highest", "clusters"):
        k = [int(x) for x in re.findall(r"\{(\d+)\}", tex[0])][-1:] or [2]
        far = 10 ** 6
        found = sorted({round(float(value(tex[0].split("=")[-1], {"n": far + n if name == "highest" else n})), 4) + 0.0 for n in range(2 * k[0] + 2)})
        true = len(found) if name == "clusters" else round(found[-1 if "superior" in prompt else 0])
    elif name == "steps":
        some = [read(t) for t in tex[1].split(", ")[:-1]]
        assert all(b / a == some[1] / some[0] for a, b in itertools.pairwise(some))
        true = Fraction(near.steps(int(tex[0]), float(some[0]), float(some[1] / some[0]))).limit_denominator(50)
    elif name == "crowd":
        n = v[-1]
        true = max(Fraction(v[0], k) for k in range(n, n + 50))
    elif name == "middles":
        a, b = Fraction(v[0]), Fraction(v[1])
        for _ in range(80):
            a, b = b, (a + b) / 2
        true = b.limit_denominator(50)
    elif name == "no-limit":
        ok = lambda t: max(abs(term(t)(200) - term(t)(k)) for k in (201, 300)) > 0.2  # noqa: E731
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: read(t) == true)
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good, true)
    if asked and "accept" in asked:
        assert judge(typed(f"$`{choices[q['answer']]}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def check_degrees(kind: str, q: dict, asked: dict | None) -> None:
    """A question about fields, codes and equations, answered again by trying everything out, with the helpers of the lesson test."""
    from . import test_degree_lessons as deg
    from . import test_ring_lessons as ring
    name, prompt = kind[4:], q["prompt"]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    tex = re.findall(r"\$`(.+?)`\$", prompt)
    v = [int(x) for x in re.findall(r"-?\d+", prompt)]
    words = [t for t in tex if re.fullmatch(r"[01]{4,}", t)]

    def read(s: str) -> tuple:
        """The numbers of a polynomial, the constant first."""
        out: dict[int, int] = {}
        for sign, size, x, k in re.findall(r"([+-]?) ?(\d*)([xt]?)(?:\^\{?(\d+)\}?)?", s.replace(" = 0", "")):
            if size or x:
                at = int(k or 1) if x else 0
                assert at not in out
                out[at] = int(sign + (size or "1"))
        return ring.cut(out.get(i, 0) for i in range(max(out) + 1))

    ok = true = None
    poly = lambda p: lambda t: read(t) == ring.cut(p)  # noqa: E731
    power = lambda t: int(t.split("^")[0]) ** int(re.search(r"\^\{?(\d+)", t)[1])  # noqa: E731
    if name == "char":
        true = next(p for p in range(2, 99) if v[0] % p == 0)
        assert deg.is_size(v[0])
    elif name == "exists":
        ok = lambda t: deg.is_size(int(t))  # noqa: E731
    elif name == "degree":
        true = next(k for k in range(1, 20) if v[0] ** k == v[1])
    elif name == "primitive":
        true = sum(math.gcd(k, v[0] - 1) == 1 for k in range(v[0] - 1))
    elif name == "order":
        # The units are the numbers 0 to q - 2 with plus.
        n, d = v[1] - 1, v[0]
        true = sum(next(k for k in range(1, n + 1) if a * k % n == 0) == d for a in range(n))
    elif name == "exponent":
        ok = lambda t: (int(t) - v[1] - v[2]) % (v[0] - 1) == 0 and 0 <= int(t) < v[0] - 1  # noqa: E731
    elif name == "inverse":
        ok = lambda t: (int(t) + v[1]) % (v[0] - 1) == 0 and 0 <= int(t) < v[0] - 1  # noqa: E731
    elif name == "power":
        ok = poly(ring.rest(ring.power(ring.X, v[0]), read(re.search(r"/\((.+?)\)`", prompt)[1]), 2))
    elif name == "atoms":
        d, p = v
        # Each polynomial that isn't irreducible is a product of irreducible ones of smaller degrees in one way: count these products.
        count: list[int] = [0]
        for k in range(1, d + 1):
            made = [1] + [0] * k
            for size, many in enumerate(count[1:], 1):
                for _ in range(many):
                    for i in range(size, k + 1):
                        made[i] += made[i - size]
            count.append(p ** k - made[k])
        true = count[d]
    elif name == "inside":
        ok = lambda t: deg.inside(power(t), power(tex[0]))  # noqa: E731
    elif name == "fields":
        p, n = v
        true = sum(any(k * j == n for j in range(1, n + 1)) for k in range(1, n + 1))
    elif name == "largest":
        p, n, q_ = v
        true = max(p ** k for k in range(1, n) if deg.inside(p ** k, q_))
        assert p ** n == q_
    elif name == "both":
        p, n, _, a, _, b = v
        assert n % a == n % b == 0
        true = max(p ** k for k in range(1, 9) if a % k == b % k == 0)
    elif name == "twins":
        true = len({v[1] * 2 ** k % (v[0] - 1) for k in range(12)})
    elif name == "apart":
        true = sum(x != y for x, y in zip(*words, strict=True))
    elif name == "repairs":
        true = max(t for t in range(20) if 2 * t < v[0])
    elif name == "linear":
        true = 2 ** v[1] if "How many words" in prompt else next(k for k in range(20) if 2 ** k == v[1])
    elif name == "room":
        true = max(w for w in range(2 ** v[0]) if w * (v[0] + 1) <= 2 ** v[0])
    elif name == "place":
        true = deg.wrong_place(words[0])
    elif name == "encode":
        ok = lambda t: tuple(t) in deg.HAMMING and t[2] + t[4:] == words[0]  # noqa: E731
    elif name == "failing":
        fails = {int(x) for x in re.findall(r"\d+", prompt.split("checks")[1].split("fail")[0])}
        (true,) = [i for i in range(1, 16) if {c for c in (1, 2, 4, 8) if f"{i:04b}"[::-1][(1, 2, 4, 8).index(c)] == "1"} == fails]
    elif name == "data":
        true = 2 ** v[0] - 1 - v[0] if "free" in prompt else next(r for r in range(20) if 2 ** r == v[0] + 1)
    elif name == "turn":
        word = words[0]
        for _ in range(v[1]):
            word = word[-1] + word[:-1]
        ok = lambda t: t == word  # noqa: E731
    elif name == "free":
        true = v[0] - v[1]
    elif name == "letters":
        ok = poly([int(b) for b in words[0]])
    elif name == "word":
        ok = lambda t: tuple(map(int, t)) in deg.multiples((1, 1, 0, 1), 7)  # noqa: E731
    elif name == "value":
        p, a, b, c, x = v
        true = ring.at((a, b, c), x, p)
    elif name in ("lost", "wrong"):
        n, k = v
        # The largest number of mistakes that the smallest distance allows.
        true = max(t for t in range(n) if (2 if name == "wrong" else 1) * t < n - k + 1)
    elif name == "repair":
        came = [int(x) for x in tex[1].split(", ")]
        (line,) = [row for a in range(7) for b in range(7) if deg.apart(row := [(a + b * x) % 7 for x in range(5)], came) == 1]
        true = next(x for x, y in zip(line, came, strict=True) if x != y)
    elif name == "root":
        n = int(m[1]) if (m := re.search(r"\\sqrt\[(\d+)\]", tex[0])) else 2
        c = int(re.search(r"\{(\d+)\}\)", tex[0])[1])
        assert any(ring.prime(p) and c % p == 0 and c % p ** 2 for p in range(2, c + 1))
        true = deg.degree(lambda a: a, deg.turns(c, n))
    elif name in ("minimal", "two-roots"):
        roots = [deg.turns(int(c), 2) for c in re.findall(r"\\sqrt\{(\d+)\}", tex[0])]
        if name == "minimal":
            a, b = re.fullmatch(r"(-?\d+) ([+-] \d*)\\sqrt\{\d+\}", tex[0]).groups()
            b = int(b.replace(" ", "") + ("" if b[-1].isdigit() else "1"))
            want = deg.polynomial(lambda r: int(a) + b * r, *roots)
        else:
            want = deg.polynomial(lambda r, s: r + s, *roots)
        ok = lambda t: t == want.strip("$`")  # noqa: E731
    elif name == "tower":
        true = v[0] * v[1] if "What's $`[M : K]`$" in prompt else v[0] / v[1]
    elif name == "not-there":
        ok = lambda t: v[0] % int(t) != 0  # noqa: E731
    elif name == "polygon":
        ok = lambda t: deg.drawable(int(re.search(r"\d+", t)[0]))  # noqa: E731
    elif name == "shift":
        p = read(tex[1])

        def square_after(s: int) -> int:
            whole: tuple = ()
            for k, c in enumerate(p):
                whole = ring.plus(whole, ring.times((c,), ring.power((s, 1), k)))
            return whole[2] if len(whole) > 2 else 0
        ok = lambda t: square_after(int(t)) == 0  # noqa: E731
    elif name == "under":
        p = read(tex[0])
        true = deg.below(p[1], p[0])
    elif name == "cubic":
        (true,) = [x for x in range(-150, 151) if ring.at(read(tex[0]), x) == 0]
    elif name == "disc":
        c, b, _, _ = read(tex[0])
        # The product of (a - b)^2 is minus the product of the slopes at the three zeros, and that's a resultant.
        ok = lambda t: abs(int(t) - (0 if 4 * b ** 3 + 27 * c * c == 0 else deg.disc((c, b, 0, 1)))) < 1  # noqa: E731
    elif name == "between":
        true = len({frozenset(range(0, v[0], d)) for d in range(1, v[0] + 1) if v[0] % d == 0})
    elif name == "still":
        true = v[0] / v[1]
    elif name == "ones":
        true = len({k for k in range(1, v[0]) if any(k * j % v[0] == 1 for j in range(v[0]))})
    elif name == "stuck":
        ok = lambda t: bool(re.search(r"[SA]_[5-9]", t))  # noqa: E731
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: int(t) == true)
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good, true)
    if asked and "accept" in asked:
        assert judge(typed(f"$`{choices[q['answer']]}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def check_rings(kind: str, q: dict, asked: dict | None) -> None:
    """A question about rings and polynomials, answered again by trying everything out, with the helpers of the lesson test."""
    from . import test_ring_lessons as ring
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    tex = re.findall(r"\$`(.+?)`\$", prompt)
    v = [int(x) for x in re.findall(r"-?\d+", prompt)]

    def read(s: str, n: int = 0) -> tuple:
        """The numbers of a polynomial, the constant first, from what's written."""
        out: dict[int, int] = {}
        for sign, size, x, k in re.findall(r"([+-]?) ?(\d*)(x?)(?:\^\{?(\d+)\}?)?", s):
            if size or x:
                at = int(k or 1) if x else 0
                assert at not in out
                out[at] = int(sign + (size or "1"))
        return ring.cut(out.get(i, 0) % n if n else out.get(i, 0) for i in range(max(out) + 1))

    def number(s: str) -> complex:
        size = re.search(r"([+-]?) ?(\d*)i$", s)
        left = s[:size.start()] if size else s
        return complex(int(left or 0), int(size[1] + (size[2] or "1")) if size else 0)

    n = int(re.search(r"Z_\{?(\d+)", prompt)[1]) if re.search(r"Z_\{?\d", prompt) else 0
    modulus = lambda: read(re.search(r"/\((.+?)\)`", prompt)[1])  # noqa: E731
    inside = lambda s: [read(t, n) for t in re.findall(r"\(([^()]+)\)", s)]  # noqa: E731
    ok = true = None
    poly = lambda p: lambda t: read(t) == ring.cut(p) and all(not n or c >= 0 for c in read(t))  # noqa: E731
    if name == "clock":
        true = value(tex[0], {}) % n
    elif name == "partner":
        true = next(b for b in range(1, n) if v[2] * b % n == 0)
    elif name == "divisors":
        true = len(ring.zero_divisors(n))
    elif name == "inverse":
        ok = lambda t: 0 < int(t) < n and int(t) * v[0] % n == 1  # noqa: E731
    elif name == "solve":
        ok = lambda t: (v[0] * int(t) + v[1] - v[2]) % n == 0 and 0 <= int(t) < n  # noqa: E731
    elif name == "square":
        found = [x for x in range(2, n) if x * x % n == x]
        assert len(found) == 2 and v[-1] in found
        true = sum(found) - v[-1]
    elif name == "powers":
        true = sum(a ** 7 % n == 0 for a in range(n))
    elif name == "field":
        ok = lambda t: ring.is_field(int(re.search(r"\d+", t)[0]))  # noqa: E731
    elif name == "roots":
        true = len(ring.solve(n, lambda x: x * x - 1))
    elif name == "times-i":
        a, b = re.findall(r"\(([^()]+)\)", tex[0])
        ok = lambda t: number(t) == number(a) * number(b)  # noqa: E731
    elif name == "norm":
        true = ring.norm(number(tex[0]))
    elif name == "norm-power":
        true = v[0] ** (2 if "z^2" in prompt else 1) * v[1]
    elif name == "nearest":
        a, b = map(number, tex)
        ok = lambda t: abs((a / b - number(t)).real) < .5 and abs((a / b - number(t)).imag) < .5  # noqa: E731
    elif name == "rest-i":
        a, b, c = map(number, tex)
        ok = lambda t: b * c + number(t) == a and ring.norm(number(t)) < ring.norm(b)  # noqa: E731
    elif name == "stays":
        ok = lambda t: ring.prime(int(t)) and not ring.squares(int(t))  # noqa: E731
        assert all(ring.prime(int(t)) for t in choices.values())
    elif name == "falls":
        (pair,) = ring.squares(v[0])
        true = pair[1]
    elif name == "no-squares":
        ok = lambda t: not ring.squares(int(t))  # noqa: E731
    elif name == "turned":
        ok = lambda t: number(t) in [number(tex[0]) * u for u in (1, -1, 1j, -1j)]  # noqa: E731
    elif name == "product":
        ok = poly(ring.times(*inside(tex[0]), n))
    elif name == "dream":
        assert v[-1] == n - 1
        ok = poly(ring.power(inside(tex[0])[0], n, n))
    elif name == "left":
        true = ring.at(read(tex[0]), -read(tex[1])[0], n)
    elif name == "quotient":
        ok = poly(ring.split(read(tex[0]), read(tex[1]), n)[0])
    elif name == "zeros":
        true = sum(ring.at(read(tex[0]), x, n) == 0 for x in range(n))
    elif name in ("share", "exponents"):
        ok = poly(ring.shared(*map(read, tex)))
    elif name == "slope":
        ok = poly([k * c % n for k, c in enumerate(read(tex[0]))][1:])
    elif name == "twice":
        p = read(tex[0])
        ok = lambda t: not ring.split(p, ring.power((-int(t), 1), 2))[1]  # noqa: E731
    elif name == "many":
        true = sum(1 for _ in itertools.product(range(n), repeat=v[0]))
    elif name in ("solid", "solid-two"):
        ok = lambda t: ring.irreducible(read(t), n)  # noqa: E731
        assert all(len(read(t)) == (3 if name == "solid" else v[0] + 1) for t in choices.values())
    elif name == "atoms":
        d = v[0]
        true = sum(ring.irreducible(p, n) for p in ring.monic(d, n)) if n < 6 else (n ** d - n) // d
    elif name == "eisen":
        *low, one = read(tex[0])
        (true,) = [p for p in range(2, 50) if ring.prime(p) and all(c % p == 0 for c in low) and low[0] % p ** 2]
        assert one == 1
    elif name == "fraction":
        (zero,) = ring.rational_zeros(read(tex[0]))
        ok = lambda t: abs(value(t, {}) - zero) < 1e-9  # noqa: E731
    elif name == "ideal":
        true = math.gcd(*v)
    elif name == "ideals":
        true = len({frozenset(d * k % n for k in range(n)) for d in range(n)})
    elif name == "size":
        true = v[1] ** v[0]
        assert v[1] == n
    elif name == "power":
        ok = poly(ring.rest(ring.power(ring.X, v[0]), modulus(), n))
    elif name == "rests":
        ok = poly(ring.rest(ring.times(*inside(tex[0]), n), modulus(), n))
    elif name == "root":
        ok = lambda t: all((x * x + 1) % int(t) for x in range(int(t)))  # noqa: E731
        assert all(ring.prime(int(t)) for t in choices.values())
    elif name == "back":
        assert ring.irreducible(modulus(), n)
        ok = poly(ring.inverse(read(tex[0]), modulus(), n))
    elif name == "line":
        a, b = (read(t.replace("x = ", ""))[0] if t != "x = 0" else 0 for t in tex[:2])
        u, w = (int(re.search(rf"{word} (-?\d+) at", prompt)[1]) for word in ("value", "and"))
        ok = lambda t: len(read(t)) < 3 and ring.at(read(t), a) == u and ring.at(read(t), b) == w  # noqa: E731
        assert [value(tex[2], {"x": x}) for x in (a, b)] == [0, 0]
    elif name == "far":
        a, b, under = re.fullmatch(r"(\d+) ([+-] \d*)\\sqrt\{-(\d+)\}", tex[0]).groups()
        b = int(b.replace(" ", "") + ("" if b[-1].isdigit() else "1"))
        true = int(a) ** 2 + int(under) * b * b
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: int(t) == true)
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good, true)
    if asked and "accept" in asked:
        assert judge(typed(f"$`{choices[q['answer']]}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def check_actions(kind: str, q: dict, asked: dict | None) -> None:
    """A question about groups at work, answered again by trying everything out, with the helpers of the lesson test."""
    from .test_action_lessons import AXES, KINDS, commutator, cycles, made, moves, on, patterns, places, ribbon, turnable, turned
    from .test_symmetry_lessons import loops, mixes, of, order, told
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    v = [int(x) for x in re.findall(r"-?\d+", prompt)]
    said = re.findall(r"(?:\([\d ]+\))+", prompt)
    solids = {"tetrahedron": 4, "cube": 6, "octahedron": 8, "dodecahedron": 12, "icosahedron": 20}
    rows = lambda n, k: itertools.product(range(k), repeat=n)  # noqa: E731
    phi = lambda d: sum(math.gcd(a, d) == 1 for a in range(1, d + 1))  # noqa: E731
    ok = true = None
    if name in ("orbits", "reach"):
        found = places(made(*(of(s, v[1]) for s in said)), v[1])
        true = len(found) if name == "orbits" else next(len(o) for o in found if v[-1] in o)
    elif name in ("stays", "size", "average"):
        ok = {"stays": lambda t: int(t) * v[1] == v[0], "size": lambda t: int(t) == v[0] * v[1], "average": lambda t: int(t) * v[0] == sum(v[1:])}[name]
        assert name != "average" or len(v) == v[0] + 1
    elif name == "fits":
        ok = lambda t: v[0] % int(t) != 0  # noqa: E731
    elif name == "keep":
        k = {"1 where": 1, "both 1 ": 2, "each of": 3}[prompt.split("leave ")[1][:7]]
        true = sum(all(p[i] == i + 1 for i in range(k)) for p in mixes(v[0])) if v[0] < 8 else math.factorial(8 - k)
    elif name in ("axis", "hold"):
        faces = solids[prompt.split()[1]]
        assert len(on(faces, "faces")) == v[0]
        if name == "axis":
            true = sum(order(p) == v[1] for p in on(faces, "corners"))
        else:
            what = prompt.split(" turns and ")[1].split()[1].strip(".")
            true = sum(p[0] == 1 for p in on(faces, what))
            assert len(next(iter(on(faces, what)))) == v[1]
    elif name == "wheel":
        true = len({min(p[i:] + p[:i] for i in range(v[0])) for p in mixes(v[0])}) if v[0] < 8 else math.factorial(7)
    elif name == "keeps":
        p = of(said[0], v[0])
        true = sum(all(c[i] == c[p[i] - 1] for i in range(v[0])) for c in rows(v[0], v[1])) if v[1] ** v[0] < 9000 else v[1] ** cycles(p)
    elif name == "loops":
        true = cycles(tuple((i + v[1]) % v[0] + 1 for i in range(v[0])))
    elif name == "flag":
        true = len({min(c, c[::-1]) for c in rows(v[0], v[1])})
    elif name == "domino":
        true = len({tuple(sorted(c)) for c in rows(2, v[1] + 1)})
    elif name in ("turned", "flipped", "prime", "bracelet"):
        true = _patterns(v[0], v[1], name in ("flipped", "bracelet"))
    elif name == "mixed":
        true = _patterns(v[0], v[2], False) - v[2]
    elif name == "paint":
        k = int(re.search(r"up to (\d)", prompt)[1])
        true = value(re.search(r"Use \$`(.+?)`\$", prompt)[1], {"k": k})
        what = re.search(r"paint the (\d+) (faces|corners) of a (\w+)", prompt)
        if k < 4 and (k == 2 or int(what[1]) < 9):
            n = int(what[1])
            group = moves(n) if what[3] in ("square", "triangle") else on(solids[what[3]], what[2])
            assert true == sum(k ** cycles(p) for p in group) / len(group) and (n > 6 or true == len(patterns(group, k)))
    elif name == "order":
        true = sum(v[0] // math.gcd(v[0], k) == v[2] for k in range(v[0]))
        assert true == phi(v[2])
    elif name == "black":
        true = len({min((a - b) % v[0], (b - a) % v[0]) for a, b in itertools.permutations(range(v[0]), 2)})
    elif name == "share":
        lengths = v[:-2]
        true = sum(sum(n * c for n, c in zip(lengths, cs)) == v[-2] for cs in rows(len(lengths), 2))
        assert sum(lengths) == v[-1]
    elif name == "index":
        k = v[-1]
        true = value(re.sub(r"x_\d", "x", re.search(r"is \$`(.+?)`\$", prompt)[1]), {"x": k})
        assert true == int(true)
    elif name == "put":
        a, b = re.findall(r"\$`([a-z])`\$", prompt)
        k = v[-1]
        ok = lambda t: value(t, {a: 3, b: 2}) == 3 ** k + 2 ** k == value(t, {a: 2, b: 3})  # noqa: E731
    elif name == "term":
        lengths = sorted(map(len, loops(of(said[0], v[-1]))))
        ok = lambda t: sorted(int(k) for k, m in re.findall(r"x_(\d)(?:\^(\d))?", t) for _ in range(int(m or 1))) == lengths  # noqa: E731
    elif name == "stay":
        true = next(k for k in range(v[1] + 1) if (v[1] - k) % v[0] == 0)
    elif name == "may":
        ok = lambda t: 0 <= int(t) <= v[1] and (v[1] - int(t)) % v[0] == 0  # noqa: E731
    elif name == "rows":
        true = sum(sum(r) % v[0] == 0 for r in rows(v[1], v[0])) if v[0] ** v[1] < 9000 else v[0] ** v[1] // v[0]
    elif name == "ribbon":
        want = {"none": 1, "a mirror ac": 3, "a mirror al": 6, "half": 4, "mirrors": 7}
        goal = next(n for start, n in want.items() if prompt.split("Which one has ")[1].startswith(start))
        same = {"F": "FGJLPR", "A": "AMTVWY", "E": "BCDEK", "S": "NSZ", "H": "HIOX"}
        ok = lambda t: KINDS[ribbon(" ".join([next(s for s, all_ in same.items() if t[6] in all_)] * 6))] == goal and len(set(t[6:-1])) == 2  # noqa: E731
    elif name == "wall":
        ok = lambda t: not turnable(int(t[:-1]))  # noqa: E731
    elif name == "need":
        true = next(n for n in range(99) if sum(v[1] ** k for k in range(n + 1)) >= v[0])
    elif name == "dial":
        true = max(min(k, v[0] - k) for k in range(v[0]))
    elif name == "home":
        x, y = v[0] * (2 if "flipped" in prompt else 1), v[1] * (3 if "twisted" in prompt else 1)
        true = next(n for n in itertools.count(1) if n % x == n % y == 0)
    elif name == "undo":
        first = re.search(r"turns (.+) of a cube", prompt)[1]
        assert {w[0] for w in first.split()} <= set(AXES)
        ok = lambda t: turned(f"{first} {t}") == turned("R R'")  # noqa: E731
    elif name == "law":
        ok = lambda t: [int(x) % m for x, m in zip(re.findall(r"\d+", t), (2, 3, 2))] == [0, 0, 0]  # noqa: E731
    elif name == "last":
        true = next(k for k in range(3) if (sum(v[:7]) + k) % 3 == 0)
    elif name in ("chain", "series"):
        true = math.prod(v) if name == "chain" else sum(v)
    elif name == "touch":
        ok = lambda t: re.fullmatch(r"\([\d ]+\)", t) is not None and of(t, 5) == commutator(said[0], said[1], 5)  # noqa: E731
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: int(t) == true)
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good, true)
    if asked and "accept" in asked:
        right = choices[q["answer"]]
        if name == "touch":
            assert right in asked["accept"] and {told(of(w.replace(",", " "), 5)) for w in asked["accept"]} == {told(of(right, 5))}, asked["accept"]
        else:
            assert judge(typed(f"$`{right}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


@lru_cache(maxsize=None)
def _patterns(n: int, k: int, flips: bool) -> int:
    """The patterns of a polygon, or of a necklace: write down every row of beads, and keep the smallest one of those that are the same."""
    rows = set()
    for c in itertools.product(range(k), repeat=n):
        rows.add(min(d[i:] + d[:i] for d in ((c, c[::-1]) if flips else (c,)) for i in range(n)))
    return len(rows)


def check_insides(kind: str, q: dict, asked: dict | None) -> None:
    """A question about what's inside a group, answered again by trying everything out, with the helpers of the lesson test."""
    from .test_inside_lessons import center, classes, clock, closed, dihedral, left, maps, quotient, seen_from, span, subgroups, swapped
    from .test_symmetry_lessons import loops, of, order, orders, units
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    v = [int(x) for x in re.findall(r"-?\d+", prompt)]
    divides = lambda n: [d for d in range(1, n + 1) if n % d == 0]  # noqa: E731
    in_set = lambda t: set(map(int, re.findall(r"\d+", t)))  # noqa: E731
    ok = true = None
    if name in ("made", "two"):
        at, new = set(), {0}
        while new:
            at, new = at | new, {(a + k) % v[-1] for a in new for k in v[:-1]} - at - new
        true = len(at)
    elif name == "many":
        true = len({span(clock(v[0]), a) for a in range(v[0])})
    elif name == "maker":
        true = next(k for k in range(1, v[1] + 1) if len(span(clock(v[2]), k)) == v[3])
    elif name == "share":
        true = min(span(clock(v[3]), v[1]) & span(clock(v[3]), v[2]) - {0})
    elif name == "missing":
        g = clock(v[-1])
        ok = lambda t: int(t) not in v[:-1] and int(t) < v[-1] and closed(g, {*v[:-1], int(t)})  # noqa: E731
    elif name == "which":
        ok = lambda t: closed(clock(v[0]), in_set(t))  # noqa: E731
    elif name == "polygon":
        true = len(subgroups(dihedral(v[0]))) if v[0] < 6 else v[0] + 3
        assert len(divides(v[0])) == 2
    elif name == "cosets":
        true = len(left(clock(v[1]), span(clock(v[1]), v[0])))
    elif name == "smallest":
        true = min(next(c for c in left(clock(v[1]), span(clock(v[1]), v[0])) if v[2] in c))
    elif name == "same":
        ok = lambda t: (int(t) - v[1]) % v[0] == 0  # noqa: E731
    elif name == "index":
        ok = lambda t: int(t) * v[1] == v[0]  # noqa: E731
    elif name == "whole":
        true = v[0] * v[1]
    elif name == "sizes":
        true = len(divides(v[0]))
    elif name == "fits":
        ok = lambda t: int(t) not in divides(v[0])  # noqa: E731
    elif name == "meet":
        true = max(set(divides(v[0])) & set(divides(v[1])))
    elif name == "both":
        true = next(n for n in itertools.count(1) if n % v[0] == n % v[1] == 0)
    elif name == "next":
        true = divides(v[0])[-2]
    elif name == "exponent":
        ok = lambda t: 0 <= int(t) < v[0] and (int(t) - v[-1]) % v[0] == 0  # noqa: E731
    elif name in ("fermat", "euler"):
        true = v[0] ** v[1] % v[2]
        assert name == "fermat" or v[-1] == len(units(v[2])[0])
    elif name == "only":
        true = next(m for m in range(2, v[0] + 1) if v[0] % m == v[1] % m == 0)
        assert [m for m in range(1, v[0] + 1) if v[0] % m == v[1] % m == 0] == [1, true]
    elif name == "prime":
        true = orders(*clock(v[0])).count(v[0])
    elif name == "sylow":
        true = max(d for d in divides(v[0]) if d == 1 or all(p % v[1] == 0 for p in divides(d)[1:]))
    elif name == "sure":
        # Groups of these sizes always have a member of some composite order, too.
        assert v[0] not in (28, 30, 40, 45, 66, 70, 84, 90)
        ok = lambda t: v[0] % int(t) == 0 and len(divides(int(t))) == 2  # noqa: E731
    elif name == "carry":
        x, a = (of(t, 5) for t in re.findall(r"is ((?:\([\d ]+\))+)", prompt))
        true = seen_from(swapped(5), x, a)
        ok = lambda t: of(t, 5) == true  # noqa: E731
    elif name == "twins":
        *loop, n = v
        true = sum([len(c) for c in loops(p) if len(c) > 1] == [len(loop)] for p in swapped(n)[0]) if n < 7 else math.comb(n, len(loop)) * math.factorial(len(loop) - 1)
    elif name == "kinds":
        true = len(classes(swapped(v[0]))) if v[0] < 5 else len({tuple(sorted(c)) for c in splits(v[0])})
    elif name == "flips":
        g = dihedral(v[0]) if v[0] < 13 else None
        true = len(classes(g)) if g else sum(1 for a in range(v[0]) if a <= -a % v[0]) + 2 - v[0] % 2
    elif name == "class":
        members, c = v
        assert members // c in class_sizes(members), prompt
        ok = lambda t: int(t) * c == members  # noqa: E731
    elif name == "center":
        true = len(center(dihedral(v[0]))) if v[0] < 25 else sum(2 * k % v[0] == 0 for k in range(v[0]))
    elif name == "alike":
        lengths = lambda p: sorted(map(len, loops(p)))  # noqa: E731
        goal = lengths(of(prompt.split(" in ")[0].split("conjugate of")[1], 5))
        ok = lambda t: lengths(of(t, 5)) == goal  # noqa: E731
    elif name == "quotient":
        true = len(quotient(clock(v[0]), span(clock(v[0]), v[1]))[0])
    elif name == "add":
        ok = lambda t: 0 <= int(t) < v[1] and (int(t) - v[0] - v[2]) % v[1] == 0  # noqa: E731
    elif name == "down":
        g = clock(v[2])
        members, work = quotient(g, span(g, v[1]))
        first = at = next(c for c in members if v[0] in c)
        true = 1
        while 0 not in at:
            at, true = work(at, first), true + 1
    elif name == "fold":
        n, k = v
        g = dihedral(n)
        turned = (*range(k + 1, n + 1), *range(1, k + 1))
        assert order(turned) * k == n
        true = len(left(g, span(g, turned)))
    elif name == "grow":
        true = v[1] * v[2]
    elif name == "powers":
        true, work = 1, units(v[0])[1]
        for _ in range(v[3]):
            true = work(true, v[2])
    elif name in ("kernel", "image"):
        k, n = v
        true = sum(k * x % n == 0 for x in range(n)) if name == "kernel" else len({k * x % n for x in range(n)})
    elif name == "solve":
        true = sum((v[0] * x - v[1]) % v[2] == 0 for x in range(v[2]))
    elif name == "split":
        ok = lambda t: int(t) * v[1] == v[0]  # noqa: E731
    elif name == "maps":
        true = len(maps(clock(v[0]), clock(v[1]), 1)) if v[0] * v[1] < 400 else sum(v[0] * b % v[1] == 0 for b in range(v[1]))
    elif name == "mirror":
        true = sum(len({k * x % v[0] for x in range(v[0])}) == v[0] for k in range(v[0]))
    elif name == "rule":
        ok = lambda t: all(value(t, {"x": a + b}) == value(t, {"x": a}) + value(t, {"x": b}) for a in range(4) for b in range(4))  # noqa: E731
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: int(t) == true)
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good, true)
    if asked and "accept" in asked:
        right = choices[q["answer"]]
        if name == "carry":
            assert right in asked["accept"] and all(of(w.replace(",", ""), 5) == true for w in asked["accept"]), asked["accept"]
        else:
            assert judge(typed(f"$`{right}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


@lru_cache(maxsize=None)
def class_sizes(members: int) -> set[int]:
    """The sizes of the classes of conjugates in some groups with so many members."""
    from .test_inside_lessons import classes, dihedral, even, seen_from, swapped
    if members in (60, 120):
        g = even(5) if members == 60 else swapped(5)
        some = [(2, 3, 1, 4, 5), (2, 1, 4, 3, 5), (2, 3, 4, 5, 1), (2, 1, 3, 4, 5), (2, 3, 4, 1, 5), (2, 1, 4, 5, 3)]
        return {len({seen_from(g, x, a) for x in g[0]}) for a in some if a in g[0]}
    groups = [dihedral(members // 2), *([even(4)] if members == 12 else [swapped(4)] if members == 24 else [])]
    return {len(x) for g in groups for x in classes(g)}


def splits(n: int, most: int = 99) -> list[tuple]:
    """Every way to write a number as a sum, the largest part first."""
    return [(k, *rest) for k in range(1, min(n, most) + 1) for rest in splits(n - k, k)] if n else [()]


def check_groups(kind: str, q: dict, asked: dict | None) -> None:
    """A question about symmetry and groups, answered again by trying everything out, with the helpers of the lesson test."""
    from .test_symmetry_lessons import back, clocks, cyclic, of, order, orders, polygon, solved, swaps, then, times, units
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    rows = [tuple(map(int, r.split(","))) for r in re.findall(r"\[([-\d, ]+)\]", prompt)]
    v = [int(x) for x in re.findall(r"-?\d+", re.sub(r"\[[-\d, ]+\]", "", prompt))]
    row = lambda t: tuple(map(int, t.strip("[]").split(",")))  # noqa: E731
    size = lambda t: [int(n) for n in re.findall(r"Z_\{?(\d+)", t)]  # noqa: E731
    fact = math.factorial
    ok = true = None
    if name in ("corners", "back"):
        n = v[0] if name == "corners" else v[0] // 2
        assert len(set(polygon(n))) == 2 * n
        true = 2 * n if name == "corners" else n
    elif name == "angle":
        ok = lambda t: int(t) * v[0] == 360  # noqa: E731
    elif name in ("turns", "jump"):
        n = v[0]
        turn, flip = then(tuple(range(2, n + 1)) + (1,)), tuple(range(n, 0, -1))
        power = lambda k: times(turn, k)  # noqa: E731
        goal = power(v[-1]) if name == "turns" else then(power(v[-1] if len(v) < 5 else v[3]), flip)
        ok = (lambda t: int(t) < n and power(int(t)) == goal) if name == "turns" else (lambda t: 0 <= int(t) < n and then(flip, power(int(t))) == goal)  # noqa: E731
    elif name == "from":
        ok = lambda t: 0 < int(t) <= len(rows[0]) and rows[0][int(t) - 1] == v[0]  # noqa: E731
    elif name in ("then", "product"):
        goal = then(*rows) if name == "then" else then(*rows[::-1])
        ok = lambda t: row(t) == goal  # noqa: E731
    elif name == "undo":
        ok = lambda t: then(rows[0], row(t)) == tuple(range(1, len(rows[0]) + 1))  # noqa: E731
    elif name == "twice":
        ok = lambda t: row(t) == times(rows[0], 2)  # noqa: E731
    elif name == "alone":
        n, m = v[0], v[1] if "first one" not in prompt else 1
        true = sum(all(p[i] == i for i in range(m)) for p in itertools.permutations(range(n))) if n < 7 else fact(n - m)
    elif name == "loops":
        ok = lambda t: of(t, 5) == rows[0]  # noqa: E731
    elif name == "list":
        ok = lambda t: row(t) == of(prompt, 5)  # noqa: E731
    elif name == "both":
        first, second = re.findall(r"\([\d ]+\)", prompt)
        ok = lambda t: of(t, 4) == then(of(first, 4), of(second, 4))  # noqa: E731
    elif name == "reverse":
        ok = lambda t: of(t, len(v)) == back(of(prompt))  # noqa: E731
    elif name == "lengths":
        begins = [sum(v[:i]) for i in range(len(v))]
        true = order(tuple(b + (i + 1) % n + 1 for b, n in zip(begins, v) for i in range(n)))
    elif name == "order":
        true = order(rows[0])
    elif name == "hundred":
        true = times(of(prompt.split("is done")[0]), v[-2])[v[-1] - 1]
    elif name == "cards":
        n = v[0]
        true = order(tuple(2 * k % (n - 1) + 1 for k in range(n - 1)) + (n,))
    elif name == "swaps":
        true = swaps(of(prompt))
    elif name == "kind":
        ok = lambda t: swaps(of(t, 5)) % 2 == ("odd" in prompt)  # noqa: E731
    elif name == "even":
        ways = [swaps([k + 1 for k in p]) % 2 for p in itertools.permutations(range(v[0]))] if v[0] < 7 else [0, 1] * (fact(7) // 2)
        true = sum(w == ("odd" in prompt) for w in ways)
    elif name == "tiles":
        ok = lambda t: solved(t.replace("_", "0")) == "Yes"  # noqa: E731
    elif name in ("neutral", "way", "solve"):
        rule = re.search(r"a \* b = (.+?)`", prompt)[1]
        work = lambda a, b: value(rule, {"a": a, "b": b})  # noqa: E731
        goal = re.search(r"`(-?\d+) \* x = (-?\d+)`", prompt)
        if name == "neutral":
            ok = lambda t: all(work(a, int(t)) == a == work(int(t), a) for a in range(-3, 4))  # noqa: E731
        elif name == "way":
            one = int(re.search(r"nothing is \$`(-?\d+)", prompt)[1])
            assert work(7, one) == 7
            ok = lambda t: work(v[-1], int(t)) == one  # noqa: E731
        else:
            ok = lambda t: work(int(goal[1]), int(t)) == int(goal[2])  # noqa: E731
    elif name == "broken":
        ok = lambda t: t == NO_GROUP[re.search(r"aren't (.+) a group", prompt)[1]]  # noqa: E731
    elif name in ("clock", "member"):
        k = v[1]
        true = next(m for m in itertools.count(1) if m * k % v[0] == 0)
    elif name == "clock-undo":
        ok = lambda t: int(t) < v[0] and (int(t) + v[1]) % v[0] == 0  # noqa: E731
    elif name == "reach":
        true = orders(*clocks(v[0])).count(v[0])
    elif name == "members":
        n = v[-1]
        true = sum(any(a * b % n == 1 for b in range(n)) for a in range(n))
        assert true == len(units(n)[0]) and v[0] == n
    elif name == "inverse":
        ok = lambda t: 0 < int(t) < v[0] and int(t) * v[1] % v[0] == 1  # noqa: E731
    elif name == "power":
        true = next(m for m in itertools.count(1) if v[0] ** m % v[-1] == 1)
    elif name == "digit":
        true = v[0] ** v[1] % 10
    elif name == "add":
        ok = lambda t: 0 <= int(t) < v[0] and int(t) % v[0] == (v[-2] + v[-1]) % v[0]  # noqa: E731
    elif name in ("pair", "sum"):
        members, work = clocks(*v[-2:])
        if name == "sum":
            ok = lambda t: tuple(map(int, t.strip("()").split(", "))) == work(tuple(v[:2]), tuple(v[2:4]))  # noqa: E731
        else:
            at, true = tuple(v[:2]), 1
            while at != (0, 0):
                at, true = work(at, tuple(v[:2])), true + 1
    elif name == "one":
        ok = lambda t: cyclic(*clocks(*size(t))) == "Yes"  # noqa: E731
    elif name == "largest":
        true = max(next(m for m in itertools.count(1) if m * a % v[0] == 0 == m * b % v[1]) for a in range(v[0]) for b in range(v[1]))
    elif name == "twos":
        true = sum(any(a) and all(2 * x % n == 0 for x, n in zip(a, size(prompt))) for a in clocks(*size(prompt))[0])
    elif name == "kinds":
        true = len(clock_rows(v[0]))
    elif name == "same":
        ok = lambda t: math.prod(size(t)) == math.prod(size(prompt)) and orders(*clocks(*size(t))) == orders(*clocks(*size(prompt)))  # noqa: E731
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: int(t) == true)
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good, true)
    if asked and "accept" in asked:
        right = choices[q["answer"]]
        if name in ("loops", "both", "reverse"):
            assert right in asked["accept"] and all(of(w.replace(",", "")) == of(right) for w in asked["accept"]), asked["accept"]
        else:
            assert judge(typed(f"$`{right}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def clock_rows(n: int, step: int = 1) -> list[tuple]:
    """Every way to write a commutative group with n members as clocks that divide each other in turn."""
    if n == 1:
        return [()]
    return [(d, *rest) for d in range(2, n + 1) if n % d == 0 and d % step == 0 for rest in clock_rows(n // d, d)]


#: What isn't a group, and the first rule it breaks: the set is closed, brackets don't matter, something does nothing, and all can be undone.
NO_GROUP = {
    **dict.fromkeys(("the odd numbers with $`+`$", "the numbers from 0 to 9 with $`+`$", "the three flips of a triangle, one after the other", "the numbers 1, 2, 3, 4 and 5, multiplied on the clock with 6 numbers"), "The result isn't always in the set"),
    **dict.fromkeys(("the whole numbers with $`-`$", "the positive fractions with $`:`$"), "The brackets matter"),
    **dict.fromkeys(("the numbers 1, 2, 3 and so on with $`+`$", "the even numbers with $`\\cdot`$"), "Nothing in the set does nothing"),
    **dict.fromkeys(("the numbers 0, 1, 2 and so on with $`+`$", "the whole numbers with $`\\cdot`$", "the numbers from 0 to 5, multiplied on the clock with 6 numbers", "the fractions with $`\\cdot`$"), "Something can't be undone"),
}


def check_estimates(kind: str, q: dict, asked: dict | None) -> None:
    """A question about slopes and areas from numbers, answered again with the rules of the lesson test, in fractions."""
    from .test_estimate_lessons import ahead, arcs, bend, both, counts, edge, middle, mix, slants, slope_in
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    lines, plain = re.findall(r"\$`(.+?)`\$", prompt), re.sub(r"\$`.+?`\$", "", prompt)
    v = [Fraction(x) for x in re.findall(r"(?<![\d^])-?\d+(?:\.\d+)?", plain)]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    rule = lambda tex: lambda x: value(tex.split("=")[-1], {"x": x, "u": x})  # noqa: E731
    last = lambda tex: Fraction(value(tex.split("=")[-1])).limit_denominator(1000)  # noqa: E731
    ok, room = None, 1e-9
    if name == "both":
        a, x, m, y, b, z, _ = v
        true = both({x: a, y: m, z: b}.get, y, z - y)
    elif name == "ahead":
        true = ahead(rule(lines[0]), v[0], last(lines[1]) * (1 if "ahead" in plain else -1))
    elif name == "cube":
        true = both(rule(lines[0]), v[0], last(lines[1]))
    elif name == "smaller":
        true = v[0] / v[1] ** (2 if "both sides" in plain else 1)
    elif name == "bend":
        true = bend(*v[:3], last(lines[0]) if lines else 1)
    elif name == "line-up":
        true = v[2] - edge({0: v[0], 1: v[1]}.get, 0, 1, 1)
    elif name == "fourth":
        p, h = v[-1], last(lines[1])
        true = bend(*((p + k * h) ** 4 for k in (-1, 0, 1)), h)
    elif name == "five":
        true = sum(w * y for w, y in zip(counts([Fraction(k) for k in range(-2, 3)], 1), v))
    elif name == "last":
        ok = lambda t: value(t) + float(sum(v)) == 0  # noqa: E731
    elif name == "degree":
        ok = lambda t: int(t) + 1 == v[0]  # noqa: E731
    elif name == "edge":
        true = slope_in(list(enumerate(v[:3])), 2)
    elif name == "uneven":
        p, s, r, t = v
        true = slope_in([(-p, -p * s), (0, 0), (r, r * t)], 0)
    elif name == "noise":
        true = (2 * v[0]) / (2 * v[1])
    elif name == "method":
        f = lambda x: v[0] * x ** 3 / 6  # noqa: E731
        true = both(f, 0, last(lines[0]))
    elif name == "best":
        total = lambda h: v[0] / h + v[1] * h * h / 6  # noqa: E731
        ok = lambda t: total(Fraction(t)) < min(total(Fraction(t) * k) for k in (Fraction(99, 100), Fraction(101, 100)))  # noqa: E731
    elif name == "mix":
        true = mix(v[1], v[2])
    elif name == "mix-order":
        true = mix(v[1], v[2], int(v[0]))
    elif name == "left":
        times = next(k for k, w in enumerate(("once", "twice", "three times"), 1) if w in plain)
        true = Fraction(1, 2) ** int(v[0] * times)
    elif name == "order":
        a, b, c = v
        ok = lambda t: abs(b - a) == abs(c - b) * 2 ** int(t)  # noqa: E731
    elif name == "column":
        true = mix(v[-2], v[-1], 2 * (1 if "trapezoids" in plain else int(v[0]) + 1))
    elif name == "new":
        n = int(v[0])
        true = len({Fraction(k, n) for k in range(n + 1)} - {Fraction(2 * k, n) for k in range(n // 2 + 1)})
    elif name == "piece":
        true = slants([tuple(Fraction(x) for x in t.strip("()").split(", ")) for t in lines])
    elif name == "table":
        true = slants(list(zip(v[4:], v[:4])))
    elif name == "even":
        true = slants([(k * v[4], y) for k, y in enumerate(v[:4])])
    elif name == "ride":
        _, u, a, b, _, c = v
        true = slants([(0, 0), (a, u), (a + b, u), (a + b + c, 0)])
    elif name == "middle":
        true = middle(rule(lines[0]), Fraction(0), v[2], int(v[0]))
    elif name == "twice":
        true = (v[1] + v[2]) / 2
    elif name == "simpson-mix":
        true = mix(v[0], (v[0] + v[1]) / 2)
    elif name in ("simpson", "simpson-long"):
        n = 2 if name == "simpson" else 4
        h = v[4] - v[3] if n == 2 else v[5]
        true = arcs(lambda k: v[int(k)], Fraction(0), Fraction(n), n) * h
    elif name == "barrel":
        h, a, m = v[:3]
        true = arcs({0: a, 1: m, 2: a}.get, Fraction(0), Fraction(2), 2) * h / 2
    elif name == "gauss":
        f = rule(lines[0])
        true = arcs(f, Fraction(-1), Fraction(1), 2)
    elif name == "exact":
        ok = lambda t: int(t) == 2 * v[0] - 1 if "Up to" in plain else 2 * int(t) - 1 == v[0]  # noqa: E731
    elif name == "move":
        x = last(lines[2])
        true = v[0] + (v[1] - v[0]) * (x + 1) / 2
    elif name == "test":
        true = abs(mix(v[0], v[1], 4) - v[1])
    elif name == "share":
        true = v[0] * v[2] / v[1]
    elif name == "tail":
        f = rule(lines[0])
        n = float(v[0])
        true, room = arcs(lambda u: f(n / u) * n / u ** 2, 1e-6, 1, 40), 1e-5
    elif name == "letter":
        ok = (lambda t: 1 / value(t) == v[0]) if "infinity" in plain else (lambda t: abs(value(t) - 2 * rule(lines[1])(1) * math.sqrt(v[1])) < 1e-9)  # noqa: E731
    elif name == "grid":
        true = math.prod([v[0]] * int(v[1]))
    elif name == "afford":
        ok = lambda t: int(t) ** int(v[1]) == v[0]  # noqa: E731
    elif name == "hits":
        true = v[0] * v[2] / v[1]
    elif name == "more":
        ok = lambda t: abs(float(v[1]) * math.sqrt(v[0] / Fraction(t)) - float(v[2])) < 1e-9  # noqa: E731
    elif name == "mean":
        true = sum(v[2:]) / 4 * (v[1] - v[0])
    elif name == "which":
        best = {"Trapezoids": ("uneven times", "full period"), "Simpson": ("even strips", "vase"), "Gauss": ("minutes to compute", "digits of the area"), "Random": ("letters", "particles"), "Short pieces": ("steep peak", "straight up"), "Both sides": ("shaky", "rounded")}
        ok = lambda t: any(t.startswith(w) and any(s in prompt for s in signs) for w, signs in best.items())  # noqa: E731
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: abs(value(t) - float(true)) < room * max(1, abs(float(true))))
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good)
    if asked and "accept" in asked:
        assert judge(typed(f"$`{choices[q['answer']]}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def check_bends(kind: str, q: dict, asked: dict | None) -> None:
    """A question about curves through points, answered again with the curves of the lesson test, in fractions."""
    from .test_bend_lessons import at, block, edges, far, go, pulled, slope_at, spline, step
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    lines, plain = re.findall(r"\$`(.+?)`\$", prompt), re.sub(r"\$`.+?`\$", "", prompt)
    v = [Fraction(x) for x in re.findall(r"-?\d+(?:\.\d+)?", plain)]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    spots = [tuple(Fraction(x) for x in t.strip("()").split(", ")) for t in lines if re.fullmatch(r"\(-?\d+, -?\d+\)", t)]
    rule = lambda tex: lambda x: value(tex.split("=")[-1], {"x": x, "t": x})  # noqa: E731
    flip = lambda points: [(y, x) for x, y in points]  # noqa: E731
    slope = lambda f, x: (f(x + 1e-3) - f(x - 1e-3)) / 2e-3  # noqa: E731
    ordinal = lambda *words: next(i for i, w in enumerate(words) if f"the {w} one" in plain)  # noqa: E731
    ok, room = None, 1e-9
    if name in ("value", "parabola", "dots"):
        x = v[-1]
        true = at(spots if name != "dots" else next([p, r] for p, r in zip(spots, spots[1:]) if p[0] < x < r[0]), x)
    elif name == "part":
        true = at([(v[0], 0), (v[1], 1)], v[2])
    elif name == "back":
        true = at(flip(spots), v[-1])
    elif name == "mix":
        true = Fraction(value(lines[0], {"t": float(value(lines[1].split("=")[1]))})).limit_denominator(1000)
    elif name == "block":
        ok = lambda t: abs(rule(lines[0].replace(")(", r") \cdot (").replace("x(", r"x \cdot (").replace(")x", r") \cdot x"))(float(v[3])) - value(t)) < 1e-9  # noqa: E731
    elif name == "block-at":
        true = block(v[:3], v[:3].index(v[3]), v[4])
    elif name == "divided":
        true = step(spots)
    elif name == "second-step":
        a, b, c, one, two = v
        true = step([(a, 0), (b, one * (b - a)), (c, one * (b - a) + two * (c - b))])
    elif name == "newton":
        true = rule(re.sub(r"(?<=[\dx)])(?=\()|(?<=[\d)])(?=x)", r" \\cdot ", lines[0]))(float(re.search(r"\((-?\d+)\)", lines[1])[1]))
    elif name == "degree":
        n = int(v[0])
        ok = lambda t: int(t) + 1 == n  # noqa: E731
    elif name == "neville":
        x, a, one, b, two = v
        true = at([(a, one), (b, two)], x)
    elif name in ("product", "outside"):
        true = far(v[:-1], v[-1])
    elif name == "limit":
        true = v[1] * v[2] / math.factorial(int(v[0]))
    elif name == "table":
        true = max(k * (100 - k) for k in range(101)) * (v[0] / 100) ** 2 * v[1] / 2
    elif name == "step":
        ok = lambda t: Fraction(t) ** 2 / 8 * v[0] == v[1]  # noqa: E731
    elif name == "edge":
        n = 2 if "two" in plain else 3
        true = float(v[0] + v[1]) / 2 + float(v[1] - v[0]) / 2 * max(edges(n))
    elif name == "smallest":
        true, room = max(abs(math.prod(x / 500 - c for c in edges(int(v[0])))) for x in range(-500, 501)), 1e-9
    elif name == "forecast":
        true = at([(v[1], v[0]), (v[3], v[2])], v[4])
    elif name == "beyond":
        ok = lambda t: not min(v) <= Fraction(t) <= max(v)  # noqa: E731
    elif name == "finer":
        ok = lambda t: Fraction(t) * v[1] ** 2 == v[0]  # noqa: E731
    elif name == "many":
        ok = lambda t: int(t) ** 2 == v[0]  # noqa: E731
    elif name == "find":
        ok = lambda t: 2 ** int(t) >= v[0] > 2 ** (int(t) - 1) if int(t) < 99 else False  # noqa: E731
    elif name == "soft":
        true = rule(lines[0])(value(lines[1].split("=")[1]))
    elif name == "slope":
        true = step(spots[1:])
    elif name == "hermite":
        (_, d), (m, w) = spots[1], v
        cs = lambda c: [0, m, c, d - m - c] if lines[2] == "x^2" else [0, m, d - m - c, c]  # noqa: E731
        ok = lambda t: abs(slope_at(cs(value(t)), 1) - w) < 1e-9  # noqa: E731
    elif name == "unknown":
        ok = lambda t: int(t) == sum(len(c) for c in spline([(k, k % 2) for k in range(int(v[0]))])) if v[0] < 9 else int(t) == (v[0] - 1) * 4  # noqa: E731
    elif name == "seam":
        true, room = slope(rule(lines[0]), float(v[1])), 1e-4
    elif name == "bend":
        f = rule(lines[0])
        true, room = slope(lambda x: slope(f, x), float(v[1])), 1e-4
    elif name == "right-side":
        pieces = spline(spots)
        m = [slope_at(pieces[0], spots[0][0]), slope_at(pieces[0], spots[1][0]), slope_at(pieces[1], spots[2][0])]
        true = m[0] + 4 * m[1] + m[2]
    elif name == "clamped":
        true = slope_at(spline(spots, tuple(v[:2]))[0], 1)
    elif name == "hill":
        true = slope_at(spline(spots)[0], spots[0][0])
    elif name in ("half", "four"):
        true = pulled(spots, Fraction(1, 2))[1]
    elif name == "weight":
        i, t = ordinal("first", "second", "third"), Fraction(value(lines[0].split("=")[1])).limit_denominator(100)
        true = pulled([(int(k == i),) for k in range(3)], t)[0]
    elif name == "start":
        true = step(spots[1:] if "at the end" in plain else spots[:2])
    elif name == "cast":
        true = go(*spots, Fraction(value(lines[0])).limit_denominator(100))[1]
    elif name == "joint":
        true = go(spots[1], spots[0], 2)[1]
    elif name == "mixes":
        n, true = int(v[0]), 0
        while n > 1:
            n, true = n - 1, true + n - 1
    elif name == "hide":
        i = ordinal("first", "middle", "last")
        x, y = spots.pop(i)
        true = (at(spots, x) - y) ** 2
    elif name == "choose":
        unseen = v[-4:]
        ok = lambda t: unseen[int(t)] == min(unseen)  # noqa: E731
    elif name == "which":
        best = {"broken": ("tax", "quick value"), "spline": ("machine", "smooth picture"), "Hermite": ("speed",), "Bézier": ("designer", "artist"), "fit": ("people", "shaky"), "Chebyshev": ("stored", "both edges")}
        ok = lambda t: any(w in t and any(s in prompt for s in signs) for w, signs in best.items())  # noqa: E731
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: abs(value(t) - float(true)) < room * max(1, abs(float(true))))
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good)
    if asked and "accept" in asked:
        assert judge(typed(f"$`{choices[q['answer']]}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def check_guesses(kind: str, q: dict, asked: dict | None) -> None:
    """A question about solving step by step, answered again with the methods of the lesson test, in fractions."""
    from .test_guess_lessons import WILD, changes, chord, cuts, out_of, rounds, strong
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    lines, plain = re.findall(r"\$`(.+?)`\$", prompt), re.sub(r"\$`.+?`\$", "", prompt)
    v = [Fraction(x) for x in re.findall(r"-?\d+(?:\.\d+)?", plain)]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    whole = lambda tex: [Fraction(x) for x in re.findall(r"-?\d+(?:\.\d+)?", tex)]  # noqa: E731
    points = [(whole(t.split("=")[0])[0], Fraction(t.split("=")[1])) for t in lines if re.match(r"f\(-?\d+\) =", t)]
    rule = lambda tex: lambda x: value(tex.split("=")[-1] if "g(x)" in tex or tex.startswith(("x =", "f(x)")) else tex.split("=")[0], {"x": x})  # noqa: E731
    slope = lambda f, x: (f(x + 1e-4) - f(x - 1e-4)) / 2e-4  # noqa: E731
    newton = lambda f, x: x - f(x) / slope(f, x)  # noqa: E731
    exponent = lambda tex: -int(re.search(r"10\^\{(-?\d+)\}", tex)[1])  # noqa: E731
    ok, room = None, 1e-9
    if name == "value":
        true = rule(lines[0])(float(whole(lines[1])[0]))
    elif name == "between":
        p, n = whole(lines[0].replace("^", " "))
        true = next(k for k in range(99) if k ** p < n < (k + 1) ** p)
    elif name == "changes":
        true = changes(lambda k: int(lines[k]), range(6))
    elif name == "middle":
        true = (v[0] + v[1]) / 2
    elif name == "half":
        at = dict(points)
        a, m, b = sorted(at)
        ok = lambda t: whole(t) in [[p, r] for p, r in ((a, m), (m, b)) if at[p] * at[r] < 0]  # noqa: E731
    elif name == "cuts":
        true = cuts(v[0], v[1])
    elif name == "length":
        true = v[0]
        for _ in range(int(v[1])):
            true /= 2
    elif name in ("line", "secant"):
        true = chord(dict(points).get, *(x for x, _ in points))
    elif name == "secant-root":
        n = whole(lines[0].split(" - ")[1])[0]
        true = chord(lambda x: x * x - n, v[0], v[1])
    elif name == "root":
        true, room = newton(lambda x: x * x - whole(lines[0])[0], float(v[0])), 1e-6
    elif name == "cube":
        true, room = newton(rule(lines[0]), float(v[0])), 1e-5
    elif name == "tangent":
        true = points[0][0] - points[0][1] / Fraction(lines[1].split("=")[1])
    elif name == "divide":
        true = rule(lines[1])(float(v[0]))
        assert abs(newton(lambda x: 1 / x - 1 / value(lines[0]), float(v[0])) - true) < 1e-5
    elif name == "level":
        ok = lambda t: abs(slope(rule(lines[0]), value(t))) < 1e-6  # noqa: E731
    elif name == "double":
        true, room = newton(rule(lines[0]), float(v[0])), 1e-6
    elif name in ("digits", "square"):
        true, times = (v[0], v[1]) if name == "digits" else (exponent(lines[0]), v[0])
        for _ in range(int(times)):
            true += true
    elif name == "order":
        a, b, c = map(exponent, lines)
        true = Fraction(c - b, b - a)
    elif name == "part":
        true = v[1]
        for _ in range(int(v[2])):
            true *= v[0]
    elif name == "steps":
        part = Fraction(*map(int, re.findall(r"\d+", lines[0])))
        true = next(n for n in range(99) if part ** n * v[0] <= 1)
    elif name == "rest":
        true, step = 0, v[1]
        for _ in range(400):
            step *= float(v[0])
            true += step
    elif name == "tolerance":
        true = v[0] / 10 ** exponent(lines[0])
    elif name == "flat":
        true = v[0] / v[1]
    elif name == "round":
        g = rule(lines[0])
        true = g(g(float(v[0])))
    elif name == "fixed":
        ok = lambda t: abs(rule(lines[0])(value(t)) - value(t)) < 1e-9  # noqa: E731
    elif name == "golden":
        true = rule(lines[0])(value(lines[1]))
    elif name == "settles":
        ok = lambda t: (abs(float(t)) ** 500 < 1) != ("run away" in prompt)  # noqa: E731
        assert all(abs(float(w)) > 1 for w in WILD)
    elif name == "other-way":
        true = 1 / value(lines[0])
    elif name == "damp":
        m = float(lines[0])
        true = (1 + m) / 2
    elif name == "jump":
        a, b, c = map(Fraction, lines[:3])
        true, step = c, c - b
        for _ in range(300):
            step = float(step * (c - b) / (b - a))
            true += step
    elif name in ("deflate", "other-zero", "remainder"):
        f, r = rule(lines[0]), float(lines[1]) if name != "remainder" else -float(re.sub(r"[x() ]", "", lines[1]))
        if name == "deflate":
            ok = lambda t: all(abs(value(t, {"x": x}) * (x - r) - f(x)) < 1e-6 for x in (0.3, 1.7, -2.6, 5.1))  # noqa: E731
        elif name == "remainder":
            true = f(r)
            a, b, c = (f(1) + f(-1)) / 2 - f(0), (f(1) - f(-1)) / 2, f(0)
            assert abs(out_of([a, b, c], r)[-1] - true) < 1e-9
        else:
            ok = lambda t: abs(f(value(t))) < 1e-6 and abs(value(t) - r) > 1e-9 or abs(value(t) - r) < 1e-9 and abs(slope(f, r)) < 1e-3  # noqa: E731
    elif name == "pivot":
        true = sorted(map(int, lines), key=abs)[-1]
    elif name == "factor":
        true = Fraction(int(lines[1]), int(lines[0]))
    elif name == "work":
        true = v[0] * (v[2] / v[1]) ** 3
    elif name in ("jacobi", "seidel"):
        rows = [[value(t.split("=")[0], {"x": x, "y": y}) for x, y in ((1, 0), (0, 1))] for t in lines[:2]]
        sides = [Fraction(t.split("=")[1]) for t in lines[:2]]
        m = [[Fraction(round(c)) for c in r] for r in rows]
        true = rounds(m, sides, 2, True)[1][0] if name == "jacobi" else rounds(m, sides, 1, False)[0][1]
    elif name == "strong":
        ok = lambda t: strong([whole(t)]) == "Yes"  # noqa: E731
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: abs(value(t) - float(true)) < room * max(1, abs(float(true))))
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good)
    if asked and "accept" in asked:
        assert judge(typed(f"$`{choices[q['answer']]}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def check_rounding(kind: str, q: dict, asked: dict | None) -> None:
    """A question about rounding and errors, answered again with Python's decimals and with its own numbers in 64 bits."""
    from .test_rounding_lessons import D, Machine, ends_in_two, from_two, horner, touchy
    from .texmath import value
    name, prompt = kind[4:], q["prompt"]
    lines, plain = re.findall(r"\$`(.+?)`\$", prompt), re.sub(r"\$`.+?`\$", "", prompt)
    said = re.findall(r"-?\d+(?:\.\d+)?", plain)
    v = [Fraction(x) for x in said]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    machine = Machine(int(v[0])) if plain.startswith("A machine keeps") else None
    binary = lambda text: from_two(text)  # noqa: E731
    keep = lambda n, digits: Fraction(Machine(int(digits))(n))  # noqa: E731
    rule = lambda tex: lambda x: value(tex, {"x": x})  # noqa: E731
    ok = None
    if name == "abs":
        true = abs(v[0] - v[1])
    elif name == "rel":
        true = 100 * abs(v[0] - v[1]) / v[0]
    elif name == "bound":
        true = v[1] * v[0] / 100
    elif name == "count":
        true = len(D(said[0]).as_tuple().digits)
    elif name in ("small", "large"):
        true = keep(said[0], said[1])
    elif name == "read":
        true = from_two(re.search(r"`([01.]+)`", prompt)[1])
    elif name == "write":
        ok = lambda t: binary(t) == v[0]  # noqa: E731
    elif name == "ends":
        ok = lambda t: ends_in_two(Fraction(*map(int, re.findall(r"\d+", t)))) == "Yes"  # noqa: E731
    elif name == "place":
        true = Fraction(1, 2 ** (["first", "second", "third", "fourth", "fifth", "sixth", "seventh"].index(plain.split()[2]) + 1))
    elif name == "exponent":
        true = math.frexp(v[0])[1] - 1
    elif name == "front":
        true = 2 * math.frexp(v[0])[0]
    elif name == "bias":
        true = int(lines[0]) + 1023
    elif name == "gap":
        true = math.ulp(float(v[-1])) / math.ulp(1.0)
    elif name == "toy-gap":
        machine = Machine(int(v[0]))
        true = Fraction(machine.context.next_plus(D(said[2])) - D(said[2]))
    elif name == "add":
        true = machine.add(*lines[0].split(" + "))
    elif name == "mul":
        true = machine.mul(*lines[0].split(r" \cdot "))
    elif name == "lost":
        true = machine.add(said[1], *[said[2]] * int(v[3]))
    elif name == "first":
        true = machine.add(*[said[1]] * int(v[2]), said[3])
    elif name == "bag":
        true = machine.add(said[1], machine.add(said[2], said[3]))
    elif name == "even":
        true = round(float(v[0]))
    elif name == "cancel":
        a, b = D(f"0.{'1' * int(v[0])}"), D(f"0.{'1' * int(v[1])}{'2' * int(v[0] - v[1])}")
        true = len((b - a).as_tuple().digits)
    elif name == "clever":
        left, right = lines[0].split(" = ")
        letter = plain[-2]
        ok = lambda t: abs(value(left) - value(right, {letter: value(t)})) < 1e-9  # noqa: E731
    elif name == "squares":
        a, b = map(int, re.findall(r"(\d+)\^2", lines[0]))
        true = a * a - b * b
    elif name == "vieta":
        f = rule(lines[0].split("=")[0])
        c, a = f(0), (f(1) + f(-1)) / 2 - f(0)
        b, root = f(1) - a - c, math.sqrt(((f(1) - f(-1)) / 2) ** 2 - 4 * a * c)
        true = round((-b + root) / (2 * a) * (-b - root) / (2 * a), 9)
    elif name == "horner":
        true = rule(lines[0])(int(lines[1].split("= ")[1]))
    elif name == "horner-step":
        f = rule(lines[0])
        a = round((f(1) + f(-1)) / 2 - f(0))
        true = horner(int(lines[1].split("= ")[1]), a, round((f(1) - f(-1)) / 2), 0)[1]
    elif name == "work":
        true = v[0] if "Horner" in plain else sum(range(int(v[0]) + 1))
    elif name in ("power", "diff"):
        true = Fraction(touchy(rule(lines[0]), float(lines[1].split("= ")[1]) if name == "diff" else 1.3)).limit_denominator(2000)
    elif name == "lose":
        true = v[0] - int(lines[0].split("^")[1])
    elif name == "grow":
        true = v[1]
        for _ in range(int(v[2])):
            true *= v[0]
    elif name == "stable":
        ok = lambda t: abs(float(t) ** 500) < 1  # noqa: E731
    elif name == "slope":
        a, h = int(re.search(r"f\((\d) \+ h", lines[1])[1]), Fraction(lines[2].split("= ")[1])
        c = int(re.match(r"f\(x\) = (\d?)x\^2", lines[0])[1] or 1)
        true = (c * (a + h) ** 2 - c * a * a) / h
    elif name == "best":
        top = Fraction(re.search(r"frac\{([\d.]+)\}", lines[0])[1])
        total = lambda h: h + top / h  # noqa: E731
        ok = lambda t: all(total(Fraction(t)) <= total(Fraction(t) * k) for k in (Fraction(9, 10), Fraction(11, 10)))  # noqa: E731
    elif name == "order":
        true = Fraction(math.log2(v[0] / v[1])).limit_denominator(100)
    elif name == "faster":
        true = v[1] ** int(v[0])
    else:
        raise AssertionError(kind)
    ok = ok or (lambda t: abs(value(t) - float(true)) < 1e-9 * max(1, abs(float(true))))
    good = [key for key, text in choices.items() if ok(text)]
    assert good == [q["answer"]] and len(set(choices.values())) == 4, (prompt, choices, q["answer"], good)
    if asked and "accept" in asked:
        assert judge(choices[q["answer"]] if name in ("write",) else typed(f"$`{choices[q['answer']]}`$"), asked["accept"], asked.get("form", "any")) == "right", (prompt, asked["accept"])


def check_flows(kind: str, q: dict, asked: dict | None) -> None:
    """A question about flux and the theorems of Green, Stokes and Gauss. If the question's reason uses one side of a theorem, the other side is added up here."""
    from .test_flow_lessons import across, area, ball, fence, normal, out_of_box, over, ring, round_graph, swirl, through, tube
    from .test_field_lessons import hole, spin, spread, walk, work
    from .test_surface_lessons import grad
    from .texmath import value
    prompt, right = q["prompt"], q["answer"]
    lines, plain = re.findall(r"\$`(.+?)`\$", prompt), re.sub(r"\$`.+?`\$", "", prompt)
    said = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", plain)]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    spots = [tuple(float(v) for v in line.strip("()").split(",")) for line in lines if re.fullmatch(r"\([-\d, ]+\)", line)]
    near = lambda a, b, room=1e-4: abs(a - b) < room * (1 + abs(a))  # noqa: E731
    rule = lambda tex, names="xyz", **known: lambda *p: value(tex.split("=")[-1], {**dict(zip(names, p)), **known})  # noqa: E731

    def each(tex: str, names: str = "xyz", **known):
        rules = [rule(part, names, **known) for part in tex[1:-1].split(", ")]
        return lambda *p: tuple(r(*p) for r in rules)

    name = kind[4:]
    field = next((each(line) for line in lines if re.fullmatch(r"\(.*[xy].*, .*\)", line) and "k" not in line and "d" not in line and "frac" not in line and not re.search("[ut]", line)), None)
    full, half, way = (0, 2 * math.pi), (0, math.pi), -1 if re.search(r"\bclockwise", plain) else 1
    corners = lambda w, h: ((0, 0), (w, 0), (w, h), (0, h), (0, 0))  # noqa: E731
    floor = lambda: tuple((0, v) for v in spots[-1])  # noqa: E731
    true = ok = None
    if name == "wind":
        true = fence(lambda x, y: spots[0], *spots[1:])
    elif name == "turn":
        a, b = spots[0]
        spun = complex(a, b) * (-1j if "right" in plain else 1j)
        true = spun.real, spun.imag
    elif name == "round":
        true = across(field, ring(said[0]), full)
    elif name == "springs":
        side = math.sqrt(said[0])
        true = fence(field, *corners(side, side))
    elif name == "pond":
        true = fence(field, *corners(*spots[-1]))
    elif name == "balance":
        ok = lambda t: near(across(each(lines[1], k=value(t)), ring(1.3, 0.4, 0.2), full), 0)  # noqa: E731
    elif name == "inside":
        true = spin(field, *spots[0])
    elif name in ("box", "grow"):
        true = way * walk(field, *corners(*spots[-1]))
    elif name == "disk":
        true = work(field, ring(said[0], way=way), full)
    elif name == "ring":
        true = work(field, ring(said[1]), full) + work(field, ring(said[0], way=-1), full)
    elif name == "winding":
        m, n = ([1.0] if words[0] else [float(words[1])] for words in re.findall(r"(once)|(\d+) times", plain))
        true = work(hole, lambda t: (2 * math.cos(t), math.sin(t)), (0, 2 * math.pi)) * (m[0] - n[0])
    elif name in ("corners", "kite"):
        true = walk(lambda x, y: (0, x), *spots, spots[0])
    elif name == "ellipse":
        true = work(lambda x, y: (-y, 0), each(lines[0], "t"), full)
    elif name == "spot":
        true = each(lines[0], "uv")(*(float(line.split("=")[1]) for line in lines[1:]))
    elif name == "normal":
        true = normal(lambda x, y: (x, y, rule(lines[0])(x, y)), *spots[0][:2])
    elif name == "cross":
        true = normal(each(lines[0].split("= ")[1], "uv"), *(float(line.split("=")[1]) for line in lines[2:]))
    elif name in ("ball", "coat"):
        true = area(ball(said[0]), half, full) * (said[1] if name == "coat" else 1)
    elif name == "roof":
        true = area(lambda x, y: (x, y, rule(lines[0])(x, y)), *floor())
    elif name == "pipe":
        true = area(tube(said[0]), full, (0, said[1]))
    elif name == "band":
        h, r = said
        true = area(ball(r), (math.acos(h / r), math.pi / 2), full)
    elif name == "height":
        low, high = (float(line.split("=")[1]) for line in lines[:2])
        band = (math.acos(high / said[0]), math.acos(low / said[0])), full
        true = over(lambda x, y, z: z, ball(said[0]), *band) / area(ball(said[0]), *band)
    elif name == "net":
        true = through(lambda *p: spots[0], lambda x, y: (x, y, 0), (0, said[0]), (0, 1)) * (1 if " up " in plain else -1)
    elif name == "slope":
        true = through(lambda *p: spots[0], lambda x, y: (x, y, rule(lines[1])(x, y)), *floor())
    elif name in ("globe", "cubes"):
        true = through(field, ball(said[0]), half, full)
    elif name == "side":
        true = through(field, tube(said[0]), full, (0, said[1]))
    elif name == "film":
        a, b, c = spots[0]
        bent = round_graph(lambda r: said[0] ** 2 - r * r)
        true = through(lambda *p: (a, b, c), bent, (0, said[0]), full)
    elif name == "dome":
        r = math.sqrt(rule(lines[1])(0, 0))
        true = through(swirl(field), round_graph(lambda s: r * r - s * s), (0, r), full, pieces=1)
    elif name == "wire":
        a, b, c = spots[0]
        true = walk(lambda x, y, z: ((b * z - c * y) / 2, (c * x - a * z) / 2, (a * y - b * x) / 2), *spots[1:], spots[1])
    elif name == "source":
        ok = lambda t: near(spread(each(lines[1], k=value(t)), 0.7, 1.3, -0.4), 0)  # noqa: E731
    elif name == "solid":
        size = said[0] ** (1 / 3)
        true = size ** 3 * out_of_box(field)
    elif name == "brick":
        a, b, c = spots[1]
        stretched = lambda x, y, z: tuple(v / s for v, s in zip(field(a * x, b * y, c * z), (a, b, c)))  # noqa: E731
        true = a * b * c * out_of_box(stretched)
    elif name == "charges":
        true = sum(said[1:3])
    elif name == "planet":
        if "tunnel" in plain:
            part = value(lines[0])
            true = said[0] * part ** 3 / part ** 2
        else:
            true = said[0] / said[1] ** 2
    elif name in ("lap", "lap-at"):
        at = spots[0] if spots else (0.7, 1.3)
        true = spread(lambda *p: grad(rule(lines[0]), *p), *at)
    elif name == "theorem":
        words = {"Green's theorem": r"flat (field|region)", "Stokes' theorem": r"in space|curl|soap", "Gauss's theorem": r"closed|box|ball", "The theorem about gradients": r"hill|potential"}
        ok = lambda t: bool(re.search(words[t], plain))  # noqa: E731
    else:
        raise AssertionError(f"no check for {kind}")
    if isinstance(true, tuple):
        ok = lambda t: all(near(a, b) for a, b in zip(true, each(t)(), strict=True))  # noqa: E731
    elif ok is None:
        ok = lambda t: near(true, value(t))  # noqa: E731
    assert [i for i, t in choices.items() if ok(t)] == [right], (prompt, choices, right, true)
    if asked and "accept" in asked:
        typed = asked["accept"][0]
        assert judge(typed, asked["accept"], asked.get("form", "any")) == "right", typed


def check_surfaces(kind: str, q: dict, asked: dict | None) -> None:
    """A question about a function of two letters. Slopes are measured with small steps, so nothing is shared with the code that wrote the question."""
    from .texmath import value
    prompt, right = q["prompt"], q["answer"]
    lines, plain = re.findall(r"\$`(.+?)`\$", prompt), re.sub(r"\$`.+?`\$", "", prompt)
    said = [float(v) for v in re.findall(r"\d+(?:\.\d+)?", plain)]
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    whole = lambda tex: tuple(float(v) for v in tex.strip("()").split(","))  # noqa: E731
    spots = [(0.7, -1.3, 0.9), (-0.4, 0.8, 1.7), (1.1, 0.3, -0.6)]
    world = lambda spot: {**dict(zip("xyz", spot)), "t": spot[0], "e": math.e}  # noqa: E731
    at = lambda tex, *spot: value(tex, world((*spot, 0.0, 0.0)[:3]))  # noqa: E731
    rule = lines[0].split("=", 1)[-1] if lines else ""
    near = lambda a, b: abs(a - b) < 1e-3 * (1 + abs(a) + abs(b))  # noqa: E731

    def slope_of(tex: str, i: int, spot: tuple) -> float:
        step = [v + 1e-4 * (j == i) for j, v in enumerate(spot)], [v - 1e-4 * (j == i) for j, v in enumerate(spot)]
        return (at(tex, *step[0]) - at(tex, *step[1])) / 2e-4

    def twice(tex: str, i: int, j: int, spot: tuple) -> float:
        move = lambda k: tuple(v + 1e-3 * k * (n == j) for n, v in enumerate(spot))  # noqa: E731
        side = lambda s: (at(tex, *(v + 1e-3 * (n == i) for n, v in enumerate(s))) - at(tex, *(v - 1e-3 * (n == i) for n, v in enumerate(s)))) / 2e-3  # noqa: E731
        return (side(move(1)) - side(move(-1))) / 2e-3

    sides = lambda tex: tex.split("=")  # noqa: E731
    level = lambda tex: "{} - ({})".format(*sides(tex))  # noqa: E731
    alike = lambda made, true: all(near(at(made, *s), true(s)) for s in spots)  # noqa: E731
    slopes = lambda tex, spot: tuple(slope_of(tex, i, spot) for i in range(len(spot)))  # noqa: E731
    dot = lambda a, b: sum(v * w for v, w in zip(a, b))  # noqa: E731

    def numbers(goal: float):
        return lambda tex: near(value(tex, {}), goal)

    def places(goal: tuple):
        return lambda tex: all(near(v, w) for v, w in zip(whole(tex), goal, strict=True))

    def fits():
        name = kind[4:]
        if name == "value":
            return numbers(at(rule, *whole(lines[1][1:])))
        if name == "middle":
            grid = [(i, j) for i in range(-13, 14) for j in range(-13, 14)]
            return places((max if "highest" in prompt else min)(grid, key=lambda p: at(rule, *p)))
        if name == "cut":
            p = float(sides(lines[1])[1])
            return lambda tex: alike(sides(tex)[1], lambda s: at(rule, p, s[1]))
        if name == "ring":
            return lambda tex: near(at(rule, float(tex), 0), float(lines[1]))
        if name == "shape":
            along, across = twice(rule, 0, 0, (0.0, 0.0)), twice(rule, 1, 1, (0.0, 0.0))
            bends = {round(math.copysign(1, v)) if abs(v) > 1e-3 else 0 for v in (along, across)}
            goal = {(1,): "bowl", (-1,): "dome", (-1, 1): "saddle", (0,): "plane", (0, 1): "trough"}[tuple(sorted(bends))]
            return lambda text: text == f"A {goal}"
        if name == "path":
            line = sides(lines[0])[1]
            return numbers(at(lines[1], 1e-4, at(line, 1e-4)))
        if name in ("partial", "growth", "wave"):
            i = "xy".index(lines[1][-1])
            return lambda tex: alike(tex, lambda s: slope_of(rule, i, s[:2]))
        if name in ("mixed", "second"):
            i, j = ("xy".index(c) for c in lines[1][-3:-1])
            return lambda tex: alike(tex, lambda s: twice(rule, i, j, s[:2]))
        if name == "slope":
            return numbers(slope_of(rule, "xy".index(lines[1][2]), whole(lines[1][3:])))
        if name == "compass":
            way = {"east": (1, 0), "west": (-1, 0), "north": (0, 1), "south": (0, -1)}[re.search(r"toward the (\w+) at", prompt)[1]]
            return numbers(dot(slopes(rule, whole(lines[3])), way))
        if name == "fits":
            of_x, of_y = sides(lines[0])[1], sides(lines[1])[1]
            return lambda tex: all(near(slope_of(of_x, 1, s[:2]), slope_of(of_y.replace("k", f"{tex} \\cdot ", 1), 0, s[:2])) for s in spots)
        if name == "touch":
            p = whole(lines[1])
            return lambda tex: near(at(sides(tex)[1], *p), at(rule, *p)) and all(near(*pair) for pair in zip(slopes(sides(tex)[1], p), slopes(rule, p)))
        if name in ("plane", "nearby"):
            (p, h), (_, u), (_, v) = re.findall(r"(\([^)]+\)) = (-?\d+)", lines[0])
            i, j = (b - a for a, b in zip(whole(p), whole(lines[1].lstrip("f"))))
            return numbers(float(h) + float(u) * i + float(v) * j)
        if name == "error":
            a, b, i, j = said
            return lambda tex: abs(float(tex) - (a * b - (a - i / 1e3) * (b - j / 1e3)) * 1e3) < 0.01
        if name == "percent":
            i, j = said
            return lambda tex: near(((1 + i / 1e6) ** (e := lambda c: int((re.search(rf"{c}(?:\^(\d))?", rule)[1] or 1)))("x") * (1 + j / 1e6) ** e("y") - 1) * 1e6, float(tex))
        if name == "normal":
            return places((*slopes(rule, whole(lines[1])), -1))
        if name == "arrow":
            down = "down" in prompt
            return places(tuple(-v if down else v for v in slopes(rule, whole(lines[1]))))
        if name == "three":
            return places(slopes(rule, whole(lines[1])))
        if name in ("steepest", "toward", "climb"):
            g = slopes(rule, whole(lines[1])) if name == "climb" else whole(lines[0]) if name == "toward" else tuple(float(sides(t)[1]) for t in lines)
            way = g if name == "steepest" else whole(lines[-1])
            return numbers(dot(g, way) / math.hypot(*way))
        if name == "angle":
            size, angle = said
            return numbers(size * math.cos(math.radians(angle)))
        if name == "flat":
            return lambda tex: max(map(abs, slopes(lines[0], whole(tex)))) < 1e-6
        if name == "level":
            return lambda tex: dot(whole(lines[0]), whole(lines[1].replace("n", tex))) == 0
        if name in ("tangent", "ball"):
            f, p = level(lines[0]), whole(lines[1])

            def touches(tex: str) -> bool:
                g, n = slopes(f, p), slopes(level(tex), p)
                return near(at(level(tex), *p), 0) and all(near(g[i] * n[j], g[j] * n[i]) for i in range(len(p)) for j in range(i))
            return touches
        if name == "walk":
            u, v, i, j = (float(t) for t in re.findall(r"= (-?\d+)", lines[0]))
            return numbers(u * i + v * j)
        if name == "time":
            x, y = sides(lines[1])[1], sides(lines[2])[1]
            z = lambda t: at(rule, value(x, {"t": t}), value(y, {"t": t}))  # noqa: E731
            return lambda tex: all(near(value(tex, {"t": t}), (z(t + 1e-4) - z(t - 1e-4)) / 2e-4) for t in (0.6, 1.2, -0.9))
        if name == "sides":
            a, b, i, j = (v * s for v, s in zip(said, (1, 1, *(1 if w == "grows" else -1 for w in re.findall("grows|shrinks", prompt)))))
            return numbers(((a + i * 1e-5) * (b + j * 1e-5) - (a - i * 1e-5) * (b - j * 1e-5)) / 2e-5)
        if name in ("curve", "implicit"):
            f = level(lines[0])
            p = whole(lines[-1])
            assert near(at(f, *p), 0)
            moved_, follows = (0, 1) if name == "curve" else ("xy".index(lines[-2][-2]), 2)
            g = slopes(f, p)
            return lambda tex: near(value(tex, {}) * g[follows], -g[moved_])
        assert name == "step"
        p, size = whole(lines[2]), float(re.search(r"\d\.\d+", lines[1])[0])
        return places(tuple(v - size * g for v, g in zip(p, slopes(rule, p))))

    ok = fits()
    assert [c for c, text in choices.items() if ok(text)] == [right], (prompt, choices, right)
    if asked and "accept" in asked:
        assert asked["prompt"].split(" Answer as")[0].startswith(prompt.split(" Answer as")[0]), asked["prompt"]
        for text in (*asked["accept"], *([choices[right]] if "\\" not in choices[right] and "{" not in choices[right] else [])):
            assert judge(text, asked["accept"], asked.get("form", "any")) == "right", (asked, text)


def check_four_operations(kind: str, q: dict, asked: dict | None) -> None:
    """A question about the four operations: a line of numbers is worked out, and for the rest, the numbers are tried one after the other."""
    prompt, choices = q["prompt"], {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    plain = re.sub(r"(?<=\d),(?=\d{3})", "", prompt)
    n = [int(v) for v in re.findall(r"\d+", plain)]

    def worked_out(tex: str) -> Fraction:
        code = re.sub(r"\\sqrt\{(\d+)\}", lambda m: str(first(lambda r: r * r == int(m[1]))), tex)
        code = code.replace(r"\times", "*").replace(r"\div", "/").replace("^", "**")
        return Fraction(eval(re.sub(r"\d+", r"Fraction('\g<0>')", code), {"__builtins__": {}, "Fraction": Fraction}))

    def first(fits) -> int:
        return next(x for x in range(100_000) if fits(x))

    def said(text: str) -> int:
        small = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
        tens = "twenty thirty forty fifty sixty seventy eighty ninety".split()
        whole = now = 0
        for word in text.replace("-", " ").split():
            if word == "thousand":
                whole, now = now * 1000, 0
            else:
                now = now * 100 if word == "hundred" else now + (small.index(word) if word in small else 20 + 10 * tens.index(word))
        return whole + now

    def solve() -> int | Fraction:
        lines = re.findall(r"\$`(.+?)`\$", prompt)
        if kind == "ops-worth":
            digit, number = str(n[0]), str(n[1])
            assert number.count(digit) == 1, prompt
            return n[1] - int(number.replace(digit, "0"))
        if kind == "ops-words":
            return said(re.search(r": (.+)\.", prompt)[1])
        if kind == "ops-round":
            unit = {"ten": 10, "hundred": 100, "thousand": 1000}[prompt.split()[-1].strip(".")]
            return min(range(0, n[0] + unit + 1, unit), key=lambda m: (abs(m - n[0]), -m))
        if kind == "ops-smallest":
            unit = {"ten": 10, "hundred": 100, "thousand": 1000}[prompt.split()[-1].strip("?")]
            return first(lambda x: 2 * abs(x - n[0]) <= unit)
        if kind == "ops-gap":
            return first(lambda x: n[0] + x == n[1])
        if kind in ("ops-missing", "ops-digit"):
            left, right = lines[0].split("=")
            return first(lambda x: worked_out(left.replace(r"\square", str(x))) == int(right))
        if kind == "ops-neighbor":
            left, right = lines[0].split("=")
            assert worked_out(left) == int(right), prompt
            return worked_out(lines[1])
        if kind == "ops-box":
            return worked_out(lines[0]) - sum(n[2:])
        if kind == "ops-rest":
            return n[0] % n[1]
        if kind == "ops-groups":
            return first(lambda k: k * n[1] >= n[0]) if "trips" in prompt else first(lambda k: (k + 1) * n[1] > n[0])
        if kind == "ops-back":
            return first(lambda x: divmod(x, n[0]) == (n[1], n[2]))
        if kind == "ops-story":
            if "tickets" in prompt:
                return sum([n[1]] * n[0]) + n[2]
            return first(lambda x: x + n[1] * n[2] == n[0]) if "books" in prompt else first(lambda x: x * n[0] + n[2] == n[1])
        if kind == "ops-time":
            return first(lambda t: divmod(n[0] * 60 + n[1] + t, 60) == (n[2], n[3]))
        if kind == "ops-posts":
            way, gap = (n[0], n[1]) if "both ends" in prompt else (n[1], n[0])
            return len(range(0, way + ("both ends" in prompt), gap))
        if kind == "ops-two":
            found = first(lambda x: x + x + n[1] == n[0])
            return found + n[1] * ("larger" in prompt)
        assert prompt == f"$`{lines[0]}`$", prompt
        return worked_out(lines[0])

    if kind == "ops-largest":
        values = {k: int(v.replace(",", "")) for k, v in choices.items()}
        assert values[q["answer"]] == max(values.values()) and len(set(values.values())) == 4, prompt
        return
    right = solve()
    assert Fraction(choices[q["answer"]]) == right, f"{prompt}: {choices[q['answer']]}, not {right}"
    assert sum(Fraction(v) == right for v in choices.values()) == 1, prompt
    if asked:
        assert Fraction(asked["accept"][0]) == right, prompt


def check_encryption(kind: str, q: dict, asked: dict | None) -> None:
    """A question about the math behind encryption, checked by trying one number after the other."""
    prompt, choices = q["prompt"], {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    n = [int(v) for v in re.findall(r"\d+", prompt)]
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    def common(a: int, b: int) -> int:
        return max(d for d in range(1, a + b) if a % d == b % d == 0)

    def splits(v: int) -> list[int]:
        return [d for d in range(1, v + 1) if v % d == 0]

    def first(fits, start: int = 0) -> int:
        return next(x for x in range(start, 10_000) if fits(x))

    def phi(v: int) -> int:
        return sum(common(k, v) == 1 for k in range(1, v + 1))

    def solve() -> int:
        if kind == "enc-affine":
            return (n[0] * n[3] + n[1]) % 26
        if kind == "enc-back":
            return first(lambda x: (n[0] * x + n[1]) % 26 == n[3])
        if kind == "enc-keys":  # a key is good if no two letters become the same one
            return sum(len({a * x % n[0] for x in range(n[0])}) == n[0] for a in range(n[0])) * n[0]
        if kind in ("enc-xor", "enc-key"):
            return first(lambda c: all((c >> k & 1) == ((n[0] >> k & 1) != (n[1] >> k & 1)) for k in range(8)))
        if kind == "enc-odd":
            return max(d for d in splits(n[0] - 1) if d % 2)
        if kind == "enc-start":
            return n[1] ** max(d for d in splits(n[0] - 1) if d % 2) % n[0]
        if kind == "enc-order":
            return first(lambda k: n[0] ** k % n[1] == 1, 1)
        if kind == "enc-log":
            return first(lambda x: n[0] ** x % n[2] == n[1])
        if kind == "enc-send":
            return n[1] ** n[2] % n[0]
        if kind == "enc-agree":
            return n[2] ** n[1] % n[0]
        if kind == "enc-break":
            p, g, one, two = n
            return two ** first(lambda a: g ** a % p == one) % p
        if kind == "enc-secret-size":
            return phi(n[0] * n[1])
        if kind == "enc-private":
            return first(lambda d: n[2] * d % phi(n[0] * n[1]) == 1)
        if kind in ("enc-lock", "enc-signed"):
            return n[2] ** n[1] % n[0]
        if kind == "enc-open":
            return n[2] ** n[1] % n[0]
        if kind == "enc-primes":
            p, big = splits(n[0])[1:3]
            assert p * big == n[0] and (p - 1) * (big - 1) == n[1], prompt
            return big
        if kind == "enc-hash":
            return first(lambda k: 2 ** k * 2 ** k == 2 ** n[0])
        if kind == "enc-root":
            return first(lambda x: (x * x - n[1]) % n[2] == 0)
        if kind == "enc-split":
            return max(d for d in splits(n[0]) if d * d < n[0])
        if kind == "enc-runners":
            assert max(n[1:3]) < n[0], prompt
            return common(abs(n[1] - n[2]), n[0])
        if kind == "enc-group":
            return len(splits(n[0]))
        if kind == "enc-field":  # x^3 + x + 1 is 11, and its multiples stand for 0
            def times(a: int, b: int) -> int:
                out = 0
                for k in range(4):
                    out ^= (a << k) * (b >> k & 1)
                return out
            whole = times(*n[-2:])
            return first(lambda r: any(times(11, k) == whole ^ r for k in range(8)))
        if kind in ("enc-mirror", "enc-curve"):
            curve = re.search(r"x\^3 \+ (\d*)x \+ (\d+) \\pmod(?:\{(\d+)\})", prompt)
            a, b, p = int(curve[1] or 1), int(curve[2]), int(curve[3])
            points = [(int(x), int(y)) for x, y in re.findall(r"\((\d+), (\d+)\)", prompt)]
            assert all((y * y - x ** 3 - a * x - b) % p == 0 for x, y in points), prompt
            if kind == "enc-mirror":
                return first(lambda y: (y + points[0][1]) % p == 0)
            (x1, y1), (x2, y2) = points  # the line through both points meets the curve in one more
            m = first(lambda m: (m * (x2 - x1) - (y2 - y1)) % p == 0)
            on = [x for x in range(p) if ((y1 + m * (x - x1)) ** 2 - x ** 3 - a * x - b) % p == 0]
            third = [x for x in on if x not in (x1, x2)] or [x for x in on if (2 * x + x1 + x2 - x - m * m) % p == 0]
            assert len(third) == 1, prompt
            return third[0]
        if kind == "enc-line":
            i, y, j, z = n[-4:]
            return first(lambda s: any(s + m * i == y and s + m * j == z for m in range(40)))
        if kind == "enc-pieces":
            p, i, y, j, z = n[1:6]
            return first(lambda s: any((s + m * i - y) % p == (s + m * j - z) % p == 0 for m in range(p)))
        assert kind == "enc-proof", kind
        q_, x, r, c = n[:4]
        return (r + c * x) % q_

    if kind == "enc-shift":
        letter = re.search(r"What does (\w) become", prompt)[1]
        assert choices[q["answer"]] == (letters * 2)[letters.index(letter) + n[0]] and len(set(choices.values())) == 4
        return
    if kind == "enc-square":
        assert [k for k, v in choices.items() if any((x * x - int(v)) % n[0] == 0 for x in range(n[0]))] == [q["answer"]], prompt
        return
    right = solve()
    assert [k for k, v in choices.items() if int(v) == right] == [q["answer"]], (prompt, right)
    for said in re.findall(r"\$`([^`]+)`\$", q["explanation"]):  # the calculations in the explanation are right, too
        if said == "1 + 1 = 0":
            continue
        sides = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"((\1)/(\2))", said.replace(")(", ")*(")).replace(r"\cdot", "*").replace("^", "**").split(" = ")
        values = [eval(side) for side in sides if re.fullmatch(r"[\d+*/(). -]+", side)]
        assert not values or max(values) - min(values) < 1e-6, (prompt, said)
    if asked:
        for typed in [str(right), str(right + 1)]:
            assert (check_answer(typed, asked["accept"][0], asked.get("form", "any")) == "right") == (typed == str(right)), (prompt, typed)


def check_sets(kind: str, q: dict, asked: dict | None) -> None:
    """A question about sets, functions or relations, checked with Python's own sets, or by going through all the cases."""
    from . import texsets as ts
    prompt, choices = q["prompt"], {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    parts = re.findall(r"\$`(.+?)`\$", prompt)
    n = [int(v) for v in re.findall(r"\d+", prompt)]
    right = choices[q["answer"]]
    given = {p[0]: ts.value(p[4:]) for p in parts if re.match(r"[ABUfg] = \\\{", p)}

    def only(good) -> None:
        assert [k for k, tex in choices.items() if good(tex)] == [q["answer"]], (q, right)

    def number(answer: int) -> None:
        only(lambda tex: tex.lstrip("-").isdigit() and int(tex) == answer)
        assert asked and int(asked["accept"][0]) == answer, (asked, answer)

    def values(answer) -> None:
        answer = frozenset(answer)
        only(lambda tex: ts.value(tex) == frozenset(answer))
        assert asked and ts.typed(asked["accept"][0]) == frozenset(answer), (asked, answer)

    def line(tex: str, letter: str, at: int) -> int:
        return eval(re.sub(r"(\d)\(", r"\1*(", re.sub(rf"{letter}(\^2)?", lambda m: f"({at}){'**2' if m[1] else ''}", re.sub(rf"(\d)(?={letter})", r"\1*", tex))))

    def pairs_of(tex: str) -> frozenset:
        return ts.value(tex)

    def closed(pairs) -> frozenset:
        members = {x for p in pairs for x in p}
        reach = {x: {b for a, b in pairs if a == x} for x in members}
        for _ in members:
            reach = {x: ends | {c for b in ends for c in reach[b]} for x, ends in reach.items()}
        return frozenset((x, y) for x, ends in reach.items() for y in ends)

    if kind == "set-members":
        world, rule = re.match(r"\\\{x \\in \\mathbb\{(.)\} \\mid (.+)\\\}$", parts[0]).groups()
        nums, everything = [int(v) for v in re.findall(r"-?\d+", rule)], range(0 if world == "N" else -99, 99)
        test = (lambda x: x * x < nums[1]) if "x^2 <" in rule else (lambda x: x * x == nums[1]) if "x^2 =" in rule else (lambda x: x and nums[0] % x == 0) if "divides" in rule else (
            lambda x: nums[0] < x <= nums[1]) if "\\le" in rule else (lambda x: x < nums[0] and x % nums[1] == 0)
        values(x for x in everything if test(x))
    elif kind == "set-size":
        number(len(set(n)))
    elif kind == "set-subsets":
        if "has" in prompt and "How many members" in prompt:
            number(next(k for k in range(20) if sum(math.comb(k, i) for i in range(k + 1)) == n[0]))
        else:
            number(sum(math.comb(n[0], i) for i in range(n[0] + ("proper" not in prompt))))
    elif kind in ("set-combine", "set-outside"):
        values(ts.value(parts[-1], given))
    elif kind == "set-same":
        only(lambda tex: ts.always(f"{parts[0]} = {tex}"))
    elif kind == "set-true":
        only(ts.value)
    elif kind == "set-union":
        a, b, c = n
        both = [k for k in range(min(a, b) + 1) if ("cup B| =" in prompt and a + b - k == c) or ("cap B| =" in prompt and k == c)]
        assert len(both) == 1
        number(both[0] if "cup B| =" in prompt else len({*range(a), *range(a - c, a - c + b)}))
    elif kind == "set-neither":
        people, a, b, both = n
        one, two = set(range(a)), set(range(a - both, a - both + b))
        assert max(one | two) < people
        number(people - len(one | two) if "neither" in prompt else len(one ^ two) if "exactly one" in prompt else len(one - two))
    elif kind == "set-divisible":
        number(sum(k % n[2] == 0 or k % n[3] == 0 for k in range(1, n[1] + 1)))
    elif kind == "set-three":
        a, b, c, ab, ac, bc, every = n
        cells = [a - ab - ac + every, b - ab - bc + every, c - ac - bc + every, ab - every, ac - every, bc - every, every]
        assert min(cells) >= 0
        number(sum(cells))
    elif kind == "set-product":
        if "a < b" in prompt:
            number(sum(1 for _ in itertools.combinations(range(n[2]), 2)))
        else:
            number(len(list(itertools.product(range(n[0]), range(n[1])))) if "How many pairs" in prompt else n[0] // n[1])
    elif kind == "set-functions":
        number(sum(1 for _ in itertools.product(range(n[1]), repeat=n[0])))
    elif kind in ("set-arrows", "set-kind"):
        def sort(pairs, start, goal) -> str:
            ends = [b for _, b in pairs]
            if sorted(a for a, _ in pairs) != sorted(start) or not set(ends) <= goal:
                return ""
            return {(True, True): "injective and surjective", (True, False): "injective, but not surjective", (False, True): "surjective, but not injective",
                    (False, False): "neither injective nor surjective"}[len(set(ends)) == len(ends), set(ends) == goal]
        if kind == "set-arrows":
            only(lambda tex: sort(pairs_of(tex), *map(ts.value, parts)))
        else:
            only(lambda tex: tex == sort(*map(ts.value, parts)))
    elif kind == "set-image":
        values(line(parts[0].split(" = ")[1], "x", x) for x in ts.value(parts[1]))
    elif kind == "set-round":
        if "guests" in prompt:
            number(next(k for k in range(99) if k * n[1] >= n[0]))
        else:
            x = float(re.search(r"-?\d+\.\d", prompt)[0])
            number(max(k for k in range(-99, 99) if k <= x) if "floor" in prompt else min(k for k in range(-99, 99) if k >= x))
    elif kind == "set-chain":
        rules = {p[0]: p.split(" = ")[1] for p in parts[:2]}
        second, first, x = re.match(r"\((\w) \\circ (\w)\)\((-?\d+)\)$", parts[2]).groups()
        number(line(rules[second], "x", line(rules[first], "x", int(x))))
    elif kind == "set-steps":
        values((a, dict(given["g"])[b]) for a, b in given["f"])
    elif kind == "set-shift":
        if "f^" in prompt:
            k, m, y = int(re.search(r"x \+ (\d+)", prompt)[1]), n[1], int(re.search(r"\((\d+)\)`", prompt)[1])
            only(lambda tex: 0 <= int(tex) < m and (int(tex) + k) % m == y)
            number(int(right))
        else:
            number((n[0] + n[1]) % n[2])
    elif kind == "set-property":
        three = (1, 2, 3)
        tests = {
            "reflexive": lambda r: {(x, x) for x in three} <= r, "symmetric": lambda r: r == {(b, a) for a, b in r}, "transitive": lambda r: closed(r) == r,
            "antisymmetric": lambda r: not any((b, a) in r for a, b in r if a != b),
        }
        test = tests[re.search(r"is (\w+)\?", prompt)[1]]
        only(lambda tex: test(pairs_of(tex)))
    elif kind == "set-missing":
        links = pairs_of(parts[0])
        only(lambda tex: closed(links) == links | {ts.value(tex)})
        assert asked and ts.typed(asked["accept"][0]) == ts.value(right)
    elif kind == "set-class":
        values(k for k in range(1, n[1] + 1) if (k - n[2]) % n[3] == 0)
    elif kind == "set-congruent":
        only(lambda tex: (lambda v: (v[0] - v[1]) % v[2] == 0)([int(x) for x in re.findall(r"-?\d+", tex)]))
    elif kind == "set-weekday":
        day = datetime.date(2024, 1, 1)
        while f"{day:%A}" not in prompt:
            day += datetime.timedelta(1)
        only(lambda tex: tex == f"{day + datetime.timedelta(n[0]):%A}")
        assert asked and asked["accept"][0] == right
    elif kind == "set-classes":
        numbers = range(-n[0], n[0] + 1) if "square" in prompt else range(n[0] * 3) if "divisible" in prompt else range(1, n[1] + 1)
        number(len({x * x if "square" in prompt else x % n[0] if "divisible" in prompt else len(str(x)) for x in numbers}))
    elif kind == "set-closure":
        number(len(closed(pairs_of(parts[0]))))
    elif kind == "set-order":
        rules = re.findall(r"\$`(\w)`\$ before \$`(\w)`\$", prompt)
        only(lambda tex: all(tex.index(a) < tex.index(b) for a, b in rules) and len(set(tex.split(", "))) == 5)
    elif kind == "set-hasse":
        members = ts.value(parts[0])
        number(sum(a != b and b % a == 0 and all(c in (a, b) or c % a or b % c for c in members) for a in members for b in members))
    elif kind == "set-list":
        numbers = [0] + [s * k for k in range(1, 99) for s in (1, -1)]
        number(numbers.index(int(parts[1])) if "At which place" in prompt else numbers[n[-1]])
    elif kind == "set-diagonal":
        rows = [p[2:] for p in parts]
        number_ = "0." + "".join("5" if rows[i][i] == "4" else "4" for i in range(4))
        only(lambda tex: tex == number_)
        assert asked and asked["accept"] == [number_]
    elif kind == "set-countable":
        large = ("real", "subsets", "endless", "aren't", "points")
        only(lambda tex: any(w in tex for w in large) == ("uncountable" in prompt))
    else:
        raise AssertionError(kind)


def check_logic(kind: str, q: dict, asked: dict | None) -> None:
    """A question about logic, checked with truth tables from ``texlogic``, by trying, or by playing the game that is asked about."""
    from . import texlogic as tl
    from .texmath import value
    prompt, choices = q["prompt"], {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    parts = re.findall(r"\$`(.+?)`\$", prompt)
    n = [int(v) for v in re.findall(r"\d+", prompt)]
    letters, right = "pqr", choices[q["answer"]]
    column = lambda tex: tl.column(tex, letters)  # noqa: E731

    def only(good) -> None:
        assert [k for k, tex in choices.items() if good(tex)] == [q["answer"]], (q, right)

    def number(answer: int, base: int = 10) -> None:
        only(lambda tex: int(tex, base) == answer)
        assert asked and int(asked["accept"][0], base) == answer, (asked, answer)

    def statement(good) -> None:
        only(lambda tex: column(tex) == good)
        if asked and "accept" in asked:
            assert column(tl.typed(asked["accept"][0])) == good, asked

    def formula(letter: str, good) -> None:
        only(lambda tex: all(value(tex, {letter: k}) == good(k) for k in range(1, 8)))
        assert asked and all(value(asked["accept"][0], {letter: k}) == good(k) for k in range(1, 8)), asked

    if kind == "log-rows":
        number(sum(column(parts[0])))
    elif kind == "log-size":
        number(sum(1 for _ in itertools.product("TF", repeat=n[0])))
    elif kind == "log-which":
        row = {x: said == "true" for x, said in re.findall(r"\$`(\w)`\$ is (true|false)", prompt)}
        only(lambda tex: tl.holds(tex, row))
    elif kind == "log-column":
        shown = [x == "T" for x in re.search(r"column ((?:[TF], ){3}[TF])", prompt)[1].split(", ")]
        only(lambda tex: tl.column(tex, "pq") == shown)
        assert asked and tl.column(tl.typed(asked["accept"][0]), "pq") == shown
    elif kind == "log-binary":
        number(sum(int(x, 2) for x in parts[0].split(" + ")), 2)
    elif kind == "log-island":
        knights = {"both knaves": lambda a, b: a + b == 0, "At least one of us is a knave": lambda a, b: a + b < 2, "same kind": lambda a, b: a + b != 1, "different kinds": lambda a, b: a + b == 1, "Exactly one": lambda a, b: a + b == 1,
                   "\"The other one is a knave": lambda a, b: b == 0, "\"The other one is a knight": lambda a, b: b == 1, "I'm a knave, or": lambda a, b: a <= b, "I'm a knight, and": lambda a, b: a > b}
        one, two = (next(rule for words, rule in knights.items() if words in said) for said in re.findall(r"says: (\"[^\"]+)", prompt))
        fits = [(a, b) for a in (0, 1) for b in (0, 1) if one(a, b) == a and two(b, a) == b]
        assert len(fits) == 1
        only(lambda text: tuple(int(x == "knight") for x in re.findall(r"knight|knave", text)) == fits[0])
    elif kind == "log-fits":
        number(sum(a and b for a, b in zip(column(parts[3]), column(parts[4]))))
    elif kind in ("log-negate", "log-arrow"):
        statement(column(parts[0]))
        assert not re.search(r"\\to|\\neg\s*\(|\\neg\s*\\neg", right) and asked["form"] == "inside"
    elif kind == "log-outside":
        letter = next(x for x in "xyn" if x in parts[0])
        plain = lambda tex: re.sub(r"\\text\{ or \}", "or", tex).replace(r"\le", "<=").replace(r"\ge", ">=")  # noqa: E731
        good = lambda tex: all(eval(plain(tex), {letter: x / 2}) != eval(plain(parts[0]), {letter: x / 2}) for x in range(-40, 41))  # noqa: E731
        only(good)
        assert good(asked["accept"][0])
    elif kind == "log-relative":
        start, end = parts[0].split(r" \to ")
        turned = lambda x: x.removeprefix(r"\neg ") if x[0] == "\\" else rf"\neg {x}"  # noqa: E731
        only(lambda tex: tex == {"converse": rf"{end} \to {start}", "inverse": rf"{turned(start)} \to {turned(end)}", "contrapositive": rf"{turned(end)} \to {turned(start)}"}[prompt.split()[2]])
        assert tl.same(right, parts[0]) == ("contrapositive" in prompt)
    elif kind == "log-short":
        statement(column(parts[0]))
        assert len(tl.tokens(right)) < len(tl.tokens(parts[0]))
    elif kind == "log-argument":
        left = [row for row in tl.rows(letters) if all(tl.holds(p, row) for p in parts)]
        assert left
        only(lambda tex: all(tl.holds(tex, row) for row in left))
    elif kind == "log-example":
        a, b = parts[0].split("=")
        found = [k for k in range(1, 400) if value(a, {"n": k}) == value(b, {"n": k})]
        assert len(found) == 1
        number(found[0])
    elif kind == "log-break":
        a, b = parts[0].split("<")
        number(next(k for k in range(1, 400) if value(a, {"n": k}) >= value(b, {"n": k})))
    elif kind == "log-turn":
        spaces = [range(-3, 4), (0,), (1,), (5,), (0, 1), (-1, 2), (3, 4, 9), range(10), (2, 3), (-2,), (9,), (4, 5), (0, 3), (1, 2, 6), (0, 7), (-9, 0, 9)]
        do = {"<": lambda a, b: a < b, ">": lambda a, b: a > b, "=": lambda a, b: a == b, r"\le": lambda a, b: a <= b, r"\ge": lambda a, b: a >= b, r"\ne": lambda a, b: a != b}

        def is_so(line: str, space) -> bool:
            one, two, rest = re.fullmatch(r"\\(forall|exists) x \\, \\(forall|exists) y: (.+)", line).groups()
            left, sign, k = rest.rsplit(" ", 2)
            every = {"forall": all, "exists": any}
            return every[one](every[two](do[sign](value(left, {"x": x, "y": y}), int(k)) for y in space) for x in space)
        assert all(is_so(right, s) != is_so(parts[0], s) for s in spaces)
        count = lambda line: re.findall("forall|exists", line)  # noqa: E731
        only(lambda tex: all(a != b for a, b in zip(count(tex), count(parts[0]))) and tex.rsplit(" ", 2)[1] != parts[0].rsplit(" ", 2)[1])
    elif kind == "log-inside":
        whole, tail = parts[1].split("=")[0], int(parts[1].endswith("+ 1"))
        formula("k", lambda k: (value(whole, {"n": value(parts[0].split("=")[1], {"k": k})}) - tail) / 2)
    elif kind == "log-remainder":
        found = {value(parts[1], {"n": n[1] * k + n[0]}) % n[1] for k in range(8)}
        assert len(found) == 1
        number(int(found.pop()))
    elif kind == "log-socks":  # with the worst luck, everything is spread as evenly as possible
        many, boxes = n[:2]
        full, taken = [0] * boxes, 0
        while max(full) < many:
            full[taken % boxes] += 1
            taken += 1
        number(taken)
    elif kind == "log-partners":
        taken = []
        for x in range(1, n[1] + 1):
            taken += [x] * (n[2] - x not in taken)
        number(len(taken) + 1)
    elif kind in ("log-odds", "log-gauss"):
        a, b, c, last = map(int, re.findall(r"\d+", parts[0]))
        assert b - a == c - b
        number(sum(range(a, last + 1, b - a)))
    elif kind in ("log-next", "log-closed"):
        first, last = parts[0].split(r"\ldots + ")
        term = lambda k: value(last, {"n": k})  # noqa: E731
        assert [int(x) for x in first.split(" + ") if x] == [term(k) for k in (1, 2, 3)]
        formula("n", (lambda k: term(k + 1)) if kind == "log-next" else lambda k: sum(term(j) for j in range(1, k + 1)))
    elif kind == "log-stamps":
        a, b = n
        number(max(set(range(200)) - {a * x + b * y for x in range(120) for y in range(120)}))
    elif kind == "log-tiles":
        tiles = lambda side: 4 * tiles(side // 2) + 1 if side > 1 else 0  # noqa: E731
        number(tiles(n[0]))
    elif kind == "log-breaks":
        split = lambda a, b: 0 if a * b == 1 else 1 + (split(1, b) + split(a - 1, b) if a > 1 else split(1, 1) + split(1, b - 1))  # noqa: E731
        number(split(1, n[0]) if "tournament" in prompt else split(*n))
    elif kind == "log-subtract":
        a, b = n
        while a != b:
            a, b = max(a, b) - min(a, b), min(a, b)
        number(a)
    elif kind == "log-reach":
        start, step = n[:2]
        only(lambda tex: int(tex) in range(start, 1000, step))
    elif kind == "log-wipe":
        board, extra = list(range(1, n[1] + 1)), {"plus": 1, "minus": -1}.get((re.search("plus|minus", prompt) or [""])[0], 0)
        while len(board) > 1:
            board.append(board.pop(0) + board.pop(-1) + extra)
        number(board[0])
    else:
        raise AssertionError(f"nothing checks {kind} yet")


def connection_answer(kind: str, prompt: str) -> Fraction | float:
    """The answer to a question about connections, found another way than in the question: from lists that fit the numbers, or by trying."""
    ask, tex = prompt.split("\n\n")
    words, n = ([Fraction(v) for v in re.findall(r"-?\d+(?:\.\d+)?", re.sub(r"[xym]_\d|- (?=\d)", lambda m: "-" if m[0][0] == "-" else "", text))] for text in (ask, tex))

    def line() -> tuple[Fraction, Fraction]:
        """The slope and the height of the line that is written there."""
        m = re.search(r"= (-?\d*)x ([+-]) (\d+)", prompt)
        return Fraction({"": 1, "-": -1}.get(m[1], m[1])), Fraction(f"{m[2]}{m[3]}")

    def fitting(r: Fraction, sx: Fraction, sy: Fraction) -> tuple[list[float], list[float]]:
        """Four pairs with exactly this correlation and these standard deviations."""
        u, v, rest = [1, 1, -1, -1], [1, -1, 1, -1], math.sqrt(1 - r * r)
        k = math.sqrt(3 / 4)
        return [k * float(sx) * a for a in u], [k * float(sy) * (float(r) * a + rest * b) for a, b in zip(u, v)]

    points = [(Fraction(a), Fraction(b)) for a, b in re.findall(r"\((-?\d+), (-?\d+)\)", tex)]
    if kind == "cor-predict":
        (m, b), x = line(), int(n[-1])
        return b + sum(m for _ in range(x))
    if kind == "cor-points":
        (x, y), (u, v) = points
        return y + (v - y) * (words[-1] - x) / (u - x)
    if kind == "cor-more":
        m, b = line()
        return m * (100 + words[0]) + b - (m * 100 + b)
    if kind == "cor-gap":
        m, b = line()
        return next(d for d in range(-50, 51) if m * points[0][0] + b + d == points[0][1])
    if kind == "cor-growth":
        value = n[0]
        for _ in range(int(n[2])):
            value *= n[1]
        return value
    if kind == "cor-products":  # multiplied out: the sum of the products, less what the means make
        half = len(n) // 2
        xs, ys = n[:half], n[half:]
        assert [Fraction(sum(vs), half) for vs in (xs, ys)] == words
        return sum(x * y for x, y in zip(xs, ys)) - Fraction(sum(xs) * sum(ys), half)
    if kind == "cor-cov":
        return next(k for k in range(-20, 21) if sum(k for _ in range(int(words[0]) - 1)) == n[0])
    if kind == "cor-r":
        r = n[0] / (n[1] * n[2])
        assert math.isclose(statistics.covariance(*fitting(r, n[1], n[2])), n[0])
        return r
    if kind == "cor-sums":
        r = next(r for k in range(-99, 100) if k * k * n[1] * n[2] == n[0] * n[0] * 10000 and (r := Fraction(k, 100)) * n[0] > 0)
        return r
    if kind == "cor-units":
        xs, ys = [1, 2, 3], [0, 0, 0]
        ys[0], ys[2] = int(-n[0]), int(n[0])
        changed = [x * words[0] if "times" in ask else x + words[0] for x in xs]
        return Fraction(statistics.covariance(changed, [Fraction(y) for y in ys])).limit_denominator(100)
    if kind == "cor-ranks":
        return statistics.correlation(n[:5], n[5:])
    if kind in ("cor-slope", "cor-start"):
        if kind == "cor-slope":
            return next(m for m in range(-20, 21) if m * n[1] == n[0])
        return next(b for b in range(-300, 300) if n[0] * n[1] + b == n[2])
    if kind == "cor-from-r":
        return round(statistics.linear_regression(*fitting(*n)).slope, 9)
    if kind == "cor-dots":
        return round(statistics.linear_regression(*zip(*points)).slope, 9)
    if kind == "cor-squares":
        m, b = line()
        return sum((y - m * x - b) ** 2 for x, y in points)
    if kind == "cor-explained":
        xs, ys = fitting(n[0], Fraction(1), Fraction(1))
        slope, start = statistics.linear_regression(xs, ys)
        left = sum((y - slope * x - start) ** 2 for x, y in zip(xs, ys)) / sum(y * y for y in ys)
        return round(left if "**not**" in ask else 1 - left, 9)
    if kind == "cor-share":
        return (words[0] - words[1]) / words[0]
    if kind == "cor-usual":
        return next(s for s in range(1, 100) if s * s * len(range(2, int(n[0]))) == words[0])
    if kind == "cor-middle":
        return n[0] + (words[0] - n[0]) * n[1]
    if kind == "cor-both":
        return n[0] * n[1]
    if kind == "cor-t":
        return next(t for t in range(-20, 21) if t * n[1] == n[0])
    if kind == "cor-free":
        return len(range(2, int(n[0])))
    if kind == "cor-error":
        return math.sqrt(n[0] ** 2 / n[1])
    assert kind == "cor-net", kind
    m, b = line()
    return m * n[-1] + b + (-words[0] if "begin" in ask else words[0])


def quarters(values: list[int]) -> tuple[float, float]:
    """The first and the third quartile, without the median of an odd list."""
    values, half = sorted(values), len(values) // 2
    return statistics.median(values[:half]), statistics.median(values[-half:])


def data_answer(kind: str, prompt: str) -> float | str:
    """The answer to a question about data, worked out with Python's own statistics."""
    said, given = prompt.split("$`", 1)[0], re.findall(r"\$`(.+?)`\$", prompt)[-1]
    n = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", re.sub(r"_\d", "", given))]
    words = [int(v) for v in re.findall(r"\d+", said)]
    simple = {"dat-mean": statistics.mean, "dat-median": statistics.median, "dat-mode": statistics.mode, "dat-variance": statistics.pvariance, "dat-sd": statistics.pstdev, "dat-sample": statistics.variance,
              "dat-geo": statistics.geometric_mean, "dat-speed": statistics.harmonic_mean, "dat-range": lambda v: max(v) - min(v)}
    if kind in simple:
        return simple[kind](n)
    if kind == "dat-missing":
        return words[0] * (len(n) + 1) - sum(n)
    if kind == "dat-next":
        return words[2] * (words[0] + 1) - words[0] * words[1]
    if kind == "dat-join":
        return statistics.mean([n[0]] * words[0] + [n[1]] * words[1])
    if kind in ("dat-quartile", "dat-iqr"):
        low, high = quarters(n)
        return high - low if kind == "dat-iqr" else high if "third" in said else low
    if kind == "dat-fence":
        return n[1] + 1.5 * (n[1] - n[0]) if "upper" in said else n[0] - 1.5 * (n[1] - n[0])
    if kind == "dat-stranger":
        low, high = quarters(n)
        (far,) = (v for v in n if not low - 1.5 * (high - low) <= v <= high + 1.5 * (high - low))
        return far
    if kind == "dat-share":
        return 100 * words[0] / words[1]
    if kind == "dat-grow":
        return 100 * (n[1] / n[0] - 1)
    if kind == "dat-table":
        _, a, first, b, second, c, third = words
        assert a + b + c == 10
        return statistics.mean([first] * a + [second] * b + [third] * c)
    if kind == "dat-move":  # a list with this mean and this spread, moved value by value
        mean, spread = n[:2]
        rule = given.split("y = ")[1]
        moved = [float(run(f"subs({rule}, x = {v:g})").text) for v in (mean - spread, mean + spread)]
        return statistics.mean(moved) if "mean" in said else statistics.pstdev(moved)
    if kind == "dat-z":
        return float(run(f"decimal(zscore({n[2]:g}, {n[0]:g}, {n[1]:g}))").text)
    if kind == "dat-zback":
        return n[0] + n[1] * n[2]
    if kind == "dat-change":
        before = [float(v) for v in range(words[0])]
        after = [*before[:-1], before[-1] + words[1]]
        middle = statistics.mean if "the mean" in said else statistics.median
        return middle(after) - middle(before)
    assert kind == "dat-shape", kind
    return DATA_SHAPES[0 if n[0] > n[1] else 1 if n[0] < n[1] else 2]


def check_data(kind: str, q: dict) -> None:
    solved = data_answer(kind, q["prompt"])
    for c in q["choices"]:
        text = c["text"].strip("$`")
        same = text == solved if isinstance(solved, str) else abs(float(text) - solved) < 1e-9
        assert same == (c["id"] == q["answer"]), (q["prompt"], solved, c)
    assert len({c["text"] for c in q["choices"]}) == 4, q


def in_words(tex: str) -> str:
    """A formula from a question about change, as somebody types it."""
    tex = re.sub(r"\^\{([^{}]+)\}", r"^(\1)", tex.replace("\\left", "").replace("\\right", "").replace("\\,", ""))
    tex = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", tex)
    return tex.replace("\\cdot", "*").replace("\\ln x", "ln(x)").replace("\\", "").replace("{", "(").replace("}", ")")


def change_answer(kind: str, prompt: str) -> str:
    """The answer to a question about differential equations, from the math tools."""
    maths = re.findall(r"\$`(.+?)`\$", prompt)
    equation, *starts = map(in_words, maths[-1].split(r", \quad "))
    left, right = equation.split(" = ")
    if kind == "deq-slope":
        x, y = maths[0].strip("()").split(", ")
        return run(f"subs({right}, x = {x}, y = {y})").text
    if kind == "deq-euler":
        return run(f"euler({equation}, {starts[0]}, 1, 2)").text
    if kind == "deq-half":
        life, time = re.findall(r"(\d+) days", prompt)
        return run(f"{right}*(1/2)^({time}/{life})").text
    if kind == "deq-double":
        time, more = re.fullmatch(r"y\((\d+)\) = (\d+)", starts[0]).groups()
        return run(f"{time}/log2({more}/{right})").text
    if kind == "deq-rest":
        return run(f"rests({equation})").text
    if kind == "deq-stable":
        return re.search(r"(-?\d+) is stable", run(f"rests({equation})").note)[1]
    if kind == "deq-factor":
        part = left.removeprefix("y'").strip().removesuffix("y").replace("+ ", "").replace("- ", "-")
        return run(f"subs(e^(integrate({part + '1' if part in ('', '-') else part}, x)), C = 0)").text.replace("abs(x)", "x")
    if kind == "deq-tank":
        volume, grams, liters = re.search(r"holds (\d+) liters.* with (\d+) grams.* flows in, (\d+) liters", prompt).groups()
        return run(f"{grams}*{liters} - {liters}*{right}/{volume}").text
    if kind == "deq-zeros":
        quadratic = left.replace("y''", "r^2").replace("y'", "r").replace("y", "")
        return max(run(f"solve({quadratic} = 0, r)").text.replace("r = ", "").split(" or "), key=int)
    if kind == "deq-door":  # the solution says it: waves or not, and an exponent or not
        found = run(equation).text
        return DOORS[(1 if "e^" in found else 0) if "cos" in found else 2 if "B*x" in found else 3]
    return run(", ".join([equation, *starts])).text


def check_change(kind: str, q: dict, asked: dict) -> None:
    choices = {c["id"]: c["text"].strip("$`") for c in q["choices"]}
    assert len(set(choices.values())) == 4, q
    if kind in ("deq-fits", "deq-push", "deq-line", "deq-rhythm", "deq-fade"):  # each choice is put into the equation
        maths = re.findall(r"\$`(.+?)`\$", q["prompt"])
        for key, choice in choices.items():
            there = in_words(maths[0]).replace("K", f"({in_words(choice)})*") if kind in ("deq-fits", "deq-rhythm") else in_words(choice)
            assert run(f"issolution({there}, {in_words(maths[-1])})").text == ("true" if key == q["answer"] else "false"), (q, there)
        return
    solved = change_answer(kind, q["prompt"])
    if kind == "deq-door":
        assert solved == choices[q["answer"]], (q["prompt"], solved)
        return
    assert judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
    for key, choice in choices.items():
        assert judge(in_words(choice), asked["accept"], "any") == ("right" if key == q["answer"] else "wrong"), (q, choice)


def series_answer(kind: str, prompt: str) -> str:
    """The answer to a question about series, from the math tools."""
    from .test_trigonometry_lessons import plain
    maths = re.findall(r"`(.+?)`", prompt)

    def line(tex: str) -> str:
        return plain(re.sub(r"\^\{([^{}]+)\}", r"^(\1)", tex).replace("\\,", "").replace("\\quad", "").replace("\\pi", "*pi"))

    given = maths[-1]
    if m := re.match(r"\\sum_\{k=(\d+)\}\^\{\\infty\} (.+)", given):
        start, term = int(m[1]), line(re.sub(r"\^k (?!\\cdot)", "^k*", re.sub(r"\\sqrt\[(.)\]\{(\w+)\}", r"\2^{1/\1}", m[2])))
    at = lambda k: re.sub("k", f"({k})", term)  # noqa: E731
    if kind in ("ser-geometric", "ser-telescope", "ser-weighted", "ser-known", "ser-function"):
        return run(f"sum({term}, k, {start}, inf)").text
    if kind == "ser-partial":
        return run(f"sum({term}, k, 1, {maths[0][2:]})").text
    if kind == "ser-sums":
        return run(f"limit({line(given.split(' = ')[1])}, n, inf)").text
    if kind == "ser-near":
        return run(f"limit({line(given.split('} ', 1)[1])}, x, 0)").text
    if kind == "ser-like":
        return next(str(p) for p in range(1, 9) if run(f"limit(({term})*k^{p}, k, inf)").text not in ("0", "inf"))
    if kind == "ser-ratio":
        return run(f"limit(({at('k + 1')})/({term}), k, inf)").text
    if kind == "ser-root":
        return run(f"limit({term.removesuffix('^k')}, k, inf)").text
    if kind == "ser-error":
        return run(f"abs({at(re.search(r'after (.+?) terms', prompt)[1])})").text
    if kind == "ser-sure":
        found = run(f"converges({term}, k, {start})")
        to_0 = run(f"limit({term.removeprefix('(-1)^k*').replace('(-1)^k', '1')}, k, inf)").text == "0" if found.text == "diverges" else True
        return SERIES_ENDS[(0 if "conditionally" not in found.note else 1) if found.text == "converges" else 3 if to_0 else 2]
    if kind == "ser-radius":
        return re.search(r"radius of convergence is (.+)\.", run(f"interval({term}, k, x, {start})").note)[1]
    if kind == "ser-interval":
        return run(f"interval({term}, k, x, {start})").text
    if kind in ("ser-front", "ser-any"):
        n = int(maths[0][2:])
        return run(f"subs(taylor({line(given)}, 0, {n}) - taylor({line(given)}, 0, {n - 1}), x = 1)").text
    if kind == "ser-copy":
        return run(f"taylor({line(given)}, 0, 2)").text
    if kind == "ser-center":
        zero, first, second = (line(part.split(" = ")[1]).strip(", ") for part in given.split("\\quad"))
        return run(f"{zero} + ({first})*(x - ({maths[0]})) + ({second})/2*(x - ({maths[0]}))^2").text
    if kind == "ser-back":
        return run(f"subs(diff({line(given.split(' = ')[1].removesuffix(' + ' + chr(92) + 'dots'))}, x, {maths[0].count(chr(39))}), x = 0)").text
    if kind == "ser-bound":
        real, copy = (line(part) for part in given.split(" \\approx "))
        gaps = (run(f"subs(abs(taylor({real}, 0, {n}) - ({copy})), x = {line(maths[0]).split(' = ')[1]})").text for n in range(2, 6))
        return next(g for g in gaps if g != "0")
    if kind == "ser-bounce":
        height = re.search(r"height of (\d+) m", prompt)[1]
        return run(f"{height} + 2*sum({height}*({line(maths[0])})^k, k, 1, inf)").text
    return run(line(given)).text


def derivative_answer(kind: str, prompt: str) -> str:
    """The answer to a question about derivatives, from the math tools."""
    from .test_trigonometry_lessons import plain
    maths = re.findall(r"`(.+?)`", prompt)
    if kind in ("der-numbers", "der-gears"):
        given = dict(part.split(" = ") for part in maths[-1].split(r", \quad "))
        if kind == "der-gears":
            place = maths[1].split(" = ")[1]
            inner, outer = given["g'(" + place + ")"], given["f'(" + given["g(" + place + ")"] + ")"]
            return run(f"({inner})*({outer})").text
        # u and v are lines with these values and slopes at x = 0
        u, v = (f"({given[n]} + ({given[n + chr(39)]})*x)" for n in "uv")
        return run(f"subs(diff({u}{'/' if 'frac' in maths[0] else '*'}{v}), x = 0)").text
    if kind == "der-circle":
        return run(f"implicit({maths[-1]}, {maths[0]})").text
    if kind == "der-stop":
        return run(f"solve(diff({maths[1].split(' = ')[1]}, t) = 0)").text.split(" = ")[1]
    rule = re.sub(r"\^\{(.+)\}", r"^(\1)", maths[-1].split(" = ")[1])
    rule = rule if "e^(" in rule else plain(rule)
    if kind in ("der-slope", "der-root"):
        return run(f"subs(diff({rule}), {maths[0]})").text
    if kind == "der-level":
        return run(f"solve(diff({rule}) = 0)").text.split(" = ")[1]
    if kind == "der-inverse":
        place = run(f"solve({rule} = {maths[0].split(' = ')[1]})").text.split(" or ")[0].split(" = ")[1]
        return run(f"1/subs(diff({rule}), x = {place})").text
    return run(f"diff({rule}{', x, 2' if kind == 'der-second' else ''})").text


def extreme_answer(kind: str, prompt: str) -> str:
    """The answer to a question about what derivatives are good for, from the math tools."""
    from .test_trigonometry_lessons import plain
    maths = re.findall(r"`(.+?)`", prompt)
    numbers = [int(n) for n in re.findall(r"\d+", re.sub(r"\$`.+?`\$", "", prompt))]
    if kind == "ext-fight":
        rule = re.sub(r"e\^\{(\w+)\}", r"e^(\1)", maths[0].removeprefix(r"\lim_{x \to 0} "))
        top, low = re.match(r"\\frac\{(.+)\}\{(.+)\}$", rule).groups()
        return run(f"limit(({top if 'e^' in top else plain(top)})/({plain(low)}), x, 0)").text
    if kind == "ext-ladder":
        foot, speed = maths[2].split(" = ")[1], numbers[0]
        return run(f"subs(diff(sqrt({maths[3].split(' = ')[1]} - ({foot} + {speed}t)^2)), t = 0)").text
    if kind == "ext-grow":
        speed, side = numbers
        return run(f"subs(diff(({side} + {speed}t)^{3 if 'cube' in prompt else 2}), t = 0)").text
    if kind == "ext-estimate":
        inside = re.search(r"\d+", maths[1])[0]
        return run(f"linearize(sqrt(x), {maths[0].split(' = ')[1]}, {inside})").text
    if kind == "ext-product":
        rule = f"x*({numbers[0]} - 2x)" if "fence" in prompt else f"x*({numbers[0]} - x)"
        return run(f"extremes({rule}, 0, {numbers[0]}{'/2' if 'fence' in prompt else ''})").text.strip("[]").split(", ")[1]
    if kind in ("ext-box", "ext-price"):
        rule, end = (f"x*({numbers[0]} - 2x)^2", f"{numbers[0]}/2") if kind == "ext-box" else (f"x*({maths[1].replace('p', 'x')})", run(f"solve({maths[1]} = 0)").text.split(" = ")[1])
        best = run(f"extremes({rule}, 0, {end})").to_dict()["table"]["rows"][1]
        return best[1 if "How much" in prompt else 0]
    if kind == "ext-profit":
        income, cost = (part.split(" = ")[1] for part in maths[1].split(r", \qquad "))
        return run(f"solve(diff({income}) = diff({cost}, x))").text.split(" = ")[1]
    rule = maths[-1].split(" = ")[1]
    if kind == "ext-slope":
        return run(f"solve(diff({rule}) {'>' if 'climb' in prompt else '<'} 0)").text
    if kind == "ext-bend":
        return run(f"solve(diff({rule}, x, 2) {'>' if 'upward' in prompt else '<'} 0)").text
    if kind == "ext-inflection":
        return run(f"solve(diff({rule}, x, 2) = 0)").text.split(" = ")[1]
    if kind in ("ext-place", "ext-height"):
        rows = run(f"extremes({rule})").to_dict()["table"]["rows"]
        return next(r[kind == "ext-height"] for r in rows if r[2] == ("maximum" if "hill" in prompt else "minimum"))
    if kind == "ext-ends":
        return run(f"extremes({rule}, {maths[0]}, {maths[1]})").text.strip("[]").split(", ")["largest" in prompt]
    if kind == "ext-mean":
        return run(f"meanvalue({rule}, {maths[1]}, {maths[2]})").text.split(" = ")[1]
    if kind == "ext-newton":
        return run(f"{maths[0].split(' = ')[1]} - subs(({rule})/diff({rule}), {maths[0]})").text
    return run(f"subs(diff({rule}), x = {numbers[0]})").text  # ext-marginal


def space_answer(kind: str, prompt: str) -> str:
    """The answer to a question about curves with a clock and about space, from the math tools."""
    from .test_trigonometry_lessons import plain
    from .texmath import value
    maths = re.findall(r"`(.+?)`", prompt)
    lines = [plain(m) for m in maths if "\\" not in m]
    as_list = lambda text: text.replace("(", "[").replace(")", "]")  # noqa: E731
    if kind == "space-where":
        t = value(maths[2].split("=")[1])
        return f"({', '.join(f'{value(m.split(chr(61))[1], {chr(116): t}):g}' for m in maths[:2])})"
    if kind == "space-clock":
        x, y = maths[0].split(r"\qquad")
        return run(f"eliminate({plain(x)}, {plain(y)})").text
    if kind == "space-speed":
        (a, b), (c, d) = ([value(m.split("=")[1], {"t": t}) for m in maths[0].split(r"\qquad")] for t in (0, 1))
        return f"{math.dist((a, b), (c, d)):g}"
    if kind == "space-wheel":
        t = int(re.search(r"after (\d+) seconds", prompt)[1])
        return f"{round(value(maths[1].split('=')[1], {'t': t}), 6):g}"
    if kind == "space-throw":
        lands = float(run(f"solve({lines[1].split('=')[1]} = 0)").text.split(" = ")[-1])
        if "How high" in prompt or "meters high" in prompt:
            return f"{value(maths[1].split('=')[1], {'t': lands / 2}):g}"
        return f"{value(maths[0].split('=')[1], {'t': lands}):g}" if "away" in prompt else f"{lands:g}"
    if kind == "space-far":
        return run(f"dist({lines[0]}, {lines[1]})").text
    if kind in ("space-center", "space-radius"):
        return dict(run(f"sphere({lines[0]})").table["rows"])[kind[6:]]
    if kind == "space-dot":
        return f"{value(maths[0]):g}"
    if kind == "space-right":
        # The dot product is a line in k, and k is where that line is 0.
        low, high = (value(f"{maths[1]} \\cdot {maths[2]}", {"k": k}) for k in (0, 1))
        return f"{low / (low - high):g}"
    if kind == "space-cross":
        return f"({', '.join(f'{v:g}' for v in value(maths[0]))})"
    if kind == "space-plane":
        point, normal = (re.search(r"\(.*\)", m)[0] for m in maths[0].split(r"\qquad"))
        return run(f"plane({point}, {as_list(normal)})").text
    if kind == "space-gap":
        return run(f"dist({lines[0]}, {lines[1]})").text
    found = dict(re.findall(r"(\w) = ([^,]+)", run(f"solve({', '.join(lines)})").text))
    return f"({found['x']}, {found['y']}, {found['z']})"


def conic_answer(kind: str, prompt: str) -> str:
    """The answer to a question about conic sections, from the math tools or from plain distances."""
    from .test_trigonometry_lessons import plain
    maths = [plain(m) for m in re.findall(r"`(.+?)`", prompt)]
    numbers = [int(n) for n in re.findall(r"\d+", prompt)]
    if kind == "conic-dish":
        return run(f"solve({numbers[0]}^2/4 = 4p*{numbers[1]})").text.removeprefix("p = ")
    if kind == "conic-near":  # the sun is c away from the center
        a, c = numbers[0] / 2, numbers[0] / 2 * numbers[2] / 10
        return f"{a - c if 'nearest' in prompt else a + c:g}"
    if kind == "conic-meet":
        found = re.findall(r"x = (-?\d+), y = (-?\d+)", run(f"solve({maths[0]}, {maths[1]})").text)
        return next(f"({x}, {y})" for x, y in found if int(x) > 0)
    curve = next(m for m in maths if "=" in m)
    if kind == "conic-slope":
        return re.search(r"y = (\S+)", run(f"asymptotes({curve})").text)[1].replace("x", "(1)")
    result = run(f"conic({curve})")
    if kind == "conic-kind":
        return " ".join(result.note.split()[:2]).rstrip(",")
    cell = {"center": "center", "radius": "radius", "focus": "focus", "directrix": "directrix", "axis": "long axis", "flatness": "eccentricity"}.get(kind[6:], "foci")
    value = dict(result.table["rows"])[cell].split(" and ")[-1]
    return value if kind != "conic-ellipse-focus" else re.search(r"[1-9]\d*", value)[0]


def circle_answer(kind: str, prompt: str) -> str:
    """The answer to a question about the unit circle, from the math tools. An angle in degrees comes without its sign."""
    formulas = [line_of(f) for f in re.findall(r"\$`(.+?)`\$", prompt)]
    said = re.findall(r"(-?\d+)°", prompt)
    if kind == "uc-degrees":
        return run(f"degrees({formulas[0]})").text
    if kind in ("uc-coterminal", "uc-reference"):
        return run(f"degrees({kind[3:]}({said[-1]}°))").text
    if kind in ("uc-arc", "uc-sector"):
        r, angle = (part.split("=")[1] for part in formulas[0].split(","))
        return run(f"{r}*({angle})" if kind == "uc-arc" else f"({r})^2*({angle})/2").text
    if kind == "uc-other":
        size = run(f"sqrt(1 - ({formulas[1].split('=')[1]})^2)").text
        positive = ("first", "fourth") if "cos" in formulas[0] else ("first", "second")
        return size if re.search(r"the (\w+) quadrant", prompt)[1] in positive else f"-{size}"
    if kind == "uc-back":
        name = "cos" if "cosine" in prompt else "sin"
        found = [d for d in range(int(said[0]) + 1, int(said[1])) if run(f"simplify({name}({d}°) - ({formulas[0]}))").text == "0"]
        assert len(found) == 1
        return str(found[0])
    return run(formulas[0]).text


def function_answer(prompt: str) -> str:
    """The answer to a question about a function, worked out by the math tools from the words of the question alone."""
    ask, _, rule = prompt.rpartition("\n\n")
    words = [typed(f"$`{f}`$") for f in re.findall(r"\$`(.*?)`\$", ask or prompt)]
    if "average rate" in prompt:
        a, b = re.search(r"from (-?\d+) to (-?\d+)", prompt).groups()
        return run(f"rate({words[0].split(' = ')[1]}, {a}, {b})").text
    defs = typed(rule).replace(r"\quad", "")
    body = defs.split(" = ", 1)[1]
    if "For which" in ask:
        return run(f"{defs}, {words[1]}").text
    if "domain" in ask:
        return run(f"domain({body})").text
    if "range" in ask:  # the height of the vertex, and whether it's a top or a bottom
        height = re.findall(r"-?\d+", run(f"vertex({body})").text)[1]
        return f"y {'<=' if run(f'{defs}, f(1000)').text.startswith('-') else '>='} {height}"
    if "inverse" in ask:
        return run(f"{defs}, f^-1(x)").text
    if "moved" in ask:
        size, side, up, way = re.search(r"moved (\d+) to the (\w+) and (\d+) (\w+)", ask).groups()
        inside = f"x {'-' if side == 'right' else '+'} {size}"
        return f"y = {run(f'subs({body}, x = {inside})').text} {'+' if way == 'up' else '-'} {up}"
    return run(f"{defs}, {words[0]}").text


@pytest.mark.parametrize("kind", MATH_KINDS)
def test_generated_math_is_right(kind):
    """The solver gets the right answer from the prompt alone, and no wrong choice is equal to it."""
    for n in range(60):
        seed = n * 2654435761 % 2 ** 32
        q, asked = (build_question(f"{kind}-{style}-{seed:08x}") for style in ("ct" if KINDS[kind].typed else "cc"))
        assert len(q["choices"]) == 4 and (q["prompt"], q["explanation"]) == (asked["prompt"], asked["explanation"])
        if kind.startswith(("right-", "area-", "solid-")) or kind in ("circle-chord", "circle-tangent", "circle-products", "circle-arc"):
            solved = run(length_of(q["prompt"])).text
            assert len({typed(c["text"]) for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                assert judge(typed(c["text"]), asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if kind.startswith("fn-"):
            solved = function_answer(q["prompt"])
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                assert judge(typed(c["text"]), asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if kind.startswith("lg-"):
            line = [typed(tex) for tex in re.findall(r"\$`.+?`\$", q["prompt"])]
            if kind in ("lg-domain", "lg-level"):
                solved = run(f"{'domain' if kind == 'lg-domain' else 'asymptotes'}({line[0].split('=', 1)[1]})").text
            elif kind == "lg-steps":
                solved = run(f"subs({line[1]}, {line[0]})").text
            else:
                solved = run(f"solve({line[0]})" if "=" in line[0] else line[0]).text
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                assert judge(typed(c["text"]), asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if kind.startswith("sq-"):
            solved = next_or_total(kind, q["prompt"])
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                assert judge(typed(c["text"]), asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if kind.startswith("wv-"):
            solved = wave_answer(kind, q["prompt"])
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                assert judge(line_of(c["text"].strip("$`")), asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if kind.startswith("id-"):
            from .test_trigonometry_lessons import plain
            solved = identity_answer(kind, q["prompt"])
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                assert judge(plain(c["text"].strip("$`")), asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            assert "form" not in asked or judge(asked["accept"][0], asked["accept"], asked["form"]) == "right", asked
            assert kind not in ("id-shorten", "id-join", "id-one", "id-square", "id-product") or judge(solved, asked["accept"], asked["form"]) == "form", (q["prompt"], "is an answer to itself")
            continue
        if kind.startswith("te-"):
            from .test_trigonometry_lessons import plain
            solved = equation_answer(kind, q["prompt"])
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                text = " or ".join(plain(part) for part in c["text"].strip("$`").split(r" \text{ or } "))
                assert judge(text, asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            assert "form" not in asked or judge(asked["accept"][0], asked["accept"], asked["form"]) == "right", asked
            continue
        if kind.startswith("lim-"):
            from .test_trigonometry_lessons import plain
            solved = limit_answer(kind, q["prompt"])
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                choice = plain(c["text"].strip("$`").replace(r"\infty", "inf"))
                assert judge(choice, asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if kind.startswith(("der-", "ext-")):
            from .test_trigonometry_lessons import plain
            solved = (derivative_answer if kind.startswith("der-") else extreme_answer)(kind, q["prompt"])
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                text = c["text"].strip("$`")
                choice = re.sub(r"\^\{(.+)\}", r"^(\1)", text) if "e^{" in text else plain(text)
                assert judge(choice, asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if kind.startswith(("int-", "itg-")):
            from .test_trigonometry_lessons import plain
            solved, form = (integral_answer if kind.startswith("int-") else measure_answer)(kind, q["prompt"]), asked.get("form", "any")
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any" if form == "simplest" else form) == "right", (q["prompt"], solved)
            for c in q["choices"]:
                choice = plain(re.sub(r"e\^\{([^{}]+)\}", r"e^(\1)", re.sub(r"\\ln\|(.+?)\|", r"ln(abs(\1))", c["text"].strip("$`"))))
                assert judge(choice, asked["accept"], form) == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if kind.startswith("lin-"):
            check_span(kind, q, asked)
            continue
        if kind.startswith("mac-"):
            check_machine(kind, q, asked)
            continue
        if kind.startswith("bas-"):
            check_basis(kind, q, asked)
            continue
        if kind.startswith("prp-"):
            check_perpendicular(kind, q, asked)
            continue
        if kind.startswith("whl-"):
            check_whole_numbers(kind, q, asked)
            continue
        if kind.startswith("fra-"):
            check_fraction(kind, q, asked)
            continue
        if kind.startswith("dcm-"):
            check_decimal(kind, q, asked)
            continue
        if kind.startswith("neg-"):
            check_negative(kind, q, asked)
            continue
        if kind.startswith("pct-"):
            check_percent(kind, q, asked)
            continue
        if kind.startswith("srf-"):
            check_surfaces(kind, q, asked)
            continue
        if kind.startswith("pks-"):
            check_peaks(kind, q, asked)
            continue
        if kind.startswith("vol-"):
            check_volumes(kind, q, asked)
            continue
        if kind.startswith("fld-"):
            check_fields(kind, q, asked)
            continue
        if kind.startswith("est-"):
            check_estimates(kind, q, asked)
            continue
        if kind.startswith("lms-"):
            check_limits(kind, q, asked)
            continue
        if kind.startswith("sms-"):
            check_sums(kind, q, asked)
            continue
        if kind.startswith("fam-"):
            check_families(kind, q, asked)
            continue
        if kind.startswith("prf-"):
            check_strict(kind, q, asked)
            continue
        if kind.startswith("con-"):
            check_gaps(kind, q, asked)
            continue
        if kind.startswith("gal-"):
            check_degrees(kind, q, asked)
            continue
        if kind.startswith("pol-"):
            check_rings(kind, q, asked)
            continue
        if kind.startswith("wrk-"):
            check_actions(kind, q, asked)
            continue
        if kind.startswith("ins-"):
            check_insides(kind, q, asked)
            continue
        if kind.startswith("grp-"):
            check_groups(kind, q, asked)
            continue
        if kind.startswith("mot-"):
            check_steps(kind, q, asked)
            continue
        if kind.startswith("crv-"):
            check_bends(kind, q, asked)
            continue
        if kind.startswith("slv-"):
            check_guesses(kind, q, asked)
            continue
        if kind.startswith("rnd-"):
            check_rounding(kind, q, asked)
            continue
        if kind.startswith("flw-"):
            check_flows(kind, q, asked)
            continue
        if kind.startswith("ops-"):
            check_four_operations(kind, q, asked)
            continue
        if kind.startswith("enc-"):
            check_encryption(kind, q, asked)
            continue
        if kind.startswith("net-"):
            check_networks(kind, q, asked)
            continue
        if kind.startswith("cnt-"):
            check_counting(kind, q, asked)
            continue
        if kind.startswith("set-"):
            check_sets(kind, q, asked)
            continue
        if kind.startswith("log-"):
            check_logic(kind, q, asked)
            continue
        if kind.startswith("eig-"):
            check_eigen(kind, q, asked)
            continue
        if kind.startswith("cor-"):
            check_chance(kind, q, connection_answer)
            continue
        if kind.startswith("tst-"):
            check_chance(kind, q, hypothesis_answer)
            continue
        if kind.startswith("sam-"):
            check_chance(kind, q, sample_answer)
            continue
        if kind.startswith("dis-"):
            check_chance(kind, q, distribution_answer)
            continue
        if kind.startswith("cha-"):
            check_chance(kind, q)
            continue
        if kind.startswith("dat-"):
            check_data(kind, q)
            continue
        if kind.startswith("deq-"):
            check_change(kind, q, asked)
            continue
        if kind.startswith("ser-"):
            from .test_trigonometry_lessons import plain
            solved = series_answer(kind, q["prompt"])
            assert len({c["text"] for c in q["choices"]}) == 4, q
            if kind == "ser-sure":
                assert solved == next(c["text"] for c in q["choices"] if c["id"] == q["answer"]), (q["prompt"], solved)
                continue
            assert judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                choice = plain(re.sub(r"e\^\{(.+)\}", r"e^(\1)", c["text"].strip("$`")))
                assert judge(choice, asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if kind.startswith("mat-"):
            from .texmath import is_near, value
            solved = matrix_answer(kind, q["prompt"])
            assert judge(solved, asked["accept"], asked.get("form", "any")) == "right", (q["prompt"], solved)
            right = next(c["text"] for c in q["choices"] if c["id"] == q["answer"])
            sizes = [value(c["text"].strip("$`"), {"x": 0.37}) for c in q["choices"]]
            assert sum(is_near(v, value(right.strip("$`"), {"x": 0.37})) for v in sizes) == 1, q
            assert judge(value_text(right), asked["accept"], "any") == "right", q
            continue
        if kind.startswith(("conic-", "space-")):
            from .test_trigonometry_lessons import plain
            solved = (conic_answer if kind.startswith("conic-") else space_answer)(kind, q["prompt"])
            assert len({c["text"] for c in q["choices"]}) == 4, q
            for c in q["choices"]:
                text = c["text"] if kind == "conic-kind" else plain(c["text"].strip("$`"))
                same = text == solved if kind == "conic-kind" else judge(text, [solved], "any") == "right"
                assert same == (c["id"] == q["answer"]), (q, c, solved)
            assert kind == "conic-kind" or judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            continue
        if kind.startswith(("tri-", "vec-")):
            from .test_trigonometry_lessons import plain
            solved = (vector_answer if kind.startswith("vec-") else triangle_answer)(kind, q["prompt"])
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any", 1e-5) == "right", (q["prompt"], solved)
            for c in q["choices"]:
                text = " or ".join(plain(part) for part in c["text"].strip("$`").split(r" \text{ or } ")).rstrip("°")
                assert judge(text, asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            assert "form" not in asked or judge(asked["accept"][0], asked["accept"], asked["form"]) == "right", asked
            continue
        if kind.startswith("uc-"):
            solved = circle_answer(kind, q["prompt"])
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                text = c["text"].rstrip("°") if len(asked["accept"]) == 2 else line_of(c["text"].strip("$`"))
                assert judge(text, asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if kind.startswith("zf-"):
            line = [typed(tex) for tex in re.findall(r"\$`.+?`\$", q["prompt"])]
            if kind == "zf-remainder":
                solved = run(f"polydiv({line[1]}, {line[0]})").text.strip("[]").split(", ")[1]
            elif kind == "zf-others":
                solved = " or ".join(x for x in run(f"solve({line[1]} = 0)").text.split(" or ") if x != f"x = {line[0]}")
            elif kind in ("zf-level", "zf-break"):
                x, y = run(f"asymptotes({line[0].split('=')[1]})").text.split(", ")[-2:] if kind == "zf-break" else ("", run(f"asymptotes({line[0].split('=')[1]})").text.split(", ")[-1])
                solved = y if kind == "zf-level" else x
            else:
                solved = run(f"together({line[0]})" if kind == "zf-add" else f"solve({line[0]})").text
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                assert judge(typed(c["text"]), asked["accept"], asked.get("form", "any")) == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if kind.startswith("cx-"):
            line = typed(q["prompt"])
            turn = {"counterclockwise": f"i * ({line})", "clockwise": f"-i * ({line})"}.get(next(iter(re.findall(r"\w*clockwise", q["prompt"])), ""), line)
            solved = run(f"zeros({line})" if kind == "cx-solve" else turn).text
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                assert judge(typed(c["text"]), asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if kind.startswith(("grid-", "move-")):
            points = [tuple(p) for p in re.findall(r"\((-?\d+), (-?\d+)\)", q["prompt"])]
            if kind == "grid-circle":  # the center is the only choice that makes the left side 0
                solved = [c for c in map(typed_point, q["choices"]) if fits(typed(q["prompt"]).split("=")[0] + "= 0", c, ("x", "y"))]
                assert len(solved) == 1
                solved = solved[0]
            else:
                solved = slope(*points) if kind == "grid-slope" else [run(c).text for c in moved(q["prompt"])]
            solved = solved if isinstance(solved, str) else f"({solved[0]}, {solved[1]})"
            assert len({c["text"] for c in q["choices"]}) == 4 and judge(solved, asked["accept"], "any") == "right", (q["prompt"], solved)
            for c in q["choices"]:
                assert judge(typed(c["text"]), asked["accept"], "any") == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)
            continue
        if "$" not in q["prompt"]:  # angles, asked in words: the last step of the explanation has the size
            sizes = [int(c["text"][:-1]) for c in q["choices"]]
            size = int(next(c["text"] for c in q["choices"] if c["id"] == q["answer"])[:-1])
            assert len(set(sizes)) == 4 and all(0 < s < 360 for s in sizes) and size == angle_of(q["prompt"]), q
            assert all(judge(f"{s}{sign}", asked["accept"], "any") == ("right" if s == size else "wrong") for s in sizes for sign in ("", "°")), q
            continue
        line = typed(q["prompt"])
        solved = run(f"factor({line})" if asked.get("form") == "factored" else f"expand({line})" if asked.get("form") == "expanded" else line).text
        assert judge(solved, asked["accept"], asked.get("form", "any")) == "right", (q["prompt"], solved)
        for c in q["choices"]:
            verdict = judge(typed(c["text"]), asked["accept"], asked.get("form", "any"))
            assert verdict == ("right" if c["id"] == q["answer"] else "wrong"), (q, c)


def test_generated_math_decks_have_the_math_tag():
    assert generate_deck("equations", 3, seed=1).tags == ("generated", "math")
    assert generate_deck("routing", 3, seed=1).tags == ("generated", "networking")


def test_command_line(capsys):
    assert cli(["math", "2x + 3 = 11"]) == 0
    assert "x = 4" in capsys.readouterr().out
    assert cli(["math", "--json", "1/3"]) == 0
    assert json.loads(capsys.readouterr().out)["decimal"].startswith("0.333")
    assert cli(["math"]) == 0
    assert "solve(equation, letter)" in capsys.readouterr().out
    assert cli(["math", "1/0"]) == 1
    assert "SQ_MATH_DOMAIN" in capsys.readouterr().err


@pytest.mark.parametrize("line, steps", [
    ("expand((x + 3)^2)", ["(x + 3)(x + 3)", "x^2 + 3x + 3x + 9", "x^2 + 6x + 9"]),
    ("expand(5(x - 2)^2)", ["5(x - 2)(x - 2)", "5(x^2 - 2x - 2x + 4)", "5(x^2 - 4x + 4)", "5x^2 - 20x + 20"]),
    ("expand(x + 1)", []),
    ("polydiv(x^3 - 2x + 5, x - 1)", ["x^2 - 2x + 5", "5 - x", "4", "x^3 - 2x + 5 = (x - 1)(x^2 + x - 1) + 4"]),
    ("(x + 2)(x + 3) = x^2 + 16", ["x^2 + 5x + 6 = x^2 + 16", "5x + 6 = 16", "5x = 10", "x = 2"]),
    ("(x - 1)(x + 2) = 0", ["x - 1 = 0 or x + 2 = 0"]),
    ("factor(6x^2 + 9x)", ["3x*(2x + 3)"]),
    ("factor(x^3 + 2x^2 + 5x + 10)", ["x^2*(x + 2) + 5(x + 2)", "(x + 2)(x^2 + 5)"]),
    ("factor(x^2 - x - 6)", ["(x + 2)(x - 3)"]),
    ("factor(6x^2 + 7x - 3)", ["6x^2 + 9x - 2x - 3", "3x*(2x + 3) - 1(2x + 3)", "(2x + 3)(3x - 1)"]),
    ("factor(4x^2 - 25)", ["(2x + 5)(2x - 5)"]),
    ("factor(8x^3 - 27)", ["(2x - 3)(4x^2 + 6x + 9)"]),
    ("factor(x^4 - 5x^2 + 4)", ["(x^2 - 1)(x^2 - 4)", "(x + 2)(x - 2)(x^2 - 1)", "(x + 1)(x + 2)(x - 1)(x - 2)"]),
    ("factor(x^3 - 7x + 6)", ["(x - 1)(x^2 + x - 6)", "(x + 3)(x - 1)(x - 2)"]),
    ("factor(xy + 3x - 2y - 6)", ["x*(y + 3) - 2(y + 3)", "(y + 3)(x - 2)"]),
    ("simplify((x^2 - 9)/(x^2 + 5x + 6))", ["(x + 3)(x - 3)/((x + 2)(x + 3))", "(x - 3)/(x + 2)"]),
    ("(x - 3)^2 = 16", ["x - 3 = ±4", "x = 3 ± 4", "x = -1 or x = 7"]),
    ("2(x + 1)^2 - 6 = 8", ["(x + 1)^2 = 7", "x + 1 = ±sqrt(7)", "x = -1 ± sqrt(7)"]),
    ("(x + 4)^2 = -9", [""]),
    ("x^2 + 6x + 4 = 0", ["x = (-b ± sqrt(b^2 - 4a*c))/(2a)", "", "x = (-6 ± sqrt(20))/2", "x = -3 ± sqrt(5)"]),
    ("square(x^2 + 6x + 4 = 0)", ["x^2 + 6x = -4", "x^2 + 6x + 9 = 5", "(x + 3)^2 = 5", "x + 3 = ±sqrt(5)", "x = -3 ± sqrt(5)"]),
    ("square(2x^2 - 12x + 7)", ["2(x^2 - 6x) + 7", "2(x^2 - 6x + 9 - 9) + 7", "2(x - 3)^2 - 18 + 7", "2(x - 3)^2 - 11"]),
    ("vertex(2x^2 - 12x + 10)", ["x = 3", "y = -8"]),
    ("x^2 = 5x - 6", ["x^2 - 5x + 6 = 0", "(x - 2)(x - 3) = 0", "x - 2 = 0 or x - 3 = 0"]),
])
def test_steps_a_person_would_write(line, steps):
    assert [s.get("text", "") for s in run(line).to_dict().get("steps", [])] == steps


@pytest.mark.parametrize("line", ["degree(0)", "degree(1/x)", "degree(x + 1/y)", "coefficients(sqrt(x))"])
def test_what_is_no_polynomial_is_refused(line):
    with pytest.raises(MathDomainError):
        run(line)


@pytest.mark.parametrize("line, text", [
    ("integrate(x^4, x, 0, 43)", "147008443/5"), ("integrate(x^9, x, 0, 100)", "10000000000000000000"),
])
def test_large_integrals_are_not_refused(line, text):
    assert run(line).text == text


def test_a_shorter_fraction_names_the_forbidden_value():
    result = run("simplify((x^2 - 9)/(x^2 + 5x + 6))")
    assert result.text == "(x - 3)/(x + 2)" and "x can't be -3." in result.note


@pytest.mark.parametrize("line, text", [
    ("(x^2 - 1)/(x - 1) = x + 1", "x != 1"), ("1/x = 1/x", "x != 0"), ("sqrt(x) = sqrt(x)", "x >= 0"), ("x = x", "all real numbers"),
    ("1/(x - 1) <= 1/(x - 1)", "x != 1"), ("1/(x - 1) + x > 1/(x - 1)", "0 < x < 1 or x > 1"), ("1/(x^3 + x + 1) > 2", "-0.6823278038 < x < -0.4238537991"),
    ("x/(x - 2) = 2/(x - 2)", "no solution"),
])
def test_a_number_without_a_value_is_no_solution(line, text):
    assert run(f"solve({line})").text == text


def test_fractions_are_cleared_with_the_common_denominator():
    steps = [say for say, _ in run("solve(x/(x - 2) = 2/(x - 2))").steps]
    assert steps[0] == "x can't be 2, because a denominator would be 0." and steps[1].endswith("the common denominator, x - 2.")
    assert steps[-1] == "x = 2 makes a denominator 0, so it is left out."


def test_asymptotes_name_the_holes():
    assert run("asymptotes((x^2 - 9)/(x^2 + 5x + 6))").note == "The graph has a hole at (-3, 6)."
    assert "a hole" not in run("asymptotes((x - 1)/(x - 1)^2)").note


def test_a_solution_without_a_logarithm_is_left_out():
    answer = run("solve(log(x) + log(x - 3) = 1)")
    assert answer.text == "x = 5"
    assert [say for say, _ in answer.steps][-1] == "x = -2 is left out: it would need the logarithm of a number that is not above 0."
    assert run("solve(log(x - 5) = log(3 - x))").text == "no solution"


def test_an_unknown_base_and_exponent_is_refused():
    with pytest.raises(MathUnsolvedError):
        run("solve(x^x = 4)")


def test_logarithms_have_two_forms():
    assert [check_answer(a, "2ln(x) + ln(y)", "split") for a in ("ln(y) + 2ln(x)", "ln(x^2) + ln(y)", "ln(x)")] == ["right", "form", "wrong"]
    assert [check_answer(a, "sin(2x)", "joined") for a in ("sin(2x)", "2sin(x)cos(x)", "sin(x)")] == ["right", "form", "wrong"]
    assert [check_answer(a, "sin(x)^2", "split") for a in ("(1 - cos(2x))/2", "1 - cos(x)^2", "cos(2x)")] == ["right", "form", "wrong"]
    assert [check_answer(a, "pi/3", "simplest") for a in ("pi/3", "asin(sqrt(3)/2)", "pi/6")] == ["right", "form", "wrong"]
    assert [check_answer(a, "sin(x)^2", "simplest") for a in ("sin(x)^2", "1 - cos(x)^2")] == ["right", "form"]
    assert [check_answer(a, "ln(x^2*y)", "joined") for a in ("ln(y*x^2)", "2ln(x) + ln(y)", "ln(x)")] == ["right", "form", "wrong"]


def test_zeros_say_how_often_they_count():
    note = run("zeros((x - 1)^2*(x^2 + 1)^3)").note
    assert "x - 1 is there twice, so its zero counts twice" in note and "x^2 + 1 is there 3 times, so each of its zeros counts 3 times" in note


@pytest.mark.parametrize("line", ["zeros(5)", "zeros(0)", "zeros(1/x)", "zeros(a*x^2 + 1, x)"])
def test_what_is_no_polynomial_has_no_zeros_to_look_for(line):
    with pytest.raises(MathUnsolvedError):
        run(line)


@pytest.mark.parametrize("line", ["vertex(2x + 1)", "vertex(x^3)", "discriminant(x)", "square(x^3 = 8)", "square(1/x)"])
def test_what_is_no_quadratic_is_refused(line):
    with pytest.raises(MathUnsolvedError):
        run(line)


@pytest.mark.parametrize("line, words", [
    ("discriminant(x^2 + 3x + 1)", "two real values"), ("discriminant(x^2 + 2x + 1)", "exactly one value"), ("discriminant(x^2 + 1)", "no real value"),
    ("vertex(x^2)", "lowest"), ("vertex(-x^2)", "highest"), ("square(x^2 + 6x + 4)", "lowest value is -5, at x = -3"),
])
def test_a_quadratic_says_what_its_numbers_mean(line, words):
    assert words in run(line).note


@pytest.mark.parametrize("line", ["limit((-1)^n, n, inf)", "limit((-2)^n, n, inf)", "sum(2^k, k, 0, inf)", "sum(1/k, k, 1, inf)", "sum(k, k, 1, k)", "sum(1/k, k, 1, n)",
                                  "sequence(2, 3, 5, 7, 11, 13)", "sequence(1, 2)", "terms(1/n, n, 0, 3)", "iterate(a + b, [a, b], 1, 5)", "pascal(-1)", "unitcircle(x)", "quadrant(2i)", "expandtrig(sin(20x))", "jointrig(sin(x)^50)", "verify(sin(x))", "verify(sin(x) < 1)", "verify(i*x = x)", "onewave(sin(x) + sin(2x))", "onewave(tan(x))", "amplitude(tan(x))", "wave(sin(x) + sin(2x))", "wave(a*sin(x))", "wave(5)", "period(sin(x) - cos(x - pi/2))", "midline(sin(x) + cos(2x))", "reference(10^9)", "solve(sin(x) = x)", "solve(sin(x) = 1/2, 2 <= x < 1)", "solve(sin(x) = 1/2, 0 <= x < 5000)", "solve(cos(x) = 0, 0 < x < inf)", "solve(sin(x), 0 <= x < 5, x)"])
def test_rows_of_numbers_without_an_answer(line):
    with pytest.raises(MathError):
        run(line)


@pytest.mark.parametrize("rule", ["7 - 3n", "5*(-2)^n", "n^2/2 - n + 3", "4*(1/3)^n + 2", "(-1)^n*(2n + 1)", "n^3 - 2n", "(n + 1)/(2n + 3)", "n^2/(n^2 + 1)"])
def test_a_rule_is_found_again(rule):
    numbers = run(f"terms({rule}, n, 1, 6)").text
    found = run(f"sequence({numbers})").text
    assert run(f"terms({found}, n, 1, 12)").text == run(f"terms({rule}, n, 1, 12)").text


@pytest.mark.parametrize("term", ["4 - 3k", "k^2 - k", "2k^3 + 1", "5*(1/2)^k", "3^k - 2k", "(-2)^k", "k^5"])
@pytest.mark.parametrize("start", [0, 1, 4])
def test_a_formula_for_a_sum_is_true(term, start):
    formula = run(f"sum({term}, k, {start}, n)").text
    for last in (start, start + 1, start + 7):
        assert run(f"f(n) = {formula}, f({last})").value.key == run(f"sum({term}, k, {start}, {last})").value.key


def test_the_unit_circle_shows_its_steps():
    found = run("unitcircle(-840°)")
    assert [say for say, _ in found.steps] == ["Add 3 full turns, which leads to the same place: -840° becomes 240°.", "It is in the third quadrant. Take half a turn away: 60°.",
                                               "A point there has a negative x and a negative y. The sizes are those of the reference angle."]
    assert dict(found.table["rows"]) == {"angle": "240° = 4pi/3", "quadrant": "3", "reference angle": "60° = pi/3", "cos": "-1/2", "sin": "-sqrt(3)/2", "tan": "sqrt(3)"}
    assert dict(run("unitcircle(90°)").table["rows"])["tan"] == "undefined"
    assert run("quadrant(180°)").note == "The direction is straight to the left, on an axis between two quadrants."


@pytest.mark.parametrize("typed, accepted, verdict", [
    ("1/(5(1 - x^2/5))", "1/(5 - x^2)", "right"), ("y = 1/(5(1 + x^2/5))", "1/(5 - x^2)", "wrong"),
    ("x = pi/3 + 2pi n or x = 5pi/3 + 2pi n", "x = -pi/3 + 2pi*n or x = pi/3 + 2pi*n", "right"), ("x = ±pi/3 + 360°k", "x = -pi/3 + 2pi*n or x = pi/3 + 2pi*n", "right"), ("x = pi/3 + pi n", "x = -pi/3 + 2pi*n or x = pi/3 + 2pi*n", "wrong"),
    ("5pi/4 - pi n", "x = pi*n + pi/4", "right"), ("x = pi/4", "x = pi*n + pi/4", "wrong"), ("2n + 1", "2n - 1", "wrong"), ("13pi/6 + 2pi n < x < 17pi/6 + 2pi n", "2pi*n + pi/6 < x < 2pi*n + 5pi/6", "right"),
    ("13pi/6 + 2pi n <= x < 17pi/6 + 2pi n", "2pi*n + pi/6 < x < 2pi*n + 5pi/6", "wrong"), ("2pi n < x < pi/2 + 2pi n or pi + 2pi n < x < 3pi/2 + 2pi n", "pi*n < x < pi*n + pi/2", "right"),
])
def test_the_same_angles_can_be_written_in_many_ways(typed, accepted, verdict):
    assert check_answer(typed, accepted) == verdict
