---
title: "AT12: A function for a question"
group: "Unit 1: Functions"
summary: Name what goes in, name what comes out, and write down the rule. Then the whole unit works for you.
---
## What you'll learn

- how to turn a question into a function
- how to use everything from this unit on it
- how to tell from a table which kind of function it is

## Three steps

1. **What goes in?** Name it with a letter and its unit.
2. **What comes out?** That's what the question is about.
3. **How do you get from one to the other?** Try it with a number first, and watch what you do. Then do the same with the letter.

## The largest pen

*You have 40 m of fence for a rectangular pen, and a wall is one of the long sides. How large can it be?*

- What goes in: the width $`x`$, in meters.
- What comes out: the area, in square meters.
- With a number: a width of 5 is needed twice, so $`40 - 2 \cdot 5 = 30`$ is left for the length. The area is $`5 \cdot 30 = 150`$.
- With the letter:

```math
f(x) = x(40 - 2x) = 40x - 2x^2
```

Now ask what the unit has taught you.

- **What may go in?** Both sides need to be above 0, so $`0 < x < 20`$.
- **What can come out?** It's a parabola that opens downward, with zeros at 0 and 20. So the vertex lies at 10, and $`f(10) = 200`$.

```graph
alt: A parabola from 0 to 20 with its highest point at (10, 200). A slider moves a point along it.
title: The area of the pen
x: -2..22
y: -20..240
xstep: 2
ystep: 40
slider a = 5 (1..19 step 1)
y = 40x - 2x^2 for 0..20
hollow point (0, 0)
hollow point (20, 0)
point (a, 40a - 2a^2)
show "width" = a
show "area" = 40a - 2a^2
```

So the largest pen is 10 m by 20 m, with 200 square meters.

> [!PITFALL]
> Answer what was asked. "How large can it be?" asks for the area, 200. "How wide should it be?" asks for what goes in, 10.

## Which kind of function?

Sometimes you have only a table. Look at how the results change while $`x`$ goes up in equal steps.

| $`x`$ | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| first | 5 | 8 | 11 | 14 | 17 |
| second | 1 | 2 | 5 | 10 | 17 |

- In the first row, the steps are 3, 3, 3, 3. **Equal steps** mean a line, here $`3x + 5`$.
- In the second row, the steps are 1, 3, 5, 7. They aren't equal, but **the steps of the steps** are: 2, 2, 2. That means a parabola, here $`x^2 + 1`$.

> [!TIP]
> For a parabola, half of the second step is the number in front of $`x^2`$. The value at 0 is the constant. Then one more point gives you the number in front of $`x`$.

Why? From $`x`$ to $`x + 1`$, the function $`ax^2 + bx + c`$ changes by $`2ax + a + b`$. You can work that out with a difference quotient, as in [AT8](/tracks/algebra-2/at08-how-fast-it-changes). That's a line with the slope $`2a`$, so its own steps are all $`2a`$.

## Practice

1. A taxi costs 4 dollars plus 3 dollars per km. What's the price for $`x`$ km?
2. A square has the side $`x`$. A strip 2 wide is cut off one side. What's the area of the rest, multiplied out?
3. Two numbers have the sum 30, and one of them is $`x`$. What's their product, multiplied out?
4. What's the largest product that two numbers with the sum 30 can have?
5. A ball is $`20x - 5x^2`$ meters high after $`x`$ seconds. When is it back on the ground?
6. A ball is $`20x - 5x^2`$ meters high after $`x`$ seconds. How high does it get?
7. A table has 7, 12, 17, 22 at 0, 1, 2, 3. What's the rule?
8. A table has 3, 5, 9, 15, 23 at 0, 1, 2, 3, 4. What's the rule?
9. A tank has 500 liters and loses 25 liters per minute. For which times does the rule $`500 - 25x`$ make sense?
10. A shop sells $`50 - x`$ caps a day at $`x`$ dollars each. At which price does it take in the most?

:::solution Answers
1. $`3x + 4`$
2. $`x^2 - 2x`$, from $`x(x - 2)`$.
3. $`30x - x^2`$, from $`x(30 - x)`$.
4. $`225`$, for $`x = 15`$, halfway between the zeros 0 and 30.
5. $`x = 4`$. The other zero is 0, when it was thrown.
6. $`20`$ meters, after 2 seconds.
7. $`5x + 7`$. The steps are all 5.
8. $`x^2 + x + 3`$. The steps are 2, 4, 6, 8, and their steps are all 2.
9. $`0 \le x \le 20`$. After 20 minutes, it's empty.
10. $`25`$ dollars. $`x(50 - x)`$ has the zeros 0 and 50.
:::

## The whole unit on one page

| You want | Do this | Lesson |
|---|---|---|
| a value | put it in, with parentheses | AT0 |
| to read a graph | across is in, up is out | AT1 |
| the domain | no 0 below a fraction line, nothing negative under a root | AT2 |
| the range | look for the lowest and the highest point | AT3 |
| the value of a piecewise function | find the row first | AT4 |
| to move a graph | $`f(x - h) + k`$ goes $`h`$ to the right and $`k`$ up | AT5 |
| to flip or stretch it | $`-f(x)`$, $`f(-x)`$, $`a f(x)`$, $`f(bx)`$ | AT6 |
| symmetry | put in $`-x`$ and compare | AT7 |
| how fast it changes | change of the result by change of what goes in | AT8 |
| two functions in a row | from the inside to the outside | AT9 |
| the way back | solve $`y = f(x)`$ for $`x`$ | AT10 |
| to know whether there is one | level lines meet the graph at most once | AT11 |

## Self-check

> [!CHECK]
> - What are the three steps from a question to a function?
> - How do you recognize a line in a table? And a parabola?
> - Which lesson of this unit would you repeat first?

## Checkpoint

That's unit 1. Play the [Functions](/decks/functions) deck, where you type the answers, and [Endless functions](/decks/generate:functions), which has new numbers on every run.

You know now what a function is, whatever its rule looks like. The next unit is about new numbers: what if the square root of -1 had a value after all?
