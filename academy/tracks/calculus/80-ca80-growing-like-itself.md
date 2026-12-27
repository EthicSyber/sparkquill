---
title: "CA80: Growing like itself"
group: "Unit 6: Differential equations"
summary: The more there is, the faster it changes. That's one short equation, and it's everywhere.
---
## What you'll learn

- why $`y' = ky`$ always leads to an exponential function
- how to find $`k`$ from two measurements
- doubling times, half-lives, and how to date a bone

## The equation

Interest, bacteria, radioactive atoms, a drug in the blood: the change is a fixed share of what's there. So

```math
y' = k y
```

Separate, integrate, and you get $`y = C e^{kt}`$. At $`t = 0`$ that's $`C`$, so $`C`$ is what you start with:

```math
y = y_0 e^{kt}
```

For $`k > 0`$ it grows, for $`k < 0`$ it decays. You know these functions from [AT38](/tracks/algebra-2/at38-doubling-and-halving). New is the reason: they're the **only** functions that change in proportion to themselves.

## Doubling and halving

When is there twice as much? When $`e^{kt} = 2`$. The amount at the start doesn't matter:

```math
t_2 = \frac{\ln 2}{k} \approx \frac{0.693}{k}
```

For decay, the same formula with $`\left\vert k\right\vert`$ gives the **half-life**.

*Something grows by $`k = 0.05`$ a year. When has it doubled?* After $`\frac{0.693}{0.05} \approx 13.9`$ years.

> [!NOTE]
> Banks use 72 instead of 69.3, because it's easier to divide: at 6 percent, money doubles in about $`72 : 6 = 12`$ years.

## Find k from two measurements

*A culture has 200 bacteria. After 3 hours, there are 600. How many are there after 5 hours?*

The start is $`y_0 = 200`$. The second measurement gives $`k`$:

```math
600 = 200 e^{3k} \qquad 3k = \ln 3 \qquad k = \frac{\ln 3}{3} \approx 0.366
```

So after 5 hours:

```math
200 e^{5 \cdot \ln(3)/3} = 200 \cdot 3^{5/3} \approx 1248
```

## How old is a bone?

Living things take in carbon-14 all the time. After death, it decays with a half-life of 5730 years. *A bone has only 30 percent of its carbon-14 left. How old is it?*

```math
0.3 = e^{-kt} \qquad k = \frac{\ln 2}{5730} \qquad t = \frac{-\ln 0.3}{\ln 2} \cdot 5730 \approx 9953
```

It's about 10,000 years old. After 50,000 years, so little is left that the method stops working.

```graph
alt: The share of carbon-14 that's left falls from 1 to one half after 5.73 thousand years, to one quarter after twice that time, and so on. A dashed line at the height 0.3 meets the curve at about 10.
title: One half, one quarter, one eighth
x: -1..24
y: -0.1..1.1
xstep: 5
ystep: 0.25
y = 2^(-x/5.73) for 0..24
point (5.73, 0.5)
point (11.46, 0.25)
point (17.19, 0.125)
dashed segment (0, 0.3) (9.953, 0.3)
dashed segment (9.953, 0.3) (9.953, 0)
point (9.953, 0.3) "30% left"
```

> [!PITFALL]
> $`k = 0.05`$ isn't the same as "5 percent more each year". After one year you have $`e^{0.05} \approx 1.0513`$ times as much. For 5 percent a year, take $`k = \ln 1.05 \approx 0.0488`$.

> [!TIP]
> [`y' = 0.05y, y(0) = 200`](/math#y%27%20%3D%200.05y%2C%20y%280%29%20%3D%20200) gives the function, and [`solve(200*e^(3k) = 600)`](/math#solve%28200%2Ae%5E%283k%29%20%3D%20600%29) finds $`k`$.

## Practice

1. Solve $`y' = 0.2y`$ with $`y(0) = 50`$. Use $`t`$ for the time.
2. Solve $`y' = -3y`$ with $`y(0) = 7`$. Use $`t`$ for the time.
3. What's the doubling time for $`k = 0.02`$? Write it exactly.
4. A half-life is 8 days. What's $`k`$ in $`y' = -ky`$?
5. A population grows from 100 to 400 in 6 years. What's its doubling time?
6. How much is left after 3 half-lives?
7. $`y' = ky`$, $`y(0) = 10`$ and $`y(2) = 90`$. What's $`y(1)`$?
8. A drug has a half-life of 4 hours. After how many hours is one sixteenth left?
9. You drink a coffee with 100 mg of caffeine at 3 PM. The half-life is 5 hours. How many mg are left at 1 AM?

:::solution Answers
1. $`y = 50 e^{0.2t}`$
2. $`y = 7 e^{-3t}`$
3. $`\dfrac{\ln 2}{0.02} = 50 \ln 2`$, which is about 34.7
4. $`k = \dfrac{\ln 2}{8}`$, which is about 0.087
5. 3 years, because it doubled twice.
6. $`\dfrac{1}{8}`$
7. 30. It triples in each unit of time.
8. 16 hours, because $`16 = 2^4`$.
9. 25 mg, after two half-lives.
:::

## Self-check

> [!CHECK]
> - What do money, bacteria and atoms have in common here?
> - Why doesn't the doubling time depend on the start?
> - What's the difference between $`k = 0.05`$ and 5 percent a year?

## Checkpoint

Hot coffee cools down, too. But it doesn't go to 0 degrees: [CA81](/tracks/calculus/ca81-cooling-down).
