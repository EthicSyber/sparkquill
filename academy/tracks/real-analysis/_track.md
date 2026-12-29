---
title: "Real analysis"
summary: "Why calculus works: numbers without holes, limits, continuity and proofs, from the ground up."
project: every rule of calculus, proven from one single property of the numbers
school: Mathematics
order: 112
decks: [limits-of-sequences, infinite-sums, continuity, slopes-and-areas-with-proof, sequences-of-functions]
quiz: real-analysis-quiz
tags: [real-analysis]
---
## How this track works

In calculus, you learned how to use limits, derivatives and integrals. This track shows why they work. It starts with a single property of the numbers: there are no holes between them. From that, everything else follows, one proof after the other.

Why bother, if the rules work anyway? Because sometimes they don't. There are sums that change their value when you change the order. There are functions without gaps that have no slope anywhere, and limits that you may not swap. People ran into all of this 200 years ago, and that's why they began to ask what a limit really is. Once you know the proofs, you know when you can trust a rule, and when you can't.

Every lesson has one new idea, practice with full answers, and only uses what came before it. The proofs are short, and each one gets its own **Why?**

## What you need

- **[Calculus](/tracks/calculus)**: limits, derivatives, integrals and series, at least once. You don't have to remember every rule.
- **[Discrete math](/tracks/discrete-math)** helps a lot: the unit about proofs, with contradiction and induction. The lessons point to the right place when they need something from there.

## How to use it

Read a proof with a pencil. Cover the next line, and guess what comes. Try the statement with a few numbers first, and ask what would go wrong if you left out one of its conditions. It's normal to need three readings.

The [math tools](/math) help you to try things out. `supremum` and `infimum` find the edges of a set, and `rising` checks whether a sequence goes one way. `fromwhere` finds the place for an epsilon, and `cauchyfrom` does it without the limit. `clusters` finds the numbers that a sequence keeps coming back to, `fractionin` finds a fraction in a gap, `babylon` takes roots step by step, and `ebounds` traps the number e.

For sums, `telescope` finds what cancels, `condense` looks only at the doubles, and `rootratio` prepares the two tests. `restafter` and `enoughterms` tell you what's still missing. `greedy` and `reorder` change the order of a sum, and `seriesproduct` multiplies two of them. `blanket`, `offthelist`, `cantor` and `dust` play with small sets.

For continuity, `delta` answers an epsilon, `kindofgap` names a gap, and `glue` closes one between two pieces. `openclosed` and `subcover` look at sets. `lipschitz` and `onedelta` find numbers that work at every place, and `farapart` shows where that's impossible. `thomae` and `stairs` are two strange functions, and `staysin` finds fixed points.

For slopes and areas, `slopekind(abs(x), 0)` says whether there's a slope, a corner or an upright tangent, and `smoothglue(x^2, a*x + b, 1)` finds the numbers that join two pieces without a corner. `rolle(x^3 - x, 0, 1)` finds a level place, `cauchymean(x^3, x^2, 0, 3)` the place that works for two functions, and `whereslope(x^3, 12, 0, 3)` each place with a given slope. `restplace(e^x, 0, 2, 1)` finds the place in Lagrange's rest. `darboux(x^2, 0, 1, 4)` works out a lower and an upper sum, `enoughpieces(x^2, 0, 1, 1/50)` finds how many pieces are enough, `cutsum(x^2, [0, 1, 3], [1, 2])` is a sum with your own cuts, and `popcornsum(10)` shows how small an upper sum of Thomae's function can be.

For sequences of functions, `pointlimit(x^n, [0, 1/2, 1])` finds the limit place by place, `supnorm(x^2, x, 0, 1)` the largest distance of two functions, and `distances(x^n, 0, 0, 1/2)` how the distance from the limit goes on. `uniformfrom(sin(n*x)/n, 0, 0, 1, 1/20)` says from when on the whole graph is close, `limitareas(x^n, 0, 0, 1)` compares the areas with the area of the limit, and `mtest(x^n/n^2, -1, 1)` looks for a roof over each term. `seriessolve([-1, 0], [0, 1], 7)` finds a wave from an equation, `blancmange(1/3)` is a height of a curve without a slope anywhere, `bernstein(x^2, 4)` copies a curve with coins, `contraction(cos(x), 0, 1, 1/1000)` counts the rounds to a point that stays, and `picard(y, 0, 1, 4)` builds the solution of a differential equation.

After each lesson, take its quiz. [Endless limits of sequences](/decks/generate:limits-of-sequences), [infinite sums](/decks/generate:infinite-sums), [continuity](/decks/generate:continuity), [slopes and areas with proof](/decks/generate:slopes-and-areas-with-proof) and [sequences of functions](/decks/generate:sequences-of-functions) have new questions on every run. In the decks [Limits of sequences](/decks/limits-of-sequences), [Infinite sums](/decks/infinite-sums), [Continuity](/decks/continuity), [Slopes and Areas with Proof](/decks/slopes-and-areas-with-proof) and [Sequences of Functions](/decks/sequences-of-functions), you type your answers.

## The path

### Unit 1: Numbers and limits

| Lesson | The new idea |
|---|---|
| RA0 | There are holes between the fractions, and calculus falls into them |
| RA1 | The supremum is the smallest upper bound, whether it's reached or not |
| RA2 | In the real numbers, every edge is a number |
| RA3 | The whole numbers pass every real number |
| RA4 | Steps that are shorter than a gap can't jump over it |
| RA5 | The straight way is never longer than a detour |
| RA6 | A limit means: close, and staying close, for every epsilon |
| RA7 | You may be generous when you look for the place |
| RA8 | There's only one limit, and a sequence with a limit is bounded |
| RA9 | Split epsilon in two, and the rules for limits follow |
| RA10 | Between two walls that meet, there's no way out |
| RA11 | Rising with a ceiling is enough for a limit |
| RA12 | A recipe has its limit where nothing changes any more |
| RA13 | The number e sits between a rising and a falling sequence |
| RA14 | Every bounded sequence has a part that settles down |
| RA15 | Terms that crowd together have a limit |

### Unit 2: Infinite sums

| Lesson | The new idea |
|---|---|
| RA16 | An endless sum is the limit of its partial sums |
| RA17 | If the terms are differences, nearly everything cancels |
| RA18 | Terms that go to 0 aren't enough |
| RA19 | Below a sum that converges, you're safe |
| RA20 | For falling terms, only the places 1, 2, 4, 8 count |
| RA21 | A fixed share each time means a geometric ceiling |
| RA22 | The largest limit of the roots decides |
| RA23 | Swings that get shorter trap the sum |
| RA24 | Some sums only live from their signs |
| RA25 | Another order can give any number |
| RA26 | Multiply sums along the diagonals of a table |
| RA27 | A decimal is a series, so 0.999... is 1 |
| RA28 | Rows first or columns first can matter |
| RA29 | All fractions together have the length 0 |
| RA30 | Every list of real numbers misses one |
| RA31 | A set can have no length and still be uncountable |

### Unit 3: Continuity

| Lesson | The new idea |
|---|---|
| RA32 | A limit is a strip that keeps the graph in a band |
| RA33 | First epsilon, then delta, and every x comes last |
| RA34 | Stay close first, then the other factor can't run away |
| RA35 | Continuous means that the limit is the value |
| RA36 | A function has a limit if every sequence agrees |
| RA37 | Sums, products and chains of continuous functions have no gaps |
| RA38 | A function that only climbs can only jump |
| RA39 | A function can know which numbers are fractions |
| RA40 | Limits can't leave a closed set |
| RA41 | Any cover of a closed, bounded interval can be cut down to finitely many pieces |
| RA42 | Without gaps and without holes, no height is skipped |
| RA43 | On a closed, bounded interval, the highest point is reached |
| RA44 | One delta for all places comes for free on a closed, bounded interval |
| RA45 | A limit on the steepness gives the simplest delta of all |
| RA46 | The inverse of a climb without gaps has no gaps |
| RA47 | A map of an interval into itself leaves a point where it is |

### Unit 4: Derivatives and integrals

| Lesson | The new idea |
|---|---|
| RA48 | The slope is the limit of a quotient, and it may not exist |
| RA49 | A slope means that a line is so close that even the rest loses against the distance |
| RA50 | The rules for slopes are theorems, and the short proof of the chain rule has a hole |
| RA51 | At a peak inside, the slope has to be 0 |
| RA52 | Between two equal heights, there's a level place |
| RA53 | Somewhere, the slope is exactly the average slope |
| RA54 | The sign of the slope decides, but only on an interval |
| RA55 | One place can serve two functions, and that proves L'Hôpital's rule |
| RA56 | The next derivative says how far a Taylor polynomial is off |
| RA57 | Trap an area between a lower and an upper sum |
| RA58 | The swing in each piece decides whether there's an area |
| RA59 | Gaps are fine as long as they have the length 0 |
| RA60 | Bounds for the function give bounds for its integral |
| RA61 | The growing area has the function as its slope |
| RA62 | A derivative can have gaps, but it can't skip a value |
| RA63 | An area under 1/t is a logarithm, and everything follows from that |

### Unit 5: Sequences of functions

| Lesson | The new idea |
|---|---|
| RA64 | Smooth functions can have a limit with a jump |
| RA65 | Uniform means one N for all places |
| RA66 | The largest distance turns endlessly many limits into one |
| RA67 | A uniform limit of continuous functions has no gaps |
| RA68 | Uniform limits and areas may be swapped |
| RA69 | For slopes, it's the slopes that have to converge uniformly |
| RA70 | One number on top of each function is enough |
| RA71 | A power series converges in an interval around 0, and evenly inside of it |
| RA72 | Inside its radius, a power series can be treated like a polynomial |
| RA73 | One series, and all the laws of powers follow |
| RA74 | Two series, and the circle and pi come out at the end |
| RA75 | A smooth function doesn't have to be equal to its Taylor series |
| RA76 | A curve can have no gap and no slope anywhere |
| RA77 | Polynomials come as close as you like to every continuous function |
| RA78 | A map that shrinks distances has one point that stays, and equations get one solution |
| RA79 | Everything rests on one property: the line has no holes |

### Where to go from here

That's the whole track, and the last stone in a long road of mathematics that begins with [counting and adding](/tracks/arithmetic). If you'd like to see the theorems at work, [numerical methods](/tracks/numerical-methods) uses contractions, rests and polynomials on every page. [Abstract algebra](/tracks/abstract-algebra) proves things in the same spirit, with symmetry in place of distance. And if a rule from [calculus](/tracks/calculus) ever looked like magic, go back to it now. You know why it's true.
