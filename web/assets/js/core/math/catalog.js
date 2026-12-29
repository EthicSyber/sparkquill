/** The math tools. Written by scripts/make_fixtures.py from src/sparkquill/mathkit/tools.py: change that file instead. */
export const TOOLS = [
  {
    "name": "places",
    "call": "places(number)",
    "topic": "Arithmetic",
    "about": "What each digit of a number is worth.",
    "example": "places(40507)",
    "least": 1,
    "most": 1
  },
  {
    "name": "words",
    "call": "words(number)",
    "topic": "Arithmetic",
    "about": "A number in words.",
    "example": "words(1200034)",
    "least": 1,
    "most": 1
  },
  {
    "name": "compare",
    "call": "compare(a, b)",
    "topic": "Arithmetic",
    "about": "Which of two numbers is larger, and why.",
    "example": "compare(3/4, 5/6)",
    "least": 2,
    "most": 2
  },
  {
    "name": "nearest",
    "call": "nearest(number, unit)",
    "topic": "Arithmetic",
    "about": "A number rounded to the nearest ten, hundred, tenth or any other unit.",
    "example": "nearest(3472, 100)",
    "least": 2,
    "most": 2
  },
  {
    "name": "column",
    "call": "column(calculation)",
    "topic": "Arithmetic",
    "about": "A sum, a difference, a product or a division by hand, digit by digit.",
    "example": "column(5204 - 1768)",
    "least": 1,
    "most": 1
  },
  {
    "name": "boxes",
    "call": "boxes(a, b)",
    "topic": "Arithmetic",
    "about": "A product in boxes: tens times tens, tens times ones and so on.",
    "example": "boxes(23, 14)",
    "least": 2,
    "most": 2
  },
  {
    "name": "longdiv",
    "call": "longdiv(a, b)",
    "topic": "Arithmetic",
    "about": "Long division, with the rest.",
    "example": "longdiv(7384, 6)",
    "least": 2,
    "most": 2
  },
  {
    "name": "shorten",
    "call": "shorten(fraction)",
    "topic": "Arithmetic",
    "about": "A fraction, as short as possible.",
    "example": "shorten(84/126)",
    "least": 1,
    "most": 1
  },
  {
    "name": "mixed",
    "call": "mixed(fraction)",
    "topic": "Arithmetic",
    "about": "A fraction as whole ones and a part.",
    "example": "mixed(17/5)",
    "least": 1,
    "most": 1
  },
  {
    "name": "samebottom",
    "call": "samebottom(fraction, fraction, ...)",
    "topic": "Arithmetic",
    "about": "Fractions cut into pieces of the same size.",
    "example": "samebottom(3/4, 5/6)",
    "least": 2,
    "most": 8
  },
  {
    "name": "partof",
    "call": "partof(share, number)",
    "topic": "Arithmetic",
    "about": "A part of a number, such as 3/4 of 60.",
    "example": "partof(3/4, 60)",
    "least": 2,
    "most": 2
  },
  {
    "name": "wholefrom",
    "call": "wholefrom(share, part)",
    "topic": "Arithmetic",
    "about": "The whole behind a part: 3/4 of what is 45?",
    "example": "wholefrom(3/4, 45)",
    "least": 2,
    "most": 2
  },
  {
    "name": "todecimal",
    "call": "todecimal(fraction)",
    "topic": "Arithmetic",
    "about": "A fraction as a decimal, also if its digits never end.",
    "example": "todecimal(3/8)",
    "least": 1,
    "most": 1
  },
  {
    "name": "tofraction",
    "call": "tofraction(decimal, digits)",
    "topic": "Arithmetic",
    "about": "A decimal as a fraction. The digits that repeat come after it, if there are any.",
    "example": "tofraction(0.375)",
    "least": 1,
    "most": 2
  },
  {
    "name": "walk",
    "call": "walk(sum)",
    "topic": "Arithmetic",
    "about": "A sum as a walk on the number line, also below zero.",
    "example": "walk(5 - 8 + 1)",
    "least": 1,
    "most": 1
  },
  {
    "name": "gather",
    "call": "gather(sum)",
    "topic": "Arithmetic",
    "about": "A long sum with the pluses and the minuses apart.",
    "example": "gather(3 - 8 + 5 - 2)",
    "least": 1,
    "most": 1
  },
  {
    "name": "signs",
    "call": "signs(product)",
    "topic": "Arithmetic",
    "about": "The sign of a product, by counting the minus signs.",
    "example": "signs((-2)*3*(-4))",
    "least": 1,
    "most": 1
  },
  {
    "name": "opposite",
    "call": "opposite(number)",
    "topic": "Arithmetic",
    "about": "The number just as far on the other side of zero.",
    "example": "opposite(-5)",
    "least": 1,
    "most": 1
  },
  {
    "name": "howfar",
    "call": "howfar(a, b)",
    "topic": "Arithmetic",
    "about": "How far two numbers are apart on the number line.",
    "example": "howfar(-7, 12)",
    "least": 2,
    "most": 2
  },
  {
    "name": "ratio",
    "call": "ratio(a, b, ...)",
    "topic": "Arithmetic",
    "about": "A ratio with the smallest whole numbers.",
    "example": "ratio(12, 18)",
    "least": 2,
    "most": 8
  },
  {
    "name": "share",
    "call": "share(amount, a, b, ...)",
    "topic": "Arithmetic",
    "about": "An amount that is shared in a ratio.",
    "example": "share(60, 2, 3)",
    "least": 3,
    "most": 9
  },
  {
    "name": "ruleofthree",
    "call": "ruleofthree(a, x, b)",
    "topic": "Arithmetic",
    "about": "If a costs x, what does b cost?",
    "example": "ruleofthree(3, 7.50, 5)",
    "least": 3,
    "most": 3
  },
  {
    "name": "tradeoff",
    "call": "tradeoff(a, x, b)",
    "topic": "Arithmetic",
    "about": "If a people need x days, how many do b people need?",
    "example": "tradeoff(4, 6, 3)",
    "least": 3,
    "most": 3
  },
  {
    "name": "percent",
    "call": "percent(part, whole)",
    "topic": "Arithmetic",
    "about": "How many percent one number is of another, or a number as a percentage.",
    "example": "percent(12, 80)",
    "least": 1,
    "most": 2
  },
  {
    "name": "percentof",
    "call": "percentof(percent, whole)",
    "topic": "Arithmetic",
    "about": "So many percent of a number. You can also type 15% of 80.",
    "example": "percentof(15, 80)",
    "least": 2,
    "most": 2
  },
  {
    "name": "hundred",
    "call": "hundred(percent, part)",
    "topic": "Arithmetic",
    "about": "The whole behind a percentage: 15% of what is 12?",
    "example": "hundred(15, 12)",
    "least": 2,
    "most": 2
  },
  {
    "name": "percentchange",
    "call": "percentchange(old, new)",
    "topic": "Arithmetic",
    "about": "How many percent something has grown or shrunk.",
    "example": "percentchange(80, 92)",
    "least": 2,
    "most": 2
  },
  {
    "name": "afterpercent",
    "call": "afterpercent(start, change, ...)",
    "topic": "Arithmetic",
    "about": "A number after changes by percent, one after the other.",
    "example": "afterpercent(80, 20, -20)",
    "least": 2,
    "most": 13
  },
  {
    "name": "interest",
    "call": "interest(money, percent, years)",
    "topic": "Arithmetic",
    "about": "Money with interest on the interest, year by year.",
    "example": "interest(1000, 3, 5)",
    "least": 3,
    "most": 3
  },
  {
    "name": "bysteps",
    "call": "bysteps(calculation)",
    "topic": "Arithmetic",
    "about": "One operation at a time, in the right order.",
    "example": "bysteps(20 - 2*(1 + 3)^2/4)",
    "least": 1,
    "most": 1
  },
  {
    "name": "simplify",
    "call": "simplify(expression)",
    "topic": "Numbers",
    "about": "The shortest form SparkQuill knows.",
    "example": "simplify(sqrt(12) + sqrt(27))",
    "least": 1,
    "most": 1
  },
  {
    "name": "decimal",
    "call": "decimal(number, figures)",
    "topic": "Numbers",
    "about": "A number as a decimal.",
    "example": "decimal(pi, 12)",
    "least": 1,
    "most": 2
  },
  {
    "name": "scientific",
    "call": "scientific(number, figures)",
    "topic": "Numbers",
    "about": "A number in scientific notation.",
    "example": "scientific(0.00042)",
    "least": 1,
    "most": 2
  },
  {
    "name": "gcd",
    "call": "gcd(a, b, ...)",
    "topic": "Numbers",
    "about": "The largest number that divides all of them.",
    "example": "gcd(84, 36)",
    "least": 1,
    "most": 99
  },
  {
    "name": "lcm",
    "call": "lcm(a, b, ...)",
    "topic": "Numbers",
    "about": "The smallest number that all of them divide.",
    "example": "lcm(4, 6, 10)",
    "least": 1,
    "most": 99
  },
  {
    "name": "base",
    "call": "base(number, base)",
    "topic": "Numbers",
    "about": "A whole number in another base, from 2 to 36.",
    "example": "base(255, 16)",
    "least": 2,
    "most": 2
  },
  {
    "name": "contfrac",
    "call": "contfrac(number)",
    "topic": "Numbers",
    "about": "A fraction as a continued fraction.",
    "example": "contfrac(415/93)",
    "least": 1,
    "most": 1
  },
  {
    "name": "expand",
    "call": "expand(expression)",
    "topic": "Algebra",
    "about": "Brackets multiplied out.",
    "example": "expand((x + 2)^3)",
    "least": 1,
    "most": 1
  },
  {
    "name": "splitlogs",
    "call": "splitlogs(expression)",
    "topic": "Algebra",
    "about": "Logarithms of products and powers taken apart.",
    "example": "splitlogs(ln(x^2/y))",
    "least": 1,
    "most": 1
  },
  {
    "name": "joinlogs",
    "call": "joinlogs(expression)",
    "topic": "Algebra",
    "about": "A sum of logarithms as one logarithm.",
    "example": "joinlogs(2ln(x) - ln(y))",
    "least": 1,
    "most": 1
  },
  {
    "name": "factor",
    "call": "factor(expression)",
    "topic": "Algebra",
    "about": "A product of factors that can't be split further.",
    "example": "factor(6x^2 + 5x - 6)",
    "least": 1,
    "most": 1
  },
  {
    "name": "together",
    "call": "together(expression)",
    "topic": "Algebra",
    "about": "One fraction, with common factors divided out.",
    "example": "together(1/x + 1/(x + 1))",
    "least": 1,
    "most": 1
  },
  {
    "name": "apart",
    "call": "apart(fraction)",
    "topic": "Algebra",
    "about": "A fraction taken apart into simpler ones.",
    "example": "apart((5x - 1)/(x^2 - 1))",
    "least": 1,
    "most": 1
  },
  {
    "name": "subs",
    "call": "subs(expression, x = value)",
    "topic": "Algebra",
    "about": "The value when a letter is replaced.",
    "example": "subs(x^2 + 1, x = 3)",
    "least": 2,
    "most": 9
  },
  {
    "name": "solve",
    "call": "solve(equation, letter)",
    "topic": "Algebra",
    "about": "Equations, inequalities and systems, with the steps.",
    "example": "solve(2x + 3 = 11)",
    "least": 1,
    "most": 12
  },
  {
    "name": "nsolve",
    "call": "nsolve(equation, from, to)",
    "topic": "Algebra",
    "about": "A solution between two points, as a decimal.",
    "example": "nsolve(cos(x) = x, 0, 1)",
    "least": 3,
    "most": 3
  },
  {
    "name": "asymptotes",
    "call": "asymptotes(fraction)",
    "topic": "Algebra",
    "about": "The lines a graph gets close to, and the holes in it.",
    "example": "asymptotes((2x + 1)/(x - 3))",
    "least": 1,
    "most": 1
  },
  {
    "name": "zeros",
    "call": "zeros(polynomial, letter)",
    "topic": "Algebra",
    "about": "Every zero of a polynomial, complex ones included.",
    "example": "zeros(x^2 - 4x + 13)",
    "least": 1,
    "most": 2
  },
  {
    "name": "square",
    "call": "square(quadratic)",
    "topic": "Algebra",
    "about": "The square completed, for a quadratic or a quadratic equation.",
    "example": "square(x^2 + 6x + 5)",
    "least": 1,
    "most": 1
  },
  {
    "name": "vertex",
    "call": "vertex(quadratic)",
    "topic": "Algebra",
    "about": "The lowest or highest point of a parabola.",
    "example": "vertex(x^2 - 4x + 1)",
    "least": 1,
    "most": 1
  },
  {
    "name": "discriminant",
    "call": "discriminant(quadratic, letter)",
    "topic": "Algebra",
    "about": "b^2 - 4ac, which tells how many real solutions there are.",
    "example": "discriminant(2x^2 - 4x - 1)",
    "least": 1,
    "most": 2
  },
  {
    "name": "degree",
    "call": "degree(polynomial, letter)",
    "topic": "Algebra",
    "about": "The highest power, or the largest sum of exponents when there are several letters.",
    "example": "degree(4x^3 - x + 7)",
    "least": 1,
    "most": 2
  },
  {
    "name": "coefficients",
    "call": "coefficients(polynomial, letter)",
    "topic": "Algebra",
    "about": "The numbers in front of the powers, highest first.",
    "example": "coefficients(4x^3 - x + 7)",
    "least": 1,
    "most": 2
  },
  {
    "name": "sequence",
    "call": "sequence(a, b, c, ...)",
    "topic": "Algebra",
    "about": "The rule behind a row of numbers.",
    "example": "sequence(2, 5, 8, 11)",
    "least": 1,
    "most": 99
  },
  {
    "name": "terms",
    "call": "terms(expression, letter, from, to)",
    "topic": "Algebra",
    "about": "The numbers a rule gives.",
    "example": "terms(3n - 1, n, 1, 6)",
    "least": 4,
    "most": 4
  },
  {
    "name": "iterate",
    "call": "iterate(expression, letter, start, count)",
    "topic": "Algebra",
    "about": "A rule used again and again on its own result.",
    "example": "iterate(2a + 1, a, 1, 6)",
    "least": 4,
    "most": 4
  },
  {
    "name": "pascal",
    "call": "pascal(n)",
    "topic": "Algebra",
    "about": "A row of Pascal's triangle.",
    "example": "pascal(5)",
    "least": 1,
    "most": 1
  },
  {
    "name": "polydiv",
    "call": "polydiv(a, b)",
    "topic": "Algebra",
    "about": "One polynomial divided by another: quotient and remainder.",
    "example": "polydiv(x^3 - 1, x - 2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "inverse",
    "call": "inverse(function)",
    "topic": "Algebra",
    "about": "The function that undoes another.",
    "example": "inverse(2x + 3)",
    "least": 1,
    "most": 1
  },
  {
    "name": "domain",
    "call": "domain(function)",
    "topic": "Algebra",
    "about": "The numbers you can put in.",
    "example": "domain(sqrt(x - 2)/(x - 5))",
    "least": 1,
    "most": 1
  },
  {
    "name": "parity",
    "call": "parity(function)",
    "topic": "Algebra",
    "about": "Whether a function is even, odd or neither.",
    "example": "parity(x^3 - 4x)",
    "least": 1,
    "most": 1
  },
  {
    "name": "rate",
    "call": "rate(function, from, to)",
    "topic": "Algebra",
    "about": "The average rate of change between two places.",
    "example": "rate(x^2, 1, 4)",
    "least": 3,
    "most": 3
  },
  {
    "name": "table",
    "call": "table(expression, from, to, step)",
    "topic": "Algebra",
    "about": "A table of values.",
    "example": "table(x^2, -3, 3)",
    "least": 3,
    "most": 4
  },
  {
    "name": "dist",
    "call": "dist(point, point)",
    "topic": "Geometry",
    "about": "The distance between two points, or from a point to a line or a plane, such as 2x + y = 4.",
    "example": "dist((1, 2), (4, 6))",
    "least": 2,
    "most": 2
  },
  {
    "name": "midpoint",
    "call": "midpoint(point, point)",
    "topic": "Geometry",
    "about": "The point halfway.",
    "example": "midpoint((1, 2), (4, 6))",
    "least": 2,
    "most": 2
  },
  {
    "name": "slope",
    "call": "slope(point, point)",
    "topic": "Geometry",
    "about": "How steep a line is.",
    "example": "slope((1, 2), (4, 6))",
    "least": 2,
    "most": 2
  },
  {
    "name": "line",
    "call": "line(point, point)",
    "topic": "Geometry",
    "about": "The line through two points, in the plane or in space.",
    "example": "line((1, 2), (3, 8))",
    "least": 2,
    "most": 2
  },
  {
    "name": "area",
    "call": "area(point, point, point, ...)",
    "topic": "Geometry",
    "about": "The area of a shape from its corners, in order.",
    "example": "area((0, 0), (4, 0), (4, 3))",
    "least": 1,
    "most": 50
  },
  {
    "name": "perimeter",
    "call": "perimeter(point, point, point, ...)",
    "topic": "Geometry",
    "about": "The way around a shape.",
    "example": "perimeter((0, 0), (4, 0), (4, 3))",
    "least": 3,
    "most": 50
  },
  {
    "name": "hypot",
    "call": "hypot(a, b)",
    "topic": "Geometry",
    "about": "The longest side of a right triangle.",
    "example": "hypot(5, 12)",
    "least": 2,
    "most": 2
  },
  {
    "name": "leg",
    "call": "leg(hypotenuse, side)",
    "topic": "Geometry",
    "about": "The missing short side of a right triangle.",
    "example": "leg(13, 5)",
    "least": 2,
    "most": 2
  },
  {
    "name": "triangle",
    "call": "triangle(three parts)",
    "topic": "Geometry",
    "about": "A triangle from three sides, or from any three parts with their names: sides a, b, c and angles A, B, C.",
    "example": "triangle(a = 5, b = 7, C = 60°)",
    "least": 3,
    "most": 3
  },
  {
    "name": "circumradius",
    "call": "circumradius(a, b, c)",
    "topic": "Geometry",
    "about": "The radius of the circle around a triangle, from its sides.",
    "example": "circumradius(5, 6, 7)",
    "least": 3,
    "most": 3
  },
  {
    "name": "inradius",
    "call": "inradius(a, b, c)",
    "topic": "Geometry",
    "about": "The radius of the circle inside a triangle, from its sides.",
    "example": "inradius(5, 6, 7)",
    "least": 3,
    "most": 3
  },
  {
    "name": "circle",
    "call": "circle(point, point, point)",
    "topic": "Geometry",
    "about": "The circle through three points, or the center and the radius from an equation.",
    "example": "circle((1, 0), (0, 1), (-1, 0))",
    "least": 1,
    "most": 3
  },
  {
    "name": "conic",
    "call": "conic(equation)",
    "topic": "Geometry",
    "about": "The circle, ellipse, parabola or hyperbola of an equation, or of a focus, a directrix and an eccentricity.",
    "example": "conic(4x^2 + 9y^2 - 16x + 18y = 11)",
    "least": 1,
    "most": 3
  },
  {
    "name": "eliminate",
    "call": "eliminate(x = ..., y = ...)",
    "topic": "Geometry",
    "about": "One equation for a curve whose x and y both depend on t.",
    "example": "eliminate(x = 3cos(t), y = 2sin(t))",
    "least": 2,
    "most": 2
  },
  {
    "name": "plane",
    "call": "plane(point, point, point)",
    "topic": "Geometry",
    "about": "The plane through three points, or through a point and perpendicular to a vector, or what an equation says about its plane.",
    "example": "plane((1, 0, 0), (0, 2, 0), (0, 0, 3))",
    "least": 1,
    "most": 3
  },
  {
    "name": "sphere",
    "call": "sphere(equation)",
    "topic": "Geometry",
    "about": "The center and the radius of a sphere, or the equation of a center and a radius.",
    "example": "sphere(x^2 + y^2 + z^2 - 2x + 4z = 4)",
    "least": 1,
    "most": 2
  },
  {
    "name": "polygon",
    "call": "polygon(sides)",
    "topic": "Geometry",
    "about": "The angles of a polygon.",
    "example": "polygon(6)",
    "least": 1,
    "most": 1
  },
  {
    "name": "degrees",
    "call": "degrees(radians)",
    "topic": "Trigonometry and complex numbers",
    "about": "An angle in degrees.",
    "example": "degrees(3pi/4)",
    "least": 1,
    "most": 1
  },
  {
    "name": "radians",
    "call": "radians(degrees)",
    "topic": "Trigonometry and complex numbers",
    "about": "An angle in radians.",
    "example": "radians(150)",
    "least": 1,
    "most": 1
  },
  {
    "name": "coterminal",
    "call": "coterminal(angle)",
    "topic": "Trigonometry and complex numbers",
    "about": "The same direction, between 0 and a full turn.",
    "example": "coterminal(765°)",
    "least": 1,
    "most": 1
  },
  {
    "name": "quadrant",
    "call": "quadrant(angle)",
    "topic": "Trigonometry and complex numbers",
    "about": "The quadrant in which an angle ends.",
    "example": "quadrant(200°)",
    "least": 1,
    "most": 1
  },
  {
    "name": "reference",
    "call": "reference(angle)",
    "topic": "Trigonometry and complex numbers",
    "about": "The angle to the x-axis.",
    "example": "reference(210°)",
    "least": 1,
    "most": 1
  },
  {
    "name": "unitcircle",
    "call": "unitcircle(angle)",
    "topic": "Trigonometry and complex numbers",
    "about": "The point of an angle on the unit circle, with its sine, cosine and tangent.",
    "example": "unitcircle(5pi/6)",
    "least": 1,
    "most": 1
  },
  {
    "name": "wave",
    "call": "wave(function)",
    "topic": "Trigonometry and complex numbers",
    "about": "The amplitude, period, shift and midline of a wave.",
    "example": "wave(3sin(2x - pi/2) + 1)",
    "least": 1,
    "most": 1
  },
  {
    "name": "amplitude",
    "call": "amplitude(wave)",
    "topic": "Trigonometry and complex numbers",
    "about": "How far a wave goes from its midline.",
    "example": "amplitude(3sin(2x) + 1)",
    "least": 1,
    "most": 1
  },
  {
    "name": "period",
    "call": "period(wave)",
    "topic": "Trigonometry and complex numbers",
    "about": "How long a wave is until it starts again.",
    "example": "period(sin(2x) + cos(3x))",
    "least": 1,
    "most": 1
  },
  {
    "name": "midline",
    "call": "midline(wave)",
    "topic": "Trigonometry and complex numbers",
    "about": "The line halfway between the highest and the lowest place.",
    "example": "midline(3sin(2x) + 1)",
    "least": 1,
    "most": 1
  },
  {
    "name": "onewave",
    "call": "onewave(sum)",
    "topic": "Trigonometry and complex numbers",
    "about": "A sine and a cosine with the same period as one wave.",
    "example": "onewave(3sin(x) + 4cos(x))",
    "least": 1,
    "most": 1
  },
  {
    "name": "expandtrig",
    "call": "expandtrig(expression)",
    "topic": "Trigonometry and complex numbers",
    "about": "Sums and multiples of angles taken apart.",
    "example": "expandtrig(sin(x + y))",
    "least": 1,
    "most": 1
  },
  {
    "name": "jointrig",
    "call": "jointrig(expression)",
    "topic": "Trigonometry and complex numbers",
    "about": "Products and powers of sines and cosines as a sum.",
    "example": "jointrig(sin(x)*cos(x))",
    "least": 1,
    "most": 1
  },
  {
    "name": "verify",
    "call": "verify(equation)",
    "topic": "Trigonometry and complex numbers",
    "about": "Whether an equation is true for every value, with the proof.",
    "example": "verify(tan(x)^2 + 1 = sec(x)^2)",
    "least": 1,
    "most": 1
  },
  {
    "name": "re",
    "call": "re(z)",
    "topic": "Trigonometry and complex numbers",
    "about": "The real part.",
    "example": "re((3 + 4i)/(1 - 2i))",
    "least": 1,
    "most": 1
  },
  {
    "name": "im",
    "call": "im(z)",
    "topic": "Trigonometry and complex numbers",
    "about": "The imaginary part.",
    "example": "im((2 + i)^3)",
    "least": 1,
    "most": 1
  },
  {
    "name": "conj",
    "call": "conj(z)",
    "topic": "Trigonometry and complex numbers",
    "about": "The conjugate.",
    "example": "conj(3 + 4i)",
    "least": 1,
    "most": 1
  },
  {
    "name": "arg",
    "call": "arg(z)",
    "topic": "Trigonometry and complex numbers",
    "about": "The angle of a complex number.",
    "example": "arg(-1 + i)",
    "least": 1,
    "most": 1
  },
  {
    "name": "polar",
    "call": "polar(z)",
    "topic": "Trigonometry and complex numbers",
    "about": "Distance from 0 and angle of a complex number or a point.",
    "example": "polar(1 + i)",
    "least": 1,
    "most": 1
  },
  {
    "name": "frompolar",
    "call": "frompolar(distance, angle)",
    "topic": "Trigonometry and complex numbers",
    "about": "The point with this distance from 0 in this direction.",
    "example": "frompolar(2, 60°)",
    "least": 2,
    "most": 2
  },
  {
    "name": "demoivre",
    "call": "demoivre(z, power)",
    "topic": "Trigonometry and complex numbers",
    "about": "A power of a complex number through its size and angle.",
    "example": "demoivre(1 + i, 10)",
    "least": 2,
    "most": 2
  },
  {
    "name": "roots",
    "call": "roots(z, order)",
    "topic": "Trigonometry and complex numbers",
    "about": "All square roots, cube roots and so on, complex ones included.",
    "example": "roots(8i, 3)",
    "least": 2,
    "most": 2
  },
  {
    "name": "diff",
    "call": "diff(expression, letter, times)",
    "topic": "Calculus",
    "about": "The derivative, rule by rule.",
    "example": "diff(x^2*sin(x))",
    "least": 1,
    "most": 3
  },
  {
    "name": "integrate",
    "call": "integrate(expression, letter, from, to)",
    "topic": "Calculus",
    "about": "An antiderivative, or the exact area between two limits.",
    "example": "integrate(x*e^x)",
    "least": 1,
    "most": 4
  },
  {
    "name": "usub",
    "call": "usub(expression, part, from, to)",
    "topic": "Calculus",
    "about": "Integration by substitution, with a new letter for one part.",
    "example": "usub(2x*cos(x^2), x^2)",
    "least": 1,
    "most": 4
  },
  {
    "name": "areabetween",
    "call": "areabetween(expression, expression, from, to)",
    "topic": "Calculus",
    "about": "The area between two curves. Without ends, from their first crossing to the last.",
    "example": "areabetween(x + 2, x^2)",
    "least": 2,
    "most": 4
  },
  {
    "name": "byparts",
    "call": "byparts(expression, part, from, to)",
    "topic": "Calculus",
    "about": "Integration by parts. The part is what you take the derivative of.",
    "example": "byparts(x*e^x, x)",
    "least": 2,
    "most": 4
  },
  {
    "name": "avgvalue",
    "call": "avgvalue(expression, from, to)",
    "topic": "Calculus",
    "about": "How high a function is on average.",
    "example": "avgvalue(x^2, 0, 3)",
    "least": 3,
    "most": 3
  },
  {
    "name": "fromslope",
    "call": "fromslope(derivative, at, value)",
    "topic": "Calculus",
    "about": "The function with this derivative and this value at a place.",
    "example": "fromslope(2x, 1, 5)",
    "least": 3,
    "most": 3
  },
  {
    "name": "diffint",
    "call": "diffint(expression, letter, from, to)",
    "topic": "Calculus",
    "about": "The derivative of an integral with a letter in its limits.",
    "example": "diffint(sin(t^2), t, 0, x)",
    "least": 4,
    "most": 4
  },
  {
    "name": "trapezoid",
    "call": "trapezoid(expression, from, to, pieces)",
    "topic": "Calculus",
    "about": "The area from slanted strips, with a table of the heights.",
    "example": "trapezoid(x^2, 0, 3, 6)",
    "least": 4,
    "most": 4
  },
  {
    "name": "simpson",
    "call": "simpson(expression, from, to, pieces)",
    "topic": "Calculus",
    "about": "The area from arcs of parabolas, with a table of the heights.",
    "example": "simpson(e^(-x^2), 0, 1, 4)",
    "least": 4,
    "most": 4
  },
  {
    "name": "volume",
    "call": "volume(expression, expression, from, to)",
    "topic": "Calculus",
    "about": "The solid you get when a shape spins around the x-axis. For a shape above the axis, one function is enough.",
    "example": "volume(sqrt(x), 0, 4)",
    "least": 2,
    "most": 4
  },
  {
    "name": "shells",
    "call": "shells(expression, expression, from, to)",
    "topic": "Calculus",
    "about": "The solid you get when a shape spins around the y-axis.",
    "example": "shells(x^2, 0, 2)",
    "least": 2,
    "most": 4
  },
  {
    "name": "arclength",
    "call": "arclength(expression, from, to)",
    "topic": "Calculus",
    "about": "How long a curve is. Two functions of t work, too.",
    "example": "arclength(x^(3/2), 0, 4)",
    "least": 3,
    "most": 4
  },
  {
    "name": "surface",
    "call": "surface(expression, from, to)",
    "topic": "Calculus",
    "about": "The outside of the solid you get when a curve spins around the x-axis.",
    "example": "surface(sqrt(x), 0, 2)",
    "least": 3,
    "most": 3
  },
  {
    "name": "centroid",
    "call": "centroid(expression, expression, from, to)",
    "topic": "Calculus",
    "about": "Where a flat shape balances.",
    "example": "centroid(4 - x^2, 0)",
    "least": 2,
    "most": 4
  },
  {
    "name": "polararea",
    "call": "polararea(radius, from, to)",
    "topic": "Calculus",
    "about": "The area inside a curve in polar coordinates.",
    "example": "polararea(1 + cos(t), 0, 2pi)",
    "least": 3,
    "most": 3
  },
  {
    "name": "nint",
    "call": "nint(expression, from, to)",
    "topic": "Calculus",
    "about": "The area as a decimal.",
    "example": "nint(e^(-x^2), -inf, inf)",
    "least": 3,
    "most": 3
  },
  {
    "name": "limit",
    "call": "limit(expression, letter, value, side)",
    "topic": "Calculus",
    "about": "What it gets close to.",
    "example": "limit(sin(x)/x, x, 0)",
    "least": 2,
    "most": 4
  },
  {
    "name": "near",
    "call": "near(expression, value)",
    "topic": "Calculus",
    "about": "A table of the values close to a place, from both sides.",
    "example": "near(sin(x)/x, 0)",
    "least": 2,
    "most": 2
  },
  {
    "name": "bisect",
    "call": "bisect(expression, from, to, times)",
    "topic": "Calculus",
    "about": "Closes in on a zero by halving, with a table.",
    "example": "bisect(x^2 - 2, 1, 2)",
    "least": 3,
    "most": 4
  },
  {
    "name": "diffquotient",
    "call": "diffquotient(expression, at)",
    "topic": "Calculus",
    "about": "The slope of a curve from two places that move together, step by step.",
    "example": "diffquotient(x^2)",
    "least": 1,
    "most": 2
  },
  {
    "name": "rectangles",
    "call": "rectangles(expression, from, to, number, side)",
    "topic": "Calculus",
    "about": "The area under a curve with rectangles. With n for the number, you get a formula.",
    "example": "rectangles(x^2, 0, 3, 6)",
    "least": 4,
    "most": 5
  },
  {
    "name": "taylor",
    "call": "taylor(expression, at, order)",
    "topic": "Calculus",
    "about": "The Taylor polynomial, with a table of the derivatives.",
    "example": "taylor(sin(x), 0, 5)",
    "least": 3,
    "most": 3
  },
  {
    "name": "taylorerror",
    "call": "taylorerror(expression, at, order, place)",
    "topic": "Calculus",
    "about": "How far a Taylor polynomial is from the function at a place, and how far it can be at most.",
    "example": "taylorerror(sin(x), 0, 5, 1)",
    "least": 4,
    "most": 4
  },
  {
    "name": "powerseries",
    "call": "powerseries(expression, at)",
    "topic": "Calculus",
    "about": "A function as a sum of powers without an end.",
    "example": "powerseries(x*e^(-x^2), 0)",
    "least": 1,
    "most": 2
  },
  {
    "name": "converges",
    "call": "converges(expression, letter, from)",
    "topic": "Calculus",
    "about": "Whether a sum without an end settles, and how you can tell.",
    "example": "converges(1/n^2, n)",
    "least": 1,
    "most": 3
  },
  {
    "name": "interval",
    "call": "interval(expression, counting letter, letter, from)",
    "topic": "Calculus",
    "about": "The x for which a power series settles.",
    "example": "interval(x^n/n, n, x)",
    "least": 3,
    "most": 4
  },
  {
    "name": "partialsums",
    "call": "partialsums(expression, letter, from, count)",
    "topic": "Calculus",
    "about": "The first sums of a series, one after the other.",
    "example": "partialsums(1/n^2, n, 1, 10)",
    "least": 4,
    "most": 4
  },
  {
    "name": "extremes",
    "call": "extremes(expression, from, to)",
    "topic": "Calculus",
    "about": "Hills and valleys. With two ends, the lowest and the highest value between them.",
    "example": "extremes(x^3 - 3x)",
    "least": 1,
    "most": 3
  },
  {
    "name": "climbs",
    "call": "climbs(expression)",
    "topic": "Calculus",
    "about": "Where a curve climbs, and in a table where it falls.",
    "example": "climbs(x^3 - 3x)",
    "least": 1,
    "most": 1
  },
  {
    "name": "bends",
    "call": "bends(expression)",
    "topic": "Calculus",
    "about": "The inflection points, and which way a curve bends.",
    "example": "bends(x^3 - 3x)",
    "least": 1,
    "most": 1
  },
  {
    "name": "sketch",
    "call": "sketch(expression)",
    "topic": "Calculus",
    "about": "Everything that helps to draw a curve, in one table.",
    "example": "sketch(x^3 - 3x)",
    "least": 1,
    "most": 1
  },
  {
    "name": "meanvalue",
    "call": "meanvalue(expression, from, to)",
    "topic": "Calculus",
    "about": "Where the slope is as large as it is on average.",
    "example": "meanvalue(x^2, 1, 5)",
    "least": 3,
    "most": 3
  },
  {
    "name": "linearize",
    "call": "linearize(expression, at, value)",
    "topic": "Calculus",
    "about": "The tangent as a stand-in for a function close to a place.",
    "example": "linearize(sqrt(x), 4, 4.1)",
    "least": 2,
    "most": 3
  },
  {
    "name": "newton",
    "call": "newton(equation, start, times)",
    "topic": "Calculus",
    "about": "A zero with Newton's method, step by step.",
    "example": "newton(x^2 - 2, 1)",
    "least": 2,
    "most": 3
  },
  {
    "name": "lhopital",
    "call": "lhopital(expression, letter, value, side)",
    "topic": "Calculus",
    "about": "A limit with L'Hôpital's rule: derivatives above and below.",
    "example": "lhopital(sin(x)/x, x, 0)",
    "least": 2,
    "most": 4
  },
  {
    "name": "tangent",
    "call": "tangent(expression, at)",
    "topic": "Calculus",
    "about": "The line that touches a curve at a point. For an equation in x and y, give both coordinates.",
    "example": "tangent(x^2, 3)",
    "least": 2,
    "most": 2
  },
  {
    "name": "normal",
    "call": "normal(expression, at)",
    "topic": "Calculus",
    "about": "The line that crosses a curve at a right angle.",
    "example": "normal(x^2, 3)",
    "least": 2,
    "most": 2
  },
  {
    "name": "implicit",
    "call": "implicit(equation, point)",
    "topic": "Calculus",
    "about": "The slope y' of a curve given by an equation with x and y.",
    "example": "implicit(x^2 + y^2 = 25)",
    "least": 1,
    "most": 2
  },
  {
    "name": "logdiff",
    "call": "logdiff(expression)",
    "topic": "Calculus",
    "about": "The derivative by way of the logarithm, for powers and long products.",
    "example": "logdiff(x^x)",
    "least": 1,
    "most": 1
  },
  {
    "name": "sum",
    "call": "sum(expression, letter, from, to)",
    "topic": "Calculus",
    "about": "Terms added up. The end can be a letter, and many series can go on to inf.",
    "example": "sum(k^2, k, 1, 10)",
    "least": 4,
    "most": 4
  },
  {
    "name": "product",
    "call": "product(expression, letter, from, to)",
    "topic": "Calculus",
    "about": "Terms multiplied.",
    "example": "product(k, k, 1, 6)",
    "least": 4,
    "most": 4
  },
  {
    "name": "dsolve",
    "call": "dsolve(equation, start, ...)",
    "topic": "Calculus",
    "about": "The functions that solve an equation with y' or y''. With a start, the one function that fits.",
    "example": "dsolve(y' = 2x*y, y(0) = 3)",
    "least": 1,
    "most": 4
  },
  {
    "name": "issolution",
    "call": "issolution(function, equation, start, ...)",
    "topic": "Calculus",
    "about": "Whether a function solves a differential equation.",
    "example": "issolution(y = x^2, x*y' = 2y)",
    "least": 2,
    "most": 5
  },
  {
    "name": "rests",
    "call": "rests(equation)",
    "topic": "Calculus",
    "about": "Where a quantity stays as it is, and whether it comes back after a push.",
    "example": "rests(y' = y*(3 - y))",
    "least": 1,
    "most": 2
  },
  {
    "name": "euler",
    "call": "euler(equation, start, end, steps)",
    "topic": "Calculus",
    "about": "Follows the slopes in small straight steps, with a table.",
    "example": "euler(y' = x + y, y(0) = 1, 1, 4)",
    "least": 4,
    "most": 4
  },
  {
    "name": "ode",
    "call": "ode(slope, start, end, steps)",
    "topic": "Calculus",
    "about": "The solution of y' = slope from a starting point, as decimals.",
    "example": "ode(x + y, (0, 1), 1)",
    "least": 3,
    "most": 4
  },
  {
    "name": "grad",
    "call": "grad(expression, letters)",
    "topic": "Calculus",
    "about": "The gradient: one derivative for each letter.",
    "example": "grad(x^2*y, [x, y])",
    "least": 2,
    "most": 2
  },
  {
    "name": "jacobian",
    "call": "jacobian(expressions, letters)",
    "topic": "Calculus",
    "about": "All first derivatives, as a matrix.",
    "example": "jacobian([x*y, x + y], [x, y])",
    "least": 2,
    "most": 2
  },
  {
    "name": "partial",
    "call": "partial(expression, letter, ...)",
    "topic": "Several variables",
    "about": "The derivative for one letter, while the others stay put. More letters take more derivatives, and an equation gives the slope of z.",
    "example": "partial(x^2*y^3, x)",
    "least": 2,
    "most": 9
  },
  {
    "name": "gradient",
    "call": "gradient(expression, point)",
    "topic": "Several variables",
    "about": "The gradient of a function: the arrow that points straight uphill.",
    "example": "gradient(x^2*y, (1, 3))",
    "least": 1,
    "most": 2
  },
  {
    "name": "slopeto",
    "call": "slopeto(expression, point, direction)",
    "topic": "Several variables",
    "about": "The slope of a surface in any direction.",
    "example": "slopeto(x^2 + x*y, (1, 2), (3, 4))",
    "least": 3,
    "most": 3
  },
  {
    "name": "steepest",
    "call": "steepest(expression, point)",
    "topic": "Several variables",
    "about": "How steep a surface is at a point, and which way is up.",
    "example": "steepest(x^2 + x*y, (1, 2))",
    "least": 2,
    "most": 2
  },
  {
    "name": "tangentplane",
    "call": "tangentplane(expression, point)",
    "topic": "Several variables",
    "about": "The plane that touches a surface: a function of x and y, or an equation with x, y and z.",
    "example": "tangentplane(x^2 + y^2, (1, 2))",
    "least": 2,
    "most": 2
  },
  {
    "name": "nearby",
    "call": "nearby(expression, point, place)",
    "topic": "Several variables",
    "about": "The tangent plane as a stand-in for a function close to a point.",
    "example": "nearby(sqrt(x^2 + y^2), (3, 4), (3.1, 3.9))",
    "least": 2,
    "most": 3
  },
  {
    "name": "errorof",
    "call": "errorof(expression, point, errors)",
    "topic": "Several variables",
    "about": "How far off a result can be, if the values that go in are a little off.",
    "example": "errorof(x*y, (30, 20), (0.1, 0.2))",
    "least": 3,
    "most": 3
  },
  {
    "name": "hessian",
    "call": "hessian(expression, point)",
    "topic": "Several variables",
    "about": "All the second derivatives of a function, as a matrix.",
    "example": "hessian(x^3 + x*y^2, (1, 2))",
    "least": 1,
    "most": 2
  },
  {
    "name": "level",
    "call": "level(expression, height)",
    "topic": "Several variables",
    "about": "A level curve: all the points with one value. Instead of the height, you can give a point on the curve.",
    "example": "level(x^2 + 4y^2, (2, 1))",
    "least": 2,
    "most": 2
  },
  {
    "name": "cut",
    "call": "cut(surface, letter = value)",
    "topic": "Several variables",
    "about": "A slice of a surface.",
    "example": "cut(x^2 - y^2, x = 1)",
    "least": 2,
    "most": 2
  },
  {
    "name": "planelimit",
    "call": "planelimit(expression, point)",
    "topic": "Several variables",
    "about": "A limit in the plane: many paths, and a proof where one is found.",
    "example": "planelimit(x*y/(x^2 + y^2), (0, 0))",
    "least": 2,
    "most": 2
  },
  {
    "name": "chain",
    "call": "chain(expression, rule, ...)",
    "topic": "Several variables",
    "about": "The chain rule along every way: the letters inside depend on others.",
    "example": "chain(x^2*y, x = t^2, y = t^3)",
    "least": 2,
    "most": 7
  },
  {
    "name": "critical",
    "call": "critical(expression)",
    "topic": "Several variables",
    "about": "Every place where a surface is level, and whether it's a peak, a valley or a pass.",
    "example": "critical(x^3 + y^3 - 3x*y)",
    "least": 1,
    "most": 1
  },
  {
    "name": "secondtest",
    "call": "secondtest(expression, point)",
    "topic": "Several variables",
    "about": "Peak, valley or pass: what the second derivatives say about one point.",
    "example": "secondtest(x^2 - y^2, (0, 0))",
    "least": 2,
    "most": 2
  },
  {
    "name": "closeup",
    "call": "closeup(expression, point)",
    "topic": "Several variables",
    "about": "The stand-in of second degree that fits best close to a point.",
    "example": "closeup(e^x*cos(y), (0, 0))",
    "least": 2,
    "most": 2
  },
  {
    "name": "lagrange",
    "call": "lagrange(expression, rule, ...)",
    "topic": "Several variables",
    "about": "The smallest and the largest value on a curve or a surface, with the multiplier.",
    "example": "lagrange(x*y, x^2 + 4y^2 = 8)",
    "least": 2,
    "most": 4
  },
  {
    "name": "within",
    "call": "within(expression, region)",
    "topic": "Several variables",
    "about": "The smallest and the largest value in a region: an inequality, two opposite corners of a rectangle, or all its corners.",
    "example": "within(x^2 + 2y^2 - x, x^2 + y^2 <= 1)",
    "least": 2,
    "most": 13
  },
  {
    "name": "descend",
    "call": "descend(expression, start, size, steps)",
    "topic": "Several variables",
    "about": "Goes downhill in small steps against the gradient, with a table.",
    "example": "descend(x^2 + 3y^2, (4, 2), 0.1, 10)",
    "least": 4,
    "most": 4
  },
  {
    "name": "double",
    "call": "double(expression, range, range)",
    "topic": "Several variables",
    "about": "The volume under a surface: two integrals, the inside one first. Its borders may use the other letter.",
    "example": "double(x*y, (y, 0, x), (x, 0, 2))",
    "least": 3,
    "most": 3
  },
  {
    "name": "triple",
    "call": "triple(expression, range, range, range)",
    "topic": "Several variables",
    "about": "Three integrals, one after the other, for a solid.",
    "example": "triple(x, (z, 0, 1 - x - y), (y, 0, 1 - x), (x, 0, 1))",
    "least": 4,
    "most": 4
  },
  {
    "name": "swaporder",
    "call": "swaporder(expression, range, range)",
    "topic": "Several variables",
    "about": "A double integral with its letters in the other order.",
    "example": "swaporder(e^(y^2), (y, x, 1), (x, 0, 1))",
    "least": 3,
    "most": 3
  },
  {
    "name": "inpolar",
    "call": "inpolar(expression, range, range)",
    "topic": "Several variables",
    "about": "A double integral in polar coordinates: r is the distance, t the angle.",
    "example": "inpolar(x^2 + y^2, (r, 0, 2), (t, 0, 2pi))",
    "least": 3,
    "most": 3
  },
  {
    "name": "incylinder",
    "call": "incylinder(expression, range, range, range)",
    "topic": "Several variables",
    "about": "A triple integral in cylindrical coordinates, with z, r and t.",
    "example": "incylinder(z, (z, 0, 4 - r^2), (r, 0, 2), (t, 0, 2pi))",
    "least": 4,
    "most": 4
  },
  {
    "name": "insphere",
    "call": "insphere(expression, range, range, range)",
    "topic": "Several variables",
    "about": "A triple integral in spherical coordinates: r is the distance, p the angle from the z-axis, t the one around it.",
    "example": "insphere(1, (r, 0, 3), (p, 0, pi), (t, 0, 2pi))",
    "least": 4,
    "most": 4
  },
  {
    "name": "areafactor",
    "call": "areafactor(formula, formula, ...)",
    "topic": "Several variables",
    "about": "How many times larger small areas or volumes get in new coordinates.",
    "example": "areafactor(r*cos(t), r*sin(t))",
    "least": 2,
    "most": 3
  },
  {
    "name": "averageover",
    "call": "averageover(expression, range, range, ...)",
    "topic": "Several variables",
    "about": "The average of a function over an area or a solid.",
    "example": "averageover(x*y, (y, 0, 3), (x, 0, 2))",
    "least": 3,
    "most": 4
  },
  {
    "name": "balance",
    "call": "balance(density, range, range, ...)",
    "topic": "Several variables",
    "about": "The mass of a plate or a solid, and the point where it balances.",
    "example": "balance(1, (y, 0, x), (x, 0, 3))",
    "least": 3,
    "most": 4
  },
  {
    "name": "inertia",
    "call": "inertia(density, range, range, ...)",
    "topic": "Several variables",
    "about": "How hard it is to turn a plate around the origin, or a solid around the z-axis.",
    "example": "inertia(1, (r, 0, 2), (t, 0, 2pi))",
    "least": 3,
    "most": 4
  },
  {
    "name": "gridsum",
    "call": "gridsum(expression, range, range)",
    "topic": "Several variables",
    "about": "A volume from boxes. Each range also says how many parts it has.",
    "example": "gridsum(x*y, (x, 0, 2, 2), (y, 0, 4, 2))",
    "least": 3,
    "most": 3
  },
  {
    "name": "velocity",
    "call": "velocity(curve, moment)",
    "topic": "Several variables",
    "about": "How a point moves along a curve: its velocity, its speed and its acceleration.",
    "example": "velocity((cos(t), sin(t), t), pi)",
    "least": 1,
    "most": 2
  },
  {
    "name": "tangentline",
    "call": "tangentline(curve, moment)",
    "topic": "Several variables",
    "about": "The line that touches a curve at one moment.",
    "example": "tangentline((t, t^2, t^3), 1)",
    "least": 2,
    "most": 2
  },
  {
    "name": "curvelength",
    "call": "curvelength(curve, range)",
    "topic": "Several variables",
    "about": "The length of a curve in the plane or in space.",
    "example": "curvelength((cos(t), sin(t), t), (t, 0, 2pi))",
    "least": 2,
    "most": 2
  },
  {
    "name": "curvature",
    "call": "curvature(curve, moment)",
    "topic": "Several variables",
    "about": "How sharply a curve bends: 1 divided by the radius of the circle that fits best.",
    "example": "curvature((t, t^2), 0)",
    "least": 1,
    "most": 2
  },
  {
    "name": "motion",
    "call": "motion(acceleration, velocity, place)",
    "topic": "Several variables",
    "about": "Where something is at the time t, from its acceleration and its start.",
    "example": "motion((0, -10), (3, 20), (0, 2))",
    "least": 3,
    "most": 3
  },
  {
    "name": "alongcurve",
    "call": "alongcurve(expression, curve, range)",
    "topic": "Several variables",
    "about": "A function added up along a curve, such as the mass of a wire.",
    "example": "alongcurve(x*y, (cos(t), sin(t)), (t, 0, pi/2))",
    "least": 3,
    "most": 3
  },
  {
    "name": "work",
    "call": "work(field, curve, range)",
    "topic": "Several variables",
    "about": "What a field does along a curve. Points instead of the curve give straight ways: work((y, x), (0, 0), (1, 2)).",
    "example": "work((-y, x), (cos(t), sin(t)), (t, 0, 2pi))",
    "least": 3,
    "most": 12
  },
  {
    "name": "potential",
    "call": "potential(field)",
    "topic": "Several variables",
    "about": "The function whose gradient is this field, if there is one.",
    "example": "potential((2x*y, x^2 + 1))",
    "least": 1,
    "most": 1
  },
  {
    "name": "divergence",
    "call": "divergence(field, point)",
    "topic": "Several variables",
    "about": "How much more flows out of a small spot than into it.",
    "example": "divergence((x*y, y^2, z))",
    "least": 1,
    "most": 2
  },
  {
    "name": "curl",
    "call": "curl(field, point)",
    "topic": "Several variables",
    "about": "How a field makes a small wheel spin.",
    "example": "curl((-y, x))",
    "least": 1,
    "most": 2
  },
  {
    "name": "drift",
    "call": "drift(field, start, step, count)",
    "topic": "Several variables",
    "about": "Where a leaf goes that follows the arrows of a field.",
    "example": "drift((-y, x), (1, 0), 0.1, 10)",
    "least": 4,
    "most": 4
  },
  {
    "name": "fluxacross",
    "call": "fluxacross(field, curve, range)",
    "topic": "Several variables",
    "about": "How much of a field flows across a curve. Points instead of the curve give straight ways: fluxacross((x, y), (0, 0), (1, 2)).",
    "example": "fluxacross((x, y), (cos(t), sin(t)), (t, 0, 2pi))",
    "least": 3,
    "most": 12
  },
  {
    "name": "enclosed",
    "call": "enclosed(curve, range)",
    "topic": "Several variables",
    "about": "The area inside of a closed curve, from its edge. Corners give the area of a polygon: enclosed((0, 0), (4, 0), (1, 3)).",
    "example": "enclosed((3cos(t), 2sin(t)), (t, 0, 2pi))",
    "least": 2,
    "most": 12
  },
  {
    "name": "circulation",
    "call": "circulation(field, range, range)",
    "topic": "Several variables",
    "about": "The integral of a field around a region, from the curl inside: Green's theorem.",
    "example": "circulation((-y, x), (y, 0, x), (x, 0, 2))",
    "least": 3,
    "most": 3
  },
  {
    "name": "outflow",
    "call": "outflow(field, range, range, ...)",
    "topic": "Several variables",
    "about": "How much flows out of a region or a solid, from the divergence inside: Gauss's theorem.",
    "example": "outflow((x, y, z), (r, 0, 2), (p, 0, pi), (t, 0, 2pi))",
    "least": 3,
    "most": 4
  },
  {
    "name": "surfacenormal",
    "call": "surfacenormal(surface, point)",
    "topic": "Several variables",
    "about": "The arrow at a right angle to a surface with two letters, and the plane that touches it.",
    "example": "surfacenormal((r*cos(t), r*sin(t), r^2), (1, 0))",
    "least": 1,
    "most": 2
  },
  {
    "name": "surfacearea",
    "call": "surfacearea(surface, range, range)",
    "topic": "Several variables",
    "about": "The area of a bent surface.",
    "example": "surfacearea((r*cos(t), r*sin(t), r^2), (r, 0, 1), (t, 0, 2pi))",
    "least": 3,
    "most": 3
  },
  {
    "name": "oversurface",
    "call": "oversurface(expression, surface, range, range)",
    "topic": "Several variables",
    "about": "A function added up over a surface, such as the mass of a shell.",
    "example": "oversurface(z, (cos(t), sin(t), z), (z, 0, 2), (t, 0, 2pi))",
    "least": 4,
    "most": 4
  },
  {
    "name": "flux",
    "call": "flux(field, surface, range, range)",
    "topic": "Several variables",
    "about": "How much of a field flows through a surface.",
    "example": "flux((x, y, z), (x, y, 1 - x - y), (y, 0, 1 - x), (x, 0, 1))",
    "least": 4,
    "most": 4
  },
  {
    "name": "stokes",
    "call": "stokes(field, surface, range, range)",
    "topic": "Several variables",
    "about": "The integral along the edge of a surface, from the curl on it: Stokes' theorem.",
    "example": "stokes((-y, x, z), (r*cos(t), r*sin(t), 1 - r^2), (r, 0, 1), (t, 0, 2pi))",
    "least": 4,
    "most": 4
  },
  {
    "name": "laplacian",
    "call": "laplacian(expression, point)",
    "topic": "Several variables",
    "about": "The divergence of the gradient: whether the values around are higher or lower.",
    "example": "laplacian(x^2*y - y^3/3)",
    "least": 1,
    "most": 2
  },
  {
    "name": "det",
    "call": "det(matrix)",
    "topic": "Linear algebra",
    "about": "The determinant.",
    "example": "det([[1, 2], [3, 4]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "inv",
    "call": "inv(matrix)",
    "topic": "Linear algebra",
    "about": "The inverse.",
    "example": "inv([[2, 1], [5, 3]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "matmul",
    "call": "matmul(matrix, matrix)",
    "topic": "Linear algebra",
    "about": "Two matrices multiplied, entry by entry.",
    "example": "matmul([[1, 2], [3, 4]], [[5, 6], [7, 8]])",
    "least": 2,
    "most": 2
  },
  {
    "name": "augmented",
    "call": "augmented(equation, ...)",
    "topic": "Linear algebra",
    "about": "A system of equations as a table of numbers.",
    "example": "augmented(x + y + z = 6, x - y = 1, y + 2z = 8)",
    "least": 1,
    "most": 8
  },
  {
    "name": "gauss",
    "call": "gauss(equation, ...)",
    "topic": "Linear algebra",
    "about": "A system solved with row operations, step by step.",
    "example": "gauss(x + y + z = 6, x - y = 1, y + 2z = 8)",
    "least": 1,
    "most": 8
  },
  {
    "name": "cramer",
    "call": "cramer(equation, ...)",
    "topic": "Linear algebra",
    "about": "A system solved with determinants.",
    "example": "cramer(2x + y = 5, x - 3y = -1)",
    "least": 1,
    "most": 8
  },
  {
    "name": "use",
    "call": "use(matrix, vector)",
    "topic": "Linear algebra",
    "about": "What a matrix makes of a vector, as a mix of its columns.",
    "example": "use([[2, 1], [0, 3]], [4, 1])",
    "least": 2,
    "most": 2
  },
  {
    "name": "sends",
    "call": "sends(starts, goals)",
    "topic": "Linear algebra",
    "about": "The one matrix that takes each start to its goal.",
    "example": "sends([[1, 1], [1, 2]], [[3, 0], [4, 1]])",
    "least": 2,
    "most": 2
  },
  {
    "name": "turn",
    "call": "turn(angle, axis)",
    "topic": "Linear algebra",
    "about": "The matrix of a turn to the left, or around an axis in space.",
    "example": "turn(60°)",
    "least": 1,
    "most": 2
  },
  {
    "name": "mirror",
    "call": "mirror(vector)",
    "topic": "Linear algebra",
    "about": "The matrix that mirrors in the line along a vector.",
    "example": "mirror([2, 1])",
    "least": 1,
    "most": 1
  },
  {
    "name": "shadow",
    "call": "shadow(vector)",
    "topic": "Linear algebra",
    "about": "The matrix that drops everything straight onto the line along a vector.",
    "example": "shadow([2, 1])",
    "least": 1,
    "most": 1
  },
  {
    "name": "shift",
    "call": "shift(vector)",
    "topic": "Linear algebra",
    "about": "The matrix that slides points, with one more row and column.",
    "example": "shift([3, 1])",
    "least": 1,
    "most": 1
  },
  {
    "name": "lu",
    "call": "lu(matrix)",
    "topic": "Linear algebra",
    "about": "A matrix as a lower triangle times an upper one.",
    "example": "lu([[2, 1], [6, 8]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "transpose",
    "call": "transpose(matrix)",
    "topic": "Linear algebra",
    "about": "Rows and columns swapped.",
    "example": "transpose([[1, 2, 3], [4, 5, 6]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "rref",
    "call": "rref(matrix)",
    "topic": "Linear algebra",
    "about": "Reduced row echelon form, with every step.",
    "example": "rref([[1, 2, 3], [4, 5, 6]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "rank",
    "call": "rank(matrix)",
    "topic": "Linear algebra",
    "about": "How many rows are independent.",
    "example": "rank([[1, 2], [2, 4]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "nullspace",
    "call": "nullspace(matrix)",
    "topic": "Linear algebra",
    "about": "Vectors that span everything sent to zero.",
    "example": "nullspace([[1, 2], [2, 4]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "nullity",
    "call": "nullity(matrix)",
    "topic": "Linear algebra",
    "about": "How many directions a matrix loses.",
    "example": "nullity([[1, 2, 3], [2, 4, 6]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "colspace",
    "call": "colspace(matrix)",
    "topic": "Linear algebra",
    "about": "The columns that are needed for everything that can come out.",
    "example": "colspace([[1, 2, 0], [2, 4, 1]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "rowspace",
    "call": "rowspace(matrix)",
    "topic": "Linear algebra",
    "about": "Rows that span the same as all the rows.",
    "example": "rowspace([[1, 2, 0], [2, 4, 1]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "basis",
    "call": "basis(vector, ...)",
    "topic": "Linear algebra",
    "about": "The vectors of a list that are needed for its span.",
    "example": "basis([1, 2], [2, 4], [0, 1])",
    "least": 1,
    "most": 11
  },
  {
    "name": "coords",
    "call": "coords(vector, basis)",
    "topic": "Linear algebra",
    "about": "How much of each basis vector is in a vector.",
    "example": "coords([7, 4], [[1, 2], [3, 0]])",
    "least": 2,
    "most": 2
  },
  {
    "name": "inbasis",
    "call": "inbasis(matrix, basis)",
    "topic": "Linear algebra",
    "about": "The same machine in other directions.",
    "example": "inbasis([[2, 1], [1, 2]], [[1, 1], [1, -1]])",
    "least": 2,
    "most": 2
  },
  {
    "name": "cr",
    "call": "cr(matrix)",
    "topic": "Linear algebra",
    "about": "A matrix as the columns that it needs, times how to mix them.",
    "example": "cr([[1, 2, 3], [2, 4, 6]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "interpolate",
    "call": "interpolate(point, ...)",
    "topic": "Linear algebra",
    "about": "The polynomial of the lowest degree through all the points.",
    "example": "interpolate([1, 2], [2, 5], [3, 10])",
    "least": 1,
    "most": 11
  },
  {
    "name": "eigen",
    "call": "eigen(matrix)",
    "topic": "Linear algebra",
    "about": "The numbers by which a matrix only stretches, and the directions in which it does.",
    "example": "eigen([[2, 1], [1, 2]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "charpoly",
    "call": "charpoly(matrix)",
    "topic": "Linear algebra",
    "about": "The characteristic polynomial.",
    "example": "charpoly([[2, 1], [1, 2]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "diagonalize",
    "call": "diagonalize(matrix)",
    "topic": "Linear algebra",
    "about": "A matrix as P*D*P^-1, where D only stretches.",
    "example": "diagonalize([[4, 1], [2, 3]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "matpower",
    "call": "matpower(matrix, exponent)",
    "topic": "Linear algebra",
    "about": "A power of a matrix, also with a letter as the exponent.",
    "example": "matpower([[4, 1], [2, 3]], n)",
    "least": 2,
    "most": 2
  },
  {
    "name": "powermethod",
    "call": "powermethod(matrix, start, steps)",
    "topic": "Linear algebra",
    "about": "The largest eigenvalue by using the matrix again and again, with a table.",
    "example": "powermethod([[4, 1], [2, 3]], [1, 0], 10)",
    "least": 2,
    "most": 3
  },
  {
    "name": "steady",
    "call": "steady(matrix)",
    "topic": "Linear algebra",
    "about": "The shares that stay as they are, if each column says where things move.",
    "example": "steady([[0.9, 0.2], [0.1, 0.8]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "dsystem",
    "call": "dsystem(matrix, start)",
    "topic": "Linear algebra",
    "about": "The motion x' = M*x from a start, with t for the time.",
    "example": "dsystem([[1, 2], [2, 1]], [3, 1])",
    "least": 2,
    "most": 2
  },
  {
    "name": "spectral",
    "call": "spectral(matrix)",
    "topic": "Linear algebra",
    "about": "A symmetric matrix as Q*D*Q^T, with right angles in Q.",
    "example": "spectral([[2, 1], [1, 2]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "quadform",
    "call": "quadform(expression)",
    "topic": "Linear algebra",
    "about": "The matrix of squares and mixed terms, and whether they can be negative.",
    "example": "quadform(5x^2 + 4x*y + 2y^2)",
    "least": 1,
    "most": 1
  },
  {
    "name": "svd",
    "call": "svd(matrix)",
    "topic": "Linear algebra",
    "about": "Any matrix as a turn, a stretch and another turn: U*S*V^T.",
    "example": "svd([[3, 0], [4, 5]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "lowrank",
    "call": "lowrank(matrix, rank)",
    "topic": "Linear algebra",
    "about": "The matrix with this rank that comes closest.",
    "example": "lowrank([[3, 0], [4, 5]], 1)",
    "least": 2,
    "most": 2
  },
  {
    "name": "pca",
    "call": "pca(point, ...)",
    "topic": "Linear algebra",
    "about": "The directions in which a cloud of points is widest.",
    "example": "pca([1, 1], [2, 3], [3, 2], [4, 4])",
    "least": 1,
    "most": 200
  },
  {
    "name": "trace",
    "call": "trace(matrix)",
    "topic": "Linear algebra",
    "about": "The diagonal added up.",
    "example": "trace([[1, 2], [3, 4]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "identity",
    "call": "identity(size)",
    "topic": "Linear algebra",
    "about": "The identity matrix.",
    "example": "identity(3)",
    "least": 1,
    "most": 1
  },
  {
    "name": "combine",
    "call": "combine(numbers, vectors)",
    "topic": "Linear algebra",
    "about": "A mix of vectors: each one times its number, and then all added.",
    "example": "combine([2, -1], [[1, 2], [3, 0]])",
    "least": 2,
    "most": 2
  },
  {
    "name": "weights",
    "call": "weights(goal, vectors)",
    "topic": "Linear algebra",
    "about": "The numbers that mix the goal from the vectors, if there are any.",
    "example": "weights([7, 4], [[1, 2], [3, 0]])",
    "least": 2,
    "most": 2
  },
  {
    "name": "independent",
    "call": "independent(vector, ...)",
    "topic": "Linear algebra",
    "about": "Whether each vector brings in something new.",
    "example": "independent([1, 2, 3], [4, 5, 6], [7, 8, 9])",
    "least": 1,
    "most": 11
  },
  {
    "name": "relation",
    "call": "relation(vector, ...)",
    "topic": "Linear algebra",
    "about": "Numbers that mix the zero vector, if the vectors depend on each other.",
    "example": "relation([1, 2, 3], [4, 5, 6], [7, 8, 9])",
    "least": 1,
    "most": 11
  },
  {
    "name": "dot",
    "call": "dot(a, b)",
    "topic": "Linear algebra",
    "about": "The dot product.",
    "example": "dot([1, 2, 3], [4, 5, 6])",
    "least": 2,
    "most": 2
  },
  {
    "name": "cross",
    "call": "cross(a, b)",
    "topic": "Linear algebra",
    "about": "The cross product.",
    "example": "cross([1, 0, 0], [0, 1, 0])",
    "least": 2,
    "most": 2
  },
  {
    "name": "norm",
    "call": "norm(vector)",
    "topic": "Linear algebra",
    "about": "The length of a vector.",
    "example": "norm([3, 4])",
    "least": 1,
    "most": 1
  },
  {
    "name": "unit",
    "call": "unit(vector)",
    "topic": "Linear algebra",
    "about": "The same direction with length 1.",
    "example": "unit([3, 4])",
    "least": 1,
    "most": 1
  },
  {
    "name": "angle",
    "call": "angle(a, b)",
    "topic": "Linear algebra",
    "about": "The angle between two vectors, in radians.",
    "example": "angle([1, 0], [1, 1])",
    "least": 2,
    "most": 2
  },
  {
    "name": "cosine",
    "call": "cosine(a, b)",
    "topic": "Linear algebra",
    "about": "How alike two directions are, from -1 to 1, in any number of dimensions.",
    "example": "cosine([1, 2, 3, 4], [2, 4, 6, 9])",
    "least": 2,
    "most": 2
  },
  {
    "name": "proj",
    "call": "proj(a, b)",
    "topic": "Linear algebra",
    "about": "The part of a that points along b.",
    "example": "proj([3, 4], [1, 0])",
    "least": 2,
    "most": 2
  },
  {
    "name": "onto",
    "call": "onto(vector, vectors)",
    "topic": "Linear algebra",
    "about": "The nearest point to a vector in the span of others.",
    "example": "onto([1, 2, 6], [[1, 1, 0], [0, 1, 1]])",
    "least": 2,
    "most": 2
  },
  {
    "name": "perp",
    "call": "perp(vector, ...)",
    "topic": "Linear algebra",
    "about": "Everything that's perpendicular to all of them.",
    "example": "perp([1, 1, 0], [0, 1, 1])",
    "least": 1,
    "most": 11
  },
  {
    "name": "straighten",
    "call": "straighten(vector, ...)",
    "topic": "Linear algebra",
    "about": "A basis with right angles that spans the same, without roots.",
    "example": "straighten([1, 1, 0], [0, 1, 1])",
    "least": 1,
    "most": 11
  },
  {
    "name": "orthonormal",
    "call": "orthonormal(vector, ...)",
    "topic": "Linear algebra",
    "about": "Perpendicular unit vectors that span the same space.",
    "example": "orthonormal([1, 1], [1, 0])",
    "least": 1,
    "most": 11
  },
  {
    "name": "projector",
    "call": "projector(vector, ...)",
    "topic": "Linear algebra",
    "about": "The matrix that drops everything straight onto a span.",
    "example": "projector([1, 0, 1], [0, 1, 0])",
    "least": 1,
    "most": 11
  },
  {
    "name": "flip",
    "call": "flip(vector)",
    "topic": "Linear algebra",
    "about": "The matrix that mirrors in the plane perpendicular to a vector.",
    "example": "flip([1, 1, 1])",
    "least": 1,
    "most": 1
  },
  {
    "name": "qr",
    "call": "qr(matrix)",
    "topic": "Linear algebra",
    "about": "A matrix as perpendicular columns of length 1, times a triangle.",
    "example": "qr([[3, 1], [4, 3]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "leastsquares",
    "call": "leastsquares(matrix, vector)",
    "topic": "Linear algebra",
    "about": "The best answer to a system that may have no exact one.",
    "example": "leastsquares([[1, 0], [1, 1], [1, 2]], [1, 2, 4])",
    "least": 2,
    "most": 2
  },
  {
    "name": "shortest",
    "call": "shortest(matrix, vector)",
    "topic": "Linear algebra",
    "about": "The shortest of all the best answers.",
    "example": "shortest([[1, 2, 2]], [9])",
    "least": 2,
    "most": 2
  },
  {
    "name": "polyfit",
    "call": "polyfit(degree, point, ...)",
    "topic": "Linear algebra",
    "about": "The polynomial that comes closest to the points.",
    "example": "polyfit(1, [0, 1], [1, 2], [2, 4])",
    "least": 2,
    "most": 12
  },
  {
    "name": "summary",
    "call": "summary(values)",
    "topic": "Statistics and probability",
    "about": "Everything about a list on one page.",
    "example": "summary(4, 8, 15, 16, 23, 42)",
    "least": 1,
    "most": 200
  },
  {
    "name": "mean",
    "call": "mean(values)",
    "topic": "Statistics and probability",
    "about": "The average.",
    "example": "mean(4, 8, 15, 16, 23, 42)",
    "least": 1,
    "most": 200
  },
  {
    "name": "median",
    "call": "median(values)",
    "topic": "Statistics and probability",
    "about": "The middle value.",
    "example": "median(4, 8, 15, 16, 23, 42)",
    "least": 1,
    "most": 200
  },
  {
    "name": "mode",
    "call": "mode(values)",
    "topic": "Statistics and probability",
    "about": "The value that comes most often.",
    "example": "mode(1, 2, 2, 3)",
    "least": 1,
    "most": 200
  },
  {
    "name": "wmean",
    "call": "wmean(values, weights)",
    "topic": "Statistics and probability",
    "about": "An average where some values count more than others.",
    "example": "wmean([90, 80, 70], [3, 2, 1])",
    "least": 2,
    "most": 2
  },
  {
    "name": "geomean",
    "call": "geomean(values)",
    "topic": "Statistics and probability",
    "about": "The average factor, for things that multiply.",
    "example": "geomean(1.5, 0.96)",
    "least": 1,
    "most": 200
  },
  {
    "name": "harmean",
    "call": "harmean(values)",
    "topic": "Statistics and probability",
    "about": "The average speed over stretches of the same length.",
    "example": "harmean(60, 40)",
    "least": 1,
    "most": 200
  },
  {
    "name": "freq",
    "call": "freq(values)",
    "topic": "Statistics and probability",
    "about": "How often each value comes, as a table.",
    "example": "freq(3, 5, 3, 4, 5, 3)",
    "least": 1,
    "most": 200
  },
  {
    "name": "bins",
    "call": "bins(values, width)",
    "topic": "Statistics and probability",
    "about": "How many values fall into each group of this width.",
    "example": "bins([3, 8, 12, 17, 4], 5)",
    "least": 2,
    "most": 2
  },
  {
    "name": "range",
    "call": "range(values)",
    "topic": "Statistics and probability",
    "about": "Highest minus lowest.",
    "example": "range(4, 8, 15)",
    "least": 1,
    "most": 200
  },
  {
    "name": "quartiles",
    "call": "quartiles(values)",
    "topic": "Statistics and probability",
    "about": "The five-number summary.",
    "example": "quartiles(1, 3, 5, 7, 9, 11)",
    "least": 1,
    "most": 200
  },
  {
    "name": "iqr",
    "call": "iqr(values)",
    "topic": "Statistics and probability",
    "about": "The third quartile minus the first.",
    "example": "iqr(1, 3, 5, 7, 9, 11)",
    "least": 1,
    "most": 200
  },
  {
    "name": "outliers",
    "call": "outliers(values)",
    "topic": "Statistics and probability",
    "about": "Values that stand far apart from the rest.",
    "example": "outliers(12, 14, 15, 15, 17, 40)",
    "least": 1,
    "most": 200
  },
  {
    "name": "percentile",
    "call": "percentile(values, percent)",
    "topic": "Statistics and probability",
    "about": "The value with at least this share of the list at or below it.",
    "example": "percentile([12, 15, 19, 30, 41], 80)",
    "least": 2,
    "most": 2
  },
  {
    "name": "var",
    "call": "var(values)",
    "topic": "Statistics and probability",
    "about": "The variance of a sample (divided by n - 1).",
    "example": "var(2, 4, 4, 4, 5, 5, 7, 9)",
    "least": 1,
    "most": 200
  },
  {
    "name": "stdev",
    "call": "stdev(values)",
    "topic": "Statistics and probability",
    "about": "The standard deviation of a sample.",
    "example": "stdev(2, 4, 4, 4, 5, 5, 7, 9)",
    "least": 1,
    "most": 200
  },
  {
    "name": "pvar",
    "call": "pvar(values)",
    "topic": "Statistics and probability",
    "about": "The variance of everyone (divided by n).",
    "example": "pvar(2, 4, 4, 4, 5, 5, 7, 9)",
    "least": 1,
    "most": 200
  },
  {
    "name": "pstdev",
    "call": "pstdev(values)",
    "topic": "Statistics and probability",
    "about": "The standard deviation of everyone.",
    "example": "pstdev(2, 4, 4, 4, 5, 5, 7, 9)",
    "least": 1,
    "most": 200
  },
  {
    "name": "zscore",
    "call": "zscore(value, mean, sd)",
    "topic": "Statistics and probability",
    "about": "How many standard deviations a value is from the mean.",
    "example": "zscore(82, 70, 8)",
    "least": 3,
    "most": 3
  },
  {
    "name": "linreg",
    "call": "linreg(xs, ys)",
    "topic": "Statistics and probability",
    "about": "The line that fits best: the one with the smallest squares of the gaps.",
    "example": "linreg([1, 2, 3], [2, 4, 5])",
    "least": 2,
    "most": 2
  },
  {
    "name": "corr",
    "call": "corr(xs, ys)",
    "topic": "Statistics and probability",
    "about": "How closely two lists follow a line, from -1 to 1.",
    "example": "corr([1, 2, 3], [2, 4, 5])",
    "least": 2,
    "most": 2
  },
  {
    "name": "cov",
    "call": "cov(xs, ys)",
    "topic": "Statistics and probability",
    "about": "The covariance: do two lists grow together?",
    "example": "cov([1, 2, 3], [2, 4, 5])",
    "least": 2,
    "most": 2
  },
  {
    "name": "rsquared",
    "call": "rsquared(xs, ys)",
    "topic": "Statistics and probability",
    "about": "The share of the spread in y that the best line explains.",
    "example": "rsquared([1, 2, 3], [2, 4, 5])",
    "least": 2,
    "most": 2
  },
  {
    "name": "residuals",
    "call": "residuals(xs, ys)",
    "topic": "Statistics and probability",
    "about": "The gaps between each y and the best line.",
    "example": "residuals([1, 2, 3], [2, 4, 6.5])",
    "least": 2,
    "most": 2
  },
  {
    "name": "predict",
    "call": "predict(xs, ys, x)",
    "topic": "Statistics and probability",
    "about": "The height of the best line at x.",
    "example": "predict([1, 2, 3, 4, 5], [2, 4, 5, 4, 6], 6)",
    "least": 3,
    "most": 3
  },
  {
    "name": "spearman",
    "call": "spearman(xs, ys)",
    "topic": "Statistics and probability",
    "about": "The correlation of the places. It only asks if y goes up when x does.",
    "example": "spearman([1, 2, 3, 4], [1, 10, 100, 1000])",
    "least": 2,
    "most": 2
  },
  {
    "name": "slopetest",
    "call": "slopetest(xs, ys)",
    "topic": "Statistics and probability",
    "about": "Could this slope be just luck?",
    "example": "slopetest([1, 2, 3, 4, 5], [2, 4, 5, 4, 6])",
    "least": 2,
    "most": 2
  },
  {
    "name": "slopeinterval",
    "call": "slopeinterval(xs, ys, level)",
    "topic": "Statistics and probability",
    "about": "Where the true slope is, with 95% or another level.",
    "example": "slopeinterval([1, 2, 3, 4, 5], [2, 4, 5, 4, 6])",
    "least": 2,
    "most": 3
  },
  {
    "name": "forecast",
    "call": "forecast(xs, ys, x, level)",
    "topic": "Statistics and probability",
    "about": "Where the next y will be at this x, with 95% or another level.",
    "example": "forecast([1, 2, 3, 4, 5], [2, 4, 5, 4, 6], 6)",
    "least": 3,
    "most": 4
  },
  {
    "name": "expreg",
    "call": "expreg(xs, ys)",
    "topic": "Statistics and probability",
    "about": "The curve y = a*b^x that fits, for things that grow by a percentage.",
    "example": "expreg([0, 1, 2, 3], [5, 8, 11, 17])",
    "least": 2,
    "most": 2
  },
  {
    "name": "powreg",
    "call": "powreg(xs, ys)",
    "topic": "Statistics and probability",
    "about": "The curve y = a*x^b that fits.",
    "example": "powreg([1, 2, 4, 8], [3, 8, 25, 70])",
    "least": 2,
    "most": 2
  },
  {
    "name": "either",
    "call": "either(a, b, both)",
    "topic": "Statistics and probability",
    "about": "The chance of one thing or another, if you know the chance of both.",
    "example": "either(1/2, 1/3, 1/6)",
    "least": 3,
    "most": 3
  },
  {
    "name": "given",
    "call": "given(both, known)",
    "topic": "Statistics and probability",
    "about": "The chance of something, once you know that something else happened.",
    "example": "given(1/6, 1/2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "bayes",
    "call": "bayes(before, sign if true, sign if not)",
    "topic": "Statistics and probability",
    "about": "How likely something is after you've seen a sign for it.",
    "example": "bayes(0.01, 0.9, 0.05)",
    "least": 3,
    "most": 3
  },
  {
    "name": "atleastone",
    "call": "atleastone(p, n)",
    "topic": "Statistics and probability",
    "about": "The chance that something happens at least once in n tries.",
    "example": "atleastone(1/6, 4)",
    "least": 2,
    "most": 2
  },
  {
    "name": "comb",
    "call": "comb(n, k)",
    "topic": "Statistics and probability",
    "about": "Ways to choose k of n when order doesn't matter.",
    "example": "comb(52, 5)",
    "least": 2,
    "most": 2
  },
  {
    "name": "perm",
    "call": "perm(n, k)",
    "topic": "Statistics and probability",
    "about": "Ways to arrange k of n.",
    "example": "perm(10, 3)",
    "least": 2,
    "most": 2
  },
  {
    "name": "rearrange",
    "call": "rearrange(sizes)",
    "topic": "Statistics and probability",
    "about": "Orders of a row in which some things look the same.",
    "example": "rearrange(4, 4, 2, 1)",
    "least": 1,
    "most": 99
  },
  {
    "name": "draws",
    "call": "draws(good, all, draws, hits)",
    "topic": "Statistics and probability",
    "about": "The chance of so many good ones, drawn without putting back.",
    "example": "draws(4, 52, 5, 2)",
    "least": 4,
    "most": 4
  },
  {
    "name": "expected",
    "call": "expected(values, chances)",
    "topic": "Statistics and probability",
    "about": "What you get on average over many tries.",
    "example": "expected([0, 1, 5], [1/2, 1/3, 1/6])",
    "least": 2,
    "most": 2
  },
  {
    "name": "expvar",
    "call": "expvar(values, chances)",
    "topic": "Statistics and probability",
    "about": "The variance of something random.",
    "example": "expvar([0, 1, 5], [1/2, 1/3, 1/6])",
    "least": 2,
    "most": 2
  },
  {
    "name": "expsd",
    "call": "expsd(values, chances)",
    "topic": "Statistics and probability",
    "about": "How far you usually are from what you expect.",
    "example": "expsd([0, 10], [1/2, 1/2])",
    "least": 2,
    "most": 2
  },
  {
    "name": "dice",
    "call": "dice(number, sides)",
    "topic": "Statistics and probability",
    "about": "Every sum of some dice, and how likely it is.",
    "example": "dice(2)",
    "least": 1,
    "most": 2
  },
  {
    "name": "birthday",
    "call": "birthday(people, days)",
    "topic": "Statistics and probability",
    "about": "The chance that two people share a birthday.",
    "example": "birthday(23)",
    "least": 1,
    "most": 2
  },
  {
    "name": "tries",
    "call": "tries(p, n, luck)",
    "topic": "Statistics and probability",
    "about": "Try something n times, and see how often it happens.",
    "example": "tries(1/6, 1000)",
    "least": 2,
    "most": 3
  },
  {
    "name": "binomial",
    "call": "binomial(n, p)",
    "topic": "Statistics and probability",
    "about": "Every number of hits in n tries, and how likely it is.",
    "example": "binomial(10, 1/2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "binompdf",
    "call": "binompdf(n, p, k)",
    "topic": "Statistics and probability",
    "about": "The chance of exactly k hits in n tries.",
    "example": "binompdf(10, 1/2, 3)",
    "least": 3,
    "most": 3
  },
  {
    "name": "binomcdf",
    "call": "binomcdf(n, p, k)",
    "topic": "Statistics and probability",
    "about": "The chance of at most k hits in n tries.",
    "example": "binomcdf(10, 1/2, 3)",
    "least": 3,
    "most": 3
  },
  {
    "name": "binombetween",
    "call": "binombetween(n, p, low, high)",
    "topic": "Statistics and probability",
    "about": "The chance of a number of hits from low to high.",
    "example": "binombetween(10, 1/2, 4, 6)",
    "least": 4,
    "most": 4
  },
  {
    "name": "geompdf",
    "call": "geompdf(p, k)",
    "topic": "Statistics and probability",
    "about": "The chance that the first hit comes exactly on try k.",
    "example": "geompdf(1/6, 3)",
    "least": 2,
    "most": 2
  },
  {
    "name": "geomcdf",
    "call": "geomcdf(p, k)",
    "topic": "Statistics and probability",
    "about": "The chance that the first hit comes on try k or earlier.",
    "example": "geomcdf(1/6, 4)",
    "least": 2,
    "most": 2
  },
  {
    "name": "poissonpdf",
    "call": "poissonpdf(mean, k)",
    "topic": "Statistics and probability",
    "about": "The chance of exactly k events.",
    "example": "poissonpdf(3, 2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "poissoncdf",
    "call": "poissoncdf(mean, k)",
    "topic": "Statistics and probability",
    "about": "The chance of at most k events.",
    "example": "poissoncdf(3, 2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "expcdf",
    "call": "expcdf(mean, x)",
    "topic": "Statistics and probability",
    "about": "The chance that the next event comes within x.",
    "example": "expcdf(10, 5)",
    "least": 2,
    "most": 2
  },
  {
    "name": "normcdf",
    "call": "normcdf(x, mean, sd)",
    "topic": "Statistics and probability",
    "about": "The chance of at most x in a normal distribution.",
    "example": "normcdf(1.96)",
    "least": 1,
    "most": 3
  },
  {
    "name": "normbetween",
    "call": "normbetween(low, high, mean, sd)",
    "topic": "Statistics and probability",
    "about": "The chance of a value from low to high in a normal distribution.",
    "example": "normbetween(85, 115, 100, 15)",
    "least": 2,
    "most": 4
  },
  {
    "name": "norminv",
    "call": "norminv(p, mean, sd)",
    "topic": "Statistics and probability",
    "about": "The value with chance p below it.",
    "example": "norminv(0.975)",
    "least": 1,
    "most": 3
  },
  {
    "name": "tcdf",
    "call": "tcdf(t, df)",
    "topic": "Statistics and probability",
    "about": "The chance of at most t in Student's t distribution.",
    "example": "tcdf(2, 10)",
    "least": 2,
    "most": 2
  },
  {
    "name": "tinv",
    "call": "tinv(p, df)",
    "topic": "Statistics and probability",
    "about": "The value with chance p below it in Student's t distribution.",
    "example": "tinv(0.975, 10)",
    "least": 2,
    "most": 2
  },
  {
    "name": "meanerror",
    "call": "meanerror(sd, n)",
    "topic": "Statistics and probability",
    "about": "The standard error: how far the mean of n values usually is from the true mean.",
    "example": "meanerror(12, 36)",
    "least": 2,
    "most": 2
  },
  {
    "name": "properror",
    "call": "properror(p, n)",
    "topic": "Statistics and probability",
    "about": "The standard error of a share in a sample of n.",
    "example": "properror(0.5, 400)",
    "least": 2,
    "most": 2
  },
  {
    "name": "zinterval",
    "call": "zinterval(mean, sd, n, level)",
    "topic": "Statistics and probability",
    "about": "An interval for the true mean, if you know the standard deviation of everybody.",
    "example": "zinterval(52, 6, 36, 0.95)",
    "least": 3,
    "most": 4
  },
  {
    "name": "tinterval",
    "call": "tinterval(mean, sd, n, level)",
    "topic": "Statistics and probability",
    "about": "An interval for the true mean from a sample, or from a list.",
    "example": "tinterval(52, 6, 9, 0.95)",
    "least": 1,
    "most": 4
  },
  {
    "name": "propinterval",
    "call": "propinterval(hits, n, level)",
    "topic": "Statistics and probability",
    "about": "An interval for the true share, from the hits in a sample.",
    "example": "propinterval(540, 1000)",
    "least": 2,
    "most": 3
  },
  {
    "name": "wilson",
    "call": "wilson(hits, n, level)",
    "topic": "Statistics and probability",
    "about": "An interval for a share that also works for few hits, or none.",
    "example": "wilson(0, 20)",
    "least": 2,
    "most": 3
  },
  {
    "name": "meandiff",
    "call": "meandiff(mean, sd, n, mean, sd, n, level)",
    "topic": "Statistics and probability",
    "about": "An interval for the difference of two true means.",
    "example": "meandiff(83, 12, 40, 78, 10, 50)",
    "least": 6,
    "most": 7
  },
  {
    "name": "propdiff",
    "call": "propdiff(hits, n, hits, n, level)",
    "topic": "Statistics and probability",
    "about": "An interval for the difference of two true shares.",
    "example": "propdiff(120, 200, 90, 180)",
    "least": 4,
    "most": 5
  },
  {
    "name": "meansize",
    "call": "meansize(margin, sd, level)",
    "topic": "Statistics and probability",
    "about": "How many values you need for a mean with this margin of error.",
    "example": "meansize(2, 15)",
    "least": 2,
    "most": 3
  },
  {
    "name": "propsize",
    "call": "propsize(margin, level, p)",
    "topic": "Statistics and probability",
    "about": "How many people to ask for a share with this margin of error.",
    "example": "propsize(0.03)",
    "least": 1,
    "most": 3
  },
  {
    "name": "recapture",
    "call": "recapture(marked, caught, again)",
    "topic": "Statistics and probability",
    "about": "How many animals there are, from marking some and catching some again.",
    "example": "recapture(50, 40, 8)",
    "least": 3,
    "most": 3
  },
  {
    "name": "tanks",
    "call": "tanks(largest, count)",
    "topic": "Statistics and probability",
    "about": "How many numbered things there are, from the largest number you've seen.",
    "example": "tanks(60, 4)",
    "least": 2,
    "most": 2
  },
  {
    "name": "bootstrap",
    "call": "bootstrap([a, b, ...], runs, luck)",
    "topic": "Statistics and probability",
    "about": "Draw new samples from your sample, and see how much their means jump.",
    "example": "bootstrap([3, 5, 8, 12, 14], 1000)",
    "least": 1,
    "most": 3
  },
  {
    "name": "chisqcdf",
    "call": "chisqcdf(x, df)",
    "topic": "Statistics and probability",
    "about": "The chance of at most x in a chi-squared distribution.",
    "example": "chisqcdf(3.84, 1)",
    "least": 2,
    "most": 2
  },
  {
    "name": "chisqinv",
    "call": "chisqinv(p, df)",
    "topic": "Statistics and probability",
    "about": "The value with chance p below it in a chi-squared distribution.",
    "example": "chisqinv(0.95, 3)",
    "least": 2,
    "most": 2
  },
  {
    "name": "binomtest",
    "call": "binomtest(hits, n, p)",
    "topic": "Statistics and probability",
    "about": "Could this many hits be just luck, if each try has the chance p? All chances are added up.",
    "example": "binomtest(16, 20, 1/2)",
    "least": 3,
    "most": 3
  },
  {
    "name": "proptest",
    "call": "proptest(hits, n, p)",
    "topic": "Statistics and probability",
    "about": "The same for many tries, or for two groups: proptest(120, 200, 90, 180).",
    "example": "proptest(560, 1000, 1/2)",
    "least": 3,
    "most": 4
  },
  {
    "name": "ztest",
    "call": "ztest(mean, claim, sd, n)",
    "topic": "Statistics and probability",
    "about": "Could this mean be luck, if the true one is the claim? Or two groups: ztest(83, 12, 40, 78, 10, 50).",
    "example": "ztest(52, 50, 6, 36)",
    "least": 4,
    "most": 6
  },
  {
    "name": "ttest",
    "call": "ttest([a, b, ...], claim)",
    "topic": "Statistics and probability",
    "about": "The same with the spread of the sample. It also takes two lists, or ttest(mean, claim, sd, n).",
    "example": "ttest([12, 15, 11, 14, 13], 11)",
    "least": 1,
    "most": 4
  },
  {
    "name": "fisher",
    "call": "fisher(a, b, c, d)",
    "topic": "Statistics and probability",
    "about": "Hits and misses in two small groups: every way to deal out the hits is counted.",
    "example": "fisher(7, 3, 2, 8)",
    "least": 4,
    "most": 4
  },
  {
    "name": "shuffle",
    "call": "shuffle([a, b, ...], [c, d, ...], runs, luck)",
    "topic": "Statistics and probability",
    "about": "Shuffle the values of two groups, and see how often their means are as far apart as in real life.",
    "example": "shuffle([12, 15, 14, 17], [9, 11, 12, 10])",
    "least": 2,
    "most": 4
  },
  {
    "name": "chisqfit",
    "call": "chisqfit([a, b, ...], [shares])",
    "topic": "Statistics and probability",
    "about": "Do these counts fit to the shares that somebody claims? Without shares, all should be alike.",
    "example": "chisqfit([8, 12, 9, 11, 6, 14])",
    "least": 1,
    "most": 2
  },
  {
    "name": "chisqtable",
    "call": "chisqtable([[a, b], [c, d]])",
    "topic": "Statistics and probability",
    "about": "Do the rows of a table of counts have anything to do with its columns?",
    "example": "chisqtable([[30, 20], [15, 35]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "testpower",
    "call": "testpower(gap, sd, n, line)",
    "topic": "Statistics and probability",
    "about": "How likely a test finds a real difference of this size.",
    "example": "testpower(2, 6, 36)",
    "least": 3,
    "most": 4
  },
  {
    "name": "testsize",
    "call": "testsize(gap, sd, power, line)",
    "topic": "Statistics and probability",
    "about": "How many values a test needs to find a real difference of this size.",
    "example": "testsize(2, 6, 0.8)",
    "least": 2,
    "most": 4
  },
  {
    "name": "isprime",
    "call": "isprime(n)",
    "topic": "Number theory",
    "about": "Whether n is prime.",
    "example": "isprime(2^31 - 1)",
    "least": 1,
    "most": 1
  },
  {
    "name": "primefactors",
    "call": "primefactors(n)",
    "topic": "Number theory",
    "about": "The primes a number is made of.",
    "example": "primefactors(5040)",
    "least": 1,
    "most": 1
  },
  {
    "name": "primes",
    "call": "primes(from, to)",
    "topic": "Number theory",
    "about": "The primes in a range.",
    "example": "primes(10, 50)",
    "least": 1,
    "most": 2
  },
  {
    "name": "nextprime",
    "call": "nextprime(n)",
    "topic": "Number theory",
    "about": "The first prime above n.",
    "example": "nextprime(100)",
    "least": 1,
    "most": 1
  },
  {
    "name": "divisors",
    "call": "divisors(n)",
    "topic": "Number theory",
    "about": "Everything that divides n.",
    "example": "divisors(60)",
    "least": 1,
    "most": 1
  },
  {
    "name": "mod",
    "call": "mod(a, n)",
    "topic": "Number theory",
    "about": "The remainder.",
    "example": "mod(-7, 5)",
    "least": 2,
    "most": 2
  },
  {
    "name": "powmod",
    "call": "powmod(a, b, n)",
    "topic": "Number theory",
    "about": "The remainder of a^b, quickly.",
    "example": "powmod(7, 128, 13)",
    "least": 3,
    "most": 3
  },
  {
    "name": "modinv",
    "call": "modinv(a, n)",
    "topic": "Number theory",
    "about": "The number that undoes multiplying by a, modulo n.",
    "example": "modinv(3, 26)",
    "least": 2,
    "most": 2
  },
  {
    "name": "bezout",
    "call": "bezout(a, b)",
    "topic": "Number theory",
    "about": "The gcd as a sum of multiples of a and b.",
    "example": "bezout(240, 46)",
    "least": 2,
    "most": 2
  },
  {
    "name": "crt",
    "call": "crt(remainders, moduli)",
    "topic": "Number theory",
    "about": "The number with these remainders (Chinese remainder theorem).",
    "example": "crt([2, 3, 2], [3, 5, 7])",
    "least": 2,
    "most": 2
  },
  {
    "name": "totient",
    "call": "totient(n)",
    "topic": "Number theory",
    "about": "How many numbers below n share no factor with it.",
    "example": "totient(36)",
    "least": 1,
    "most": 1
  },
  {
    "name": "divisorcount",
    "call": "divisorcount(n)",
    "topic": "Number theory",
    "about": "How many divisors a number has.",
    "example": "divisorcount(360)",
    "least": 1,
    "most": 1
  },
  {
    "name": "divisorsum",
    "call": "divisorsum(n)",
    "topic": "Number theory",
    "about": "All the divisors of a number, added up.",
    "example": "divisorsum(28)",
    "least": 1,
    "most": 1
  },
  {
    "name": "primecount",
    "call": "primecount(n)",
    "topic": "Number theory",
    "about": "How many primes there are up to n.",
    "example": "primecount(1000)",
    "least": 1,
    "most": 1
  },
  {
    "name": "factpower",
    "call": "factpower(n, p)",
    "topic": "Number theory",
    "about": "How often a prime goes into n!.",
    "example": "factpower(100, 5)",
    "least": 2,
    "most": 2
  },
  {
    "name": "goldbach",
    "call": "goldbach(n)",
    "topic": "Number theory",
    "about": "An even number as a sum of two primes, in every way.",
    "example": "goldbach(48)",
    "least": 1,
    "most": 1
  },
  {
    "name": "congruence",
    "call": "congruence(a, b, n)",
    "topic": "Number theory",
    "about": "Every x for which a x and b leave the same rest, divided by n.",
    "example": "congruence(6, 4, 10)",
    "least": 3,
    "most": 3
  },
  {
    "name": "dioph",
    "call": "dioph(a, b, c)",
    "topic": "Number theory",
    "about": "All the whole numbers x and y with a x + b y = c. Every whole number k gives one pair.",
    "example": "dioph(5, 8, 71)",
    "least": 3,
    "most": 3
  },
  {
    "name": "timestable",
    "call": "timestable(n)",
    "topic": "Number theory",
    "about": "The multiplication table of the rests modulo n.",
    "example": "timestable(7)",
    "least": 1,
    "most": 1
  },
  {
    "name": "luhn",
    "call": "luhn(digits)",
    "topic": "Number theory",
    "about": "The check digit of a credit card.",
    "example": "luhn(7992739871)",
    "least": 1,
    "most": 1
  },
  {
    "name": "ean",
    "call": "ean(digits)",
    "topic": "Number theory",
    "about": "The check digit of a barcode, or of an ISBN with 13 digits.",
    "example": "ean(978030640615)",
    "least": 1,
    "most": 1
  },
  {
    "name": "fibonacci",
    "call": "fibonacci(n)",
    "topic": "Number theory",
    "about": "The nth Fibonacci number.",
    "example": "fibonacci(50)",
    "least": 1,
    "most": 1
  },
  {
    "name": "truth",
    "call": "truth(statement)",
    "topic": "Logic and sets",
    "about": "A truth table.",
    "example": "truth(p and q -> p)",
    "least": 1,
    "most": 1
  },
  {
    "name": "equiv",
    "call": "equiv(statement, statement)",
    "topic": "Logic and sets",
    "about": "Whether two statements always agree.",
    "example": "equiv(not (p and q), not p or not q)",
    "least": 2,
    "most": 2
  },
  {
    "name": "negate",
    "call": "negate(statement)",
    "topic": "Logic and sets",
    "about": "The opposite, with every not as far inside as it goes.",
    "example": "negate(p and q -> r)",
    "least": 1,
    "most": 1
  },
  {
    "name": "follows",
    "call": "follows(premises, conclusion)",
    "topic": "Logic and sets",
    "about": "Whether something has to be true if the premises are.",
    "example": "follows([p -> q, not q], not p)",
    "least": 2,
    "most": 2
  },
  {
    "name": "satisfy",
    "call": "satisfy(statement, statement, ...)",
    "topic": "Logic and sets",
    "about": "Every way to make the statements true together.",
    "example": "satisfy(a <-> not b, b <-> a and b)",
    "least": 1,
    "most": 20
  },
  {
    "name": "minimize",
    "call": "minimize(statement)",
    "topic": "Logic and sets",
    "about": "The shortest way to write it with and, or and not.",
    "example": "minimize(p and q or p and not q or not p and q)",
    "least": 1,
    "most": 1
  },
  {
    "name": "dnf",
    "call": "dnf(statement)",
    "topic": "Logic and sets",
    "about": "One part for each row where it's true, joined with or.",
    "example": "dnf(p <-> q)",
    "least": 1,
    "most": 1
  },
  {
    "name": "cnf",
    "call": "cnf(statement)",
    "topic": "Logic and sets",
    "about": "One part for each row where it's false, joined with and.",
    "example": "cnf(p <-> q)",
    "least": 1,
    "most": 1
  },
  {
    "name": "forall",
    "call": "forall(statement, n, from, to)",
    "topic": "Logic and sets",
    "about": "Whether it's true for every number in a range or a set, or a counterexample.",
    "example": "forall(isprime(n^2 + n + 41), n, 0, 50)",
    "least": 3,
    "most": 4
  },
  {
    "name": "exists",
    "call": "exists(statement, n, from, to)",
    "topic": "Logic and sets",
    "about": "Whether it's true for some number in a range or a set, and for which.",
    "example": "exists(n^2 = 2n + 15, n, 0, 10)",
    "least": 3,
    "most": 4
  },
  {
    "name": "induction",
    "call": "induction(term, k, from, formula)",
    "topic": "Logic and sets",
    "about": "Both steps of a proof by induction, for a formula of a sum.",
    "example": "induction(2k - 1, k, 1, n^2)",
    "least": 4,
    "most": 4
  },
  {
    "name": "union",
    "call": "union(set, set)",
    "topic": "Logic and sets",
    "about": "Everything in any of them.",
    "example": "union({1, 2}, {2, 3})",
    "least": 1,
    "most": 20
  },
  {
    "name": "intersect",
    "call": "intersect(set, set)",
    "topic": "Logic and sets",
    "about": "Only what is in all of them.",
    "example": "intersect({1, 2}, {2, 3})",
    "least": 1,
    "most": 20
  },
  {
    "name": "difference",
    "call": "difference(set, set)",
    "topic": "Logic and sets",
    "about": "What is in the first and not in the second.",
    "example": "difference({1, 2}, {2, 3})",
    "least": 2,
    "most": 2
  },
  {
    "name": "symdiff",
    "call": "symdiff(set, set)",
    "topic": "Logic and sets",
    "about": "What is in exactly one of them.",
    "example": "symdiff({1, 2}, {2, 3})",
    "least": 2,
    "most": 2
  },
  {
    "name": "complement",
    "call": "complement(set, everything)",
    "topic": "Logic and sets",
    "about": "Everything that is not in the set.",
    "example": "complement({1, 2}, {1, 2, 3, 4})",
    "least": 2,
    "most": 2
  },
  {
    "name": "regions",
    "call": "regions(set, set, set)",
    "topic": "Logic and sets",
    "about": "Which members are in which sets, and the sum that counts each one once.",
    "example": "regions({1, 2, 3, 4}, {3, 4, 5})",
    "least": 2,
    "most": 3
  },
  {
    "name": "size",
    "call": "size(set)",
    "topic": "Logic and sets",
    "about": "How many members a set has.",
    "example": "size({2, 3, 5, 7})",
    "least": 1,
    "most": 1
  },
  {
    "name": "subset",
    "call": "subset(set, set)",
    "topic": "Logic and sets",
    "about": "Whether all of the first is in the second.",
    "example": "subset({1}, {1, 2})",
    "least": 2,
    "most": 2
  },
  {
    "name": "sameset",
    "call": "sameset(set, set)",
    "topic": "Logic and sets",
    "about": "Whether two sets have the same members.",
    "example": "sameset({1, 2}, {2, 1, 1})",
    "least": 2,
    "most": 2
  },
  {
    "name": "powerset",
    "call": "powerset(set)",
    "topic": "Logic and sets",
    "about": "Every set you can make from its members.",
    "example": "powerset({1, 2, 3})",
    "least": 1,
    "most": 1
  },
  {
    "name": "pairs",
    "call": "pairs(set, set)",
    "topic": "Logic and sets",
    "about": "Every pair with one from each.",
    "example": "pairs({1, 2}, {a, b})",
    "least": 2,
    "most": 2
  },
  {
    "name": "relate",
    "call": "relate(statement, x, y, set)",
    "topic": "Logic and sets",
    "about": "Every pair that makes a statement true.",
    "example": "relate(mod(x - y, 3) = 0, x, y, {1, 2, 3, 4, 5})",
    "least": 4,
    "most": 5
  },
  {
    "name": "properties",
    "call": "properties(pairs, set)",
    "topic": "Logic and sets",
    "about": "Whether a relation is reflexive, symmetric, antisymmetric and transitive.",
    "example": "properties({(1, 1), (2, 2), (1, 2)}, {1, 2})",
    "least": 1,
    "most": 2
  },
  {
    "name": "classes",
    "call": "classes(pairs, set)",
    "topic": "Logic and sets",
    "about": "The classes of an equivalence relation.",
    "example": "classes({(1, 1), (2, 2), (3, 3), (1, 3), (3, 1)}, {1, 2, 3})",
    "least": 1,
    "most": 2
  },
  {
    "name": "closure",
    "call": "closure(pairs)",
    "topic": "Logic and sets",
    "about": "All links that you get by following several of them.",
    "example": "closure({(1, 2), (2, 3), (3, 4)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "hasse",
    "call": "hasse(pairs)",
    "topic": "Logic and sets",
    "about": "An order without the links that follow from others.",
    "example": "hasse({(1, 2), (2, 4), (1, 4)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "toposort",
    "call": "toposort(pairs, set)",
    "topic": "Logic and sets",
    "about": "An order in which nothing comes before what it needs.",
    "example": "toposort({(1, 3), (2, 3), (3, 4)})",
    "least": 1,
    "most": 2
  },
  {
    "name": "mapping",
    "call": "mapping(pairs, from, to)",
    "topic": "Logic and sets",
    "about": "Whether pairs are a function, and if it is injective or surjective.",
    "example": "mapping({(1, a), (2, b), (3, b)}, {1, 2, 3}, {a, b})",
    "least": 3,
    "most": 3
  },
  {
    "name": "order",
    "call": "order(a, n)",
    "topic": "Abstract algebra",
    "about": "How often a is multiplied by itself until it is 1 modulo n.",
    "example": "order(2, 7)",
    "least": 2,
    "most": 2
  },
  {
    "name": "primroot",
    "call": "primroot(n)",
    "topic": "Abstract algebra",
    "about": "The smallest number whose powers give every unit modulo n.",
    "example": "primroot(23)",
    "least": 1,
    "most": 1
  },
  {
    "name": "units",
    "call": "units(n)",
    "topic": "Abstract algebra",
    "about": "The multiplication group modulo n, with its table.",
    "example": "units(8)",
    "least": 1,
    "most": 1
  },
  {
    "name": "cycles",
    "call": "cycles(permutation)",
    "topic": "Abstract algebra",
    "about": "A permutation as cycles, with its order.",
    "example": "cycles([2, 3, 1, 5, 4])",
    "least": 1,
    "most": 1
  },
  {
    "name": "compose",
    "call": "compose(p, q)",
    "topic": "Abstract algebra",
    "about": "Two permutations or sets of pairs after each other.",
    "example": "compose([2, 1, 3], [1, 3, 2])",
    "least": 2,
    "most": 2
  },
  {
    "name": "symmetries",
    "call": "symmetries(n)",
    "topic": "Abstract algebra",
    "about": "Every way to put a polygon with equal sides back into its place.",
    "example": "symmetries(4)",
    "least": 1,
    "most": 1
  },
  {
    "name": "mixup",
    "call": "mixup([loop], [loop], ...)",
    "topic": "Abstract algebra",
    "about": "The permutation that some loops describe.",
    "example": "mixup([1, 3, 2], [4, 5])",
    "least": 1,
    "most": 20
  },
  {
    "name": "undo",
    "call": "undo(permutation)",
    "topic": "Abstract algebra",
    "about": "The way back from a permutation.",
    "example": "undo([2, 3, 1, 5, 4])",
    "least": 1,
    "most": 1
  },
  {
    "name": "home",
    "call": "home(permutation)",
    "topic": "Abstract algebra",
    "about": "How often a permutation is repeated until everything is back.",
    "example": "home([2, 3, 1, 5, 4])",
    "least": 1,
    "most": 1
  },
  {
    "name": "repeat",
    "call": "repeat(permutation, n)",
    "topic": "Abstract algebra",
    "about": "A permutation done n times.",
    "example": "repeat([2, 3, 1, 5, 4], 100)",
    "least": 2,
    "most": 2
  },
  {
    "name": "swaps",
    "call": "swaps(permutation)",
    "topic": "Abstract algebra",
    "about": "A permutation as swaps of two, and whether it's even or odd.",
    "example": "swaps([2, 3, 4, 1])",
    "least": 1,
    "most": 1
  },
  {
    "name": "riffle",
    "call": "riffle(cards)",
    "topic": "Abstract algebra",
    "about": "How many perfect shuffles bring a deck back into order.",
    "example": "riffle(52)",
    "least": 1,
    "most": 1
  },
  {
    "name": "fifteen",
    "call": "fifteen([tiles])",
    "topic": "Abstract algebra",
    "about": "Whether a sliding puzzle can be solved. 0 is the gap.",
    "example": "fifteen([1, 2, 3, 4, 5, 6, 8, 7, 0])",
    "least": 1,
    "most": 1
  },
  {
    "name": "optable",
    "call": "optable(rule, a, b, set)",
    "topic": "Abstract algebra",
    "about": "The table of a rule for two members of a set.",
    "example": "optable(mod(a + b, 4), a, b, {0, 1, 2, 3})",
    "least": 4,
    "most": 4
  },
  {
    "name": "isgroup",
    "call": "isgroup(rule, a, b, set)",
    "topic": "Abstract algebra",
    "about": "Whether a set with a rule is a group, and what's missing if it isn't.",
    "example": "isgroup(mod(a*b, 5), a, b, {1, 2, 3, 4})",
    "least": 4,
    "most": 4
  },
  {
    "name": "around",
    "call": "around(k, n)",
    "topic": "Abstract algebra",
    "about": "Go k on again and again on a clock with n numbers.",
    "example": "around(8, 12)",
    "least": 2,
    "most": 2
  },
  {
    "name": "generators",
    "call": "generators(n)",
    "topic": "Abstract algebra",
    "about": "The numbers that reach everything on a clock with n numbers.",
    "example": "generators(12)",
    "least": 1,
    "most": 1
  },
  {
    "name": "clockorders",
    "call": "clockorders(n, m, ...)",
    "topic": "Abstract algebra",
    "about": "How many members of clocks side by side have which order.",
    "example": "clockorders(4, 6)",
    "least": 1,
    "most": 5
  },
  {
    "name": "samegroup",
    "call": "samegroup([clocks], [clocks])",
    "topic": "Abstract algebra",
    "about": "Whether two rows of clocks are the same group.",
    "example": "samegroup([4, 6], [2, 12])",
    "least": 2,
    "most": 2
  },
  {
    "name": "abelian",
    "call": "abelian(n)",
    "topic": "Abstract algebra",
    "about": "Every commutative group with n members.",
    "example": "abelian(72)",
    "least": 1,
    "most": 1
  },
  {
    "name": "members",
    "call": "members(group)",
    "topic": "Abstract algebra",
    "about": "The members of a group, with their orders and what undoes them.",
    "example": "members(D_4)",
    "least": 1,
    "most": 1
  },
  {
    "name": "makes",
    "call": "makes(group, set)",
    "topic": "Abstract algebra",
    "about": "The smallest subgroup with some members in it.",
    "example": "makes(Z_12, {8, 6})",
    "least": 2,
    "most": 2
  },
  {
    "name": "issubgroup",
    "call": "issubgroup(group, set)",
    "topic": "Abstract algebra",
    "about": "Whether some members are a group of their own.",
    "example": "issubgroup(D_4, {e, t^2, f, t^2f})",
    "least": 2,
    "most": 2
  },
  {
    "name": "subgroups",
    "call": "subgroups(group)",
    "topic": "Abstract algebra",
    "about": "Every subgroup of a group.",
    "example": "subgroups(S_3)",
    "least": 1,
    "most": 1
  },
  {
    "name": "cosets",
    "call": "cosets(group, subgroup)",
    "topic": "Abstract algebra",
    "about": "The cosets of a subgroup, from the left and from the right.",
    "example": "cosets(S_3, {e, (1, 2)})",
    "least": 2,
    "most": 2
  },
  {
    "name": "conjugates",
    "call": "conjugates(group, member)",
    "topic": "Abstract algebra",
    "about": "The members that look the same from another place, for one member or for all.",
    "example": "conjugates(S_4)",
    "least": 1,
    "most": 2
  },
  {
    "name": "center",
    "call": "center(group)",
    "topic": "Abstract algebra",
    "about": "The members that commute with all the others.",
    "example": "center(D_4)",
    "least": 1,
    "most": 1
  },
  {
    "name": "commutes",
    "call": "commutes(group, member)",
    "topic": "Abstract algebra",
    "about": "Everything that commutes with a member.",
    "example": "commutes(D_4, f)",
    "least": 2,
    "most": 2
  },
  {
    "name": "isnormal",
    "call": "isnormal(group, subgroup)",
    "topic": "Abstract algebra",
    "about": "Whether a subgroup is normal.",
    "example": "isnormal(D_4, {e, t^2})",
    "least": 2,
    "most": 2
  },
  {
    "name": "quotient",
    "call": "quotient(group, subgroup)",
    "topic": "Abstract algebra",
    "about": "The group that the cosets of a normal subgroup make.",
    "example": "quotient(D_4, {e, t^2})",
    "least": 2,
    "most": 2
  },
  {
    "name": "whichgroup",
    "call": "whichgroup(group, subgroup)",
    "topic": "Abstract algebra",
    "about": "The usual name of a group or of a subgroup.",
    "example": "whichgroup(U_15)",
    "least": 1,
    "most": 2
  },
  {
    "name": "clockmaps",
    "call": "clockmaps(m, n)",
    "topic": "Abstract algebra",
    "about": "Every map from the clock with m numbers to the one with n that keeps adding.",
    "example": "clockmaps(12, 8)",
    "least": 2,
    "most": 2
  },
  {
    "name": "keepsrule",
    "call": "keepsrule(rule, x, group, group)",
    "topic": "Abstract algebra",
    "about": "Whether a map between groups keeps their rule, with its kernel and image.",
    "example": "keepsrule(2x, x, Z_6, Z_12)",
    "least": 4,
    "most": 4
  },
  {
    "name": "kernel",
    "call": "kernel(rule, x, group, group)",
    "topic": "Abstract algebra",
    "about": "Everything that a map between groups sends to the member that does nothing.",
    "example": "kernel(x^2, x, U_15, U_15)",
    "least": 4,
    "most": 4
  },
  {
    "name": "automorphisms",
    "call": "automorphisms(group)",
    "topic": "Abstract algebra",
    "about": "Every way to rename the members of a group so that its table stays right.",
    "example": "automorphisms(Z_8)",
    "least": 1,
    "most": 1
  },
  {
    "name": "orbits",
    "call": "orbits(moves)",
    "topic": "Abstract algebra",
    "about": "Where moves carry things: what can reach what.",
    "example": "orbits({(1, 2, 3), (5, 6)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "groupsize",
    "call": "groupsize(moves)",
    "topic": "Abstract algebra",
    "about": "How many different moves a few moves make together, also on Rubik's cube.",
    "example": "groupsize({(1, 2, 3, 4, 5), (1, 2)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "stabilizer",
    "call": "stabilizer(moves, thing)",
    "topic": "Abstract algebra",
    "about": "How many moves leave a thing where it is.",
    "example": "stabilizer(D_6, 1)",
    "least": 2,
    "most": 2
  },
  {
    "name": "solid",
    "call": "solid(faces)",
    "topic": "Abstract algebra",
    "about": "The turns of a regular solid with 4, 6, 8, 12 or 20 faces.",
    "example": "solid(6)",
    "least": 1,
    "most": 1
  },
  {
    "name": "patterns",
    "call": "patterns(moves, colors)",
    "topic": "Abstract algebra",
    "about": "How many patterns are really different, if moves don't count.",
    "example": "patterns(D_4, 3)",
    "least": 2,
    "most": 2
  },
  {
    "name": "inventory",
    "call": "inventory(moves, [uses])",
    "topic": "Abstract algebra",
    "about": "How many patterns use each color a given number of times.",
    "example": "inventory(D_6, [3, 3])",
    "least": 2,
    "most": 2
  },
  {
    "name": "cycleindex",
    "call": "cycleindex(moves)",
    "topic": "Abstract algebra",
    "about": "The loops of all moves of a group in one polynomial.",
    "example": "cycleindex(D_4)",
    "least": 1,
    "most": 1
  },
  {
    "name": "necklaces",
    "call": "necklaces(beads, colors)",
    "topic": "Abstract algebra",
    "about": "How many necklaces are different, if you may turn them.",
    "example": "necklaces(6, 2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "bracelets",
    "call": "bracelets(beads, colors)",
    "topic": "Abstract algebra",
    "about": "How many bracelets are different, if you may turn and flip them.",
    "example": "bracelets(6, 2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "paint",
    "call": "paint(faces, colors)",
    "topic": "Abstract algebra",
    "about": "How many ways there are to paint the faces of a regular solid.",
    "example": "paint(6, 3)",
    "least": 2,
    "most": 2
  },
  {
    "name": "commutator",
    "call": "commutator(a, b)",
    "topic": "Abstract algebra",
    "about": "What's left of two permutations and their ways back.",
    "example": "commutator((1, 2, 3), (3, 4, 5))",
    "least": 2,
    "most": 2
  },
  {
    "name": "farthest",
    "call": "farthest(moves)",
    "topic": "Abstract algebra",
    "about": "The positions of a small puzzle by the moves they need.",
    "example": "farthest({(1, 2), (1, 2, 3, 4)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "fewestmoves",
    "call": "fewestmoves(moves, position)",
    "topic": "Abstract algebra",
    "about": "The shortest way to a position with some moves.",
    "example": "fewestmoves({(1, 2), (1, 2, 3, 4)}, (1, 3))",
    "least": 2,
    "most": 2
  },
  {
    "name": "rubik",
    "call": "rubik(turns)",
    "topic": "Abstract algebra",
    "about": "What some turns of Rubik's cube do, and how often until it's solved again.",
    "example": "rubik(R U R' U')",
    "least": 1,
    "most": 1
  },
  {
    "name": "cubelaws",
    "call": "cubelaws(swaps, twists, flips)",
    "topic": "Abstract algebra",
    "about": "Whether a cube that was taken apart can be solved.",
    "example": "cubelaws(1, 0, 0)",
    "least": 3,
    "most": 3
  },
  {
    "name": "ring",
    "call": "ring(clock)",
    "topic": "Abstract algebra",
    "about": "A clock that adds and multiplies: which numbers have a partner, and which ones make 0.",
    "example": "ring(Z_12)",
    "least": 1,
    "most": 1
  },
  {
    "name": "zerodivisors",
    "call": "zerodivisors(clock)",
    "topic": "Abstract algebra",
    "about": "The numbers that make 0 with another number that isn't 0.",
    "example": "zerodivisors(Z_12)",
    "least": 1,
    "most": 1
  },
  {
    "name": "idempotents",
    "call": "idempotents(clock)",
    "topic": "Abstract algebra",
    "about": "The numbers of a clock that are their own squares.",
    "example": "idempotents(Z_30)",
    "least": 1,
    "most": 1
  },
  {
    "name": "gaussdivide",
    "call": "gaussdivide(a, b)",
    "topic": "Abstract algebra",
    "about": "Divide whole numbers with i in them, with a small rest.",
    "example": "gaussdivide(7 + 3i, 2 - i)",
    "least": 2,
    "most": 2
  },
  {
    "name": "gaussgcd",
    "call": "gaussgcd(a, b)",
    "topic": "Abstract algebra",
    "about": "The greatest common divisor of whole numbers with i in them.",
    "example": "gaussgcd(11 + 3i, 1 + 8i)",
    "least": 2,
    "most": 2
  },
  {
    "name": "gaussfactor",
    "call": "gaussfactor(a)",
    "topic": "Abstract algebra",
    "about": "Prime factors with i in them.",
    "example": "gaussfactor(5)",
    "least": 1,
    "most": 1
  },
  {
    "name": "twosquares",
    "call": "twosquares(n)",
    "topic": "Abstract algebra",
    "about": "Every way to write a number as a sum of two squares.",
    "example": "twosquares(65)",
    "least": 1,
    "most": 1
  },
  {
    "name": "polymod",
    "call": "polymod(polynomial, clock)",
    "topic": "Abstract algebra",
    "about": "Calculate with polynomials whose numbers are from a clock.",
    "example": "polymod((x + 1)^5, Z_5)",
    "least": 2,
    "most": 2
  },
  {
    "name": "zerosmod",
    "call": "zerosmod(polynomial, clock)",
    "topic": "Abstract algebra",
    "about": "The zeros of a polynomial on a clock.",
    "example": "zerosmod(x^2 - 1, Z_8)",
    "least": 2,
    "most": 2
  },
  {
    "name": "dividemod",
    "call": "dividemod(a, b, clock)",
    "topic": "Abstract algebra",
    "about": "Divide polynomials over a clock, with a rest.",
    "example": "dividemod(x^4 + 1, x^2 + 2, Z_5)",
    "least": 3,
    "most": 3
  },
  {
    "name": "gcdmod",
    "call": "gcdmod(a, b, clock)",
    "topic": "Abstract algebra",
    "about": "The greatest common divisor of polynomials over a clock.",
    "example": "gcdmod(x^4 - 1, x^3 + x, Z_3)",
    "least": 3,
    "most": 3
  },
  {
    "name": "factormod",
    "call": "factormod(polynomial, clock)",
    "topic": "Abstract algebra",
    "about": "Factor a polynomial over a clock.",
    "example": "factormod(x^4 + 1, Z_5)",
    "least": 2,
    "most": 2
  },
  {
    "name": "irreducible",
    "call": "irreducible(polynomial, clock)",
    "topic": "Abstract algebra",
    "about": "Whether a polynomial can be factored, over the fractions or over a clock, and why.",
    "example": "irreducible(x^4 + 1)",
    "least": 1,
    "most": 2
  },
  {
    "name": "irreducibles",
    "call": "irreducibles(clock, degree)",
    "topic": "Abstract algebra",
    "about": "How many polynomials of a degree can't be factored over a clock.",
    "example": "irreducibles(Z_2, 4)",
    "least": 2,
    "most": 2
  },
  {
    "name": "restring",
    "call": "restring(polynomial, clock)",
    "topic": "Abstract algebra",
    "about": "Calculate with the rests after dividing by a polynomial. Is it a field?",
    "example": "restring(x^2 + x + 1, Z_2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "restinverse",
    "call": "restinverse(a, polynomial, clock)",
    "topic": "Abstract algebra",
    "about": "The partner of a rest that makes 1 with it.",
    "example": "restinverse(x + 1, x^2 + 2, Z_5)",
    "least": 3,
    "most": 3
  },
  {
    "name": "finitefield",
    "call": "finitefield(size)",
    "topic": "Abstract algebra",
    "about": "Whether there's a field with so many members, and how to build it.",
    "example": "finitefield(16)",
    "least": 1,
    "most": 1
  },
  {
    "name": "powertable",
    "call": "powertable(a, polynomial, clock)",
    "topic": "Abstract algebra",
    "about": "The powers of a rest until one of them is 1.",
    "example": "powertable(x, x^3 + x + 1, Z_2)",
    "least": 3,
    "most": 3
  },
  {
    "name": "restpower",
    "call": "restpower(a, exponent, polynomial, clock)",
    "topic": "Abstract algebra",
    "about": "A high power of a rest, by squaring.",
    "example": "restpower(x, 100, x^3 + x + 1, Z_2)",
    "least": 4,
    "most": 4
  },
  {
    "name": "minpoly",
    "call": "minpoly(a, polynomial, clock)",
    "topic": "Abstract algebra",
    "about": "The smallest polynomial over a clock that has this member of a field as a zero.",
    "example": "minpoly(x + 1, x^4 + x + 1, Z_2)",
    "least": 3,
    "most": 3
  },
  {
    "name": "hamming",
    "call": "hamming(a, b)",
    "topic": "Abstract algebra",
    "about": "At how many places two words differ.",
    "example": "hamming([1, 0, 1, 1], [1, 1, 1, 0])",
    "least": 2,
    "most": 2
  },
  {
    "name": "code",
    "call": "code(rows, clock)",
    "topic": "Abstract algebra",
    "about": "A code from a few of its words: length, free numbers and smallest distance.",
    "example": "code([[1, 0, 0, 1, 1], [0, 1, 1, 0, 1]], Z_2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "cycliccode",
    "call": "cycliccode(polynomial, length, clock)",
    "topic": "Abstract algebra",
    "about": "The code of all multiples of a polynomial.",
    "example": "cycliccode(x^3 + x + 1, 7, Z_2)",
    "least": 3,
    "most": 3
  },
  {
    "name": "checkbits",
    "call": "checkbits(bits)",
    "topic": "Abstract algebra",
    "about": "Add checks to some bits, so that one mistake can be repaired.",
    "example": "checkbits([1, 0, 1, 1])",
    "least": 1,
    "most": 1
  },
  {
    "name": "repairbits",
    "call": "repairbits(bits)",
    "topic": "Abstract algebra",
    "about": "Find and repair one flipped bit.",
    "example": "repairbits([0, 1, 1, 0, 1, 1, 1])",
    "least": 1,
    "most": 1
  },
  {
    "name": "reedsolomon",
    "call": "reedsolomon(message, length, clock)",
    "topic": "Abstract algebra",
    "about": "Send the values of a polynomial instead of a message.",
    "example": "reedsolomon([3, 2], 6, Z_7)",
    "least": 3,
    "most": 3
  },
  {
    "name": "rsrepair",
    "call": "rsrepair(values, many, clock)",
    "topic": "Abstract algebra",
    "about": "Find a message with so many numbers again, though some values are wrong.",
    "example": "rsrepair([3, 5, 0, 2, 6, 6], 2, Z_7)",
    "least": 3,
    "most": 3
  },
  {
    "name": "minimal",
    "call": "minimal(number)",
    "topic": "Abstract algebra",
    "about": "The polynomial of the smallest degree that has a number made of roots as a zero.",
    "example": "minimal(sqrt(2) + sqrt(3))",
    "least": 1,
    "most": 1
  },
  {
    "name": "rulerandcompass",
    "call": "rulerandcompass(corners)",
    "topic": "Abstract algebra",
    "about": "Whether ruler and compass are enough for a regular polygon.",
    "example": "rulerandcompass(17)",
    "least": 1,
    "most": 1
  },
  {
    "name": "cardano",
    "call": "cardano(polynomial)",
    "topic": "Abstract algebra",
    "about": "A zero of a polynomial of degree 3, by the old formula.",
    "example": "cardano(x^3 + 6x - 20)",
    "least": 1,
    "most": 1
  },
  {
    "name": "splittypes",
    "call": "splittypes(polynomial)",
    "topic": "Abstract algebra",
    "about": "How a polynomial splits on many clocks, and what that says about its group.",
    "example": "splittypes(x^5 - x - 1)",
    "least": 1,
    "most": 1
  },
  {
    "name": "galois",
    "call": "galois(polynomial)",
    "topic": "Abstract algebra",
    "about": "The group of a polynomial up to degree 5: which moves of the zeros keep all rules.",
    "example": "galois(x^4 - 2)",
    "least": 1,
    "most": 1
  },
  {
    "name": "solvable",
    "call": "solvable(group)",
    "topic": "Abstract algebra",
    "about": "Whether a group comes down to 1 in steps that commute.",
    "example": "solvable(S_4)",
    "least": 1,
    "most": 1
  },
  {
    "name": "supremum",
    "call": "supremum(sequence or set)",
    "topic": "Real analysis",
    "about": "The smallest number that nothing in it is above.",
    "example": "supremum(n/(n + 1))",
    "least": 1,
    "most": 1
  },
  {
    "name": "infimum",
    "call": "infimum(sequence or set)",
    "topic": "Real analysis",
    "about": "The largest number that nothing in it is below.",
    "example": "infimum(x^2 < 2)",
    "least": 1,
    "most": 1
  },
  {
    "name": "rising",
    "call": "rising(sequence)",
    "topic": "Real analysis",
    "about": "Whether a sequence only goes one way, and from where on.",
    "example": "rising(n^2/2^n)",
    "least": 1,
    "most": 1
  },
  {
    "name": "fromwhere",
    "call": "fromwhere(sequence, error)",
    "topic": "Real analysis",
    "about": "The place from which on a sequence stays that close to its limit.",
    "example": "fromwhere((2n + 1)/(n + 3), 1/100)",
    "least": 2,
    "most": 2
  },
  {
    "name": "cauchyfrom",
    "call": "cauchyfrom(sequence, error)",
    "topic": "Real analysis",
    "about": "The place from which on any two terms are that close to each other.",
    "example": "cauchyfrom((-1)^n/n, 1/10)",
    "least": 2,
    "most": 2
  },
  {
    "name": "clusters",
    "call": "clusters(sequence)",
    "topic": "Real analysis",
    "about": "The numbers that a sequence comes back to again and again.",
    "example": "clusters((-1)^n*n/(n + 1))",
    "least": 1,
    "most": 1
  },
  {
    "name": "fractionin",
    "call": "fractionin(a, b)",
    "topic": "Real analysis",
    "about": "A fraction between two numbers, however close they are.",
    "example": "fractionin(sqrt(2), 3/2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "babylon",
    "call": "babylon(number, start, times)",
    "topic": "Real analysis",
    "about": "A square root by taking the middle again and again, with exact fractions.",
    "example": "babylon(2, 1, 4)",
    "least": 3,
    "most": 3
  },
  {
    "name": "ebounds",
    "call": "ebounds(n)",
    "topic": "Real analysis",
    "about": "Two numbers with e between them.",
    "example": "ebounds(100)",
    "least": 1,
    "most": 1
  },
  {
    "name": "telescope",
    "call": "telescope(term, start)",
    "topic": "Real analysis",
    "about": "A sum in which almost everything cancels. It starts at 1 if you don't say where.",
    "example": "telescope(1/(n(n + 1)))",
    "least": 1,
    "most": 2
  },
  {
    "name": "condense",
    "call": "condense(term)",
    "topic": "Real analysis",
    "about": "Only the terms at 1, 2, 4, 8 and so on, each as often as its block is long.",
    "example": "condense(1/n^2)",
    "least": 1,
    "most": 1
  },
  {
    "name": "restafter",
    "call": "restafter(term, n)",
    "topic": "Real analysis",
    "about": "What all terms after the first n can still add.",
    "example": "restafter(1/n^2, 100)",
    "least": 2,
    "most": 2
  },
  {
    "name": "enoughterms",
    "call": "enoughterms(term, error)",
    "topic": "Real analysis",
    "about": "How many terms are enough for that error.",
    "example": "enoughterms((-1)^n/n, 1/100)",
    "least": 2,
    "most": 2
  },
  {
    "name": "rootratio",
    "call": "rootratio(term)",
    "topic": "Real analysis",
    "about": "The limits that the root test and the ratio test need.",
    "example": "rootratio((3 + (-1)^n)/4^n)",
    "least": 1,
    "most": 1
  },
  {
    "name": "greedy",
    "call": "greedy(goal, steps)",
    "topic": "Real analysis",
    "about": "The terms of 1 - 1/2 + 1/3 - ... in an order that goes to your number.",
    "example": "greedy(2, 20)",
    "least": 2,
    "most": 2
  },
  {
    "name": "reorder",
    "call": "reorder(p, q)",
    "topic": "Real analysis",
    "about": "The sum 1 - 1/2 + 1/3 - ... with p positive terms, then q negative ones, and so on.",
    "example": "reorder(2, 1)",
    "least": 2,
    "most": 2
  },
  {
    "name": "seriesproduct",
    "call": "seriesproduct(a, b, count)",
    "topic": "Real analysis",
    "about": "The first terms of the product of two series that start at n = 0.",
    "example": "seriesproduct(1/2^n, 1/3^n, 5)",
    "least": 3,
    "most": 3
  },
  {
    "name": "cantor",
    "call": "cantor(x)",
    "topic": "Real analysis",
    "about": "Whether a fraction stays when the middle thirds are taken out again and again.",
    "example": "cantor(1/4)",
    "least": 1,
    "most": 1
  },
  {
    "name": "dust",
    "call": "dust(steps)",
    "topic": "Real analysis",
    "about": "What is left after some steps of taking out the middle thirds.",
    "example": "dust(5)",
    "least": 1,
    "most": 1
  },
  {
    "name": "offthelist",
    "call": "offthelist(numbers)",
    "topic": "Real analysis",
    "about": "A number that isn't on your list.",
    "example": "offthelist([0.31, 1/3, 0.777])",
    "least": 1,
    "most": 1
  },
  {
    "name": "blanket",
    "call": "blanket(length, count)",
    "topic": "Real analysis",
    "about": "Short intervals that cover the fractions between 0 and 1.",
    "example": "blanket(1/10, 8)",
    "least": 2,
    "most": 2
  },
  {
    "name": "delta",
    "call": "delta(function, place, error)",
    "topic": "Real analysis",
    "about": "The largest delta for an epsilon at one place.",
    "example": "delta(x^2, 3, 1/10)",
    "least": 3,
    "most": 3
  },
  {
    "name": "kindofgap",
    "call": "kindofgap(function, place)",
    "topic": "Real analysis",
    "about": "Whether a function has a gap at a place, and which kind.",
    "example": "kindofgap(abs(x)/x, 0)",
    "least": 2,
    "most": 2
  },
  {
    "name": "glue",
    "call": "glue(left, right, place)",
    "topic": "Real analysis",
    "about": "The number that makes two pieces of a function meet.",
    "example": "glue(x^2 + c, 3x, 2)",
    "least": 3,
    "most": 3
  },
  {
    "name": "openclosed",
    "call": "openclosed(set)",
    "topic": "Real analysis",
    "about": "Whether a set of numbers is open, closed, bounded or compact.",
    "example": "openclosed(x^2 <= 2)",
    "least": 1,
    "most": 1
  },
  {
    "name": "subcover",
    "call": "subcover(intervals, from, to)",
    "topic": "Real analysis",
    "about": "A few of the open intervals that already cover everything between two ends.",
    "example": "subcover([[-1, 1/2], [0, 1/3], [1/4, 2]], 0, 1)",
    "least": 3,
    "most": 3
  },
  {
    "name": "thomae",
    "call": "thomae(x, error)",
    "topic": "Real analysis",
    "about": "Thomae's function: 1/q at a fraction p/q, and 0 elsewhere. With an error, it finds the delta.",
    "example": "thomae(sqrt(2), 1/10)",
    "least": 1,
    "most": 2
  },
  {
    "name": "stairs",
    "call": "stairs(x)",
    "topic": "Real analysis",
    "about": "The height of the devil's staircase, which climbs only on the Cantor set.",
    "example": "stairs(1/4)",
    "least": 1,
    "most": 1
  },
  {
    "name": "lipschitz",
    "call": "lipschitz(function, from, to)",
    "topic": "Real analysis",
    "about": "How many times their distance two values can be apart at most.",
    "example": "lipschitz(x^2, 0, 3)",
    "least": 3,
    "most": 3
  },
  {
    "name": "onedelta",
    "call": "onedelta(function, from, to, error)",
    "topic": "Real analysis",
    "about": "One delta that works at all places between two ends.",
    "example": "onedelta(x^2, 0, 3, 1/10)",
    "least": 4,
    "most": 4
  },
  {
    "name": "farapart",
    "call": "farapart(function, error, delta)",
    "topic": "Real analysis",
    "about": "Two places close together with values that are far apart.",
    "example": "farapart(x^2, 1, 1/100)",
    "least": 3,
    "most": 3
  },
  {
    "name": "staysin",
    "call": "staysin(function, from, to)",
    "topic": "Real analysis",
    "about": "Whether a function sends an interval into itself, and which points stay.",
    "example": "staysin(cos(x), 0, 1)",
    "least": 3,
    "most": 3
  },
  {
    "name": "slopekind",
    "call": "slopekind(function, place)",
    "topic": "Real analysis",
    "about": "The slope at one place from both sides: a number, a corner, a tip, or none at all.",
    "example": "slopekind(abs(x), 0)",
    "least": 2,
    "most": 2
  },
  {
    "name": "smoothglue",
    "call": "smoothglue(left, right, place)",
    "topic": "Real analysis",
    "about": "The two numbers that make two pieces meet without a gap and without a corner.",
    "example": "smoothglue(x^2, a*x + b, 3)",
    "least": 3,
    "most": 3
  },
  {
    "name": "rolle",
    "call": "rolle(function, from, to)",
    "topic": "Real analysis",
    "about": "Where a function with the same value at both ends is level in between.",
    "example": "rolle(x^3 - 3x, 0, sqrt(3))",
    "least": 3,
    "most": 3
  },
  {
    "name": "cauchymean",
    "call": "cauchymean(first, second, from, to)",
    "topic": "Real analysis",
    "about": "Where the slopes of two functions have the same ratio as their changes.",
    "example": "cauchymean(x^3, x^2, 0, 2)",
    "least": 4,
    "most": 4
  },
  {
    "name": "whereslope",
    "call": "whereslope(function, slope, from, to)",
    "topic": "Real analysis",
    "about": "The places between two ends where a function has a certain slope.",
    "example": "whereslope(x^3 - x, 2, 0, 3)",
    "least": 4,
    "most": 4
  },
  {
    "name": "restplace",
    "call": "restplace(function, at, degree, place)",
    "topic": "Real analysis",
    "about": "The place where the next derivative gives the rest of a Taylor polynomial exactly.",
    "example": "restplace(e^x, 0, 2, 1)",
    "least": 4,
    "most": 4
  },
  {
    "name": "darboux",
    "call": "darboux(function, from, to, pieces)",
    "topic": "Real analysis",
    "about": "The lower and the upper sum. A list of cuts works, too: darboux(x^2, [0, 1, 3]).",
    "example": "darboux(x^2, 0, 1, 4)",
    "least": 2,
    "most": 4
  },
  {
    "name": "enoughpieces",
    "call": "enoughpieces(function, from, to, error)",
    "topic": "Real analysis",
    "about": "How many pieces bring the upper and the lower sum closer together than the error.",
    "example": "enoughpieces(x^2, 0, 1, 1/100)",
    "least": 4,
    "most": 4
  },
  {
    "name": "cutsum",
    "call": "cutsum(function, cuts, places)",
    "topic": "Real analysis",
    "about": "A sum of areas with your own cuts, and your own place in each piece.",
    "example": "cutsum(x^2, [0, 1, 3], [1/2, 2])",
    "least": 3,
    "most": 3
  },
  {
    "name": "popcornsum",
    "call": "popcornsum(pieces)",
    "topic": "Real analysis",
    "about": "The upper sum of Thomae's function from 0 to 1.",
    "example": "popcornsum(10)",
    "least": 1,
    "most": 1
  },
  {
    "name": "pointlimit",
    "call": "pointlimit(functions, place)",
    "topic": "Real analysis",
    "about": "What a sequence of functions goes to at one place, or at a list of places. The letter n is the number of the function.",
    "example": "pointlimit(x^n, [0, 1/2, 1])",
    "least": 2,
    "most": 2
  },
  {
    "name": "supnorm",
    "call": "supnorm(function, from, to)",
    "topic": "Real analysis",
    "about": "The largest distance from 0, or between two functions: supnorm(x^2, x, 0, 1).",
    "example": "supnorm(x^2 - x, 0, 1)",
    "least": 3,
    "most": 4
  },
  {
    "name": "distances",
    "call": "distances(functions, limit, from, to)",
    "topic": "Real analysis",
    "about": "The largest distance from the limit, for the functions 1, 2, 4, 8, 16 and 32.",
    "example": "distances(x/(1 + n*x^2), 0, 0, 2)",
    "least": 4,
    "most": 4
  },
  {
    "name": "uniformfrom",
    "call": "uniformfrom(functions, limit, from, to, error)",
    "topic": "Real analysis",
    "about": "The first function that is that close to the limit at all places at once.",
    "example": "uniformfrom(x/(1 + n*x^2), 0, 0, 2, 1/10)",
    "least": 5,
    "most": 5
  },
  {
    "name": "limitareas",
    "call": "limitareas(functions, limit, from, to)",
    "topic": "Real analysis",
    "about": "The areas under the functions 1, 2, 4, 8, 16 and 32, and the area under their limit.",
    "example": "limitareas(n*x*(1 - x^2)^n, 0, 0, 1)",
    "least": 4,
    "most": 4
  },
  {
    "name": "mtest",
    "call": "mtest(term, from, to)",
    "topic": "Real analysis",
    "about": "A roof of numbers over a series of functions, and whether the roofs add up to a number.",
    "example": "mtest(x^n/n^2, -1, 1)",
    "least": 3,
    "most": 3
  },
  {
    "name": "bernstein",
    "call": "bernstein(function, degree)",
    "topic": "Real analysis",
    "about": "A polynomial from the heights at evenly spaced places from 0 to 1.",
    "example": "bernstein(x^2, 4)",
    "least": 2,
    "most": 2
  },
  {
    "name": "contraction",
    "call": "contraction(function, from, to, error)",
    "topic": "Real analysis",
    "about": "How much a function shrinks all distances. With an error, how many rounds are enough.",
    "example": "contraction(cos(x), 0, 1)",
    "least": 3,
    "most": 4
  },
  {
    "name": "picard",
    "call": "picard(slope, at, value, rounds)",
    "topic": "Real analysis",
    "about": "The solution of y' = slope, built by integrating again and again.",
    "example": "picard(y, 0, 1, 4)",
    "least": 4,
    "most": 4
  },
  {
    "name": "seriessolve",
    "call": "seriessolve(factors, starts, degree)",
    "topic": "Real analysis",
    "about": "The power series of a function from an equation: the highest derivative is a mix of the lower ones.",
    "example": "seriessolve([-1, 0], [0, 1], 7)",
    "least": 3,
    "most": 3
  },
  {
    "name": "blancmange",
    "call": "blancmange(place, zigzags)",
    "topic": "Real analysis",
    "about": "A sum of endlessly many zigzags: a curve without a gap and without a slope.",
    "example": "blancmange(1/3)",
    "least": 1,
    "most": 2
  },
  {
    "name": "choices",
    "call": "choices(set, k)",
    "topic": "Counting",
    "about": "Every choice of k members, where the order doesn't count.",
    "example": "choices({a, b, c, d}, 2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "orders",
    "call": "orders(set, k)",
    "topic": "Counting",
    "about": "Every order of the members, or of k of them.",
    "example": "orders({a, b, c})",
    "least": 1,
    "most": 2
  },
  {
    "name": "multichoose",
    "call": "multichoose(kinds, k)",
    "topic": "Counting",
    "about": "Ways to take k things of some kinds, as often as you like.",
    "example": "multichoose(4, 6)",
    "least": 2,
    "most": 2
  },
  {
    "name": "pigeonhole",
    "call": "pigeonhole(things, holes)",
    "topic": "Counting",
    "about": "How many things the fullest hole has at least.",
    "example": "pigeonhole(30, 7)",
    "least": 2,
    "most": 2
  },
  {
    "name": "derange",
    "call": "derange(n)",
    "topic": "Counting",
    "about": "Orders in which nobody gets their own thing.",
    "example": "derange(5)",
    "least": 1,
    "most": 1
  },
  {
    "name": "surjections",
    "call": "surjections(n, k)",
    "topic": "Counting",
    "about": "Functions from n members to k goals that miss no goal.",
    "example": "surjections(5, 3)",
    "least": 2,
    "most": 2
  },
  {
    "name": "stirling",
    "call": "stirling(n, k)",
    "topic": "Counting",
    "about": "Ways to split n different things into k groups.",
    "example": "stirling(5, 2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "bell",
    "call": "bell(n)",
    "topic": "Counting",
    "about": "Ways to split n different things into groups.",
    "example": "bell(4)",
    "least": 1,
    "most": 1
  },
  {
    "name": "partitions",
    "call": "partitions(n, k)",
    "topic": "Counting",
    "about": "Ways to write n as a sum, or as a sum of k parts, in any order.",
    "example": "partitions(5)",
    "least": 1,
    "most": 2
  },
  {
    "name": "catalan",
    "call": "catalan(n)",
    "topic": "Counting",
    "about": "Ways to write n pairs of brackets that match.",
    "example": "catalan(4)",
    "least": 1,
    "most": 1
  },
  {
    "name": "change",
    "call": "change(amount, coins)",
    "topic": "Counting",
    "about": "Ways to pay an amount with these coins.",
    "example": "change(10, {1, 2, 5})",
    "least": 2,
    "most": 2
  },
  {
    "name": "unroll",
    "call": "unroll(rule, start, last, extra)",
    "topic": "Counting",
    "about": "Numbers that are made from the ones before.",
    "example": "unroll([1, 1], [0, 1], 10)",
    "least": 3,
    "most": 4
  },
  {
    "name": "recur",
    "call": "recur(rule, start, extra)",
    "topic": "Counting",
    "about": "A formula for numbers that are made from the ones before.",
    "example": "recur([5, -6], [2, 5])",
    "least": 2,
    "most": 3
  },
  {
    "name": "degseq",
    "call": "degseq(network)",
    "topic": "Networks",
    "about": "How many lines each dot has, the largest number first.",
    "example": "degseq({(a, b), (b, c), (c, d), (d, a), (a, c)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "adjmatrix",
    "call": "adjmatrix(network)",
    "topic": "Networks",
    "about": "The network as a matrix with a 1 for each line.",
    "example": "adjmatrix({(a, b), (b, c), (c, d), (d, a), (a, c)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "samenet",
    "call": "samenet(network, network)",
    "topic": "Networks",
    "about": "Whether two networks are the same with other names, and who is who.",
    "example": "samenet({(a, b), (b, c)}, {(1, 2), (1, 3)})",
    "least": 2,
    "most": 2
  },
  {
    "name": "components",
    "call": "components(network)",
    "topic": "Networks",
    "about": "The parts that hang together.",
    "example": "components({(a, b), (b, c), (d, e)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "bridges",
    "call": "bridges(network)",
    "topic": "Networks",
    "about": "The lines that cut something off if they fail.",
    "example": "bridges({(a, b), (b, c), (c, a), (c, d)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "walks",
    "call": "walks(network, start, end, steps)",
    "topic": "Networks",
    "about": "The number of ways with this many steps.",
    "example": "walks({(a, b), (b, c), (c, d), (d, a), (a, c)}, a, c, 3)",
    "least": 4,
    "most": 4
  },
  {
    "name": "hops",
    "call": "hops(network, start, end)",
    "topic": "Networks",
    "about": "The way with the fewest steps, or how far away everything is.",
    "example": "hops({(a, b), (b, c), (c, d), (d, a), (a, c)}, b, d)",
    "least": 2,
    "most": 3
  },
  {
    "name": "route",
    "call": "route(network, start, end)",
    "topic": "Networks",
    "about": "The shortest way if the lines have lengths.",
    "example": "route({(a, b, 4), (a, c, 2), (b, c, 1), (b, d, 5), (c, d, 8)}, a, d)",
    "least": 3,
    "most": 3
  },
  {
    "name": "onestroke",
    "call": "onestroke(network)",
    "topic": "Networks",
    "about": "A way that uses every line exactly once.",
    "example": "onestroke({(a, b), (b, c), (c, d), (d, a), (a, c)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "roundtrip",
    "call": "roundtrip(network)",
    "topic": "Networks",
    "about": "The shortest round trip through all the dots.",
    "example": "roundtrip({(a, b, 4), (a, c, 2), (b, c, 1), (b, d, 5), (c, d, 8)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "spantree",
    "call": "spantree(network)",
    "topic": "Networks",
    "about": "The cheapest lines that connect everything.",
    "example": "spantree({(a, b, 4), (a, c, 2), (b, c, 1), (b, d, 5), (c, d, 8)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "treecount",
    "call": "treecount(network)",
    "topic": "Networks",
    "about": "How many trees with all the dots are in it.",
    "example": "treecount({(a, b), (b, c), (c, d), (d, a), (a, c)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "twoteams",
    "call": "twoteams(network)",
    "topic": "Networks",
    "about": "Two teams, so that every line goes from one to the other.",
    "example": "twoteams({(a, b), (b, c), (c, d), (d, a)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "matching",
    "call": "matching(network)",
    "topic": "Networks",
    "about": "As many pairs as possible between two teams.",
    "example": "matching({(1, a), (1, b), (2, a), (3, b), (3, c)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "colors",
    "call": "colors(network)",
    "topic": "Networks",
    "about": "The smallest number of colors, so that no line joins two equal ones.",
    "example": "colors({(a, b), (b, c), (c, d), (d, a), (a, c)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "planar",
    "call": "planar(network)",
    "topic": "Networks",
    "about": "Whether it can be drawn without crossings.",
    "example": "planar({(a, b), (b, c), (c, d), (d, a), (a, c)})",
    "least": 1,
    "most": 1
  },
  {
    "name": "maxflow",
    "call": "maxflow(network, start, end)",
    "topic": "Networks",
    "about": "As much as possible through one-way lines with limits.",
    "example": "maxflow({(s, a, 4), (s, b, 3), (a, b, 2), (a, t, 2), (b, t, 5)}, s, t)",
    "least": 3,
    "most": 3
  },
  {
    "name": "xor",
    "call": "xor(a, b)",
    "topic": "Encryption",
    "about": "The binary digits of two numbers, compared one by one.",
    "example": "xor(77, 42)",
    "least": 2,
    "most": 2
  },
  {
    "name": "affine",
    "call": "affine(a, b)",
    "topic": "Encryption",
    "about": "The alphabet after the rule a x + b, and the rule that goes back.",
    "example": "affine(5, 8)",
    "least": 2,
    "most": 2
  },
  {
    "name": "fermattest",
    "call": "fermattest(n, a)",
    "topic": "Encryption",
    "about": "Fermat's test: whether n could be a prime. Without a, it takes 2.",
    "example": "fermattest(341, 3)",
    "least": 1,
    "most": 2
  },
  {
    "name": "millerrabin",
    "call": "millerrabin(n, a)",
    "topic": "Encryption",
    "about": "The test of Miller and Rabin: whether n could be a prime. Without a, it takes 2.",
    "example": "millerrabin(561, 2)",
    "least": 1,
    "most": 2
  },
  {
    "name": "dlog",
    "call": "dlog(g, h, n)",
    "topic": "Encryption",
    "about": "The smallest x for which g^x leaves the rest h, divided by n.",
    "example": "dlog(3, 13, 17)",
    "least": 3,
    "most": 3
  },
  {
    "name": "diffie",
    "call": "diffie(g, p, a, b)",
    "topic": "Encryption",
    "about": "The key that two people agree on in public, with the secrets a and b (Diffie-Hellman).",
    "example": "diffie(5, 23, 6, 15)",
    "least": 4,
    "most": 4
  },
  {
    "name": "rsa",
    "call": "rsa(p, q, e)",
    "topic": "Encryption",
    "about": "The number n = p q and the secret exponent d.",
    "example": "rsa(61, 53, 17)",
    "least": 3,
    "most": 3
  },
  {
    "name": "legendre",
    "call": "legendre(a, p)",
    "topic": "Encryption",
    "about": "1 if a is a square modulo the prime p, -1 if it isn't.",
    "example": "legendre(5, 11)",
    "least": 2,
    "most": 2
  },
  {
    "name": "sqrtmod",
    "call": "sqrtmod(a, n)",
    "topic": "Encryption",
    "about": "Every x with a square that leaves the rest a, divided by n.",
    "example": "sqrtmod(4, 15)",
    "least": 2,
    "most": 2
  },
  {
    "name": "squarerests",
    "call": "squarerests(n)",
    "topic": "Encryption",
    "about": "The rests that squares leave, divided by n.",
    "example": "squarerests(13)",
    "least": 1,
    "most": 1
  },
  {
    "name": "fermatsplit",
    "call": "fermatsplit(n)",
    "topic": "Encryption",
    "about": "An odd number split as a difference of two squares.",
    "example": "fermatsplit(8051)",
    "least": 1,
    "most": 1
  },
  {
    "name": "rho",
    "call": "rho(n, c)",
    "topic": "Encryption",
    "about": "A factor of n, by Pollard's rho method with the rule x^2 + c. Without c, it takes 1.",
    "example": "rho(8051)",
    "least": 1,
    "most": 2
  },
  {
    "name": "curvepoints",
    "call": "curvepoints(a, b, p)",
    "topic": "Encryption",
    "about": "The points of the curve y^2 = x^3 + a x + b modulo p.",
    "example": "curvepoints(2, 3, 7)",
    "least": 3,
    "most": 3
  },
  {
    "name": "curveadd",
    "call": "curveadd(a, b, p, point, point)",
    "topic": "Encryption",
    "about": "Two points added on the curve y^2 = x^3 + a x + b modulo p.",
    "example": "curveadd(2, 2, 17, (5, 1), (6, 3))",
    "least": 5,
    "most": 5
  },
  {
    "name": "curvetimes",
    "call": "curvetimes(a, b, p, point, k)",
    "topic": "Encryption",
    "about": "A point added to itself k times on the curve y^2 = x^3 + a x + b modulo p.",
    "example": "curvetimes(2, 2, 17, (5, 1), 9)",
    "least": 5,
    "most": 5
  },
  {
    "name": "fieldmul",
    "call": "fieldmul(a, b, m)",
    "topic": "Encryption",
    "about": "Two rows of bits multiplied as polynomials, modulo a third one.",
    "example": "fieldmul(87, 131, 283)",
    "least": 3,
    "most": 3
  },
  {
    "name": "secret",
    "call": "secret(p, point, ...)",
    "topic": "Encryption",
    "about": "The secret behind shared pieces: the polynomial through them modulo p, at 0.",
    "example": "secret(17, (1, 8), (3, 10))",
    "least": 2,
    "most": 12
  },
  {
    "name": "precisely",
    "call": "precisely(expression, digits)",
    "topic": "Numerical methods",
    "about": "The value of an expression with up to 50 digits.",
    "example": "precisely(sqrt(2), 40)",
    "least": 1,
    "most": 2
  },
  {
    "name": "sigfigs",
    "call": "sigfigs(number, digits)",
    "topic": "Numerical methods",
    "about": "A number rounded to so many digits that count.",
    "example": "sigfigs(0.0040371, 3)",
    "least": 2,
    "most": 2
  },
  {
    "name": "offby",
    "call": "offby(value, true value)",
    "topic": "Numerical methods",
    "about": "How far a value is from the true one: the absolute error, and all the others.",
    "example": "offby(3.14, pi)",
    "least": 2,
    "most": 2
  },
  {
    "name": "relerror",
    "call": "relerror(value, true value)",
    "topic": "Numerical methods",
    "about": "The error as a part of the true value.",
    "example": "relerror(22/7, pi)",
    "least": 2,
    "most": 2
  },
  {
    "name": "binary",
    "call": "binary(number, places)",
    "topic": "Numerical methods",
    "about": "A number in base 2, also with digits after the point.",
    "example": "binary(0.1)",
    "least": 1,
    "most": 2
  },
  {
    "name": "frombinary",
    "call": "frombinary(digits)",
    "topic": "Numerical methods",
    "about": "The value of a number that's written in base 2.",
    "example": "frombinary(101.011)",
    "least": 1,
    "most": 1
  },
  {
    "name": "stored",
    "call": "stored(number)",
    "topic": "Numerical methods",
    "about": "The number that a computer keeps in 64 bits instead of yours.",
    "example": "stored(0.1)",
    "least": 1,
    "most": 1
  },
  {
    "name": "spacing",
    "call": "spacing(number)",
    "topic": "Numerical methods",
    "about": "How far it is from a number in a computer to the next one.",
    "example": "spacing(1000)",
    "least": 1,
    "most": 1
  },
  {
    "name": "fewdigits",
    "call": "fewdigits(calculation, digits, x = value)",
    "topic": "Numerical methods",
    "about": "A calculation where every step is rounded to so many digits, next to the true value.",
    "example": "fewdigits(sqrt(101) - 10, 4)",
    "least": 2,
    "most": 6
  },
  {
    "name": "addup",
    "call": "addup([numbers], digits)",
    "topic": "Numerical methods",
    "about": "A long sum with few digits: in the given order, from small to large, and with a correction.",
    "example": "addup([1000, 0.4, 0.4, 0.4], 4)",
    "least": 2,
    "most": 2
  },
  {
    "name": "condition",
    "call": "condition(expression, value)",
    "topic": "Numerical methods",
    "about": "How many times larger a small relative error gets in a function.",
    "example": "condition(sqrt(x), 4)",
    "least": 1,
    "most": 2
  },
  {
    "name": "horner",
    "call": "horner(polynomial, value)",
    "topic": "Numerical methods",
    "about": "The value of a polynomial with as few multiplications as possible.",
    "example": "horner(2x^3 - 6x^2 + 2x - 1, 3)",
    "least": 2,
    "most": 2
  },
  {
    "name": "orderof",
    "call": "orderof([errors], factor)",
    "topic": "Numerical methods",
    "about": "The order of a method, from its errors while the step shrinks. The factor is 2 if you leave it out.",
    "example": "orderof([0.1, 0.025, 0.00625])",
    "least": 1,
    "most": 2
  },
  {
    "name": "tinysteps",
    "call": "tinysteps(expression, value, digits)",
    "topic": "Numerical methods",
    "about": "A slope from two values with few digits, for smaller and smaller steps.",
    "example": "tinysteps(x^2, 1, 6)",
    "least": 3,
    "most": 3
  },
  {
    "name": "signchanges",
    "call": "signchanges(expression, from, to, parts)",
    "topic": "Numerical methods",
    "about": "A table of values that shows where the zeros are.",
    "example": "signchanges(x^3 - 4x + 1, -3, 3, 6)",
    "least": 3,
    "most": 4
  },
  {
    "name": "cuts",
    "call": "cuts(from, to, length)",
    "topic": "Numerical methods",
    "about": "How often an interval has to be cut in half until it's short enough.",
    "example": "cuts(1, 2, 0.001)",
    "least": 3,
    "most": 3
  },
  {
    "name": "falseposition",
    "call": "falseposition(equation, from, to, times)",
    "topic": "Numerical methods",
    "about": "A zero between two ends, with the line from end to end.",
    "example": "falseposition(x^2 = 2, 1, 2)",
    "least": 3,
    "most": 4
  },
  {
    "name": "secant",
    "call": "secant(equation, start, start, times)",
    "topic": "Numerical methods",
    "about": "Newton's method without a derivative.",
    "example": "secant(x^2 = 2, 1, 2)",
    "least": 3,
    "most": 4
  },
  {
    "name": "safenewton",
    "call": "safenewton(equation, from, to, times)",
    "topic": "Numerical methods",
    "about": "Newton's method, with two ends that it can't leave.",
    "example": "safenewton(x^3 - 2x + 2, -3, 0)",
    "least": 3,
    "most": 4
  },
  {
    "name": "fixedpoint",
    "call": "fixedpoint(equation, start, times)",
    "topic": "Numerical methods",
    "about": "Puts what comes out in again, until nothing changes.",
    "example": "fixedpoint(x = cos(x), 1)",
    "least": 2,
    "most": 3
  },
  {
    "name": "settles",
    "call": "settles(expression, place)",
    "topic": "Numerical methods",
    "about": "Whether going round and round gets closer to a fixed point.",
    "example": "settles(cos(x), 0.739)",
    "least": 2,
    "most": 2
  },
  {
    "name": "speedup",
    "call": "speedup([numbers])",
    "topic": "Numerical methods",
    "about": "Guesses the goal from numbers that get closer to it: Aitken's trick.",
    "example": "speedup([1, 0.54, 0.858, 0.654])",
    "least": 1,
    "most": 1
  },
  {
    "name": "pace",
    "call": "pace([numbers], goal)",
    "topic": "Numerical methods",
    "about": "How fast numbers get closer to their goal: the order.",
    "example": "pace([1.5, 1.41667, 1.4142157], sqrt(2))",
    "least": 2,
    "most": 2
  },
  {
    "name": "deflate",
    "call": "deflate(polynomial, zero)",
    "topic": "Numerical methods",
    "about": "A polynomial without one of its zeros.",
    "example": "deflate(x^3 - 6x^2 + 11x - 6, 1)",
    "least": 2,
    "most": 2
  },
  {
    "name": "newtonsystem",
    "call": "newtonsystem((expressions), (start), times)",
    "topic": "Numerical methods",
    "about": "Newton's method for several equations at once.",
    "example": "newtonsystem((x^2 + y^2 - 4, x*y - 1), (2, 0.5))",
    "least": 2,
    "most": 3
  },
  {
    "name": "jacobi",
    "call": "jacobi(matrix, right side, times)",
    "topic": "Numerical methods",
    "about": "A linear system, round by round, with the numbers of the round before.",
    "example": "jacobi([[4, 1], [1, 3]], [9, 5])",
    "least": 2,
    "most": 3
  },
  {
    "name": "seidel",
    "call": "seidel(matrix, right side, times)",
    "topic": "Numerical methods",
    "about": "A linear system, round by round, with each new number used at once.",
    "example": "seidel([[4, 1], [1, 3]], [9, 5])",
    "least": 2,
    "most": 3
  },
  {
    "name": "dominant",
    "call": "dominant(matrix)",
    "topic": "Numerical methods",
    "about": "Whether the diagonal is strong enough for jacobi and seidel.",
    "example": "dominant([[4, 1], [1, 3]])",
    "least": 1,
    "most": 1
  },
  {
    "name": "between",
    "call": "between(point, point, place)",
    "topic": "Numerical methods",
    "about": "The value on the straight line between two points.",
    "example": "between([10, 50], [20, 80], 14)",
    "least": 3,
    "most": 3
  },
  {
    "name": "turns",
    "call": "turns(point, ...)",
    "topic": "Numerical methods",
    "about": "Lagrange's way to a polynomial through points: each point gets its turn.",
    "example": "turns([0, 1], [1, 3], [2, 2])",
    "least": 2,
    "most": 12
  },
  {
    "name": "divided",
    "call": "divided(point, ...)",
    "topic": "Numerical methods",
    "about": "Newton's way: the table of divided differences.",
    "example": "divided([0, 1], [1, 3], [2, 2])",
    "least": 2,
    "most": 12
  },
  {
    "name": "neville",
    "call": "neville(place, point, ...)",
    "topic": "Numerical methods",
    "about": "The value of the polynomial through points at one place, step by step.",
    "example": "neville(1.5, [0, 1], [1, 3], [2, 2])",
    "least": 3,
    "most": 13
  },
  {
    "name": "howoff",
    "call": "howoff(function, [places], place)",
    "topic": "Numerical methods",
    "about": "How far the polynomial through some points of a curve is from the curve.",
    "example": "howoff(sin(x), [0, 1, 2, 3], 1.5)",
    "least": 3,
    "most": 3
  },
  {
    "name": "chebyshev",
    "call": "chebyshev(number, from, to)",
    "topic": "Numerical methods",
    "about": "The best places for the points of a polynomial.",
    "example": "chebyshev(5, -1, 1)",
    "least": 3,
    "most": 3
  },
  {
    "name": "howclose",
    "call": "howclose(function, from, to, points)",
    "topic": "Numerical methods",
    "about": "Four curves through points of a function, and the largest error of each one.",
    "example": "howclose(1/(1 + 25x^2), -1, 1, 11)",
    "least": 4,
    "most": 4
  },
  {
    "name": "hermite",
    "call": "hermite(point, slope, point, slope)",
    "topic": "Numerical methods",
    "about": "The cubic through two points with two slopes.",
    "example": "hermite([0, 0], 1, [1, 2], 0)",
    "least": 4,
    "most": 4
  },
  {
    "name": "spline",
    "call": "spline(point, ...)",
    "topic": "Numerical methods",
    "about": "The natural cubic spline, piece by piece.",
    "example": "spline([0, 0], [1, 2], [2, 1], [3, 3])",
    "least": 2,
    "most": 12
  },
  {
    "name": "clamped",
    "call": "clamped(slope, slope, point, ...)",
    "topic": "Numerical methods",
    "about": "A cubic spline with given slopes at its ends.",
    "example": "clamped(0, 0, [0, 0], [1, 2], [2, 1])",
    "least": 4,
    "most": 14
  },
  {
    "name": "splineat",
    "call": "splineat(place, point, ...)",
    "topic": "Numerical methods",
    "about": "The height of the natural spline at one place.",
    "example": "splineat(1.5, [0, 0], [1, 2], [2, 1], [3, 3])",
    "least": 3,
    "most": 13
  },
  {
    "name": "bezier",
    "call": "bezier(point, ...)",
    "topic": "Numerical methods",
    "about": "The formulas of a Bézier curve.",
    "example": "bezier([0, 0], [1, 2], [3, 0])",
    "least": 2,
    "most": 6
  },
  {
    "name": "bezierat",
    "call": "bezierat(t, point, ...)",
    "topic": "Numerical methods",
    "about": "One point of a Bézier curve, line after line, and how to cut the curve there.",
    "example": "bezierat(1/2, [0, 0], [1, 2], [3, 0])",
    "least": 3,
    "most": 7
  },
  {
    "name": "leaveout",
    "call": "leaveout(point, ...)",
    "topic": "Numerical methods",
    "about": "Which degree guesses best what it hasn't seen.",
    "example": "leaveout([0, 1], [1, 2.8], [2, 5.1], [3, 7.2], [4, 8.9])",
    "least": 4,
    "most": 12
  },
  {
    "name": "bothsides",
    "call": "bothsides(function, place, step)",
    "topic": "Numerical methods",
    "about": "The slope from one step ahead, from one step back, and from both sides.",
    "example": "bothsides(sin(x), 1, 0.1)",
    "least": 3,
    "most": 3
  },
  {
    "name": "bendat",
    "call": "bendat(function, place, step)",
    "topic": "Numerical methods",
    "about": "The second derivative from three values.",
    "example": "bendat(sin(x), 1, 0.1)",
    "least": 3,
    "most": 3
  },
  {
    "name": "stencil",
    "call": "stencil([places], order)",
    "topic": "Numerical methods",
    "about": "How much each neighbor counts in a formula for a derivative.",
    "example": "stencil([-1, 0, 1], 2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "tableslope",
    "call": "tableslope(point, ...)",
    "topic": "Numerical methods",
    "about": "The slope at each point of a table.",
    "example": "tableslope([0, 1], [1, 3], [2, 4], [4, 5])",
    "least": 3,
    "most": 12
  },
  {
    "name": "beststep",
    "call": "beststep(noise, third derivative)",
    "topic": "Numerical methods",
    "about": "The best step for a slope if the values are a little wrong.",
    "example": "beststep(0.001, 1)",
    "least": 2,
    "most": 2
  },
  {
    "name": "richardson",
    "call": "richardson([values], order)",
    "topic": "Numerical methods",
    "about": "Values for a step, half of it and so on, mixed so that the errors cancel.",
    "example": "richardson([0.75, 0.6875], 2)",
    "least": 2,
    "most": 2
  },
  {
    "name": "tablearea",
    "call": "tablearea(point, ...)",
    "topic": "Numerical methods",
    "about": "The area under a table of values, also if the steps aren't even.",
    "example": "tablearea([0, 1], [1, 3], [2, 4], [4, 5])",
    "least": 2,
    "most": 12
  },
  {
    "name": "middles",
    "call": "middles(expression, from, to, pieces)",
    "topic": "Numerical methods",
    "about": "The area from flat strips that are as high as the curve in their middle.",
    "example": "middles(e^(-x^2), 0, 1, 4)",
    "least": 4,
    "most": 4
  },
  {
    "name": "romberg",
    "call": "romberg(expression, from, to, rounds)",
    "topic": "Numerical methods",
    "about": "Trapezoids with more and more pieces, and mixes in which the errors cancel.",
    "example": "romberg(e^(-x^2), 0, 1, 3)",
    "least": 4,
    "most": 4
  },
  {
    "name": "gausspoints",
    "call": "gausspoints(number)",
    "topic": "Numerical methods",
    "about": "Gauss's places and weights for an area from -1 to 1.",
    "example": "gausspoints(3)",
    "least": 1,
    "most": 1
  },
  {
    "name": "gaussarea",
    "call": "gaussarea(expression, from, to, places)",
    "topic": "Numerical methods",
    "about": "The area from a few heights at Gauss's places.",
    "example": "gaussarea(e^(-x^2), 0, 1, 3)",
    "least": 4,
    "most": 4
  },
  {
    "name": "adaptive",
    "call": "adaptive(expression, from, to, error)",
    "topic": "Numerical methods",
    "about": "The area with short pieces only where the curve is difficult.",
    "example": "adaptive(sqrt(x), 0, 1, 0.0001)",
    "least": 4,
    "most": 4
  },
  {
    "name": "exactfor",
    "call": "exactfor([places], [weights], from, to)",
    "topic": "Numerical methods",
    "about": "The largest degree for which a rule for areas is always right.",
    "example": "exactfor([0, 1, 2], [1/3, 4/3, 1/3], 0, 2)",
    "least": 4,
    "most": 4
  },
  {
    "name": "arearace",
    "call": "arearace(expression, from, to, heights)",
    "topic": "Numerical methods",
    "about": "Four rules for an area with the same number of heights, and the error of each one.",
    "example": "arearace(e^x, 0, 1, 5)",
    "least": 4,
    "most": 4
  },
  {
    "name": "darts",
    "call": "darts(expression, range, ..., number)",
    "topic": "Numerical methods",
    "about": "An integral over a box in up to six dimensions, from random points.",
    "example": "darts(x*y, (x, 0, 1), (y, 0, 2), 1000)",
    "least": 3,
    "most": 8
  },
  {
    "name": "heun",
    "call": "heun(equation, start, end, steps)",
    "topic": "Numerical methods",
    "about": "Steps along the mean of the slope here and the slope ahead.",
    "example": "heun(y' = x + y, y(0) = 1, 1, 4)",
    "least": 4,
    "most": 4
  },
  {
    "name": "midstep",
    "call": "midstep(equation, start, end, steps)",
    "topic": "Numerical methods",
    "about": "Steps along the slope in their middle.",
    "example": "midstep(y' = x + y, y(0) = 1, 1, 4)",
    "least": 4,
    "most": 4
  },
  {
    "name": "rungekutta",
    "call": "rungekutta(equation, start, end, steps)",
    "topic": "Numerical methods",
    "about": "Steps with four looks at the slope, with a table of all looks.",
    "example": "rungekutta(y' = x + y, y(0) = 1, 1, 4)",
    "least": 4,
    "most": 4
  },
  {
    "name": "backward",
    "call": "backward(equation, start, end, steps)",
    "topic": "Numerical methods",
    "about": "Euler's steps with the slope at their end, for stiff equations.",
    "example": "backward(y' = -10y, y(0) = 1, 1, 4)",
    "least": 4,
    "most": 4
  },
  {
    "name": "steprace",
    "call": "steprace(equation, start, end, looks)",
    "topic": "Numerical methods",
    "about": "Four ways to make steps, with the same number of looks at the slope.",
    "example": "steprace(y' = x + y, y(0) = 1, 1, 8)",
    "least": 4,
    "most": 4
  },
  {
    "name": "stepfit",
    "call": "stepfit(equation, start, end, error)",
    "topic": "Numerical methods",
    "about": "Steps that are short only where the slope changes quickly.",
    "example": "stepfit(y' = x + y, y(0) = 1, 1, 0.01)",
    "least": 4,
    "most": 4
  },
  {
    "name": "onestep",
    "call": "onestep(step * number)",
    "topic": "Numerical methods",
    "about": "By what each method multiplies y in one step of y' = k*y.",
    "example": "onestep(-2.5)",
    "least": 1,
    "most": 1
  },
  {
    "name": "simulate",
    "call": "simulate([rules], (letter, start), ..., time, steps)",
    "topic": "Numerical methods",
    "about": "Several letters that change together. Each one has a rule for how fast it changes.",
    "example": "simulate([v, -x], (x, 1), (v, 0), 10, 100)",
    "least": 4,
    "most": 7
  },
  {
    "name": "tinypush",
    "call": "tinypush([rules], (letter, start), ..., push, time, steps)",
    "topic": "Numerical methods",
    "about": "The same motion twice, with a tiny difference at the start.",
    "example": "tinypush([v, -sin(x)], (x, 1), (v, 0), 0.001, 10, 100)",
    "least": 5,
    "most": 8
  },
  {
    "name": "leapfrog",
    "call": "leapfrog(push, (letter, place, speed), time, steps)",
    "topic": "Numerical methods",
    "about": "Place and speed of a thing that's pushed, without losing energy.",
    "example": "leapfrog(-x, (x, 1, 0), 10, 100)",
    "least": 4,
    "most": 4
  },
  {
    "name": "energyrace",
    "call": "energyrace(push, (letter, place, speed), time, steps)",
    "topic": "Numerical methods",
    "about": "Four ways to simulate the same motion, and what they do to the energy.",
    "example": "energyrace(-x, (x, 1, 0), 10, 100)",
    "least": 4,
    "most": 4
  },
  {
    "name": "orbit",
    "call": "orbit([x, y], [speeds], pull, time, steps)",
    "topic": "Numerical methods",
    "about": "The way of a planet around a sun in the middle.",
    "example": "orbit([1, 0], [0, 1.2], 1, 10, 200)",
    "least": 5,
    "most": 5
  },
  {
    "name": "pendulum",
    "call": "pendulum(angle, length)",
    "topic": "Numerical methods",
    "about": "How long a pendulum takes for one swing, also from a large angle.",
    "example": "pendulum(pi/3, 1)",
    "least": 2,
    "most": 2
  },
  {
    "name": "epidemic",
    "call": "epidemic(meetings, healing, ill, days)",
    "topic": "Numerical methods",
    "about": "Healthy, ill and recovered people, day by day.",
    "example": "epidemic(0.4, 0.1, 0.001, 100)",
    "least": 4,
    "most": 4
  },
  {
    "name": "heatrod",
    "call": "heatrod([temperatures], share, steps)",
    "topic": "Numerical methods",
    "about": "Heat creeps along a rod whose ends stay as they are.",
    "example": "heatrod([100, 0, 0, 0, 20], 1/4, 10)",
    "least": 3,
    "most": 3
  }
];
