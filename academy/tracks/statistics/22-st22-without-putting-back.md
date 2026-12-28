---
title: "ST22: Without putting back"
group: "Unit 2: Chance"
summary: Every draw changes what's left in the bag.
---
## What you'll learn

- how to multiply when one step changes the next
- the difference between drawing with and without putting back
- how to go through all the ways that lead to a goal

## The bag remembers

A bag holds 3 red and 2 blue marbles. You take one, **keep it**, and take another. How likely are two red ones?

The first is red with the chance $`\frac{3}{5}`$. Now there are only 4 marbles left, and only 2 of them are red. So the second is red with the chance $`\frac{2}{4}`$:

```math
\frac{3}{5} \cdot \frac{2}{4} = \frac{6}{20} = \frac{3}{10}
```

You still multiply along the branches. But the chances in the second step depend on what happened in the first:

```graph
alt: A tree for two marbles without putting back. First red with 3/5 or blue with 2/5. After red: red 2/4, blue 2/4. After blue: red 3/4, blue 1/4.
title: Two marbles, without putting back
grid: none
x: -0.4..7.6
y: -1.97..1.97
segment (0, 0) (2.2, 0.95)
segment (3.3, 0.95) (5.5, 1.425)
segment (3.3, 0.95) (5.5, 0.475)
segment (0, 0) (2.2, -0.95)
segment (3.3, -0.95) (5.5, -0.475)
segment (3.3, -0.95) (5.5, -1.425)
text (1.1, 0.715) "3/5"
text (2.75, 0.95) "red"
text (4.4, 1.407) "2/4"
text (6.3, 1.425) "red"
text (4.4, 0.492) "2/4"
text (6.3, 0.475) "blue"
text (1.1, -0.715) "2/5"
text (2.75, -0.95) "blue"
text (4.4, -0.492) "3/4"
text (6.3, -0.475) "red"
text (4.4, -1.407) "1/4"
text (6.3, -1.425) "blue"
```

Dice have no memory. A bag does, if you don't put the marble back. These draws are **dependent**.

| | With putting back | Without |
|---|---|---|
| two red | $`\frac{3}{5} \cdot \frac{3}{5} = \frac{9}{25}`$ | $`\frac{3}{5} \cdot \frac{2}{4} = \frac{3}{10}`$ |
| two blue | $`\frac{2}{5} \cdot \frac{2}{5} = \frac{4}{25}`$ | $`\frac{2}{5} \cdot \frac{1}{4} = \frac{1}{10}`$ |

## Several ways

*How likely is one of each color?* There are two ways: red and then blue, or blue and then red.

```math
\frac{3}{5} \cdot \frac{2}{4} + \frac{2}{5} \cdot \frac{3}{4} = \frac{3}{10} + \frac{3}{10} = \frac{3}{5}
```

Both ways have the same chance. That's always so when you draw without putting back: the order changes where the numbers stand, but not their product.

Check: two red, two blue and one of each make $`\frac{3}{10} + \frac{1}{10} + \frac{3}{5} = 1`$.

> [!NOTE]
> Taking two marbles at once is the same as taking them one after the other without putting back. Nobody can see which one your hand touched first.

## Does the first one have an advantage?

Five friends draw matches, and one match is short. Is it better to go first? The first gets the short one with the chance $`\frac{1}{5}`$. The second only gets it if the first one didn't:

```math
\frac{4}{5} \cdot \frac{1}{4} = \frac{1}{5}
```

And the third: $`\frac{4}{5} \cdot \frac{3}{4} \cdot \frac{1}{3} = \frac{1}{5}`$. It makes no difference. Drawing lots is fair, as long as nobody looks.

## When it hardly matters

A town has 50000 people, and 20% of them have a dog. You ask two people. Strictly speaking, that's without putting back. But whether you take $`\frac{10000}{50000} \cdot \frac{9999}{49999}`$ or $`0.2 \cdot 0.2`$, you get 0.04 either way, rounded to five decimals.

> **If the sample is small compared with the whole, treat the draws as independent.** As a rule of thumb, less than a tenth is small.

> [!PITFALL]
> Without putting back, **both** numbers of the fraction can change. After a red marble, there's one red less, and one marble less in all.

## Practice

A bag holds 5 red and 3 blue marbles. You take two without putting back.

1. How likely are two red ones?
2. How likely are two blue ones?
3. How likely is one of each color?
4. And how likely are two red ones if you put the first one back?

You draw cards from a deck of 52 without putting back.

5. How likely are two aces?
6. How likely are three hearts?

Think it through.

7. Of 5 batteries, 2 are empty. You take two. How likely are both empty?
8. Four friends draw matches, and one is short. How likely does the last one get it?
9. Does it matter whether you draw first or last?

:::solution Answers
1. $`\frac{5}{14}`$
2. $`\frac{3}{28}`$
3. $`\frac{15}{28}`$
4. $`\frac{25}{64}`$
5. $`\frac{1}{221}`$
6. $`\frac{11}{850}`$
7. $`\frac{1}{10}`$
8. $`\frac{1}{4}`$
9. No
:::

## Self-check

> [!CHECK]
> - What changes in the second step when you don't put back?
> - Why do red-blue and blue-red have the same chance?
> - When can you act as if you had put back?

## Checkpoint

You've used a chance that depends on something you know already. That idea has a name, and a sign of its own: [ST23](/tracks/statistics/st23-if-you-already-know).
