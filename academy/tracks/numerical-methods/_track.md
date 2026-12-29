---
title: "Numerical methods"
summary: "How computers calculate: where rounding errors come from, how to solve what has no formula, and how to know that an answer is good enough."
project: equations, curves, areas and motion, worked out step by step to as many digits as you need
school: Mathematics
order: 110
decks: [rounding-and-errors, solving-step-by-step, curves-through-points, slopes-and-areas-from-numbers, simulating-motion]
quiz: numerical-methods-quiz
tags: [numerical-methods]
---
## How this track works

So far, the answers in mathematics came out neatly: a fraction, a root, a formula. Most problems of the real world aren't that kind. Nobody can solve $`x = \cos x`$ with a formula, and nobody can write down where three planets will be in a thousand years. Still, bridges get built, the weather gets predicted, and probes find their way to Mars.

They do it with numerical methods: start with something that's roughly right, make it better, and stop when it's good enough. The art is to know how good it is.

Every lesson has one new idea, practice with full answers, and only uses what came before it. Often you'll play the computer yourself, with a small machine that keeps only four digits. It makes the same mistakes as a big one, only sooner, so you can watch them happen.

## What you need

- **[Algebra 2](/tracks/algebra-2)**: polynomials, roots and logarithms.
- **[Calculus from the ground up](/tracks/calculus)**, the first three units: derivatives and integrals. You don't need every rule, but you should know what a slope and an area are.
- You don't need to know how to program. Where a line of Python shows up, you can read it without having learned it. If you'd like to try the methods yourself, the [Python track](/tracks/python-projects) is a good place to start.

## How to use it

Have a calculator within reach, and write down each step. If a result surprises you, don't skip it. The surprises are the lesson.

The [math tools](/math) can play the small machine: `fewdigits(sqrt(101) - 10, 4)` rounds after every step and compares the result with the true value. `sigfigs` rounds to so many digits that count, `offby` and `relerror` measure errors, and `precisely` shows up to 50 digits. `binary` and `frombinary` go to base 2 and back, `stored` shows what a computer really keeps, and `spacing` how far it is to the next number. `addup` compares three ways to add a long list, `condition` says how touchy a question is, `horner` saves steps, `orderof` measures how fast a method gets better, and `tinysteps` shows why a step can be too small.

For equations, `signchanges` looks for brackets and `cuts` counts the steps of a bisection. `falseposition`, `secant` and `safenewton` find a zero, `fixedpoint` goes round and round, and `settles` says whether that works. `speedup` jumps ahead, `pace` measures the speed, `deflate` takes a zero out of a polynomial, `newtonsystem` solves several equations at once, and `jacobi`, `seidel` and `dominant` work on linear systems.

For curves, `between`, `turns`, `divided` and `neville` go through points, `howoff`, `howclose` and `chebyshev` show how far off they are, `hermite`, `spline`, `clamped` and `splineat` make smooth pieces, `bezier` and `bezierat` pull a curve into shape, and `leaveout` chooses a degree.

For slopes, `bothsides`, `bendat`, `stencil`, `tableslope` and `beststep` work with neighbors, and `richardson` mixes two estimates into a better one. For areas, there are `tablearea`, `middles`, `romberg`, `gausspoints`, `gaussarea`, `adaptive` and `darts`, and `exactfor` and `arearace` tell you how good a rule is.

For motion, `heun`, `midstep`, `rungekutta` and `backward` follow an equation step by step, `steprace` lets them race, `stepfit` chooses the steps, and `onestep` warns you before a method explodes. `simulate` follows several letters at once, `leapfrog` and `energyrace` watch the energy, and `orbit`, `pendulum`, `epidemic`, `heatrod` and `tinypush` are small worlds to play with.

After each lesson, take its quiz. [Endless rounding and errors](/decks/generate:rounding-and-errors), [Endless solving step by step](/decks/generate:solving-step-by-step), [Endless curves through points](/decks/generate:curves-through-points), [Endless slopes and areas from numbers](/decks/generate:slopes-and-areas-from-numbers) and [Endless simulating motion](/decks/generate:simulating-motion) have new numbers on every run. In the decks [Rounding and errors](/decks/rounding-and-errors), [Solving step by step](/decks/solving-step-by-step), [Curves through points](/decks/curves-through-points), [Slopes and areas from numbers](/decks/slopes-and-areas-from-numbers) and [Simulating motion](/decks/simulating-motion), you type your answers.

## The path

### Unit 1: Rounding and errors

| Lesson | The new idea |
|---|---|
| NM0 | A computer calculates with numbers that are almost right |
| NM1 | An error only means something next to the true value |
| NM2 | Digits count from the first one that isn't 0 |
| NM3 | One tenth has no end in base 2 |
| NM4 | A few digits and an exponent make a number |
| NM5 | One bit for the sign, 11 for the exponent, 52 for the digits |
| NM6 | The gaps between numbers grow with the numbers |
| NM7 | Each step is rounded, so the order makes a difference |
| NM8 | A minus between nearly equal numbers eats the good digits |
| NM9 | Another formula for the same number can save them |
| NM10 | Add the small ones first, or carry a bag for what falls off |
| NM11 | The condition number says how touchy a question is |
| NM12 | A way is unstable if errors grow from step to step |
| NM13 | A step can be too large and too small |
| NM14 | Fewer steps, fewer errors, and the order says how fast it gets better |
| NM15 | Ask if it's close enough, and check it in another way |

### Unit 2: Solving equations step by step

| Lesson | The new idea |
|---|---|
| NM16 | Different signs at two places promise a zero in between |
| NM17 | Cutting a bracket in half never fails, and you can count the steps |
| NM18 | A line between the ends is often a better cut, but not always |
| NM19 | Newton's method squares the error |
| NM20 | It can get lost, and a bracket keeps it safe |
| NM21 | Two points can take the place of a slope |
| NM22 | The order says how fast the error melts away |
| NM23 | A number that a rule doesn't change is a solution |
| NM24 | The slope decides whether going round and round settles |
| NM25 | Three numbers in a row show where they're going |
| NM26 | Take out each zero of a polynomial, and polish at the end |
| NM27 | A small pivot ruins a solution, and a swap saves it |
| NM28 | Huge systems are solved by guessing, round by round |
| NM29 | Tangent planes solve several equations at once |
| NM30 | A small step and a small value can both fool you |
| NM31 | Each problem has its own best way |

### Unit 3: Curves through points

| Lesson | The new idea |
|---|---|
| NM32 | A line is the simplest guess about what's in between |
| NM33 | Blocks that are 1 at one place and 0 at the others make any curve |
| NM34 | A new point only adds one term |
| NM35 | Two guesses mix into a better one, without any formula |
| NM36 | The error is a product of distances, times a derivative |
| NM37 | More even points can make a polynomial worse |
| NM38 | Places that are crowded at the edges tame it |
| NM39 | Beyond the last point, nobody holds the curve |
| NM40 | Many short lines never swing |
| NM41 | A cubic fits two points and two slopes |
| NM42 | Pieces that agree on their bending look like one curve |
| NM43 | An almost empty system gives all the slopes in one sweep |
| NM44 | Points can pull at a curve without being on it |
| NM45 | Lines alone draw a round curve, and cut it |
| NM46 | A curve through every noisy point has learned the noise |
| NM47 | Each problem has its own curve |

### Unit 4: Slopes and areas from numbers

| Lesson | The new idea |
|---|---|
| NM48 | From both sides, the bend cancels |
| NM49 | A curve bends as much as the middle is away from its neighbors' mean |
| NM50 | A formula that's right for the powers is right for polynomials |
| NM51 | At the edge, two neighbors on one side do the job |
| NM52 | A small step makes noise loud |
| NM53 | Two wrong values mix into a much better one |
| NM54 | Width times mean height, piece by piece |
| NM55 | One look in the middle beats two at the edges |
| NM56 | Two parts middle and one part edges make Simpson's rule |
| NM57 | Mixing again and again gives digits for free |
| NM58 | Well-chosen places need half as many heights |
| NM59 | Short pieces only where the curve is hard |
| NM60 | A new letter takes away walls and endless ranges |
| NM61 | Every new letter multiplies the work of a grid |
| NM62 | Random places don't care how many letters there are |
| NM63 | Each problem has its own rule |

### Unit 5: Simulating motion

| Lesson | The new idea |
|---|---|
| NM64 | A state, a rule and a small step are a simulation |
| NM65 | The mean of two slopes beats the first one |
| NM66 | Four looks give four orders |
| NM67 | Two runs tell you the error |
| NM68 | The program finds the length of each step |
| NM69 | A moving thing is a place and a speed |
| NM70 | Euler's method makes energy out of nothing |
| NM71 | If the speed goes first, the energy stays |
| NM72 | One rule for the pull makes every orbit |
| NM73 | A wide swing takes longer |
| NM74 | Stiff problems need a look at the end of the step |
| NM75 | Two kinds of animals chase each other in rings |
| NM76 | An epidemic grows until enough people are safe |
| NM77 | Heat only looks at its neighbors |
| NM78 | Tiny errors can grow without mercy |
| NM79 | Each problem has its own step |

### Where to go from here

That's the whole track. If you want to know what's behind the equations that you've simulated, the [differential equations](/tracks/calculus) at the end of the calculus track solve many of them with a formula. [Linear algebra](/tracks/linear-algebra) explains why springs and bridges have their own rhythms. And the best next step is a simulation of your own: write it in [Python](/tracks/python-projects) or any other language, and test it with the math tools here.
