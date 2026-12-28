---
title: "ST23: If you already know"
group: "Unit 2: Chance"
summary: New knowledge makes the world smaller, and chances change with it.
---
## What you'll learn

- what $`P(A | B)`$ means
- how to read it from a table
- why $`P(A | B)`$ and $`P(B | A)`$ are different

## Look at fewer people

200 people were asked whether they drink coffee, and whether they get up before 7.

| | Coffee | No coffee | Together |
|---|---|---|---|
| up before 7 | 72 | 18 | 90 |
| up later | 48 | 62 | 110 |
| together | 120 | 80 | 200 |

You choose one person. The chance that they drink coffee is $`\frac{120}{200} = 0.6`$.

Now somebody tells you: this person gets up before 7. That changes everything. 110 people are out of the game, and only the 90 in the first row are left. 72 of these drink coffee, so the chance is $`\frac{72}{90} = 0.8`$.

This is called a **conditional probability**. You write

```math
P(\text{coffee} | \text{early}) = 0.8
```

and say "the probability of coffee, **given** early". What you know stands behind the bar.

> **$`P(A | B) = \frac{P(A \text{ and } B)}{P(B)}`$**

With chances instead of people, it's the same: $`\frac{0.36}{0.45} = 0.8`$. The part that's left becomes the new whole.

## Not the same backwards

Turn the bar around. How likely does somebody who drinks coffee get up before 7? Now the 120 coffee drinkers are the whole:

```math
P(\text{early} | \text{coffee}) = \frac{72}{120} = 0.6
```

That's another question, with another answer. Sometimes the difference is huge. Nearly everybody who plays in the national basketball team is tall. But hardly anybody who is tall plays in the national team.

> [!PITFALL]
> "80% of the early birds drink coffee" doesn't mean that "80% of the coffee drinkers are early birds". In court, in medicine and in the news, people mix up $`P(A | B)`$ and $`P(B | A)`$ all the time. Always ask: a share **of whom**?

## Independent again

Now you can say precisely what independent means:

> **$`A`$ and $`B`$ are independent if $`P(A | B) = P(A)`$.** Knowing $`B`$ changes nothing.

Coffee and early aren't: 0.8 isn't 0.6. That doesn't tell you *why*. Maybe coffee helps people to get up. Maybe people who have to get up need coffee. Maybe both come from having a job.

## Multiply it back

Solve the formula for "and":

> **$`P(A \text{ and } B) = P(B) \cdot P(A | B)`$**

That's what you did along the branches in [ST22](/tracks/statistics/st22-without-putting-back). The chances in the second step of a tree are conditional: they're worth something only if the first step went that way.

*30% of the emails are spam. 90% of the spam contains the word "free".* So $`0.3 \cdot 0.9 = 0.27`$, and 27% of all emails are spam with "free" in it.

> [!TIP]
> [`given(0.36, 0.45)`](/math#given%280.36%2C%200.45%29) divides the chance of both by the chance of what you know. If a question confuses you, invent 1000 people and make a table.

## Practice

Of 80 students, 40 take the bus. 35 of the 40 bus riders live far away, and 21 of the other 40 do, too.

1. How likely does a student take the bus?
2. How likely does a student live far away? Type a decimal.
3. A student takes the bus. How likely do they live far away?

You roll one die, and somebody tells you something.

4. It's an even number. How likely is it a 6?
5. It's above 4. How likely is it a 6?
6. It's below 5. How likely is it a 3?

Use the formulas.

7. $`P(A \text{ and } B) = 0.2`$ and $`P(B) = 0.5`$. What's $`P(A | B)`$?
8. It rains with the chance 0.2. If it rains, your bus is late with the chance 0.3. How likely are rain and a late bus?
9. $`P(A) = 0.3`$ and $`P(A | B) = 0.5`$. Are $`A`$ and $`B`$ independent?

:::solution Answers
1. $`\frac{1}{2}`$
2. 0.7
3. $`\frac{7}{8}`$
4. $`\frac{1}{3}`$
5. $`\frac{1}{2}`$
6. $`\frac{1}{4}`$
7. 0.4
8. 0.06
9. No
:::

## Self-check

> [!CHECK]
> - What stands behind the bar in $`P(A | B)`$?
> - Why can $`P(A | B)`$ and $`P(B | A)`$ be so different?
> - What does independent mean for $`P(A | B)`$?

## Checkpoint

A test is positive. Does that mean you're ill? That's the question with the bar turned around: [ST24](/tracks/statistics/st24-turn-it-around).
