---
title: "NM12: Errors that grow"
group: "Unit 1: Rounding and errors"
summary: Two ways to the same numbers. One is perfect, and the other one explodes.
---
## What you'll learn

- what makes a method stable or unstable
- how an error can grow at every step
- why it can help to go backward

## A chain of integrals

Take the numbers $`I_n = \int_0^1 x^n e^{x-1} \, dx`$. As $`n`$ grows, $`x^n`$ gets flatter and flatter between 0 and 1. So these numbers go down slowly toward 0, and they're all positive.

Integration by parts ([CA44](/tracks/calculus/ca44-the-product-rule-backwards)) gives a neat rule from one to the next:

```math
I_n = 1 - n \cdot I_{n - 1}
```

And the first one is easy: $`I_0 = 1 - \frac{1}{e} \approx 0.6321`$. So start there, and go up with the machine with 4 digits:

| $`n`$ | The machine | True value |
|---|---|---|
| 0 | 0.6321 | 0.6321 |
| 1 | 0.3679 | 0.3679 |
| 2 | 0.2642 | 0.2642 |
| 3 | 0.2074 | 0.2073 |
| 4 | 0.1704 | 0.1709 |
| 5 | 0.148 | 0.1455 |
| 6 | 0.112 | 0.1268 |
| 7 | 0.216 | 0.1124 |
| 8 | -0.728 | 0.1009 |

```graph
alt: The right values go down slowly from 0.63 toward 0. The values of the machine follow them at first, and from the sixth on, they jump away: up, down and off the picture.
title: One of them runs away
x: -0.4..7.6
y: -0.6..1.2
point (0, 0.6321)
point (1, 0.3679)
point (2, 0.2642)
point (3, 0.2073)
point (4, 0.1709)
point (5, 0.1455)
point (6, 0.1268)
point (7, 0.1124)
segment (0, 0.6321) (1, 0.3679)
segment (1, 0.3679) (2, 0.2642)
segment (2, 0.2642) (3, 0.2073)
segment (3, 0.2073) (4, 0.1709)
segment (4, 0.1709) (5, 0.1455)
segment (5, 0.1455) (6, 0.1268)
segment (6, 0.1268) (7, 0.1124)
hollow point (5, 0.148)
hollow point (6, 0.112)
hollow point (7, 0.216)
segment (4, 0.1704) (5, 0.148)
segment (5, 0.148) (6, 0.112)
segment (6, 0.112) (7, 0.216)
```

At the end, there's a negative number, and that's impossible. What happened? There's no cancellation to speak of, and the question isn't touchy.

## Follow the error

$`I_0`$ is off by about 0.00002. At the first step, the error is multiplied by 1. At the next one by 2, then by 3, by 4 and so on. After 8 steps, it's $`8! = 40320`$ times as large:

```math
40320 \cdot 0.00002 \approx 0.8
```

And that's just how far off the last number is.

> **A method is unstable if small errors grow from step to step. It's stable if they stay small.**

More digits don't save you. With 16 digits, the same thing happens at about $`n = 18`$.

## Turn around

Solve the same rule for the number before:

```math
I_{n - 1} = \frac{1 - I_n}{n}
```

Now you go **down**, and at each step, the error is **divided** by $`n`$. You can start with something quite wrong. Say that $`I_{12}`$ is 0, which isn't true, and go down. At $`I_8`$, you've divided the error by $`12 \cdot 11 \cdot 10 \cdot 9 = 11880`$, and you have

```math
I_8 \approx 0.1009
```

with all four digits right. The same rule, the same machine, only the other direction.

## Two questions

Now you can say what went wrong if a result is bad. Ask:

1. Is the **question** touchy? Then look at the condition number.
2. Is the **way** unstable? Then look for another way.

Only the second one is in your hands.

> [!PITFALL]
> An unstable method looks fine at the start. In the table, the first four numbers are perfect. If you test only small cases, you'll never notice.

> [!TIP]
> `fewdigits(1 - 4*0.2074, 4)` ([try it](/math#fewdigits%281%20-%204%2A0.2074%2C%204%29)) does one step of the bad way. The fresh rounding is tiny. The old error, four times as large, is what hurts.

## Practice

1. An error of 0.001 is multiplied by 2 at each step. How large is it after 5 steps?
2. After how many steps is it larger than 1?
3. An error of 0.1 is divided by 5 at each step. How large is it after 3 steps?
4. In the chain above: what's $`4!`$, the factor of the error after 4 steps?
5. Going down from a wrong $`I_{10}`$ to $`I_7`$, by how much is the error divided?
6. $`I_{12}`$ is really 0.0718. You take 0 instead. How large is the error of $`I_{11}`$, rounded to 3 places after the point?
7. A method multiplies the error by $`-0.9`$ at each step. Is it stable?
8. A method multiplies the error by $`-1.1`$ at each step. Is it stable?
9. What's $`x_3`$, if $`x_0 = 1`$ and $`x_n = 3x_{n - 1} - 2`$?

:::solution Answers
1. $`0.032`$. $`0.001 \cdot 2^5`$
2. $`10`$. $`2^{10} = 1024`$
3. $`0.0008`$. $`\frac{0.1}{125}`$
4. $`24`$. $`1 \cdot 2 \cdot 3 \cdot 4`$
5. $`720`$. $`10 \cdot 9 \cdot 8`$
6. $`0.006`$. $`\frac{0.0718}{12} \approx 0.006`$
7. Yes. The size shrinks, even if the sign jumps.
8. No. The error grows by 10% each time.
9. $`1`$. It stays at 1 forever, but if you start with 1.001, it runs away.
:::

## Self-check

> [!CHECK]
> - What's the difference between a touchy question and an unstable way?
> - Why did going down help?
> - Why isn't it enough to test a method on small cases?

## Checkpoint

There's a second kind of error, and you make it on purpose: you stop too early. Together, the two kinds have a surprise for you. [NM13](/tracks/numerical-methods/nm13-not-too-small).
