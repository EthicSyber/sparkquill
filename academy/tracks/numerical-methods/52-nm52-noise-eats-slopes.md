---
title: "NM52: Noise eats slopes"
group: "Unit 4: Slopes and areas from numbers"
summary: If your values shake a little, a small step makes a slope useless.
---
## What you'll learn

- why small mistakes in the values become large ones in the slope
- how to find the best step
- what you can do about noise

## A step that's too small

Your table has values of $`\sin x`$ with three decimals. You want the slope at 1, from both sides. The true one is 0.5403.

| Step | Value ahead | Value back | Slope | Error |
|---|---|---|---|---|
| $`0.5`$ | $`0.997`$ | $`0.479`$ | $`0.518`$ | $`0.0223`$ |
| $`0.1`$ | $`0.891`$ | $`0.783`$ | $`0.54`$ | $`0.0003`$ |
| $`0.01`$ | $`0.847`$ | $`0.836`$ | $`0.55`$ | $`0.0097`$ |
| $`0.001`$ | $`0.842`$ | $`0.841`$ | $`0.5`$ | $`0.0403`$ |

The step 0.001 gives the **worst** result. The two values are almost the same, and all that's left after the subtraction is their last digit. You know this from [NM8](/tracks/numerical-methods/nm08-when-digits-vanish): a minus between nearly equal numbers eats the good digits. Then you also divide by a tiny number, and that makes the rest huge.

## Two errors pull at the step

Say each value can be wrong by $`d`$, and the third derivative has the size $`M`$. With both sides, there are two parts:

- **The noise:** in the worst case, one value is too large and the other one too small. That's $`\frac{2d}{2h} = \frac{d}{h}`$. It grows if $`h`$ gets smaller.
- **The method:** you know it from [NM48](/tracks/numerical-methods/nm48-look-both-ways). It's $`\frac{M h^2}{6}`$, and it grows if $`h`$ gets larger.

```graph
alt: The error of a slope for steps from 0 to 0.5. A falling dashed curve is the part from noise, a rising dashed curve is the part from the method. The sum has its lowest point near 0.14.
title: Move P to change the step
x: -0.04..0.52
y: -0.012..0.075
xstep: 0.1
ystep: 0.02
dashed curve (t, 0.001/t) for t in 0.0145..0.5
dashed curve (t, t^2/6) for t in 0..0.5
y = 0.001/x + x^2/6 for x in 0.0148..0.5
drag P = (0.3, 0) step 0.01
point (P_x, 0.001/P_x + P_x^2/6)
point (0.144, 0.0104) "best"
show "error at most" = 0.001/P_x + P_x^2/6
```

Together, they make a valley, like in [NM13](/tracks/numerical-methods/nm13-not-too-small). The lowest point is where the slope of the sum is 0:

```math
-\frac{d}{h^2} + \frac{M h}{3} = 0
```

So the best step is the third root of $`\frac{3d}{M}`$:

```math
h = \sqrt[3]{\frac{3d}{M}}
```

With $`d = 0.001`$ and $`M = 1`$, that's about 0.144. Even with this step, the slope can be off by 0.01. **You lose digits.** Three good decimals in the values leave about two in the slope.

## For a computer

A computer's numbers have about 16 digits, so $`d`$ is about $`10^{-16}`$. The best step for both sides is then about $`10^{-5}`$, and the slope has 10 or 11 good digits. For one side, it was about $`10^{-8}`$, with 8 good digits.

For the second derivative, it's worse. The noise is divided by $`h^2`$, so the best step is about $`10^{-4}`$, and only 8 digits are left.

## What helps against noise

- **Take a larger step** than you'd think.
- **Fit a curve first**, as in [LA56](/tracks/linear-algebra/la56-any-curve-you-like), and take its slope. The noise is spread over many points.
- **Take the mean** of several measurements. Four times as many make the noise half as large.
- **Don't take a slope at all**, if an area does the job. In a sum, errors with different signs cancel. That's why areas are easy and slopes are hard.

> [!PITFALL]
> A more clever formula doesn't help. The stencil with five places from [NM50](/tracks/numerical-methods/nm50-more-neighbors) has a much better method error, but it lets the noise through just the same.

> [!TIP]
> `beststep(0.001, 1)` ([try it](/math#beststep%280.001%2C%201%29)) finds the best step. Give it the noise and the size of the third derivative.

## Practice

1. Each value can be wrong by 0.01. You take both sides with $`h = 0.1`$. By how much can the noise change the slope?
2. And with $`h = 0.5`$?
3. $`M = 6`$ and $`h = 0.1`$. How large is the error of the method?
4. $`d = 0.009`$ and $`M = 1`$. What's the best step?
5. How large is the noise part with this step?
6. And the part of the method? Write a decimal.
7. The noise gets 8 times smaller. By which factor does the best step get smaller?
8. Two values, 5.02 and 5.03, are 0.01 apart, and each one can be wrong by 0.005. What's the largest slope that's possible?
9. What's the smallest one?

:::solution Answers
1. $`0.1`$. $`\frac{0.01}{0.1}`$
2. $`0.02`$. $`\frac{0.01}{0.5}`$
3. $`0.01`$. $`\frac{6 \cdot 0.01}{6}`$
4. $`0.3`$. The third root of 0.027
5. $`0.03`$. $`\frac{0.009}{0.3}`$
6. $`0.015`$. $`\frac{0.09}{6}`$
7. $`2`$. The third root of 8
8. $`2`$. $`\frac{5.035 - 5.015}{0.01}`$
9. $`0`$. $`\frac{5.025 - 5.025}{0.01}`$. So you know almost nothing.
:::

## Self-check

> [!CHECK]
> - Which part of the error grows if the step gets smaller?
> - Why do you lose digits, even with the best step?
> - Why is an area less touchy than a slope?

## Checkpoint

You can't make the step as small as you like. But there's another way to a better result: take two mediocre ones, and let their errors cancel. [NM53](/tracks/numerical-methods/nm53-two-poor-guesses).
