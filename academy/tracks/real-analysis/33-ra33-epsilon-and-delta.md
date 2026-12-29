---
title: "RA33: Epsilon and delta"
group: "Unit 3: Continuity"
summary: The definition is a game with two players, and the order of the moves is everything.
---
## What you'll learn

- who chooses $`\varepsilon`$, who chooses $`\delta`$, and in which order
- what it means that a number is **not** the limit
- your first proofs with $`\delta`$

## Two players

The skeptic names an $`\varepsilon`$. You look at it and answer with a $`\delta`$. Then the skeptic tries every $`x`$ in your strip. You win the round if none of the values leaves the band. The limit is right if you can win **every** round.

So the order is: first $`\varepsilon`$, then $`\delta`$, then $`x`$. Your $`\delta`$ may depend on $`\varepsilon`$, but not on $`x`$, because $`x`$ comes last.

What if you swap the first two moves? "There's a $`\delta`$ that works for each $`\varepsilon`$" would mean that in one fixed strip, the value is closer to $`L`$ than every positive number. Then $`f(x) = L`$ in the whole strip. That's far too much to ask.

## A straight line

Show that $`\lim_{x \to 2} (3x - 1) = 5`$.

**Search.** What do you want? $`|3x - 1 - 5| < \varepsilon`$. That's $`3|x - 2| < \varepsilon`$, so $`|x - 2| < \frac{\varepsilon}{3}`$. There's your $`\delta`$.

**Proof.** Let $`\varepsilon > 0`$. Take $`\delta = \frac{\varepsilon}{3}`$. For $`0 < |x - 2| < \delta`$:

```math
|(3x - 1) - 5| = 3|x - 2| < 3\delta = \varepsilon
```

The search runs backwards, from the wish to the $`\delta`$. The proof runs forwards. In a book, you often only see the proof, and the $`\delta`$ seems to fall from the sky. Now you know where it comes from.

> [!NOTE]
> For $`f(x) = mx + b`$ with $`m \ne 0`$, $`\delta = \frac{\varepsilon}{|m|}`$ works at every place. The steeper the line, the narrower the strip.

## Saying no

When is $`L`$ **not** the limit? If the skeptic can win a round:

> [!NOTE]
> $`L`$ isn't the limit at $`a`$ if there's an $`\varepsilon > 0`$ so that every strip around $`a`$ has an $`x \ne a`$ with $`|f(x) - L| \ge \varepsilon`$.

*An example:* $`f(x) = \frac{|x|}{x}`$ has no limit at 0. Let $`L`$ be any number, and take $`\varepsilon = 1`$. In every strip there's an $`x`$ with the value 1 and one with the value $`-1`$. These two are 2 apart. If $`L`$ were closer to both of them than 1, the detour over $`L`$ would be shorter than 2. So one of them is at least 1 away from $`L`$.

## Smaller is always fine

If $`\delta`$ works, then every smaller positive number works, too: a narrower strip has fewer $`x`$ in it. So you never have to look for the **largest** $`\delta`$. Take one that's easy to prove.

And you only have to win against **small** $`\varepsilon`$. A $`\delta`$ for $`\varepsilon = 0.1`$ also works for $`\varepsilon = 5`$.

> [!PITFALL]
> A single $`\varepsilon`$ proves nothing. If you check that $`\varepsilon = 0.01`$ works, the skeptic takes 0.001. The proof has to have the letter $`\varepsilon`$ in it.

> [!TIP]
> `delta(3x - 1, 2, 1/100)` ([try it](/math#delta%283x%20-%201%2C%202%2C%201%2F100%29)) plays one round for you. Compare it with $`\frac{\varepsilon}{3}`$.

## Practice

Give the $`\delta`$ for the line.

1. $`f(x) = 4x + 1`$ and $`\varepsilon = \frac{1}{10}`$
2. $`f(x) = \frac{x}{2} - 3`$ and $`\varepsilon = \frac{1}{10}`$
3. $`f(x) = 7 - 5x`$ and $`\varepsilon = 1`$

True or false?

4. If $`\delta = 0.1`$ works, then $`\delta = 0.05`$ works, too.
5. If $`\delta = 0.1`$ works, then $`\delta = 0.2`$ works, too.
6. $`\delta`$ may depend on $`x`$.
7. $`\delta`$ may depend on $`\varepsilon`$.

And now:

8. $`f(x) = \frac{|x|}{x}`$ and the skeptic says $`\varepsilon = 3`$. You say $`L = 0`$. Do you win this round?
9. For $`f(x) = 10`$, the skeptic names $`\varepsilon`$ at the place $`a = 1`$. Which $`\delta`$ do you take?

:::solution Answers
1. $`\frac{1}{40}`$, or anything smaller.
2. $`\frac{1}{5}`$. Here the strip can be wider than the band.
3. $`\frac{1}{5}`$. Only the size of the slope counts.
4. True. A narrower strip has fewer places in it.
5. False. It can work, but it doesn't have to.
6. False. First comes $`\delta`$, and then every $`x`$ in the strip is tried.
7. True. You see $`\varepsilon`$ before you choose.
8. Yes. The values are 1 and $`-1`$, and both are closer to 0 than 3. You lose for $`\varepsilon = 1`$.
9. Any one. The distance is always 0.
:::
