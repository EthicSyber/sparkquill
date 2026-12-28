---
title: "DM33: Count the rest"
group: "Unit 3: Counting"
summary: If the things you want are hard to count, count the others and subtract.
---
## What you'll learn

- how to count with the opposite
- what to do with "at least one"
- when the opposite makes it worse

## At least one

How many four-digit codes from 0000 to 9999 have **at least one** 7 in them?

You could go case by case: exactly one 7, exactly two, and so on. But look at the opposite: codes with **no** 7. For them, each place has 9 choices:

```math
9 \cdot 9 \cdot 9 \cdot 9 = 6561
```

All codes together are $`10^4 = 10000`$. So the rest is

```math
10000 - 6561 = 3439
```

More than a third of all codes have a 7 in them. Most people guess fewer.

> [!NOTE]
> If $`U`$ is everything and $`A`$ is what you want:
>
> ```math
> |A| = |U| - |\overline{A}|
> ```

You know the words from [DM7](/tracks/discrete-math/dm07-turn-it-around): the opposite of "at least one is" is "none is". So "at least one" is nearly always a sign to count the rest.

## Not next to each other

5 friends stand in a row for a photo. In how many ways can they do that if Ada and Ben must **not** stand side by side?

All rows: the first place has 5 choices, the next one 4 and so on, so $`5 \cdot 4 \cdot 3 \cdot 2 \cdot 1 = 120`$.

Now the opposite: Ada and Ben **are** side by side. Tie them together, so they're one thing. Then there are 4 things in a row: $`4 \cdot 3 \cdot 2 \cdot 1 = 24`$ ways. For each of them, Ada can stand on the left or on the right of Ben, so it's $`2 \cdot 24 = 48`$.

The rest is $`120 - 48 = 72`$.

## Two things to avoid

A password has 6 characters out of 26 letters and 10 digits. It must have at least one letter **and** at least one digit. How many are allowed?

The opposite of "a letter and a digit" is "no letter **or** no digit". Those are two kinds:

- no digit: $`26^6 = 308915776`$
- no letter: $`10^6 = 1000000`$
- both: none, because each character is one or the other

So subtract both from everything:

```math
36^6 - 26^6 - 10^6 = 1866866560
```

If the two kinds could overlap, you'd have to add the overlap back, as in [DM20](/tracks/discrete-math/dm20-dont-count-twice).

> [!PITFALL]
> The opposite of "at least two" isn't "none". It's "none **or** exactly one". Say the opposite in full words before you calculate.

## When not to do it

How many codes with four digits have at **most** one 7? The opposite is "two, three or four of them", and that's three cases. Here the direct way is shorter: no 7 at all, $`9^4 = 6561`$, or exactly one 7. For exactly one, choose its place in 4 ways, and fill the other three with 9 choices each: $`4 \cdot 9^3 = 2916`$. Together, that's $`6561 + 2916 = 9477`$.

So first write down the cases for both, and take the side with fewer.

> [!TIP]
> Type the whole line at once: `10^4 - 9^4` ([try it](/math#10%5E4%20-%209%5E4)).

## Practice

1. How many of the numbers from 1 to 100 are **not** divisible by 7?
2. You toss a coin 6 times and write down the row of heads and tails. How many rows have at least one head?
3. How many rows of 5 letters from a to z have at least one e?
4. How many three-digit codes from 000 to 999 have at least two equal digits?
5. 6 people stand in a row. In how many ways can they do that if two of them, Cleo and Dan, don't stand side by side?
6. A set has 8 members. How many of its subsets have at least two members?
7. How many three-digit codes have at least one even digit?
8. Say the opposite: "At least three of the lamps are broken."
9. How many codes of 4 letters from a to z have at least one a **and** at least one b?

:::solution Answers
1. $`86`$, because 14 of them are divisible.
2. $`63`$, because $`2^6 - 1 = 63`$. Only the row without heads is out.
3. $`2115751`$, because $`26^5 - 25^5 = 2115751`$.
4. $`280`$, because $`1000 - 10 \cdot 9 \cdot 8 = 280`$.
5. $`480`$, because $`720 - 2 \cdot 120 = 480`$.
6. $`247`$, because $`256 - 1 - 8 = 247`$. The empty set and the 8 sets with one member are out.
7. $`875`$, because $`1000 - 5^3 = 875`$.
8. At most two of them are broken: none, one or two.
9. $`7502`$. No a: $`25^4`$. No b: $`25^4`$. Neither: $`24^4`$. So it's $`26^4 - 2 \cdot 25^4 + 24^4 = 7502`$.
:::

## Self-check

> [!CHECK]
> - Which words tell you to count the rest?
> - What's the opposite of "at least two"?
> - Why do you add the overlap back?

## Checkpoint

The photo with the five friends used a product that goes down to 1. [DM34](/tracks/discrete-math/dm34-everybody-in-a-row) takes a closer look at it.
