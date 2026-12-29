---
title: "Numerical methods"
summary: "How computers calculate: where rounding errors come from, how to solve what has no formula, and how to know that an answer is good enough."
project: equations, curves, areas and motion, worked out step by step to as many digits as you need
school: Mathematics
order: 110
decks: [rounding-and-errors, solving-step-by-step]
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

After each lesson, take its quiz. [Endless rounding and errors](/decks/generate:rounding-and-errors) and [Endless solving step by step](/decks/generate:solving-step-by-step) have new numbers on every run. In the decks [Rounding and errors](/decks/rounding-and-errors) and [Solving step by step](/decks/solving-step-by-step), you type your answers.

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

### What comes next

Unit 3 draws curves through points: what's between two measurements, and which curve is an honest guess? After that come slopes and areas from numbers, and at the end motion: springs, planets and epidemics, one small step after the other.
