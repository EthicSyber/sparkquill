# Math in questions and lessons

SparkQuill can show formulas, mark an answer as math, draw graphs people can move, and work out problems with every step. All of it runs in the browser and in Python, with nothing to install and nothing sent anywhere.

Want to try it first? Open the [math tools](https://ethicsyber.github.io/sparkquill/math.html), or run `sparkquill math "2x + 3 = 11"`.

## Show a formula

Put math between `` $` `` and `` `$ ``, the way GitHub does. It works in a question's text, choices, explanation and briefing, and in lessons and docs:

```text
What is $`\frac{1}{2} + \frac{1}{3}`$?
```

becomes: What is $`\frac{1}{2} + \frac{1}{3}`$?

In a question, a formula with a paragraph to itself is larger and stands in the middle. In a lesson, use a block with the label `math`:

````text
```math
x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
```
````

```math
x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
```

The notation is LaTeX, the part of it you need for school and university math:

| You write | You get |
|---|---|
| `x^2`, `x_1`, `x^{10}` | $`x^2`$, $`x_1`$, $`x^{10}`$ |
| `\dfrac{x + 1}{x - 2}` | $`\dfrac{x + 1}{x - 2}`$, a fraction that stays large in a line of text |
| `\frac{a}{b}`, `\sqrt{x}`, `\sqrt[3]{x}` | $`\frac{a}{b}`$, $`\sqrt{x}`$, $`\sqrt[3]{x}`$ |
| `3 \cdot 4`, `\div`, `\pm`, `\le`, `\ge`, `\ne`, `\approx` | $`3 \cdot 4`$, $`\div`$, $`\pm`$, $`\le`$, $`\ge`$, $`\ne`$, $`\approx`$ |
| `\pi`, `\theta`, `\Delta`, `\infty`, `90^\circ` | $`\pi`$, $`\theta`$, $`\Delta`$, $`\infty`$, $`90^\circ`$ |
| `\sin x`, `\log_2 8`, `\lim_{x \to 0} f(x)` | $`\sin x`$, $`\log_2 8`$, $`\lim_{x \to 0} f(x)`$ |
| `\sum_{k=1}^{n} k`, `\int_0^1 x\,dx` | $`\sum_{k=1}^{n} k`$, $`\int_0^1 x\,dx`$ |
| `\vec{v}`, `\overline{AB}`, `\mathbb{R}`, `\mathcal{P}` | $`\vec{v}`$, $`\overline{AB}`$, $`\mathbb{R}`$, $`\mathcal{P}`$ |
| `17 \bmod 5`, `a \equiv b \pmod n`, `a \not\equiv b`, `a \mathrel{R} b` | $`17 \bmod 5`$, $`a \equiv b \pmod n`$, $`a \not\equiv b`$, $`a \mathrel{R} b`$ |
| `\square + 3 = 8`, `4 \times 6` | $`\square + 3 = 8`$, $`4 \times 6`$ |
| `\in`, `\cup`, `\land`, `\to`, `\iff` | $`\in`$, $`\cup`$, $`\land`$, $`\to`$, $`\iff`$ |
| `x = 1 \text{ or } x = 2` | $`x = 1 \text{ or } x = 2`$ |
| `\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}` | $`\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}`$ |
| `\begin{cases} x + y = 1 \\ x - y = 3 \end{cases}` | $`\begin{cases} x + y = 1 \\ x - y = 3 \end{cases}`$ |

`\begin{aligned}` lines up steps at each `&`. A command SparkQuill doesn't know is an error, so a typing mistake can't reach your readers. In the terminal a formula turns into plain text, such as `x² + 1/2`.

## Mark an answer as math

A [typed answer](SCHEMA.md#typed-answers-type-command) with `"match": "math"` is compared by its value, not by its letters:

```json
{
  "id": "q3",
  "type": "command",
  "prompt": "Solve for x.\n\n$`2x + 3 = 11`$",
  "accept": ["x = 4"],
  "match": "math",
  "explanation": "Subtract $`3`$ from both sides, then divide by $`2`$."
}
```

One accepted answer is enough. These all count as the same:

| The answer | Also right |
|---|---|
| `1/2` | `0.5`, `2/4`, `50%` |
| `x + 3` | `3 + x`, `(2x + 6)/2` |
| `x = 4` | `4` |
| `2x + 1` | `f(x) = 2x + 1` |
| `x = 2 or x = 3` | `3, 2` |
| `x > 3` | `3 < x` |
| `x = 2, y = 3` | `(2, 3)`, `y = 3, x = 2` |
| `2sqrt(2)` | `sqrt(8)`, `2√2` |

When the point of the question is how the answer is written, add `form`:

| `form` | The answer has to be |
|---|---|
| `any` | anything equal. This is the default |
| `simplest` | in simplest form, so `2/4`, `x^-2` and `sqrt(8)` aren't finished |
| `expanded` | multiplied out |
| `factored` | factored all the way |
| `scientific` | in scientific notation, such as `4.2*10^-4` |
| `split` | taken apart. For logarithms, `ln(x^2*y)` isn't finished, and `2ln(x) + ln(y)` is. For sines and cosines, `sin(x)^2` isn't finished, and `(1 - cos(2x))/2` is. For fractions, `(5x - 1)/(x^2 - 1)` isn't finished, and `2/(x - 1) + 3/(x + 1)` is |
| `joined` | a single logarithm, or a single function of an angle with a number in front: `3sin(2x)`, not `6sin(x)*cos(x)` |
| `general` | every antiderivative at once, with `+ C`. `x^2 + 3` is told that `+ C` is missing, and any letter works for the constant. `ln(5x) + k` counts as `ln(x) + C`, because both have the same slope |
| `inside` | a statement of logic without arrows, and with "not" only right in front of a letter. `not (p and q)` isn't finished, and `not p or not q` is |

Somebody who types the right value in the wrong form is told so and can go on from there. In an exam it counts as wrong. For rounded answers, `"tolerance": 0.01` accepts a number that is at most that far off.

An answer can also be a statement of logic, such as `p and not q -> r`. It's compared by its truth table, so `q or p` counts for `p or q`.

It can be a set, too, such as `{1, 3}`, `{(1, a), (2, b)}` or `{{1}, {2, 3}}`. The order doesn't count, and `{}` is the empty set.

What people can type: `3/4`, `1 1/2`, `0.75`, `x^2` or `x²`, `sqrt(2)` or `√2`, `pi`, `2x`, `4.2x10^-4`, `|x|`, `sin(x)`, `<=`, `or`, `no solution`. The page shows how the text is read while they type. Something that can't be read as math doesn't count as an answer: they get a note and another try.

In the [deck builder](https://ethicsyber.github.io/sparkquill/builder.html), add a **Typed answer** and set **Matching** to **Math**.

## Draw a graph

A graph is a few lines of text: in a question's `graph` field (**Graph or shape** in the builder), or in a lesson in a block with the label `graph`.

```text
alt: The line y = mx + b, with a slope and a starting height you can change.
x: -5..5
y: -5..5
slider m = 1 (-3..3 step 0.5)
slider b = 0 (-4..4 step 0.5)
y = m*x + b
point (0, b) "start"
show "Slope" = m
```

```graph
alt: The line y = mx + b, with a slope and a starting height you can change.
x: -5..5
y: -5..5
slider m = 1 (-3..3 step 0.5)
slider b = 0 (-4..4 step 0.5)
y = m*x + b
point (0, b) "start"
show "Slope" = m
```

`alt` is the only line every graph needs. It says in words what the graph shows, for screen readers, for the terminal and for anyone without scripts. Give the numbers a question needs, but not its answer.

**Settings**

| Line | What it does |
|---|---|
| `title: Two lines` | A heading above the graph |
| `x: -5..5`, `y: 0..100` | The part you see. Without them, -10 to 10 |
| `number line: -5..5` | One line of numbers instead of two axes, for `mark` |
| `size: equal` | The same scale on both axes, so that a circle is round |
| `grid: none` | No axes and no grid, for shapes. The scale is equal, and names go on the outer side of the shape |
| `grid: polar` | Circles around the origin and rays every 30° instead of squares, for polar coordinates. The scale is equal |
| `xstep: pi/2`, `ystep: 10` | How far the grid lines are apart. `xstep: 1/4` writes fractions below the axis, and `xstep: 0.25` decimals |
| `view: 35, 25` | A drawing in space, seen from 35° to the side and 25° above. See below |

**Things to move**

| Line | What it does |
|---|---|
| `slider m = 1 (-3..3 step 0.5)` | A slider for a small letter other than x, y, t, e and i |
| `drag A = (1, 2) step 0.5` | A point to drag, or to move with the arrow keys. Its places are `A_x` and `A_y` |

**Things to draw**

| Line | What it does |
|---|---|
| `y = x^2 for 0..3` | A function, here only from 0 to 3 |
| `x = 2` | An upright line |
| `y < 2x`, `y >= x^2`, `x > 1` | The part of the plane where that is true |
| `mark x > 2`, `mark -1 <= x < 3`, `mark x < 0 or x = 4` | Part of a number line. A filled end counts, a hollow one doesn't |
| `area x^2 for 0..2` | The area between a function and the x-axis |
| `curve (cos(t), sin(t)) for t in 0..2pi` | A curve given by two functions |
| `r = 1 + cos(t)`, `r = t/2 for t in 0..4pi` | A polar curve: how far from the origin it is at the angle t. Without an end, t goes from 0 to 2pi |
| `point C = (A_x, 3)` | A point. The name is optional |
| `hollow point (2, 1)` | A point that doesn't belong to the graph, such as the end of a piece |
| `slopes x - y` | A slope field: a short stroke at many places, here for y' = x - y |
| `follow x - y from (0, 1)`, `follow x - y from A` | The solution of y' = x - y through a point. With a point you can drag, the curve moves along |
| `dots 3, 4, 4, 7` | One dot for each value, stacked over a number line |
| `boxplot 3, 4, 4, 7, 9 at 1 "name"` | A box plot at a height, here 1. Outliers get dots of their own |
| `histogram 3, 4, 4, 7 by 2` | Bars that count how many values are in each group, here with groups of 2 |
| `bars 12, 7, 4 "bus, bike, walk"` | A bar chart with a word below each bar |
| `tries 1/6 for 500 from 3 "share"` | A long run: the share of hits after each try, with the chance 1/6. The last number is the luck, and it can be a slider |
| `binomial 10, 1/2`, `geometric 1/6`, `poisson 3` | Bars for the chance of each whole number: hits in 10 tries, the try with the first hit, and events if 3 come on average |
| `bell 170, 8` | A bell curve with this mean and this standard deviation. It fits on top of the bars |
| `binomial 10, 1/2 from 4 to 6 "middle"` | The same, but only this part is filled, and its chance is shown below the graph. It works for all four |
| `student 9` | A t curve with 9 degrees of freedom. `from 0 to 2` works here, too |
| `chisquare 3` | The chi-squared curve with 3 degrees of freedom. `from 7.81 to 60` fills the part to the right of 7.81 |
| `means 170, 2 for 1000 from k` | Bars for the means of 1000 random samples, if the true mean is 170 and the standard error 2. The last number is the luck, so a slider draws new samples |
| `nets 170, 2, 1.96 for 20 from k "caught"` | An interval of 1.96 standard errors to each side, around each of 20 random means, on the heights 1 to 20. The ones that miss 170 are thick and in another color. With a label, the number that caught it is shown below the graph |
| `scatter (1, 2) (2, 4) A` | Pairs of numbers as dots, up to 60. Points that you drag can be among them |
| `fit (1, 2) (2, 4) A "r"` | The line that fits these points best. With a label, the correlation is shown below the graph |
| `gaps 2x + 1 to (1, 2) (2, 6) A "sum"` | A stroke from each point straight up or down to the line. With a label, the sum of the squares of these gaps is shown below the graph |
| `segment A B`, `line A B`, `vector A B` | Between two points: names, or places such as `(1, 2)` |
| `lattice (2, 1) (-1, 1)` | The grid that two arrows from the origin make, with a line for each whole step. Parallel arrows make a single line. The arrows can be points to drag |
| `levels x^2 + 4y^2 at 1, 4, 8` | The level curves of a function of x and y, each with its height |
| `arrows (2x, 8y)` | A field of arrows, one at each place. Their lengths fit into the grid, and only compare with each other |
| `flag (2, 1) (-1, 1) "after"` | A small flag on a grid with these two arrows, so you see what a matrix with these columns does with a picture. `flag (1, 0) (0, 1)` is the flag itself, and `dashed` in front draws it dashed. `at (4, 1)` before the label moves it to another place |
| `venn A and not B` | Two sets as circles in a frame, with the part filled where this is true. With a `C` in it, or with `of 3` at the end, there are three circles. `venn of 2` fills nothing. The size is fixed: A alone is at `(-1.7, 0)` for two sets and at `(-1.6, 1.1)` for three, and `text` puts words there |
| `polygon A B C` | A shape with 3 to 12 corners |
| `ray A B` | From A through B and on without end |
| `angle A B C` | The mark of the angle at B: an arc, or a small square for a right angle. `angle 2 A B C` has two arcs |
| `equal A B`, `equal 2 A B` | One, two or three short strokes across a side. Sides with the same strokes are equally long |
| `parallel A B`, `parallel 2 A B` | One, two or three arrow heads along a side. Sides with the same arrow heads are parallel |
| `dashed segment A B` | A line that is hidden, or only there to help. `line`, `ray`, `curve` and `flag` can be dashed, too |
| `circle A 2` | A circle with its middle and its radius |
| `text (1, 1) "words"` | Words at a place |
| `show "Area" = area(A, B, C)` | A value below the graph. `dist(A, B)` and `angle(A, B, C)`, in degrees, work too |

**Drawings in space**

A line `view: 35, 25` turns the graph into a drawing in space. It has to come before the points. If you put a slider into it, as in `view: a, 25`, the reader can turn the drawing. A third number changes how tall it is: `view: a, 25, 0.3` is for a mountain that's much higher than it's wide. Now points, segments, arrows, polygons, curves and texts have three coordinates, and there are two more lines:

| Line | What it does |
|---|---|
| `surface x^2 - y^2 for x in -2..2, y in -2..2` | The surface z = x^2 - y^2 above a part of the ground. The second range can use the first letter: `y in 0..x` |
| `surface (cos(u)*sin(v), sin(u)*sin(v), cos(v)) for u in 0..2pi, v in 0..pi` | A surface that's given by three functions of two letters, here a sphere |
| `axes 3`, `axes 3, 3, 5` | The three axes, all with this length, or each with its own |

A number line, for inequalities:

```text
alt: A number line. The part from -1 to 3 is marked, with a filled end at -1 and a hollow end at 3.
number line: -5..5
mark -1 <= x < 3
```

```graph
alt: A number line. The part from -1 to 3 is marked, with a filled end at -1 and a hollow end at 3.
number line: -5..5
mark -1 <= x < 3
```

Data, with a value you can move. In a formula, `mean(...)`, `median(...)` and `pstdev(...)` take a list. `y: -0.8..1.6` makes room above a number line:

```text
alt: Five dots on a number line. The last one can be moved, and the mean moves with it.
number line: 0..12
y: -0.8..1.6
drag A = (9, 0) step 1
dots 2, 3, 5, 6, A_x
show "mean" = mean(2, 3, 5, 6, A_x)
show "median" = median(2, 3, 5, 6, A_x)
```

```graph
alt: Five dots on a number line. The last one can be moved, and the mean moves with it.
number line: 0..12
y: -0.8..1.6
drag A = (9, 0) step 1
dots 2, 3, 5, 6, A_x
show "mean" = mean(2, 3, 5, 6, A_x)
show "median" = median(2, 3, 5, 6, A_x)
```

Put a label in quotes at the end of any line that draws something. A line that starts with `#` is a note to yourself. One graph can have 40 lines, 6 sliders and 3,000 characters.

## Let SparkQuill do the math

The [math tools](https://ethicsyber.github.io/sparkquill/math.html) page works out one line at a time and shows the steps. The same tools are in the terminal and in Python:

```console
$ sparkquill math "x^2 - 5x + 6 = 0"
$ sparkquill math "integrate(x*e^x)"
$ sparkquill math
```

The last one lists every tool, by subject:

- **Numbers and algebra**: fractions, roots, factoring, equations, functions, absolute values, inequalities such as `-3 <= 2x + 1 < 7` and `x < 1 or x > 4`, systems
- **Geometry and trigonometry**: distances, lines, triangles, polygons, complex numbers
- **Calculus**: derivatives, integrals, limits, series, differential equations
- **Linear algebra**: determinants, inverses, eigenvalues, vectors and their mixes
- **Statistics and probability**: averages, spread, regression, distributions
- **Number theory, logic, sets and abstract algebra**

A line can define functions first. Give them the names f, g or h, and put a comma before the question:

```console
$ sparkquill math "f(x) = 2x + 1, f(3)"
$ sparkquill math "f(x) = x^2, g(x) = x + 1, f(g(x))"
$ sparkquill math "f(x) = 2x + 1, f(x) = 7"
$ sparkquill math "f(x) = 2x + 1, f^-1(7)"
```

`domain(sqrt(x - 2)/(x - 5))` finds the numbers you can put in, `parity(x^3 - 4x)` says whether a function is even or odd, `rate(x^2, 1, 4)` is the average rate of change, and `inverse(2x + 3)` undoes a function.

The letter `i` is the number with `i^2 = -1`. You can calculate with it, as in `(3 + 2i)(1 - 4i)`. `solve` looks for real solutions. `zeros(x^2 - 4x + 13)` finds the complex ones, too, and says which of them count more than once. For a fraction of two polynomials, `asymptotes((x^2 - 9)/(x^2 + 5x + 6))` finds the lines that the graph gets close to, and the holes in it. It works for `2^x - 3` and `ln(x + 1)`, too.

For logarithms, `log(8, 2)`, `log_2(8)` and `log2(8)` have the base 2, `log(8)` has the base 10, and `ln(8)` the base `e`. `splitlogs(ln(x^2/y))` takes a logarithm apart, and `joinlogs(2ln(x) - ln(y))` puts them together.

`unitcircle(210°)` shows where an angle ends on the unit circle, with its quadrant, its reference angle, and its sine, cosine and tangent. `coterminal(765°)`, `quadrant(200°)` and `reference(5pi/6)` answer one of those questions. An angle without the degree sign is in radians. You can write `30°` or `30 deg`. `degrees(3pi/4)` and `radians(150)` change the unit.

`wave(3sin(2x - pi/2) + 1)` takes a wave apart: how high it goes, how long it is, how far it is moved, and the line in its middle. It works for `tan`, `cot`, `sec` and `csc`, too. `amplitude`, `period` and `midline` answer one question each, `period` for any sum as well: `period(sin(2x) + cos(3x))` is `2pi`. Waves with the same period count as one, so `amplitude(3sin(x) + 4cos(x))` is `5`, and `period(sin(x)^2)` is `pi`. `asymptotes(tan(2x))` finds the lines a graph never crosses.

`verify(tan(x)^2 + 1 = sec(x)^2)` finds out whether an equation is true for every value. If it is, you see the proof, and if not, a place where the two sides are different. `expandtrig(sin(x + y))` takes sums and multiples of angles apart, `jointrig(sin(x)*cos(x))` turns products into sums, and `onewave(3sin(x) + 4cos(x))` makes one wave out of two.

An equation with sines, cosines or tangents has either no solution or one again and again, so the answer has an `n` in it, which stands for any whole number: `solve(sin(x) = 1/2)` is `x = 2pi*n + pi/6 or x = 2pi*n + 5pi/6`. Give a range to get plain numbers: `solve(sin(2x) = cos(x), 0 <= x < 2pi)`. For degrees, write `solve(sin(x°) = 1/2, 0 <= x < 360)`. Inequalities such as `solve(2sin(x) > 1, 0 <= x < 2pi)` work the same way. `sin(acos(3/5))` and `cos(asin(x))` are worked out without an angle.

`triangle(a = 5, b = 7, C = 60°)` works out a whole triangle from any three of its parts: the sides `a`, `b`, `c` and the angles `A`, `B`, `C` across from them. You see the law it uses, and if two triangles have these parts, as with `triangle(a = 6, b = 8, A = 35°)`, you get both. Three plain numbers are the three sides: `triangle(5, 6, 7)`. `circumradius(5, 6, 7)` and `inradius(5, 6, 7)` are the circles around and inside.

`polar(1 + i)` gives the size and the angle of a complex number or the polar coordinates of a point, such as `polar([-3, 4])`, and `frompolar(2, 60°)` goes back. `demoivre(1 + i, 10)` takes a power by multiplying the angle, and `roots(8i, 3)` finds all three cube roots. `z^3 = 8i` gives the same ones. For vectors, `|[3, 4]|` is the length, and `dot`, `angle`, `unit` and `proj` show their steps.

`conic(4x^2 + 9y^2 = 36)` names a circle, an ellipse, a parabola or a hyperbola, writes it in standard form with all the steps, and lists its center, vertices, foci and asymptotes. Turned curves such as `x*y = 4` work, too. `conic((0, 1), y = -1, 1)` builds a curve from a focus, a directrix and the ratio of the distances. `solve(x*y = 12, x^2 + y^2 = 25)` finds every point where two of these curves meet.

`eliminate(x = 2t + 1, y = t^2)` gets rid of the clock in a moving point and leaves one equation in x and y. It says so when only a part of that curve is drawn.

Points and arrows can have three coordinates. `dist((1, 2, 3), (3, 5, 9))` and `area` of three points work as in the plane, `line((1, 2, 3), (3, 2, 7))` gives a line in space, and `cross([1, 2, 3], [4, 5, 6])` shows its steps. `plane((1, 0, 0), (0, 2, 0), (0, 0, 3))` finds the plane through three points, and `plane((2, 1, 3), [4, 5, 2])` the one with a normal. `sphere(x^2 + y^2 + z^2 - 2x + 4z = 4)` finds the center and the radius, and `dist((5, 4, 6), 2x + 2y + z = 9)` measures how far a point is from a plane.

`gauss(x + y + z = 6, x - y = 1, y + 2z = 8)` solves a system with row moves and shows the table after each one. `augmented` only writes down the table, and `cramer` uses determinants. `matmul([[1, 2], [3, 4]], [[5, 6], [7, 8]])` shows how each entry of a product comes about, and `det` and `inv` show their steps, too.

`apart((5x - 1)/(x^2 - 1))` takes a fraction apart into partial fractions, and `together` goes back.

`limit((x^2 - 4)/(x - 2), x, 2)` shows how the zeros cancel, and `limit((x + 1)/(x - 2), x, 2, left)` looks from one side only. When there is no limit, the message says what happens on each side. `near(sin(x)/x, 0)` makes a table of the values close to 0. `near((2x + 1)/x, inf)` does it for far out. `bisect(x^2 - 2, 1, 2)` closes in on a zero between 1 and 2.

`diffquotient(x^2)` finds the slope at every place from the difference quotient, and `diffquotient(x^2, 3)` at one place. `rectangles(x^2, 0, 3, 6)` adds up 6 rectangles under a curve. A `left`, `right` or `middle` at the end says where the heights come from, and with `n` for the number, you get a formula.

`diff(x^2*sin(x))` takes a derivative and names each rule on the way. `diff(x^5, x, 2)` takes the second one. `implicit(x^2 + y^2 = 25)` finds the slope of a curve that isn't a function, and with a point at the end, it gives the number: `implicit(x^2 + y^2 = 25, (3, 4))`. `tangent` and `normal` give the lines along and across a curve: `tangent(x^2, 3)`, `tangent(x^2 + y^2 = 25, (3, 4))`, `normal(x^2, 1)`. `logdiff(x^x)` takes the logarithm first.

The shape of a curve comes from its derivatives. `climbs(x^3 - 3x)` says where it goes up, `bends(x^3 - 3x)` where the bend changes, and `extremes(x^3 - 3x)` where the hills and valleys are, each with a table of signs or values. With two ends, `extremes(x^3 - 3x, -3, 2)` gives the smallest and the largest value between them. `sketch(x^2/(x - 1))` goes through all of it: domain, zeros, symmetry, asymptotes, hills, valleys and inflection points.

Four tools use tangents. `meanvalue(x^3, 0, 2)` finds the place with the average slope, `linearize(sqrt(x), 4, 4.1)` estimates a value, `newton(x^2 - 2, 1)` slides down to a zero step by step, and `lhopital((1 - cos(x))/x^2, x, 0)` takes the derivatives of top and bottom until a limit gives in.

`integrate(x*e^x)` finds an antiderivative, `integrate(x^2, 0, 3)` works out an area, and both explain each step. Add the letter if there's more than one: `integrate(a*x^2, x, 0, 3)`. When no formula exists, `nint(e^(-x^2), 0, 1)` gives a decimal. `usub(2x*cos(x^2), x^2)` substitutes the part you choose, and changes the limits if you add them. `fromslope(2x, 1, 5)` finds the function with the slope 2x and the value 5 at 1, and `diffint(cos(t^3), t, 0, x^2)` takes the derivative of an integral with x in its limits. `areabetween(x + 2, x^2)` finds the crossings and adds up the areas between them, and `avgvalue(x^2, 0, 3)` gives the average height.

`byparts(x*e^x, x)` integrates by parts and takes the derivative of the part you choose. `trapezoid(x^2, 0, 3, 6)` and `simpson(e^(-x^2), 0, 1, 4)` find an area from a few heights, here with 6 and 4 pieces, and say how far off they are. `volume(sqrt(x), 0, 4)` spins the area under a curve around the x-axis, and `volume(x, x^2)` the area between two curves. `shells(x^2, 0, 2)` spins it around the y-axis. `arclength(x^(3/2), 0, 4)` measures a curve, and `arclength(cos(t), sin(t), 0, 2pi)` one that is given by two functions of t. `surface(sqrt(x), 0, 2)` finds the outside of a solid, `centroid(4 - x^2, 0)` the point where a flat shape balances, and `polararea(1 + cos(t), 0, 2pi)` the area inside a curve in polar coordinates.

`sequence(2, 5, 8, 11)` finds the rule behind a row of numbers, `terms(3n - 1, n, 1, 6)` lists the numbers of a rule, and `iterate(2a + 1, a, 1, 6)` uses a rule again and again on its own result. A sum can end at a number, at a letter or never: `sum(2k + 1, k, 1, 20)`, `sum(k^2, k, 1, n)` and `sum(1/2^k, k, 1, inf)`. `pascal(5)` is a row of Pascal's triangle.

A sum without an end can have an exact value: `sum(1/n^2, n, 1, inf)` is `pi^2/6`, and `sum(x^n/n!, n, 0, inf)` is `e^x`. `converges((-1)^n/n)` says whether a series settles, with the test that shows it, and whether it needs its signs for that. A number at the end says where the sum starts: `converges(1/(n*ln(n)), n, 2)`. `partialsums(1/n^2, n, 1, 10)` lists the first sums. `interval((x - 2)^n/(n*3^n), n, x)` finds the x for which a power series settles, and checks both ends.

`taylor(cos(x), 0, 4)` builds the Taylor polynomial at 0 with the degree 4 from a table of derivatives, and `taylorerror(sin(x), 0, 5, 1)` says how far it is off at 1, and how far it can be. `powerseries(x*e^(-x^2))` writes a function as a sum without an end, and `powerseries(ln(x), 1)` does it around 1.

An equation with `y'` or `y''` in it is a differential equation, and you can simply type it: `y' = 2x*y` gives every solution, with the constant C, and `y' = 2x*y, y(0) = 3` the one through that point. Equations with two derivatives need two facts: `y'' + 4y = 0, y(0) = 1, y'(0) = 2`. You can write `dy/dx` instead of `y'`, and use other letters, as in `P' = 0.4P*(1 - P/500), P(0) = 50`. `issolution(y = 5/x, x*y' + y = 0)` puts a function in and compares both sides. `rests(y' = y*(3 - y))` finds the places where nothing changes, and says which are stable. `euler(y' = x + y, y(0) = 1, 1, 4)` goes to x = 1 in 4 steps and shows the table, and `ode(x + y, (0, 1), 1)` does it with the better method of Runge and Kutta. That works for equations without a formula, too.

`combine([2, -1], [[1, 2], [3, 0]])` mixes vectors: first the numbers, then a list of the vectors. `weights([7, 4], [[1, 2], [3, 0]])` goes the other way and finds the numbers for a goal, or says why there are none. `independent([1, 2, 3], [4, 5, 6], [7, 8, 9])` tests if each vector brings something new, and `relation` finds the numbers that mix the zero vector. `norm`, `dist`, `dot` and `angle` work with any number of components, and `cosine([1, 1, 0], [3, 2, 0])` compares directions. For vectors with two numbers, the math page draws the arrows.

`use([[3, 2], [2, 1], [1, 3]], [4, 5])` shows a matrix times a vector as a mix of its columns. `sends([[1, 1], [1, -1]], [[3, 1], [1, 5]])` finds the matrix that takes each vector of the first list to the one at the same place in the second list. `turn(60°)`, `mirror([2, 1])` and `shadow([2, 1])` build the matrix for a turn, for the mirror in the line along a vector, and for the shadow on that line. `turn(90°, z)` turns in space, around the x-, y- or z-axis. `shift([2, 1])` slides, with one more row and column, so that `shift([2, 1])*turn(90°, z)*shift([-2, -1])` turns around a point. `lu([[2, 1], [6, 8]])` takes a matrix apart into two triangles and says which rows it had to swap. For a matrix with two rows and two columns, the math page draws what it does with a flag, and for `det`, what becomes of the unit square.

`nullspace([[1, 2, 1, 4], [1, 2, 2, 7]])` finds everything that a matrix sends to zero, and `nullity` counts these directions. `colspace` keeps the columns that are needed for everything that can come out, and `rowspace` does the same for the rows. `basis([1, 1, 0], [0, 1, 1], [1, 2, 1])` says which vectors of a list you need. `coords([4, 7], [[2, 1], [-1, 2]])` measures a vector along your own directions, and `inbasis([[4, 1], [2, 3]], [[1, 1], [1, -2]])` writes the same machine in another basis. `cr` splits a matrix into the columns that it needs and the way to mix them. `interpolate([0, 1], [1, 2], [2, 7])` finds the polynomial of the lowest degree through all the points.

`onto([4, 0, -1], [[1, 1, 0], [1, -1, 1]])` finds the point in the span of some vectors that's nearest to another one, and `perp([1, 0, 2], [0, 1, -3])` finds everything that's perpendicular to them. `straighten([1, 1, 0], [2, 0, 1])` gives a basis right angles, and `orthonormal` also makes each vector one step long. `projector([1, 2])` builds the matrix that drops everything onto a span, `flip([1, -2])` builds the mirror that this arrow sticks out of, and `qr([[3, 1], [4, 3]])` splits a matrix into straight columns and a triangle.

If a system has no exact answer, `leastsquares([[1, 0], [0, 1], [1, 1]], [10, 20, 33])` finds the best one. If it has many, `shortest([[1, 2, 2]], [9])` finds the shortest. `polyfit(1, [0, 1], [1, 3], [2, 4], [3, 4])` fits a line to points, and a larger first number fits a curve of this degree.

`eigen([[2, 1], [1, 2]])` finds the directions that a matrix only stretches, and by how much. `diagonalize([[1, 1], [-2, 4]])` writes it as `P·D·P^-1`, and `spectral([[6, 2], [2, 3]])` does that for a symmetric matrix with directions at right angles. `matpower([[0, 2], [1, 1]], n)` is a formula for any number of steps, `steady([[0.9, 0.2], [0.1, 0.8]])` finds where shares settle down, and `powermethod([[4, 1], [2, 3]], [1, 0], 10)` finds the largest eigenvalue by multiplying. `dsystem([[-2, 1], [1, -2]], [10, 0])` solves linked differential equations from this start, and `quadform(5x^2 + 4x*y + 2y^2)` says whether a surface is a bowl, a dome or a saddle.

`svd([[3, 0], [4, 5]])` takes apart any matrix, also one that isn't square. `lowrank([[3, 0], [4, 5]], 1)` finds the best matrix of rank 1 and says how much it keeps, and `pca([1, 1], [2, 3], [3, 2], [4, 4])` finds the widest direction of some points.

`p -> (q or r)` gives a truth table with a column for each part. Letters stand for statements, and `and`, `or`, `not`, `->` and `<->` join them. `equiv(p -> q, not q -> not p)` compares two of them, `negate(p and (q -> r))` moves "not" inside step by step, and `follows([p -> q, not q], not p)` tests an argument: the premises in square brackets, and the conclusion after them. `satisfy(a <-> not b, b <-> a and b)` finds every case that makes all the statements true, `minimize` finds the shortest form with and, or and not, and `dnf` and `cnf` write a statement in its normal forms.

`forall(isprime(n^2 + n + 41), n, 0, 50)` tries a statement with every number from 0 to 50 and names the counterexamples, and `exists(n^2 = 2n + 15, n, 0, 10)` looks for an example. One can stand inside the other, and a set works, too: `forall(x^2 >= x, x, {0, 1/2, 2})`. `induction(2k - 1, k, 1, n^2)` does both steps of a proof by induction for a sum: the terms, their letter, where it starts, and the formula.

`{5, 2, 2, 3}` is a set, and its members can be numbers, letters, pairs such as `(1, a)`, and other sets. `union`, `intersect`, `difference`, `symdiff` and `complement` combine two of them, `size`, `subset` and `sameset` answer questions about them, `powerset({1, 2, 3})` lists all subsets, and `pairs({s, l}, {t, c, w})` lists all pairs. `regions({1, 2, 3, 4}, {3, 4, 5})` fills the parts of a Venn diagram, for three sets, too, and writes down the sum for the size of the union.

A relation is a set of pairs. You can type it, or make it out of a statement: `relate(mod(y, x) = 0, x, y, {1, 2, 3, 4})`. `properties({(1, 2), (2, 1), (2, 3)}, {1, 2, 3})` asks whether it's reflexive, symmetric, antisymmetric and transitive, and shows the pair that breaks each property. `classes` finds the classes of an equivalence relation, `closure` adds all the shortcuts, `hasse` leaves them out, and `toposort({(s, h), (t, h), (r, j)})` finds an order in which each thing comes after what it needs. `mapping({(1, r), (2, b), (3, r)}, {1, 2, 3}, {r, g, b})` says whether the arrows make a function, and whether it's injective or surjective. `compose` and `inverse` take sets of pairs, too.

`choices({a, b, c, d}, 2)` lists every way to choose, and `orders({a, b, c})` every order. For larger numbers, `comb`, `perm`, `rearrange` and `multichoose` count without a list. `derange(4)` counts the orders in which nothing is in its own place, `stirling(5, 3)` the ways to split 5 people into 3 groups, `bell(4)` those into any number of groups, `surjections(5, 3)` the ways to fill 3 boxes so that none stays empty, `partitions(5)` the ways to write 5 as a sum, `catalan(3)` the brackets that match, and `change(10, {1, 2, 5})` the ways to pay. `pigeonhole(30, 7)` tells you what's certain.

A rule such as $`a_n = 5a_{n-1} - 6a_{n-2}`$ with $`a_0 = 2`$ and $`a_1 = 5`$ is written with two lists: `unroll([5, -6], [2, 5], 8)` follows it to step 8, and `recur([5, -6], [2, 5])` finds the formula $`2^n + 3^n`$. If the rule also adds a number each time, put it at the end: `recur([2], [0], 1)`.

A network is a set of lines: `{(a, b), (b, c), d}` has two lines and one dot on its own, and `(a, b, 7)` is a line with the length 7. `degseq` lists the degrees, `components` the parts, and `bridges` the lines that must not fail. `hops(net, a, e)` finds the way with the fewest steps, `route(net, a, e)` the shortest one, `spantree(net)` the cheapest net, and `onestroke(net)` a walk over every line exactly once. `twoteams`, `colors`, `matching`, `planar`, `roundtrip`, `treecount`, `walks`, `adjmatrix` and `samenet` work the same way. In `maxflow({(s, a, 4), (a, t, 2)}, s, t)`, the lines go in one direction only, and the numbers are limits.

For whole numbers, `gcd(252, 198)` shows every line of Euclid's algorithm, `bezout` goes back through them, and `dioph(5, 8, 71)` finds all whole solutions of $`5x + 8y = 71`$. `isprime`, `primefactors`, `divisors`, `divisorcount` and `divisorsum` take a number apart. On a clock, `powmod(3, 100, 7)` finds the rest of a huge power, `modinv(3, 7)` undoes a multiplication, `congruence(6, 4, 10)` solves $`6x \equiv 4 \pmod{10}`$, `crt([2, 3], [3, 5])` puts two rests together, and `timestable(6)` draws the whole table. `luhn` and `ean` work out the check digit of a card number and a bar code.

For the math behind encryption, `xor(77, 42)` compares binary digits, and `affine(5, 8)` shows the alphabet after `5x + 8`. `millerrabin(561, 2)` tests for a prime, `dlog(3, 13, 17)` looks for an exponent, `diffie(5, 23, 6, 15)` plays both sides of a key exchange, and `rsa(61, 53, 17)` makes a pair of keys. `legendre(5, 11)`, `sqrtmod(4, 15)` and `squarerests(13)` are about squares on a clock, and `fermatsplit(8051)` and `rho(8051)` split a number. `curveadd(2, 2, 17, (5, 1), (6, 3))` adds two points on the curve $`y^2 = x^3 + 2x + 2`$ modulo 17, `curvetimes` adds a point to itself many times, and `curvepoints` lists all of them. `fieldmul(87, 131, 283)` multiplies two bytes as AES does, and `secret(17, (1, 8), (3, 10))` puts a shared secret together. These tools show every secret number, so use them to learn, and a well-known library for real secrets.

For numbers without letters, the tools calculate as you would on paper. `column(5204 - 1768)` writes the numbers below each other, with everything that's carried or regrouped, and takes sums and products, too. `longdiv(7384, 6)` divides digit by digit, and `boxes(23, 14)` cuts a product into four easy ones. `places(40507)` and `words(40507)` take a number apart, `compare(4507, 4570)` says which digit decides, and `nearest(3472, 100)` rounds. A line such as `20 - 2*(1 + 3)^2/4` shows one operation at a time, in the right order.

Fractions work the same way. `3/4 + 5/6` finds the common bottom, adds and shortens, and `(5/7)/(2/3)` turns the second one around. Write a mixed number with a space, as in `2 3/4`. `shorten(84/126)` divides the top and the bottom until nothing is left to divide, `mixed(17/5)` takes out the whole ones, `compare(3/4, 5/6)` says which one is larger, and `samebottom(2/3, 3/5, 7/10)` cuts them all into equal pieces. `partof(3/4, 60)` takes a part of a number, and `wholefrom(3/4, 45)` finds the whole number behind a part.

Decimals go into the same columns, with the points below each other: `column(12.75 + 3.8)`, `column(1.2*0.34)` and `column(7.5/4)`, which keeps dividing after the point. `places(24.375)`, `words(0.05)` and `compare(0.8, 0.45)` take decimals, and `nearest(2.96, 0.1)` rounds to 3.0. `todecimal(5/11)` divides until the digits end or repeat, and `tofraction(0.375)` goes the way back. For digits that repeat, write them as a second value: `tofraction(0.1, 6)` is 0.1666…, so 1/6.

Below zero, `walk(-3 + 5 - 8)` goes along the number line, one step for each number, and says when it passes zero. `gather(-3 + 5 - 8)` puts the pluses and the minuses apart first. `signs((-2)*3*(-4))` counts the minus signs of a product, a quotient or a power, `opposite(-7)` goes to the other side of zero, and `howfar(-4, 9)` finds the distance of two numbers. Short calculations such as `5 - (-3)` show the same steps without a tool.

For ratios, `ratio(12, 18)` finds the smallest whole numbers, and `share(60, 2, 3)` shares an amount. You can also type `12 : 18`. `ruleofthree(3, 7.50, 5)` answers "3 cost 7.50, what do 5 cost?", and `tradeoff(4, 6, 3)` "4 people need 6 days, how long do 3 people need?".

For percentages, type `15% of 80`, or use one tool for each question: `percentof(15, 80)` finds the part, `percent(12, 80)` the percentage, and `hundred(15, 12)` the whole. `percentchange(80, 92)` compares with the old number, `afterpercent(80, 20, -20)` does several changes one after the other, and `interest(1000, 3, 5)` shows interest on interest, year by year.

For a function of several letters, `partial(x^2*y^3, x)` lets only x move, and `partial(x^2*y^3, x, y)` takes one derivative after the other. `partial(x^2 + y^2 + z^2 = 9, x)` finds the slope of z from an equation. `gradient(x^2*y, (1, 2))` collects all the slopes, `steepest` shows the steepest way up, down and the level one, and `slopeto(x^2*y, (1, 2), (3, 4))` is the slope in one direction. `tangentplane(x^2 + y^2, (1, 2))` touches a surface, `nearby(x*y, (3, 4), (3.1, 4.2))` uses that plane close by, and `errorof(x*y, (30, 50), (0.1, 0.1))` says how far off a result can be. `hessian` puts the second derivatives into a square. `cut(x^2 - y^2, x = 1)` slices a surface, `level(x^2 + 4y^2, (2, 1))` finds a level curve, `planelimit(x*y/(x^2 + y^2), (0, 0))` tries many paths to a point, and `chain(x^2*y, x = t^2, y = t^3)` multiplies along every way and adds.

`critical(x^3 + y^3 - 3x*y)` finds every place where a surface is level, and says whether it's a peak, a valley or a pass. `secondtest(x^2 - y^2, (0, 0))` shows the steps for one point, and looks at the values around it if the test can't tell. `closeup(e^x*cos(y), (0, 0))` is the quadratic that fits best there. For the best place under a rule, use `lagrange(x*y, x^2 + 4y^2 = 8)`, also with two rules. `within(x^2 + 2y^2 - x, x^2 + y^2 <= 1)` searches a region with its edge, and `within(x*y, (0, 0), (3, 2))` a rectangle. Three or more points are the corners of any shape. `descend(x^2 + 3y^2, (4, 2), 0.1, 10)` goes downhill in ten small steps.

For areas and solids, `double(x*y, (y, 0, x), (x, 0, 2))` works out two integrals, one after the other. The inside one comes first, and its borders may use the letters after it. `triple(x, (z, 0, 1 - x - y), (y, 0, 1 - x), (x, 0, 1))` works out three. `swaporder(e^(y^2), (y, x, 1), (x, 0, 1))` turns the order around, so that hard integrals become easy. In round coordinates, use `inpolar(x^2 + y^2, (r, 0, 2), (t, 0, 2pi))`, `incylinder` with z, r and t, or `insphere(1, (r, 0, 3), (p, 0, pi), (t, 0, 2pi))`, where p is the angle from the z-axis. They write the function with the new letters and bring the factor along. `areafactor(r*cos(t), r*sin(t))` finds such a factor. `averageover(x*y, (y, 0, 3), (x, 0, 2))` is the average over a region, `balance(1, (y, 0, x), (x, 0, 3))` the center of mass, and `inertia(1, (r, 0, 2), (t, 0, 2pi))` says how hard it is to turn. `gridsum(x*y, (x, 0, 2, 2), (y, 0, 4, 2))` adds up boxes, here 2 by 2.

For curves, write one formula with t for each coordinate. `velocity((t^2, t^3), 1)` is the derivative at a moment, `tangentline((t, t^2, t^3), 1)` the line that touches there, `curvelength((cos(t), sin(t), t), (t, 0, 2pi))` the length, and `curvature((t, t^2), 0)` says how tight a bend is. `motion((0, -10), (3, 20), (0, 2))` finds a path from the acceleration, the velocity and the place at the start. `alongcurve(x*y, (cos(t), sin(t)), (t, 0, pi/2))` adds up a function along a curve. A field has one formula with x, y and z for each part: `work((y, x), (t, t^2), (t, 0, 1))` integrates it along a curve, and `work((y, -x), (0, 0), (1, 0), (1, 1))` from point to point. `potential((2x*y, x^2 + 1))` finds the function behind a field, or says `none`. `divergence((x*y, y^2, z))` looks for sources, and `curl((-y, x))` for whirls, both also at a point. `drift((-y, x), (1, 0), 0.1, 10)` follows the arrows in small steps.

Flux asks what goes through. `fluxacross((x, y), (cos(t), sin(t)), (t, 0, 2pi))` counts what crosses a curve from left to right, also from point to point. `enclosed((3cos(t), 2sin(t)), (t, 0, 2pi))` finds the area inside a loop, and `enclosed((0, 0), (4, 0), (1, 3))` from its corners. `circulation((-y, x), (y, 0, x), (x, 0, 2))` finds the integral around a region from the curl inside, and `outflow((x, y, z), (r, 0, 2), (p, 0, pi), (t, 0, 2pi))` what flows out of a region or a solid from the divergence. A surface has three formulas with two letters: `surfacenormal((r*cos(t), r*sin(t), r^2), (1, 0))` points straight out of it, `surfacearea((x, y, 2x + 2y), (y, 0, 1), (x, 0, 3))` measures it, `oversurface(z, (cos(t), sin(t), z), (z, 0, 2), (t, 0, 2pi))` adds up a function on it, `flux` a field through it, and `stokes` the curl of a field. The normal takes the two letters in the order of the alphabet. `laplacian(x^2*y - y^3/3)` is the divergence of the gradient.

How computers calculate has tools of its own. `precisely(sqrt(2), 40)` shows up to 50 digits of a value. `sigfigs(0.0040371, 3)` rounds to so many digits that count, and `offby(3.14, pi)` and `relerror(22/7, pi)` say how wrong a value is. `binary(0.1)` and `frombinary(101.011)` go to base 2 and back, also after the point. `stored(0.1)` shows all 64 bits of the number that a computer keeps, and `spacing(1000)` how far it is to the next one. `fewdigits(sqrt(101) - 10, 4)` rounds after every step, like a machine with 4 digits, and compares the result with the true value. A letter gets its value after the number of digits: `fewdigits(x^2 - 2, 3, x = 1.41)`. `addup([1000, 0.4, 0.4, 0.4], 4)` adds a list in three ways, `condition(sqrt(x), 4)` says how many times larger a small error gets, `horner(2x^3 - 6x^2 + 2x - 1, 3)` finds a value with few multiplications, `orderof([0.1, 0.025, 0.00625])` measures the order of a method, and `tinysteps(x^2, 1, 6)` looks for the best step for a slope. Small numbers are typed as powers: `10^-8`.

Equations without a formula are solved step by step. `signchanges(x^3 - 4x + 1, -3, 3, 6)` makes a table and shows where the zeros are, and `cuts(1, 2, 0.001)` counts how often an interval has to be cut in half. `falseposition(x^2 = 2, 1, 2)` uses the line between two ends, `secant(x^2 = 2, 1, 2)` the line through the last two points, and `safenewton(x^3 - 2x + 2, -3, 0)` is Newton's method with two ends that it can't leave. `fixedpoint(x = cos(x), 1)` puts what comes out in again, and `settles(cos(x), 0.739)` says whether that gets closer. A last number sets how many steps you want, up to 60. `speedup([1, 0.54, 0.858, 0.654])` guesses where numbers are going, and `pace([1.5, 1.41667, 1.4142157], sqrt(2))` measures how fast they get there. `deflate(x^3 - 6x^2 + 11x - 6, 1)` takes a zero out of a polynomial. `newtonsystem((x^2 + y^2 - 4, x*y - 1), (2, 0.5))` solves two to four equations at once; the start has a number for each letter, in the order of the alphabet. `jacobi([[4, 1], [1, 3]], [9, 5])` and `seidel` solve a linear system round by round, and `dominant([[4, 1], [1, 3]])` says whether that's sure to work. All of them work with about 40 digits.

Points on a curve are typed as `[x, y]`. `between([10, 50], [20, 80], 14)` is a value on the line between two of them. `turns([0, 1], [1, 3], [2, 2])` and `divided([0, 1], [1, 3], [2, 2])` find the polynomial through up to 12 points, with Lagrange's blocks or with the table of divided differences, and `neville(1.5, [0, 1], [1, 3], [2, 2])` only its value at one place. `howoff(sin(x), [0, 1, 2, 3], 1.5)` compares such a polynomial with the function, `chebyshev(5, -1, 1)` finds the best places for the points, and `howclose(1/(1 + 25x^2), -1, 1, 11)` compares four curves through points of a function. `hermite([0, 0], 1, [1, 2], 0)` is the cubic through two points with two slopes. `spline([0, 0], [1, 2], [2, 1], [3, 3])` gives the pieces of a natural cubic spline, `clamped(0, 0, [0, 0], [1, 2], [2, 1])` starts with the slopes for both ends, and `splineat(1.5, [0, 0], [1, 2], [2, 1], [3, 3])` finds one value. `bezier([0, 0], [1, 2], [3, 0])` gives the formulas of a Bézier curve with two to six points, in the plane or in space, and `bezierat(1/2, [0, 0], [1, 2], [3, 0])` finds one of its points and cuts it there. `leaveout([0, 1], [1, 2.8], [2, 5.1], [3, 7.2], [4, 8.9])` hides each point once and says which degree guesses best.

`bothsides(sin(x), 1, 0.1)` finds a slope from one step ahead, one step back and both sides, and `bendat(sin(x), 1, 0.1)` a second derivative from three values. `stencil([-2, -1, 0, 1, 2], 1)` says how much each neighbor counts in a formula for the first derivative. `tableslope([0, 1], [1, 3], [2, 4], [4, 5])` and `tablearea([0, 1], [1, 3], [2, 4], [4, 5])` work on a table, also if its steps aren't even. `beststep(0.001, 1)` finds the best step if each value can be off by 0.001 and the third derivative has the size 1, and `richardson([0.75, 0.6875], 2)` mixes the results for a step and half of it. For areas, there are `middles(e^(-x^2), 0, 1, 4)`, `romberg(e^(-x^2), 0, 1, 3)`, `gaussarea(e^(-x^2), 0, 1, 3)` with the places from `gausspoints(3)`, and `adaptive(sqrt(x), 0, 1, 0.0001)`, which takes short pieces only where the curve is difficult. `exactfor([0, 1, 2], [1/3, 4/3, 1/3], 0, 2)` finds the largest degree for which a rule is always right, and `arearace(e^x, 0, 1, 5)` compares four rules with the same number of heights. `darts(x*y, (x, 0, 1), (y, 0, 2), 1000)` estimates an integral over a box from random points. The same line always throws the same darts.

`heun(y' = x + y, y(0) = 1, 1, 4)` follows an equation in four steps to 1 and lists each look at the slope. `midstep`, `rungekutta` and `backward` take the same things, and so does `euler`. `steprace(y' = x + y, y(0) = 1, 1, 8)` compares four methods that look at the slope 8 times, `stepfit(y' = x + y, y(0) = 1, 1, 0.01)` chooses the length of each step so that its error stays below 0.01, and `onestep(-2.5)` says for the step times the number in front of y whether a method fades or explodes. `simulate([v, -x], (x, 1), (v, 0), 10, 100)` follows several letters at once: in the square brackets is one rule for each letter, then come the starts, the time and the number of steps. The rules may use the time `t`. `tinypush([v, -sin(x)], (x, 1), (v, 0), 0.001, 10, 100)` runs twice, the second time with the first letter a bit larger, and shows the gap. For a push that depends on the place, `leapfrog(-x, (x, 1, 0), 10, 100)` keeps the energy, and `energyrace(-x, (x, 1, 0), 10, 100)` shows what four methods do to it. `orbit([1, 0], [0, 1.2], 1, 10, 200)` flies around a sun, `pendulum(pi/3, 1)` times a swing from a large angle, `epidemic(0.4, 0.1, 0.001, 100)` takes the infections per day, the share that gets well per day, the share of ill people at the start and the days, and `heatrod([100, 0, 0, 0, 20], 1/4, 10)` lets heat creep along a rod.

Symmetry and groups have tools too. A permutation is a list that says where 1, 2, 3 and so on go. `symmetries(4)` lists the eight moves of a square. `mixup([1, 3, 2], [4, 5])` turns loops into a list, `undo([2, 3, 1])` finds the way back, `home([2, 3, 1, 5, 4])` counts how often a permutation has to be done until everything is back, `repeat([2, 3, 1], 100)` does it many times, and `swaps([2, 3, 1])` takes it apart into swaps and says whether it's even or odd. `riffle(52)` counts perfect shuffles, and `fifteen([1, 2, 3, 4, 5, 6, 8, 7, 0])` says whether a sliding puzzle can be solved, with 0 for the gap. `optable(mod(a*b, 5), a, b, {1, 2, 3, 4})` fills in the table of a set with a rule, and `isgroup` with the same input tests the rules of a group and names the first one that breaks. `around(3, 8)` goes round a clock in steps, `generators(12)` finds the steps that reach everything, `clockorders(2, 4)` counts the orders for clocks side by side, `samegroup([4, 6], [2, 12])` compares two groups, and `abelian(72)` lists every commutative group with 72 members.

More tools look inside a group. Write a group as `Z_12` (a clock that adds), `U_15` (a clock that multiplies), `D_4` (the moves of a square), `S_4` (every permutation of four things), `A_4` (the even ones), `Q_8` (the quaternions), or a product such as `Z_2*Z_4` or `Z_2^3`. The members of a clock are numbers, the moves of a polygon are `e`, `t`, `f`, `t^2` and `t f`, and permutations are loops such as `(1, 2, 3)`. `members(D_4)` lists them all with their orders, `whichgroup(U_15)` names the group, and `center(D_4)` finds the members that commute with everything. `makes(Z_12, {8, 6})` shows what some members make together, `issubgroup(Z_12, {0, 4, 8})` tests a set, and `subgroups(D_4)` finds every subgroup. `cosets(D_4, {e, f})` shifts a subgroup from both sides, `isnormal` with the same input compares the two, and `quotient(Z_12, {0, 4, 8})` fills in the table of the cosets. `conjugates(D_4, f)` collects what a member looks like from everywhere, and `commutes(D_4, f)` what it commutes with. For maps, `clockmaps(12, 8)` lists every map from one clock to another that keeps the rule, `keepsrule(2x, x, Z_6, Z_12)` tests a map, `kernel(x^2, x, U_15, U_15)` finds what it forgets, and `automorphisms(Q_8)` counts the ways to rename a group.

Groups also move things. Write the moves as a group (`D_4` moves the corners of a square, `Z_6` the beads of a necklace, `S_4` four things), or put a few moves in braces: loops such as `{(1, 2, 3), (5, 6)}`, lists such as `{[2, 1, 3]}`, or faces of Rubik's cube such as `{R, U^2}`. `orbits` shows what can reach what, `groupsize` counts the moves that they make together, even the 43 quintillion of the cube, and `stabilizer(D_6, 1)` counts the ones that leave a thing in its place. `solid(6)` lists the turns of the solid with six faces. `patterns(D_4, 3)` counts the colorings that are really different, `inventory(D_6, [3, 3])` does it with a fixed number of each color, and `cycleindex(D_4)` writes the formula behind both. `necklaces(6, 2)`, `bracelets(6, 2)` and `paint(6, 3)` are shortcuts for beads and solids. For puzzles, `farthest` sorts all positions by the moves they need, `fewestmoves({(1, 2), (1, 2, 3, 4)}, (1, 3))` finds a shortest way, and `commutator` does two moves and undoes them. `rubik(R U R' U')` follows every piece of the cube through some turns, from left to right, and `cubelaws(2, 3, 2)` tells whether a cube with so many swaps, twists and flips can be solved.

A clock that adds and multiplies is a ring. `ring(Z_12)` lists its units, its zero divisors and more, `zerodivisors` shows what makes 0 with what, and `idempotents` finds the numbers that are their own square. Whole numbers with i work as in `gaussdivide(7 + 3i, 2 - i)`, which gives the quotient and the rest, with `gaussgcd`, and with `gaussfactor(5)`, which splits 5 into two factors, and `twosquares(65)` finds all ways to write a number as a sum of two squares. Polynomials over a clock have the clock at the end: `polymod((x + 1)^5, Z_5)` multiplies out, `zerosmod` tries every number, `dividemod(x^4 + 1, x^2 + 2, Z_5)` and `gcdmod` divide, and `factormod(x^4 + 1, Z_5)` splits into irreducible factors. `irreducible(x^4 + 1)` tests over the fractions and says why, `irreducible(x^4 + x + 1, Z_2)` tests over a clock, and `irreducibles(Z_2, 4)` counts and lists them. `restring(x^2 + x + 1, Z_2)` is the ring of rests, with its table if it's small, and `restinverse(x + 1, x^2 + 2, Z_5)` finds an inverse in it.

Some of these rings of rests are finite fields. `finitefield(16)` says how to build one with 16 members, and why there's none with 12. `powertable(x, x^3 + x + 1, Z_2)` lists the powers of a member until they're back at 1, `restpower(x, 100, x^3 + x + 1, Z_2)` jumps to one of them, and `minpoly(x + 1, x^4 + x + 1, Z_2)` finds the smallest polynomial of a member. For codes, `hamming([1, 0, 1, 1], [1, 1, 1, 0])` counts the places where two words differ, `code([[1, 0, 0, 1, 1], [0, 1, 1, 0, 1]], Z_2)` and `cycliccode(x^3 + x + 1, 7, Z_2)` give the length, the free places and the smallest distance of a code, `checkbits([1, 0, 1, 1])` and `repairbits([0, 1, 1, 0, 1, 1, 1])` are the Hamming code, and `reedsolomon([3, 2], 6, Z_7)` and `rsrepair([3, 5, 0, 2, 6, 6], 2, Z_7)` send a message as values of a polynomial and get it back from damaged ones. `minimal(sqrt(2) + sqrt(3))` finds the smallest polynomial of a number made of roots, and `rulerandcompass(17)` says whether ruler and compass can draw a regular polygon. For equations, `cardano(x^3 + 6x - 20)` uses the formula for degree three, `splittypes(x^5 - x - 1)` factors a polynomial on many clocks, `galois(x^4 - 2)` names the group of its zeros up to degree five, and `solvable(S_4)` goes down through a group step by step.

For real analysis, a sequence is a formula with `n`, and `n` starts at 1. `supremum(n/(n + 1))` and `infimum(x^2 < 2)` find the edges of a set of numbers, and say whether they belong to it. `rising(100n/(n^2 + 400))` says which way a sequence goes, and from where on. `fromwhere((2n + 1)/(n + 3), 1/100)` finds the place from which on all terms are closer to the limit than a hundredth, and `cauchyfrom((-1)^n/n, 1/10)` the one from which on they're that close to each other. `clusters((-1)^n*(1 + 1/n))` lists the limits of all subsequences, `fractionin(sqrt(2), 1.42)` finds a fraction between two numbers, `babylon(2, 1, 4)` does four steps towards the square root of 2, and `ebounds(1000)` traps e between two decimals. They work for fractions of polynomials, for a polynomial times `q^n`, and with signs such as `(-1)^n`.

For sums without an end, `telescope(1/(n(n + 2)))` finds what cancels, and `condense(1/(n*ln(n)^2))` looks only at the terms at 1, 2, 4, 8 and so on. `restafter(1/n^2, 100)` puts what's still missing after 100 terms between two numbers, and `enoughterms((-1)^n/n, 1/100)` says how many terms are enough. `rootratio((3 + (-1)^n)/4^n)` finds the limits for the root test and the ratio test. `greedy(2, 20)` sorts the terms of 1 - 1/2 + 1/3 - ... so that they go to 2, `reorder(2, 1)` takes two positive terms and one negative one in turn, and `seriesproduct(1/2^n, 1/3^n, 5)` multiplies two series that start at 0. `cantor(1/4)` follows a fraction into the Cantor set, `dust(5)` measures what's left after five steps, `offthelist([0.31, 1/3, 0.777])` finds a number that isn't on the list, and `blanket(1/100, 8)` covers the first fractions with short intervals.

For continuity, `delta(x^2, 3, 1/10)` finds how close to 3 you have to stay so that the square is less than a tenth away from 9. `kindofgap(sin(x)/x, 0)` says whether there's a hole, a jump, a pole or a wild gap, and which value closes it. `glue(x^2 + c, 3x, 2)` finds the `c` that makes two pieces meet. `openclosed(0 < x and x <= 1)` says whether a set is open, closed, bounded or compact, and `subcover([[-1, 1/2], [0, 1/3], [1/4, 2]], 0, 1)` picks the few intervals that are enough. `thomae(3/8)` and `stairs(1/4)` work out two famous strange functions, and `thomae(sqrt(2), 1/10)` finds a delta for the first one. `lipschitz(x^2, 0, 3)` is the largest steepness between two ends, and `onedelta(x^2, 0, 3, 1/10)` a delta that works at all places there. `farapart(x^2, 1, 1/100)` finds two places close together with values far apart, and `staysin(cos(x), 0, 1)` the points that a function leaves where they are.

For slopes and areas, `slopekind(abs(x), 0)` says whether there's a slope, a corner or an upright tangent, and `smoothglue(x^2, a*x + b, 1)` finds the numbers that join two pieces without a corner. `rolle(x^3 - x, 0, 1)` finds a level place, `cauchymean(x^3, x^2, 0, 3)` the place that works for two functions at once, and `whereslope(x^3, 12, 0, 3)` each place with a given slope. `restplace(e^x, 0, 2, 1)` finds the place in Lagrange's rest. `darboux(x^2, 0, 1, 4)` works out a lower and an upper sum, `enoughpieces(x^2, 0, 1, 1/50)` finds how many pieces are enough, `cutsum(x^2, [0, 1, 3], [1, 2])` is a sum with your own cuts and places, and `popcornsum(10)` shows how small an upper sum of Thomae's function can be.

For sequences of functions, `pointlimit(x^n, [0, 1/2, 1])` finds the limit place by place, `supnorm(x^2, x, 0, 1)` the largest distance of two functions, and `distances(x^n, 0, 0, 1/2)` how the distance from the limit goes on. `uniformfrom(sin(n*x)/n, 0, 0, 1, 1/20)` says from when on the whole graph is close, `limitareas(x^n, 0, 0, 1)` compares the areas with the area of the limit, and `mtest(x^n/n^2, -1, 1)` looks for a roof over each term. `seriessolve([-1, 0], [0, 1], 7)` finds a wave from an equation, `blancmange(1/3)` is a height of a curve without a slope anywhere, `bernstein(x^2, 4)` copies a curve with coins, `contraction(cos(x), 0, 1, 1/1000)` counts the rounds to a point that stays, and `picard(y, 0, 1, 4)` builds the solution of a differential equation.

`summary(12, 14, 15, 15, 17, 18, 21, 40)` puts a list on one page: mean, median, quartiles, spread and outliers. `mean`, `median`, `quartiles`, `iqr`, `outliers` and `pstdev` show their steps one by one. `stdev` and `var` are for a sample, and divide by one less than the number of values. The quartiles leave the median out of both halves. `freq(3, 5, 3)` counts the values, and `bins([1, 2, 6, 7, 12], 5)` counts in groups of 5. `wmean([90, 80, 70], [20, 30, 50])` is a mean with weights, `geomean(1.1, 1.2, 1.65)` the one for growth, and `harmean(60, 40)` the one for speeds over the same way. `percentile([12, 14, 16, 18, 20], 80)` finds a place in the line, and `zscore(82, 70, 8)` says how many standard deviations 82 is above a mean of 70.

For chances, `either(1/4, 1/13, 1/52)` is the chance of one thing or another, and the third number is the chance of both. `given(0.36, 0.45)` is the chance of one thing if you know another. `bayes(0.01, 0.9, 0.05)` takes the chance before, the chance of the sign if it's true, and the chance of the sign if it isn't. `atleastone(1/6, 4)` is the chance of at least one hit in 4 tries. `comb(10, 4)` and `perm(8, 3)` count choices and orders, `rearrange(4, 4, 2, 1)` counts orders in which some things look the same, and `draws(3, 10, 4, 1)` is the chance of exactly 1 of the 3 good ones if you take 4 of 10. `dice(2)` shows all sums of two dice, `dice(1, 20)` those of one die with 20 faces, and `birthday(23)` the chance that two of 23 people share a birthday. `expected([300, 20, 0], [1/500, 10/500, 489/500])` multiplies values by their chances and adds, and `expvar` and `expsd` say how far off a single try usually is. `tries(1/6, 1000, 7)` plays 1,000 times. The last number is the luck: the same number gives the same game again.

For distributions, `binomial(10, 1/4)` lists the chance of each number of hits in 10 tries. `binompdf(10, 1/4, 3)` is for exactly 3 hits, `binomcdf(10, 1/4, 3)` for at most 3, and `binombetween(10, 1/4, 3, 5)` for 3 to 5. `geompdf(1/6, 3)` is the chance that the first hit comes on the third try, and `geomcdf(1/6, 3)` that it comes by then. `poissonpdf(3, 2)` and `poissoncdf(3, 2)` are for exactly 2 and at most 2 events if 3 come on average, and `expcdf(10, 5)` is the chance that the next one comes within 5 minutes if it takes 10 on average. For a bell curve with the mean 170 and the standard deviation 8, `normcdf(180, 170, 8)` is the share below 180, `normbetween(162, 178, 170, 8)` the share between two values, and `norminv(0.95, 170, 8)` the value with 95% below it. Without the last two numbers, they use the standard bell curve.

For samples, `meanerror(8, 16)` is the standard error of a mean, and `properror(0.4, 600)` the one of a share. `zinterval(498, 4, 25)` is the 95% confidence interval for a mean if you know the standard deviation, and `tinterval(498, 4, 25)` if it comes from the sample. `tinterval([12, 15, 11, 14, 13])` takes the values. `propinterval(540, 1000)` is for a share, and `wilson(9, 10)` for a share in a small sample. `meandiff(52, 10, 100, 48, 12, 64)` and `propdiff(120, 200, 90, 200)` compare two groups. All of them take another level at the end, such as `0.99`. `meansize(1, 4)` and `propsize(0.03)` say how many values or people you need for a margin of error, `tinv(0.975, 9)` finds a value of the t distribution, `recapture(100, 80, 16)` and `tanks(60, 4)` estimate how many there are in all, and `bootstrap([3, 5, 8, 9, 15, 40], 1000, 1)` draws 1000 new samples from your own.

For tests, `binomtest(16, 20, 1/2)` asks how rare 16 hits in 20 tries are if the chance is one half, and counts exactly. `proptest(560, 1000, 1/2)` does it with the bell curve, and `proptest(120, 200, 90, 180)` compares two groups. `ztest(496, 500, 12, 36)` tests a mean against a claim if you know the standard deviation: the mean, the claim, the standard deviation and the number of values. `ttest` takes the same if the standard deviation comes from the sample, and also a list and a claim, as in `ttest([12, 15, 11, 14, 13], 11)`, or two lists, as in `ttest([12, 15, 14, 17], [9, 11, 12, 10])`. For pairs, give it the list of differences. `fisher(7, 3, 2, 8)` compares hits and misses in two groups exactly, and `shuffle([5, 9, 8], [4, 6, 2])` deals out the values to the groups again. If there are more than 5000 ways, it draws at random, and `shuffle([…], […], 2000, 7)` sets how often, and the luck. `chisqfit([8, 12, 9, 11, 6, 14])` tests if all kinds are equally likely, `chisqfit([315, 108, 101, 32], [9, 3, 3, 1])` if they fit a ratio, and `chisqtable([[30, 20], [15, 35]])` if the rows and columns of a table have something to do with each other. The answer is always the p-value for both sides, and a table under the steps shows the other ones. `testpower(2, 6, 36)` is the chance to find an effect of 2 with the standard deviation 6 and 36 values, `testsize(2, 6, 0.8)` how many you need for a power of 80%, and `chisqinv(0.95, 3)` finds a value of the chi-squared distribution.

Two lists that belong together go in as `[…], […]`, first x and then y. `linreg([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])` finds the line that fits best, `predict([…], […], 6)` its height at 6, and `residuals` how far each y is from it. `cov` is the covariance, `corr` the correlation, `rsquared` the share that the line explains, and `spearman` the correlation of the places. `slopetest` asks if the slope could be luck, and `slopeinterval([…], […], 0.95)` puts a net around it. `forecast([…], […], 6, 0.95)` does that for one new value at 6, and shows the net for the mean below the steps. `expreg` fits a curve `y = a·b^x`, and `powreg` one of the form `y = a·x^b`, both with logarithms.

For a function you've defined, `f'(2)` is its slope at 2, and `f''(x)` its second derivative: `f(x) = x^3; f'(2)`.

A number can have commas for the thousands, as in `log(1,000)`. In a tool with more than one value and in a list, a comma without a space divides two values: `gcd(12,180)` is 12.

Answers are exact: `sqrt(8)` is `2sqrt(2)`, with the decimal next to it. When there is no exact method for a problem, SparkQuill says so instead of guessing. You can link to a problem: `math.html#x^2 = 2`.

For new questions on every run, play Endless arithmetic, equations, quadratics or angles on the [Quizzes](https://ethicsyber.github.io/sparkquill/quizzes.html) page, or `sparkquill generate equations`.

In code, see [the math section](PYTHON.md#math-sparkquillmathkit) of the Python reference. Every error is a `MathError`, listed with the [error codes](ERRORS.md#classes).
