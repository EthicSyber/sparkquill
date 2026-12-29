---
title: "NM59: Work where it's hard"
group: "Unit 4: Slopes and areas from numbers"
summary: A program can find the difficult places by itself.
---
## What you'll learn

- how a program notices that a piece is difficult
- how to share the allowed error
- when even this is fooled

## One wild spot

The curve $`\sqrt{x}`$ is calm from 0.5 to 1. But close to 0, it shoots up. If you use the same step everywhere, you waste most of your work on the calm part, and it's still not enough at the start.

You'd do it differently by hand: you'd look at the curve, and take short pieces where it's hard. A program can't look. But it can **test** each piece.

## The test

Work out the same piece twice with Simpson's rule:

- once as a whole: $`A`$
- once as two halves: $`B`$

If both are nearly the same, the piece is easy. If they aren't, it's hard. You can even say how hard. Simpson has the order 4, so $`B`$ has only a sixteenth of the error of $`A`$. As in [NM53](/tracks/numerical-methods/nm53-two-poor-guesses), the error of $`B`$ is then about

```math
\frac{B - A}{15}
```

Is that small enough? Take $`B`$ and go on. Is it too much? **Cut the piece in half, and test both halves.** That's all. The program calls itself again and again, only where it has to.

## Share the error

You allow an error of 0.0001 for the whole range. A piece that's half as long may use half of it, and a quarter may use a quarter. Then all pieces together stay within what you allowed.

For $`\sqrt{x}`$ from 0 to 1, the program ends up with 9 pieces:

```graph
alt: The curve y = sqrt(x) from 0 to 1, with vertical lines at the borders that the adaptive method picked: 1/2, 1/4, 1/8, 1/16 and so on. They get closer and closer to 0.
title: Short pieces only where it's steep
x: -0.06..1.12
y: -0.09..1.15
xstep: 0.25
ystep: 0.25
y = sqrt(x) for x in 0..1.1
dashed segment (1, 0) (1, 1)
dashed segment (0.5, 0) (0.5, sqrt(0.5))
dashed segment (0.25, 0) (0.25, 0.5)
dashed segment (0.125, 0) (0.125, sqrt(0.125))
dashed segment (0.0625, 0) (0.0625, 0.25)
dashed segment (0.03125, 0) (0.03125, sqrt(0.03125))
point (1, 1)
point (0.5, sqrt(0.5))
point (0.25, 0.5)
point (0.125, sqrt(0.125))
point (0.0625, 0.25)
point (0.03125, sqrt(0.03125))
```

The largest one goes from $`\frac{1}{2}`$ to 1, and the smallest one from 0 to $`\frac{1}{256}`$. It has looked at 37 places.

| Way | Heights | Error |
|---|---|---|
| Simpson with even steps | $`37`$ | $`0.00038`$ |
| Short pieces where it's hard | $`37`$ | $`0.0000027`$ |

With the same work, the result is more than 100 times better. This is called **adaptive integration**. When a calculator or a program gives you an area, this is usually how it's done, often with Gauss's places instead of Simpson's.

## A needle

The function $`\frac{1}{0.0001 + (x - 0.3)^2}`$ is a thin needle at 0.3, and it's 10,000 high. Its area from 0 to 1 is 309.40. Simpson with 100 even strips says 301.51. The adaptive way says 309.40 with 153 heights, and most of them are at the needle.

## How it's fooled

The test only knows what it sees. If a needle is so thin that it fits **between** the first five places, both $`A`$ and $`B`$ miss it. They agree, and the program is content with a wrong result.

That's like [NM16](/tracks/numerical-methods/nm16-is-there-a-zero), where a zero hid between two places. If you know where something happens, tell the program: cut the range there yourself.

> [!PITFALL]
> The error is only a guess. The number 15 is right for smooth curves. At a wall or a corner, the true error can be larger than what you allowed.

> [!TIP]
> `adaptive(sqrt(x), 0, 1, 0.0001)` ([try it](/math#adaptive%28sqrt%28x%29%2C%200%2C%201%2C%200.0001%29)) shows all the pieces. Make the last number smaller, and watch where the new ones appear.

## Practice

1. $`A = 2`$ and $`B = 2.3`$. How large is the error of $`B`$, about?
2. You allow 0.01 for this piece. Do you have to cut it?
3. You allow 0.08 for the range from 0 to 4. How much may the piece from 0 to 1 use?
4. A piece is cut in half, and each half is cut in half again. How many pieces are there now?
5. A piece has the length 1. After how many cuts is it $`\frac{1}{64}`$ long?
6. Simpson needs 3 heights for the whole piece. How many **new** ones do its two halves need?
7. $`B = 5`$ and $`A = 4.7`$. You can also use the difference to make $`B`$ better. What's the better value?
8. For $`x^3`$, how large is $`B - A`$ for every piece?
9. A curve is 0 everywhere, except for a needle from 0.30 to 0.31. The program starts with the places 0, 0.25, 0.5, 0.75 and 1. What does it say?

:::solution Answers
1. $`0.02`$. $`\frac{0.3}{15}`$
2. Yes. 0.02 is more than 0.01.
3. $`0.02`$. A quarter of the range
4. $`4`$.
5. $`6`$. $`2^6 = 64`$
6. $`2`$. The middles of both halves
7. $`5.02`$. $`5 + \frac{0.3}{15}`$
8. $`0`$. Simpson is exact for it.
9. $`0`$. It never sees the needle.
:::

## Self-check

> [!CHECK]
> - How does the program notice that a piece is hard?
> - Where does the number 15 come from?
> - How can you help a program that misses a needle?

## Checkpoint

Cutting helps at a steep start. But what if the curve goes up to infinity? Or if the range has no end? You can't cut infinity into halves. [NM60](/tracks/numerical-methods/nm60-endless-ranges-and-walls).
