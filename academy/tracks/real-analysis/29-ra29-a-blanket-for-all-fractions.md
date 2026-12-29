---
title: "RA29: A blanket for all fractions"
group: "Unit 2: Infinite sums"
summary: Fractions are everywhere, and still they take up no room at all.
---
## What you'll learn

- how to put all fractions in a list
- how to cover them with intervals of a tiny total length
- what "almost all numbers" means

## A list with everything on it

[RA4](/tracks/real-analysis/ra04-fractions-everywhere) showed that there's a fraction in every gap, however small. So you'd think that they fill the line nearly completely. They don't, and here's the proof.

First, put the fractions between 0 and 1 in a list, by the number below the line:

```math
\frac{1}{2}, \quad \frac{1}{3}, \frac{2}{3}, \quad \frac{1}{4}, \frac{3}{4}, \quad \frac{1}{5}, \frac{2}{5}, \frac{3}{5}, \frac{4}{5}, \quad \dots
```

Every one of them gets its turn after finitely many steps. A set that you can list like this is called **countable**. You met that in [DM29](/tracks/discrete-math/dm29-a-hotel-with-no-end), where a hotel without an end found room for everybody.

## The blanket

Now choose a tiny length, say $`\varepsilon = \frac{1}{100}`$. Put an interval of the length $`\frac{\varepsilon}{2}`$ around the first fraction, one of the length $`\frac{\varepsilon}{4}`$ around the second, $`\frac{\varepsilon}{8}`$ around the third, and so on. Every fraction is covered. And the total length is at most

```math
\frac{\varepsilon}{2} + \frac{\varepsilon}{4} + \frac{\varepsilon}{8} + \dots = \varepsilon
```

So all fractions between 0 and 1 fit under a blanket of the length 0.01. Or 0.000001. Each fraction has a whole interval around it, with endlessly many other fractions in it, and still the blanket stays that short.

> [!NOTE]
> A set has **length zero** (or **measure zero**) if for each $`\varepsilon > 0`$, you can cover it with a list of intervals whose lengths add up to at most $`\varepsilon`$.

> [!NOTE]
> Every countable set has length zero.

## What's left over?

The blanket has the length 0.01. So most of the interval from 0 to 1 lies bare: a part of the length 0.99 or more, without a single fraction. All those numbers are irrational. If you throw a dart at the line, it hits an irrational number "almost surely".

One step is still missing. How do you know that $`[0, 1]`$ itself doesn't fit under a short blanket? It sounds clear, but so did the opposite for the fractions. It's true: **if a list of intervals covers $`[0, 1]`$, their lengths add up to at least 1.** The proof needs a tool from unit 3. It turns the endless list into a finite one, and for finitely many intervals, you can go from 0 to 1, one interval after the other.

## Two kinds of small

So there are two ways to say that a set is small, and they don't agree:

| | How many? | How much room? | Is one in every gap? |
|---|---|---|---|
| fractions | countable | length 0 | yes |
| irrational numbers | far more | everything | yes |
| $`[0, 0.001]`$ | far more | 0.001 | no |

"Everywhere" and "nearly everything" are different things. That's worth remembering in unit 4, when you ask which functions have an integral. The answer will be about sets of length zero.

> [!PITFALL]
> The intervals overlap, and the bare part isn't one long piece. Between any two bare numbers, there's a bit of blanket, because there's a fraction. You can't draw it.

> [!TIP]
> `blanket(1/100, 8)` ([try it](/math#blanket%281%2F100%2C%208%29)) puts the first eight intervals around their fractions.

## Practice

The fractions get intervals of the length $`\frac{\varepsilon}{2^k}`$, with $`\varepsilon = \frac{1}{10}`$.

1. How long is the interval around the first fraction?
2. How long are the first three together?
3. How much of $`[0, 1]`$ is bare, at least?

Does it have length zero?

4. The set of all whole numbers.
5. The set $`\{0\}`$.
6. All numbers between 0 and $`\frac{1}{1000}`$.
7. All numbers with finitely many digits, such as 0.25 and 0.1234.

And now:

8. $`A`$ and $`B`$ have length zero. Does $`A`$ together with $`B`$?
9. The fractions are in every gap of the line. What's their length, all together?

:::solution Answers
1. $`\frac{1}{20}`$.
2. $`\frac{1}{20} + \frac{1}{40} + \frac{1}{80} = \frac{7}{80}`$.
3. $`\frac{9}{10}`$.
4. Yes. It's countable.
5. Yes. One tiny interval is enough.
6. No. Its length is $`\frac{1}{1000}`$.
7. Yes. They are fractions.
8. Yes. Use half of $`\varepsilon`$ for each of them.
9. $`0`$. Being everywhere needs no room.
:::
