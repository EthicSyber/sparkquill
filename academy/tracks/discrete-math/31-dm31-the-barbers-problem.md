---
title: "DM31: The barber's problem"
group: "Unit 2: Sets, functions and relations"
summary: Not every rule makes a set, and one small question shows why.
---
## What you'll learn

- a rule that sounds harmless and can't exist
- how mathematicians repaired the idea of a set
- why the same trick limits what computers can do

## Who shaves the barber?

In a village, the barber shaves exactly those people who don't shave themselves. Who shaves the barber?

- If the barber shaves himself, then he's one of those who shave themselves. The barber doesn't shave those. So he doesn't.
- If he doesn't shave himself, then he's one of those that the barber shaves. So he does.

Both are impossible. So what's wrong? Nothing about logic. There's just **no such barber**. The description sounds fine, but nobody can fit it.

Write it as a formula, and you see it at once. Let $`s`$ be "the barber shaves himself". The rule says $`s \leftrightarrow \neg s`$, and that's false in every row of the table.

## The same with sets

For a barber, that's a joke. In 1901, Bertrand Russell found the same thing in the foundation of mathematics.

At that time, people thought that **every** rule makes a set: just collect everything that fits. Now some sets might be members of themselves. The set of all ideas is an idea. Most sets aren't: the set of all cats isn't a cat.

So collect all the sets that are **not** members of themselves:

```math
R = \{x \mid x \notin x\}
```

Is $`R`$ a member of itself?

- If $`R \in R`$, then it fits the rule, so $`R \notin R`$.
- If $`R \notin R`$, then it fits the rule, so $`R \in R`$.

It's the barber again. But this time you can't just say "there's no such village". The rules of the time said that $`R`$ **had** to exist. So the rules themselves were broken. And from one contradiction, you can prove anything at all, as you saw in [DM8](/tracks/discrete-math/dm08-what-follows).

## The repair

Look at how you wrote sets in [DM16](/tracks/discrete-math/dm16-in-or-not-in):

```math
\{x \in \mathbb{Z} \mid x \text{ is even}\}
```

There's a set in front of the bar. That's the repair:

> [!NOTE]
> A rule may only **pick out** members of a set that you already have. $`\{x \in A \mid \dots\}`$ is always fine, and $`\{x \mid \dots\}`$ isn't.

What happens to Russell's set? You can only write $`R = \{x \in A \mid x \notin x\}`$ for some set $`A`$. Ask again whether $`R \in R`$. Now there's a way out:

> If $`R`$ were in $`A`$, you'd have the old contradiction. So $`R \notin A`$. ∎

No harm done. You've even learned something: whatever set $`A`$ is, something is missing in it. So **there's no set of all sets**.

The other sets are built step by step, with a few rules that are safe: the empty set, pairs, unions, power sets, and one endless set to begin with. These rules are called **axioms**. Ernst Zermelo wrote them down in 1908, Abraham Fraenkel added to them, and almost all of today's math stands on them.

## The same trick in a computer

Can you write a program that looks at **any** program and tells you whether it will stop, or run forever? It would be very useful. Alan Turing showed in 1936 that it's impossible.

Suppose somebody has written it, as `stops(program)`. Then you write this one:

```python
def barber():
    if stops(barber):
        while True:
            pass
```

Does `barber` stop? If `stops` says yes, it runs forever. If `stops` says no, it's finished at once. The answer is wrong either way. So nobody can ever write a `stops` that's always right.

The diagonal, Russell's set and this program are one idea: something talks about itself, and does the opposite.

> [!PITFALL]
> It doesn't follow that you can never know whether a program stops. For many programs it's easy to see. There's just no method that works for **all** of them.

> [!TIP]
> Type `satisfy(s <-> not s)` ([try it](/math#satisfy%28s%20%3C-%3E%20not%20s%29)). No row makes it true, so there's no barber.

## Practice

Possible or impossible?

1. A barber who shaves everybody in the village, also himself
2. A barber who shaves exactly those people in the **next** village who don't shave themselves
3. A book that lists exactly those books that don't list themselves
4. A book that lists exactly those books that **do** list themselves

Is it a safe way to write a set?

5. $`\{x \in \mathbb{R} \mid x^2 = x\}`$
6. $`\{x \mid x \text{ is a set}\}`$
7. $`\mathcal{P}(\mathbb{N})`$

And in general:

8. True or false: $`\varnothing \in \varnothing`$?
9. A sign says: "The sentence on the other side is true." The other side says: "The sentence on the other side is false." Can you give each of them true or false?

:::solution Answers
1. Possible. The rule doesn't say "exactly those who don't".
2. Possible. The barber isn't one of the people that the rule is about.
3. Impossible. Does it list itself?
4. Possible. It may list itself or not, and both fit the rule.
5. Yes. It picks out members of $`\mathbb{R}`$, and it's $`\{0, 1\}`$.
6. No. There's no set of all sets.
7. Yes. A power set of a set is always a set.
8. False. The empty set has no members at all.
9. No. If the first one is true, so is the second one, and then the first one is false. If it's false, the second one is false, too, and then the first one is true.
:::

## Self-check

> [!CHECK]
> - Why can't the barber exist?
> - What has to stand in front of the bar, and why?
> - What do Cantor's diagonal and Russell's set have in common?

## Checkpoint

That's the end of Unit 2. You can combine sets, turn functions around, sort things into classes and orders, and tell two kinds of endless apart. Practice with [Endless sets and relations](/decks/generate:sets), and type your answers in the deck [Sets, functions and relations](/decks/sets-functions-relations). Next, you'll count: in how many ways can you choose, order and share things?
