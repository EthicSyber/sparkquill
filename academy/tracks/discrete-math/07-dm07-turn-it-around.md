---
title: "DM7: Turn it around"
group: "Unit 1: Logic and proofs"
summary: Not all means there is one that doesn't. And with two of these words, the order changes everything.
---
## What you'll learn

- how to say the opposite of "for all" and "there is"
- how to read statements with both of them
- why their order counts

## Not all

What's the opposite of "Everybody likes pizza"? Not "Nobody likes pizza". It's enough that **one** person doesn't like it:

```math
\neg(\forall x: P(x)) \equiv \exists x: \neg P(x)
```

$`P(x)`$ is short for any sentence with the gap $`x`$. And the opposite of "Somebody can sing" is "Everybody can't", in better words "Nobody can":

```math
\neg(\exists x: P(x)) \equiv \forall x: \neg P(x)
```

"Not" moves past the sign and turns it over: $`\forall`$ becomes $`\exists`$, and $`\exists`$ becomes $`\forall`$. That's De Morgan again. "For all" is a very long "and", and "there is" is a very long "or".

With an arrow inside, use what you know from [DM3](/tracks/discrete-math/dm03-same-meaning-other-words). The opposite of "All birds can fly" is this:

```math
\neg(\forall x: B(x) \to F(x)) \equiv \exists x: B(x) \land \neg F(x)
```

There's a bird that can't fly. Hello, penguin.

## Two at once

- For every person, there's a day that is their birthday.
- There's a day that is the birthday of every person.

Only two words changed places. The first sentence is true. The second one says that we all have our birthday on the same day.

In the first one, the day may depend on the person. In the second one, one day has to work for everybody:

| Statement | In words | True? |
|---|---|---|
| $`\forall x \, \exists y: y > x`$ | For each number, there's a larger one. | yes |
| $`\exists y \, \forall x: y > x`$ | There's a number that is larger than all. | no |

Read such a line like a game. "For all" is the move of your opponent, and "there is" is yours. You win if the sentence is true in the end. In the first line, your opponent says a number, and **then** you answer. That's easy: add 1. In the second one, you have to go first.

```graph
alt: The plane with the line y = x. The part above it is marked. An upright line at x can be moved, and it always goes into the marked part.
title: For each x, is there a y above the line?
x: -5..5
y: -5..5
xstep: 1
ystep: 1
slider a = 2 (-5..5 step 1)
y > x
x = a
point (a, a)
```

Every upright line gets into the marked part, so for each $`x`$ there's a $`y`$. But no level line lies in it completely, so no $`y`$ works for all.

If both words are the same, the order doesn't matter. $`\forall x \, \forall y`$ is the same as $`\forall y \, \forall x`$.

## The opposite of a long one

Go from left to right. Turn each sign over, and at the end, turn the sentence around:

```math
\neg(\forall x \, \exists y: x + y = 0) \equiv \exists x \, \forall y: x + y \ne 0
```

You've met a famous example, if you've done calculus. "$`f(x)`$ gets as close to $`L`$ as you like" is "for every distance $`\varepsilon`$, there's a $`\delta`$ so that for all $`x`$…". It has three of these words, and that's why it's hard to read. Now you can take it apart.

> [!PITFALL]
> "All that glitters is not gold" is meant as "Not all that glitters is gold". Everyday language is sloppy with "all" and "not". In math, say which one comes first.

> [!TIP]
> The tools can be put into each other. `forall(exists(x + y = 5, y, 0, 5), x, 0, 5)` ([try it](/math#forall%28exists%28x%20%2B%20y%20%3D%205%2C%20y%2C%200%2C%205%29%2C%20x%2C%200%2C%205%29)) and `exists(forall(x + y = 5, x, 0, 5), y, 0, 5)` ([try it](/math#exists%28forall%28x%20%2B%20y%20%3D%205%2C%20x%2C%200%2C%205%29%2C%20y%2C%200%2C%205%29)) have different answers.

## Practice

Say the opposite.

1. All swans are white.
2. There is a number that is larger than all.
3. $`\forall x: x^2 > 3`$
4. $`\exists x: x < 0`$
5. $`\forall x \, \exists y: y < x`$

True or false for real numbers?

6. $`\forall x \, \exists y: x + y = 0`$
7. $`\exists y \, \forall x: x + y = 0`$
8. $`\exists y \, \forall x: x \cdot y = 0`$

And one more:

9. $`x`$ and $`y`$ are positive whole numbers. Is $`\exists y \, \forall x: y \le x`$ true?

:::solution Answers
1. There is a swan that isn't white.
2. For each number, there is one that is at least as large.
3. $`\exists x: x^2 \le 3`$
4. $`\forall x: x \ge 0`$
5. $`\exists x \, \forall y: y \ge x`$
6. True. Take $`y = -x`$.
7. False. One $`y`$ can't be the opposite of every number.
8. True. Take 0.
9. Yes. Take 1.
:::

## Self-check

> [!CHECK]
> - What happens to $`\forall`$ when "not" moves past it?
> - Who moves first in $`\exists y \, \forall x`$?
> - When may you swap two of these signs?

## Checkpoint

Now you can say nearly everything in math precisely. The next question is how one truth leads to another: [DM8](/tracks/discrete-math/dm08-what-follows).
