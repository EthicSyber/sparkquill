---
title: "CA28: One more"
group: "Unit 2: What derivatives are good for"
summary: What does one more piece cost, and is it worth it? In business, the derivative is called "marginal".
---
## What you'll learn

- what marginal cost and marginal revenue are
- why the best amount is where they're equal
- when each piece costs the least

## The next one

A workshop makes mugs. Making $`x`$ mugs a day costs this many dollars:

```math
C(x) = 900 + 4x + 0.01x^2
```

900 for the rent, 4 for the clay of each mug, and a bit more and more for extra hours. *What does one more mug cost if you already make 100?*

```math
C'(x) = 4 + 0.02x \qquad C'(100) = 6
```

About 6 dollars. The exact answer is $`C(101) - C(100) = 6.01`$. The derivative is the easy way to nearly the same number, because one mug is a small step ([CA25](/tracks/calculus/ca25-close-enough)).

Economists say **marginal cost** for $`C'(x)`$. The rent doesn't matter for it. It's paid anyway.

## Is it worth it?

To sell $`x`$ mugs a day, the price has to be $`20 - 0.03x`$ dollars. So this comes in, the **revenue**:

```math
R(x) = x(20 - 0.03x) = 20x - 0.03x^2 \qquad R'(x) = 20 - 0.06x
```

The profit is $`P(x) = R(x) - C(x)`$. As long as one more mug brings in more than it costs, make it. Stop when both are the same:

```math
P'(x) = R'(x) - C'(x) = 0 \qquad R'(x) = C'(x)
```

> **The profit is largest where marginal revenue equals marginal cost.**

Here, $`20 - 0.06x = 4 + 0.02x`$ gives $`x = 200`$. The price is then 14 dollars, and the profit is $`P(200) = 700`$ dollars a day.

```graph
alt: Dollars against mugs a day: the revenue y = 20x minus 0.03 x squared and dashed the cost y = 900 + 4x + 0.01 x squared. A slider moves the number of mugs from 0 to 400. A segment between the two curves shows the profit, which is largest at 200.
title: Revenue and cost (dashed)
x: 0..400
y: 0..4500
xstep: 50
ystep: 500
slider a = 120 (0..400 step 10)
y = 20x - 0.03x^2
dashed curve (t, 900 + 4t + 0.01t^2) for t in 0..400
segment (a, 900 + 4a + 0.01a^2) (a, 20a - 0.03a^2)
point (a, 20a - 0.03a^2)
point (a, 900 + 4a + 0.01a^2)
show "marginal revenue" = 20 - 0.06a
show "marginal cost" = 4 + 0.02a
show "profit" = 16a - 0.04a^2 - 900
```

Look at the two curves at 200. The gap is widest where they're parallel.

## The cheapest mug

The **average cost** is $`\frac{C(x)}{x}`$. With few mugs, the rent makes each one expensive. With many, the extra hours do.

```math
A(x) = \frac{900}{x} + 4 + 0.01x \qquad A'(x) = -\frac{900}{x^2} + 0.01
```

It's 0 at $`x = 300`$, where each mug costs $`A(300) = 10`$ dollars on average. And one more mug costs $`C'(300) = 10`$ dollars, too. That's no accident. If the next one is cheaper than the average, it pulls the average down. If it's more expensive, it pulls it up. It's the same with your grades.

> [!PITFALL]
> The cheapest mug isn't the best plan. At 300 mugs the average cost is lowest, but the profit is largest at 200.

## Practice

The cost is $`C(x) = 200 + 3x + 0.05x^2`$ in problems 1 to 3.

1. What's $`C'(x)`$?
2. You make 40 pieces. What does one more cost, in dollars? Use the derivative.
3. What does it cost exactly?
4. $`R(x) = 50x - 0.5x^2`$. What's the marginal revenue at 30?
5. One more piece brings in 12 dollars and costs 9. Should you make it?
6. $`R(x) = 50x - 0.5x^2`$ and $`C(x) = 100 + 10x`$. How many pieces bring the largest profit?
7. How large is that profit, in dollars?
8. $`C(x) = 100 + 2x + x^2`$. For how many pieces is the average cost the lowest?

:::solution Answers
1. $`3 + 0.1x`$
2. $`7`$
3. $`7.05`$, because $`C(41) - C(40) = 7.05`$.
4. $`20`$
5. Yes. It adds 3 dollars to the profit.
6. $`40`$
7. $`700`$
8. $`10`$
:::

## Self-check

> [!CHECK]
> - What does "marginal" mean?
> - Why doesn't the rent change the best amount?
> - When does the average go down?

## Checkpoint

Time to put it all together: [CA29](/tracks/calculus/ca29-derivatives-at-work).
