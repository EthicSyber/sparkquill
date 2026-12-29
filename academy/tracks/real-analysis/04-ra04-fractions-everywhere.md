---
title: "RA4: Fractions everywhere"
group: "Unit 1: Numbers and limits"
summary: Between any two real numbers, there's a fraction. And there's a number that isn't one, too.
---
## What you'll learn

- how to find a fraction between any two numbers
- what dense means
- why the holes are everywhere, too

## Steps that are small enough

Take two real numbers $`a < b`$, however close they are. Is there a fraction between them?

Think of a long walk on the number line. Your steps have the length $`\frac{1}{n}`$. If your steps are shorter than the gap from $`a`$ to $`b`$, you can't jump over it. So you'll put a foot into it.

> [!NOTE]
> Between any two real numbers $`a < b`$, there's a fraction. The fractions are **dense** in $`\mathbb{R}`$.

> **Why?** By Archimedes, there's an $`n`$ with $`\frac{1}{n} < b - a`$. Let $`m`$ be the first whole number above $`na`$. Then $`m - 1 \le na < m`$. Divide by $`n`$: $`a < \frac{m}{n}`$, and $`\frac{m}{n} \le a + \frac{1}{n} < a + (b - a) = b`$. ∎

**An example.** Find a fraction between $`\sqrt{2} \approx 1.4142`$ and $`1.42`$. The gap is about 0.0058, so $`n = 200`$ is enough. $`200\sqrt{2} \approx 282.8`$, so $`m = 283`$. The fraction is $`\frac{283}{200} = 1.415`$.

```graph
alt: A number line. Steps of 1/200 are marked by points at 1.405, 1.41, 1.415, 1.42 and 1.425. The gap from the square root of 2 to 1.42 is marked by a line above, and the point 1.415 is below it.
title: A step lands in the gap
grid: none
x: 0..9.6
y: -1..1
segment (0.4, 0) (9.2, 0)
segment (4.484, 0.35) (6.8, 0.35)
point (0.800, 0)
point (2.800, 0) "282/200"
point (4.800, 0) "283/200"
point (6.800, 0)
point (8.800, 0)
```

## Once is never enough

If there's one fraction between $`a`$ and $`b`$, there are infinitely many. Call the first one $`r`$. Then there's one between $`a`$ and $`r`$, and so on.

And the other numbers? A number that isn't a fraction is called **irrational**.

> [!NOTE]
> Between any two real numbers $`a < b`$, there's also an irrational number.

> **Why?** Take a fraction $`r`$ between $`a`$ and $`b`$. Now add a tiny irrational number: $`r + \frac{\sqrt{2}}{n}`$, with an $`n`$ so large that you stay below $`b`$. If this sum were a fraction, then $`\sqrt{2} = n \cdot (\text{sum} - r)`$ would be one, too. ∎

So both kinds are everywhere, mixed as finely as you like. You can't zoom in far enough to see only one kind. You'll meet functions that use this in unit 3, and they look very strange.

> [!NOTE]
> Every real number $`x`$ is the supremum of all fractions below $`x`$.

> **Why?** $`x`$ is an upper bound. And if you take away $`\varepsilon`$, there's still a fraction between $`x - \varepsilon`$ and $`x`$. ∎

So the fractions are enough to describe each real number exactly. That's why a calculator can get as close to $`\pi`$ as you pay for.

> [!PITFALL]
> Dense doesn't mean "all". The fractions are dense, and still, most numbers aren't fractions. In unit 2, you'll see how little room the fractions take.

> [!TIP]
> `fractionin(sqrt(2), 1.42)` ([try it](/math#fractionin%28sqrt%282%29%2C%201.42%29)) shows the steps of the proof, and then the simplest fraction in the gap.

## Practice

Use the proof: take the smallest $`n`$ with $`\frac{1}{n} < b - a`$, and then the first whole number $`m`$ above $`na`$. Which fraction do you get?

1. $`a = 0.3`$ and $`b = 0.6`$
2. $`a = \frac{1}{3}`$ and $`b = \frac{1}{2}`$
3. $`a = 2.1`$ and $`b = 2.2`$

Is it irrational?

4. $`3 + \sqrt{2}`$
5. $`\sqrt{2} \cdot \sqrt{2}`$
6. $`\frac{\sqrt{2}}{1000}`$

And now:

7. What's the supremum of all fractions below $`\sqrt{7}`$?
8. Is there a smallest fraction above 0?
9. Is the set of all numbers $`\frac{m}{10}`$ with whole $`m`$ dense in $`\mathbb{R}`$?

:::solution Answers
1. $`\frac{1}{2}`$. $`\frac{1}{4} < 0.3`$, and $`4 \cdot 0.3 = 1.2`$, so it's $`\frac{2}{4}`$.
2. $`\frac{3}{7}`$. The gap is $`\frac{1}{6}`$, so $`n = 7`$, and $`\frac{7}{3} \approx 2.33`$.
3. $`\frac{24}{11}`$. $`n = 11`$, and $`11 \cdot 2.1 = 23.1`$.
4. Yes. Take away 3, and $`\sqrt{2}`$ would be a fraction.
5. No. It's 2.
6. Yes. Multiply by 1000.
7. $`\sqrt{7}`$. Every real number is the supremum of the fractions below it.
8. No. There's one between 0 and every other.
9. No. There's none between 0.01 and 0.02.
:::

## Self-check

> [!CHECK]
> - Why must the steps be shorter than the gap?
> - What does dense mean?
> - How do you get an irrational number between two others?
