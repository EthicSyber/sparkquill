---
title: "RA31: Dust"
group: "Unit 2: Infinite sums"
summary: Take out the middle third, again and again. What stays has no length, but it's as large as the whole line.
---
## What you'll learn

- how the Cantor set is made
- why it has length zero and is still uncountable
- how to tell who's in it, with digits in base three

## Take out the middle

Start with $`[0, 1]`$. Take out the open middle third, everything between $`\frac{1}{3}`$ and $`\frac{2}{3}`$. Two pieces stay. Take out the middle third of each one. Now it's four. And so on, without an end.

```graph
alt: Five rows of bars under each other. The first is one bar from 0 to 9. In each next row, the middle third of every bar is missing, so there are 2, 4, 8 and 16 bars.
title: The first four steps
grid: none
x: -0.3..9.3
y: -0.5..4.5
polygon (0.000, 3.88) (9.000, 3.88) (9.000, 4.12) (0.000, 4.12)
polygon (0.000, 2.88) (3.000, 2.88) (3.000, 3.12) (0.000, 3.12)
polygon (6.000, 2.88) (9.000, 2.88) (9.000, 3.12) (6.000, 3.12)
polygon (0.000, 1.88) (1.000, 1.88) (1.000, 2.12) (0.000, 2.12)
polygon (2.000, 1.88) (3.000, 1.88) (3.000, 2.12) (2.000, 2.12)
polygon (6.000, 1.88) (7.000, 1.88) (7.000, 2.12) (6.000, 2.12)
polygon (8.000, 1.88) (9.000, 1.88) (9.000, 2.12) (8.000, 2.12)
polygon (0.000, 0.88) (0.333, 0.88) (0.333, 1.12) (0.000, 1.12)
polygon (0.667, 0.88) (1.000, 0.88) (1.000, 1.12) (0.667, 1.12)
polygon (2.000, 0.88) (2.333, 0.88) (2.333, 1.12) (2.000, 1.12)
polygon (2.667, 0.88) (3.000, 0.88) (3.000, 1.12) (2.667, 1.12)
polygon (6.000, 0.88) (6.333, 0.88) (6.333, 1.12) (6.000, 1.12)
polygon (6.667, 0.88) (7.000, 0.88) (7.000, 1.12) (6.667, 1.12)
polygon (8.000, 0.88) (8.333, 0.88) (8.333, 1.12) (8.000, 1.12)
polygon (8.667, 0.88) (9.000, 0.88) (9.000, 1.12) (8.667, 1.12)
polygon (0.000, -0.12) (0.111, -0.12) (0.111, 0.12) (0.000, 0.12)
polygon (0.222, -0.12) (0.333, -0.12) (0.333, 0.12) (0.222, 0.12)
polygon (0.667, -0.12) (0.778, -0.12) (0.778, 0.12) (0.667, 0.12)
polygon (0.889, -0.12) (1.000, -0.12) (1.000, 0.12) (0.889, 0.12)
polygon (2.000, -0.12) (2.111, -0.12) (2.111, 0.12) (2.000, 0.12)
polygon (2.222, -0.12) (2.333, -0.12) (2.333, 0.12) (2.222, 0.12)
polygon (2.667, -0.12) (2.778, -0.12) (2.778, 0.12) (2.667, 0.12)
polygon (2.889, -0.12) (3.000, -0.12) (3.000, 0.12) (2.889, 0.12)
polygon (6.000, -0.12) (6.111, -0.12) (6.111, 0.12) (6.000, 0.12)
polygon (6.222, -0.12) (6.333, -0.12) (6.333, 0.12) (6.222, 0.12)
polygon (6.667, -0.12) (6.778, -0.12) (6.778, 0.12) (6.667, 0.12)
polygon (6.889, -0.12) (7.000, -0.12) (7.000, 0.12) (6.889, 0.12)
polygon (8.000, -0.12) (8.111, -0.12) (8.111, 0.12) (8.000, 0.12)
polygon (8.222, -0.12) (8.333, -0.12) (8.333, 0.12) (8.222, 0.12)
polygon (8.667, -0.12) (8.778, -0.12) (8.778, 0.12) (8.667, 0.12)
polygon (8.889, -0.12) (9.000, -0.12) (9.000, 0.12) (8.889, 0.12)
```

> [!NOTE]
> The **Cantor set** $`C`$ has all numbers of $`[0, 1]`$ that are never taken out.

## Nothing is left

After $`n`$ steps, there are $`2^n`$ pieces, and each one has the length $`\frac{1}{3^n}`$. Together, that's $`\left(\frac{2}{3}\right)^n \to 0`$. So $`C`$ fits under a blanket as short as you like: it has length zero. You can also add up what's taken out:

```math
\frac{1}{3} + \frac{2}{9} + \frac{4}{27} + \dots = \frac{1}{3} \cdot \frac{1}{1 - \frac{2}{3}} = 1
```

That's all of it.

## Everything is left

Who stays? The ends of the pieces do: 0, 1, $`\frac{1}{3}`$, $`\frac{2}{3}`$, $`\frac{1}{9}`$ and so on. They are never in the middle. But there are more, far more.

Write the numbers in base three ([RA27](/tracks/real-analysis/ra27-digits-without-end)). The first digit says in which third you are: 0 for the left one, 1 for the middle one, 2 for the right one. The first step takes out the digit 1 at the first place. The second step takes out the digit 1 at the second place. So:

> [!NOTE]
> A number is in $`C`$ exactly if you can write it in base three with the digits 0 and 2 only.

(The end $`\frac{1}{3}`$ is 0.1 in base three. But it has a second name, 0.0222..., so it stays.)

*Is $`\frac{1}{4}`$ in there?* In base three, it's $`0.020202\dots`$, because $`\frac{2}{9} + \frac{2}{81} + \dots = \frac{2}{9} \cdot \frac{1}{1 - \frac{1}{9}} = \frac{1}{4}`$. So yes. And it isn't the end of any piece, because all ends have a power of 3 below the line.

> [!NOTE]
> The Cantor set is uncountable. It has as many points as the whole interval $`[0, 1]`$.

> **Why?** Take a number in $`C`$, and turn every digit 2 into 1. Read the result in base two. So $`0.0202\dots`$ in base three becomes $`0.0101\dots`$ in base two, which is $`\frac{1}{3}`$. Every number of $`[0, 1]`$ has digits in base two, so every one of them is hit. A countable set can't do that ([RA30](/tracks/real-analysis/ra30-not-on-any-list)). ∎

So $`C`$ is nothing if you measure it, and everything if you count it. It contains no interval at all, not even a tiny one. That's why people call it dust.

## What it's good for

The Cantor set is the place where bad guesses go to die. "A set of length zero must be countable": no. "A set without any interval must be small": no. And in unit 3, it has two more surprises. It's **closed**, so no sequence can leave it. And there's a function that climbs from 0 to 1 without gaps, but only on this dust.

It's also the oldest **fractal**: the left part of $`C`$ is the whole set again, three times smaller.

> [!PITFALL]
> "What's never taken out" isn't the same as "the ends". There are only countably many ends. Nearly all points of $`C`$ are like $`\frac{1}{4}`$: never an end, never taken out.

> [!TIP]
> `cantor(1/4)` ([try it](/math#cantor%281%2F4%29)) follows a fraction from piece to piece. `dust(5)` ([try it](/math#dust%285%29)) measures what's left after five steps.

## Practice

1. How many pieces are left after 4 steps?
2. How long are they together?
3. How much is taken out in step 3?

Is it in the Cantor set?

4. $`\frac{1}{2}`$
5. $`\frac{2}{9}`$
6. $`\frac{3}{4}`$
7. $`\frac{4}{27}`$

And now:

8. Which number is $`0.2020\dots`$ in base three?
9. You take out the middle **tenth** each time instead. Does what's left have length zero?

:::solution Answers
1. $`2^4 = 16`$.
2. $`\left(\frac{2}{3}\right)^4 = \frac{16}{81}`$.
3. $`4 \cdot \frac{1}{27} = \frac{4}{27}`$.
4. No. It goes in the first step.
5. Yes. It's the end of a piece.
6. Yes. It's $`1 - \frac{1}{4}`$, and the set is the same from both sides.
7. No. It's between $`\frac{1}{9}`$ and $`\frac{2}{9}`$.
8. $`\frac{2}{3} \cdot \frac{1}{1 - 1/9} = \frac{3}{4}`$.
9. Yes. $`\left(\frac{9}{10}\right)^n \to 0`$. It only takes longer.
:::
