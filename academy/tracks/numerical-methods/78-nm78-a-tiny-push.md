---
title: "NM78: A tiny push"
group: "Unit 5: Simulating motion"
summary: Some motions make every small error huge. Then even perfect rules can't see far ahead.
---
## What you'll learn

- what chaos means in math
- why a better start helps so little
- what you can still say about a chaotic motion

## A cup of coffee in 1961

Edward Lorenz simulated a toy weather on an early computer. One day, he wanted to see a part of it again. He typed in the numbers from the middle of a printout, started the machine and went for a coffee.

When he came back, the weather was completely different. No bug, no broken part. The printout showed 0.506, but the machine had worked with 0.506127. That tiny gap was enough.

## The rules

His later, smaller model has just three letters:

```math
x' = 10(y - x)
```

```math
y' = x(28 - z) - y
```

```math
z' = x y - \frac{8}{3} z
```

There's no chance in it. The same start always gives the same way. That's what makes it so strange.

## Two runs

Start both runs at $`(1, 1, 1)`$, but give the second one a push of 0.000001:

| Time | Gap between the runs |
|---|---|
| 0 | 0.000001 |
| 15 | 0.000024 |
| 18 | 0.00011 |
| 21 | 0.0023 |
| 24 | 0.026 |
| 27 | 4.3 |
| 30 | 34 |

On average, the gap gets about 10 times larger every 2.5 time units. In the end, it's as large as the whole motion, and the two runs have nothing in common any more. That's **chaos**: fixed rules, but tiny differences grow like an exponential function.

```graph
alt: Two curves that start almost together at time 21. From time 21.7 on, they go apart, and at 22 one goes down while the other one goes up.
title: Two runs that started 0.001 apart
x: 20.95..23.05
y: -21..21
xstep: 1
ystep: 10
segment (21, 1.5016) (21.12, 1.0519)
segment (21.12, 1.0519) (21.24, 2.0428)
segment (21.24, 2.0428) (21.36, 5.2994)
segment (21.36, 5.2994) (21.48, 13.0276)
segment (21.48, 13.0276) (21.6, 13.8951)
segment (21.6, 13.8951) (21.72, 3.2831)
segment (21.72, 3.2831) (21.84, -1.0633)
segment (21.84, -1.0633) (21.96, -2.9669)
segment (21.96, -2.9669) (22.08, -6.4087)
segment (22.08, -6.4087) (22.2, -12.7285)
segment (22.2, -12.7285) (22.32, -12.2394)
segment (22.32, -12.2394) (22.44, -4.4464)
segment (22.44, -4.4464) (22.56, -1.3806)
segment (22.56, -1.3806) (22.68, -1.2438)
segment (22.68, -1.2438) (22.8, -2.6146)
segment (22.8, -2.6146) (22.92, -6.8066)
dashed segment (21, 2.321) (21.12, 2.8389)
dashed segment (21.12, 2.8389) (21.24, 5.8961)
dashed segment (21.24, 5.8961) (21.36, 12.3318)
dashed segment (21.36, 12.3318) (21.48, 13.007)
dashed segment (21.48, 13.007) (21.6, 4.7277)
dashed segment (21.6, 4.7277) (21.72, 1.1134)
dashed segment (21.72, 1.1134) (21.84, 0.5901)
dashed segment (21.84, 0.5901) (21.96, 1.0931)
dashed segment (21.96, 1.0931) (22.08, 2.9285)
dashed segment (22.08, 2.9285) (22.2, 8.4494)
dashed segment (22.2, 8.4494) (22.32, 16.7253)
dashed segment (22.32, 16.7253) (22.44, 7.9659)
dashed segment (22.44, 7.9659) (22.56, -0.4449)
dashed segment (22.56, -0.4449) (22.68, -3.2362)
dashed segment (22.68, -3.2362) (22.8, -6.2779)
dashed segment (22.8, -6.2779) (22.92, -11.4885)
```

## Why a better start helps so little

Say you want to know the future until the gap is 1.

- Your start is off by 0.001. That's 3 factors of 10, so you can see about 7.5 time units ahead.
- You buy instruments that are **1,000 times** better. Now it's 6 factors of 10, or 15 time units. That's only twice as far.

Each further digit gives you the same small piece of time. For the real weather, that ends at about two weeks. It's not that the computers are too slow.

Even with a perfect start, the computer rounds after 16 digits, as in [NM5](/tracks/numerical-methods/nm05-sixty-four-bits). That's a push, too. So a long chaotic run on two different machines gives two different results, and **neither is wrong**.

## A tiny chaos to try

You don't need three letters. Take a number between 0 and 1, and repeat $`x \to 4x(1 - x)`$. From 0.3, you get 0.84, 0.5376 and then 0.9943. Start at 0.301 instead, and after about ten rounds, nothing looks the same.

## What's still true

- **The near future** is fine.
- **The big picture** is fine, too. Both runs of Lorenz stay in the same region and visit the same places equally often. You can't know the weather on June 1 in three years. But you know it'll be warmer than in January.
- **Many runs** help. Weather services start 50 runs with slightly different starts. If all of them say rain, take an umbrella.

> [!PITFALL]
> Not everything is chaos. For a pendulum with friction, the gap between two runs **shrinks**. Push it a little, and it ends at the same place. Look at the gap before you blame chaos for a mistake.

> [!TIP]
> `tinypush([10(y - x), x*(28 - z) - y, x*y - 8/3*z], (x, 1), (y, 1), (z, 1), 0.000001, 30, 3000)` ([try it](/math#tinypush%28%5B10%28y%20-%20x%29%2C%20x%2A%2828%20-%20z%29%20-%20y%2C%20x%2Ay%20-%208%2F3%2Az%5D%2C%20%28x%2C%201%29%2C%20%28y%2C%201%29%2C%20%28z%2C%201%29%2C%200.000001%2C%2030%2C%203000%29)) makes the table. The number after the starts is the push.

## Practice

For questions 1 to 4, repeat $`x \to 4x(1 - x)`$.

1. Which number comes after 0.1?
2. Which one comes after that?
3. What happens from 0.75 on?
4. What happens from 0.5 on?
5. A gap gets 10 times larger every 2 days. It starts at 0.0001. When is it 1?
6. The start gets 100 times better. How many days do you win?
7. A gap doubles every day. How many times as large is it after 10 days?
8. Two runs start with exactly the same numbers on the same computer. What's the gap after a year?
9. Why do weather services make 50 runs?

:::solution Answers
1. $`0.36`$. $`4 \cdot 0.1 \cdot 0.9 = 0.36`$
2. $`0.9216`$. $`4 \cdot 0.36 \cdot 0.64 = 0.9216`$
3. It stays. $`4 \cdot 0.75 \cdot 0.25 = 0.75`$
4. It goes to 1, then to 0, and stays there.
5. After 8 days. That's 4 factors of 10.
6. $`4`$ days. That's 2 factors of 10.
7. $`1024`$. $`2^{10} = 1024`$
8. $`0`$. There's no chance in it.
9. To see how sure they can be. If the runs agree, the forecast is good.
:::

## Self-check

> [!CHECK]
> - What does chaos mean here?
> - Why does a start that's 1,000 times better help so little?
> - What can you still say about a chaotic motion?
