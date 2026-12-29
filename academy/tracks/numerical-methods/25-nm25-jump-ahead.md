---
title: "NM25: Jump ahead"
group: "Unit 2: Solving equations step by step"
summary: Three numbers in a row give away where the whole chain is going.
---
## What you'll learn

- how to guess the goal from three steps
- how to make a slow method faster
- when the trick makes no sense

## A game with halves

Here are three numbers from a chain: 1, 0.5, 0.75. Where is it going?

The first step is $`-0.5`$, and the second one is $`0.25`$. Each step is $`-\frac{1}{2}`$ times the one before. If it goes on like this, you add up a geometric series. You know its sum from [AT58](/tracks/algebra-2/at58-sums-without-end):

```math
1 - 0.5 + 0.25 - 0.125 + \dots = \frac{1}{1 + 0.5} = \frac{2}{3}
```

So the chain ends at $`\frac{2}{3}`$. You know that after three numbers, without walking there.

## Aitken's trick

Now for any three numbers $`a`$, $`b`$, $`c`$. The first step is $`b - a`$, the second one is $`c - b`$, and their quotient is $`q = \frac{c - b}{b - a}`$. The whole way from $`a`$ to the goal is $`\frac{b - a}{1 - q}`$. If you put in $`q`$ and tidy up, you get

```math
\text{goal} \approx a - \frac{(b - a)^2}{c - 2b + a}
```

For 1, 0.5 and 0.75, that's

```math
1 - \frac{(-0.5)^2}{0.75 - 1 + 1} = 1 - \frac{0.25}{0.75} = \frac{2}{3}
```

Alexander Aitken published it in 1926. He was famous for calculating in his head at an incredible speed.

## Help for the cosine key

The chain of the cosine isn't an exact geometric series, but it's close to one. Take three numbers in a row, and jump:

| Chain | Jump |
|---|---|
| $`1`$ | |
| $`0.5403`$ | |
| $`0.8576`$ | $`0.7280`$ |
| $`0.6543`$ | $`0.7337`$ |
| $`0.7935`$ | $`0.7369`$ |
| $`0.7014`$ | $`0.7381`$ |

The goal is 0.7391. The last number of the chain is off by 0.038, and the jump is off by 0.001. And it cost nothing but a bit of arithmetic.

It gets even better if you **go on from where you landed**. Press the key twice, jump, press twice, jump:

```math
1 \to 0.7280 \to 0.739067 \to 0.7390851332
```

Three jumps, and ten digits are right. This is called **Steffensen's method**. It squares the error like Newton's method, and it doesn't need a derivative.

## Pi from a crawling series

$`4 - \frac{4}{3} + \frac{4}{5} - \frac{4}{7} + \dots`$ is $`\pi`$, but it's terribly slow. After seven terms, you're at 3.284. Now jump, always from three sums in a row:

```math
3.1667 \quad 3.1333 \quad 3.1452 \quad 3.1397 \quad 3.1427
```

And from these five, jump once more: 3.1421, 3.1415, 3.1416. Seven terms were enough for three places after the point.

> [!PITFALL]
> At the end, $`c - 2b + a`$ is a difference of nearly equal numbers, and it can even be 0. You know what that means from [NM8](/tracks/numerical-methods/nm08-when-digits-vanish). So stop jumping when nothing changes anymore.

> [!TIP]
> `speedup([1, 0.54, 0.858, 0.654])` ([try it](/math#speedup%28%5B1%2C%200.54%2C%200.858%2C%200.654%5D%29)) takes every three numbers in a row. Lists of up to 60 numbers work.

## Practice

Where is the chain going?

1. 0, 4, 6
2. 8, 4, 6
3. 1, 1.9, 1.99
4. 100, 60, 44
5. 3, 5, 7

And now:

6. The steps of a chain are 0.6, 0.3, 0.15. What's $`q`$?
7. A chain is at 5. The next step is 2, and each one is $`\frac{1}{3}`$ of the one before. Where does it end?
8. How often do you press the key for one jump, if you go on from where you landed?
9. $`a = 2`$, $`b = 2`$, $`c = 2`$. Does the formula work?

:::solution Answers
1. $`8`$. $`0 - \frac{4^2}{6 - 8 + 0} = 0 + 8`$
2. $`\frac{16}{3}`$. $`8 - \frac{(-4)^2}{6 - 8 + 8} = 8 - \frac{16}{6}`$
3. $`2`$. Each step is a tenth of the one before: 1.9, 1.99, 1.999
4. $`\frac{100}{3}`$. $`100 - \frac{(-40)^2}{44 - 120 + 100} = 100 - \frac{1600}{24}`$
5. Nowhere. The steps don't get smaller, and the formula divides by 0.
6. $`0.5`$. $`\frac{0.3}{0.6}`$
7. $`8`$. $`5 + \frac{2}{1 - \frac{1}{3}} = 5 + 3`$
8. $`2`$. With the start, that makes three numbers.
9. No. It divides 0 by 0. But you're there already.
:::

## Self-check

> [!CHECK]
> - What has to be true about the steps, so that the jump lands well?
> - How does Steffensen's method go on after a jump?
> - What can go wrong close to the goal?

## Checkpoint

So far, you've looked for one solution. Polynomials have several. How do you find them all without finding the same one twice? [NM26](/tracks/numerical-methods/nm26-one-zero-at-a-time).
