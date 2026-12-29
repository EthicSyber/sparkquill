---
title: "NM8: When digits vanish"
group: "Unit 1: Rounding and errors"
summary: Subtract two numbers that are nearly the same, and most of what you knew is gone.
---
## What you'll learn

- what cancellation is
- why a minus can turn a tiny error into a huge one
- how to see it coming

## Nearly the same

How much longer is a side of 10.05 meters than one of 10 meters? 0.05 meters. No problem, as long as the numbers are exact. But what if 10.05 was rounded?

Let the machine with 4 digits calculate $`\sqrt{101} - 10`$:

```math
\sqrt{101} = 10.0498... \to 10.05
```

```math
10.05 - 10 = 0.05
```

The true value is 0.049876. The machine is off by about 0.25%, although it rounded only once, and by less than 0.002%. The error has grown to more than a hundred times its size. Where did that happen?

Not at the root. Its last digit was a little off, as always. And not in the subtraction either: $`10.05 - 10`$ is exactly 0.05. But look at the digits:

```text
  10.05        four digits, the last one is rounded
- 10.00
-------
   0.05        only the last one is left
```

The three good digits in front were the same in both numbers. They **canceled**, and what's left is the one digit that was rounded.

> **Cancellation: when you subtract two numbers that are nearly equal, the good digits in front vanish, and the rounded ones at the end take over.**

## The absolute error stays

It gets clearer with the errors from [NM1](/tracks/numerical-methods/nm01-how-wrong-is-it). The absolute error is the same before and after the minus: about 0.0001. But before, the number was about 10, and after, it's only 0.05. The error is now compared with something 200 times smaller, so the **relative** error is 200 times larger.

## Total loss

It can get worse. What's $`1 - \cos(0.01)`$, with 4 digits? The cosine is 0.99995, so the machine stores 1.000. Then $`1 - 1 = 0`$. The true value is about 0.00005. **All** digits are gone.

With 16 digits, the same happens a little later. At $`x = 10^{-8}`$, any computer says that $`1 - \cos x`$ is 0, and that's wrong by 100%.

## See it coming

Watch out for a minus between two numbers that are nearly equal. Typical places:

- $`\sqrt{x + 1} - \sqrt{x}`$ for a large $`x`$
- $`1 - \cos x`$ and $`e^x - 1`$ for a small $`x`$
- $`-b + \sqrt{b^2 - 4ac}`$, if $`b^2`$ is much larger than $`4ac`$
- a slope, $`\frac{f(x + h) - f(x)}{h}`$, for a small $`h`$

> [!PITFALL]
> The minus isn't the culprit. It only shows an error that was already there. If both numbers are exact, you may subtract them without any fear, no matter how close they are.

> [!TIP]
> `fewdigits(sqrt(101) - 10, 4)` ([try it](/math#fewdigits%28sqrt%28101%29%20-%2010%2C%204%29)) shows each step, and `fewdigits(1 - cos(0.01), 4)` ([try it](/math#fewdigits%281%20-%20cos%280.01%29%2C%204%29)) the total loss.

## Practice

1. A machine keeps 4 significant digits. What does it say for $`\sqrt{102} - 10`$?
2. Two lengths are 25.13 and 25.11 centimeters, both rounded to 4 digits. How many good digits can their difference have at most?
3. Both are off by 0.005 at most. By how much can the difference be off at most?
4. The difference is 0.02. How many percent of that is the possible error?
5. A machine keeps 3 significant digits. What does it say for $`1 - \cos(0.05)`$? The cosine is 0.99875.
6. The machine keeps 5 significant digits. What does it say for $`\sqrt{10001} - 100`$? The root is 100.004999...
7. Where do digits cancel for a large $`x`$: in $`\sqrt{x + 1} - \sqrt{x}`$ or in $`\sqrt{x + 1} + \sqrt{x}`$?
8. Two numbers have the same first 10 digits, and you know 16 digits of each. How many good digits are left after subtracting?
9. You count 1002 and 1001 people, both exactly. How large is the error of the difference?

:::solution Answers
1. $`0.1`$. $`\sqrt{102} \approx 10.0995`$ is stored as 10.10.
2. $`1`$. The first three digits cancel.
3. $`0.01`$. $`0.005 + 0.005`$
4. $`50`$ percent. $`\frac{0.01}{0.02} = 0.5`$
5. $`0.001`$. $`0.99875 \to 0.999`$, and the true value is 0.00125.
6. $`0`$. With 5 digits, the root is stored as 100.00.
7. In $`\sqrt{x + 1} - \sqrt{x}`$. In a sum, nothing cancels.
8. $`6`$. $`16 - 10`$
9. $`0`$. Both numbers were exact.
:::

## Self-check

> [!CHECK]
> - What happens to the absolute error in a subtraction, and what happens to the relative one?
> - Why isn't the minus itself the problem?
> - Where should you expect cancellation?

## Checkpoint

You can't get lost digits back. But you can keep them from getting lost, with a little algebra. [NM9](/tracks/numerical-methods/nm09-write-it-another-way).
