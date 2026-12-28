---
title: "ST64: Could it be luck?"
group: "Unit 5: Tests"
summary: A lady, eight cups of tea, and the idea behind every test.
---
## What you'll learn

- how to put a claim on trial
- what a null hypothesis is
- why you ask what luck alone would do

## Eight cups of tea

England, about a hundred years ago. A lady says that she can taste if the milk or the tea went into the cup first. Most people at the table laugh. The statistician Ronald Fisher makes an experiment.

He prepares eight cups. In four of them the milk went in first, in the other four the tea. They stand in random order. The lady knows that there are four of each, and has to find the four cups with the milk first. She gets all four right.

Can she really taste it? Or was she lucky?

## What would luck do?

You can't look into her head. But you can work out what happens if she **only guesses**. Then any 4 of the 8 cups are as likely as any other 4. As in [ST26](/tracks/statistics/st26-when-order-doesnt-matter), there are

```math
\binom{8}{4} = 70
```

ways to choose, and only one of them is right. So somebody who can't taste anything gets all four right with the chance

```math
\frac{1}{70} \approx 0.014
```

That's possible, but rare. Either something rare has happened, or she isn't guessing.

> **A test asks: if it were only luck, how often would you see something like this?**

## The boring explanation

The idea that nothing special is going on has a name: the **null hypothesis**, written $`H_0`$. Here it says "she's only guessing". The other idea is the **alternative**, $`H_1`$: "she can taste it, at least a little".

| Claim | Null hypothesis |
|---|---|
| This coin is loaded | Heads and tails are equally likely |
| The new medicine helps | It works like the old one |
| The machine fills too little | It fills 500 grams on average, as printed |

The null hypothesis is always the one you can calculate with. "She only guesses" gives you exact chances. "She can taste it a little" doesn't, because how much is a little?

It works like a trial in court. The accused is innocent until there's enough evidence. If there isn't enough, the verdict is "not guilty", and not "we've proved that they're innocent".

## With one mistake

What if she had found only three of the four? She'd have chosen 3 of the 4 right cups, and 1 of the 4 wrong ones:

```math
\binom{4}{3} \cdot \binom{4}{1} = 16
```

So 16 of the 70 ways have exactly three right cups. Together with the perfect one, a guesser gets three or more right in 17 of 70 cases. That's 24%, about one time in four. Nobody would be surprised by that.

```graph
alt: Five bars, for 0 to 4 right cups if you only guess. Their heights are 1, 16, 36, 16 and 1. Most often, two cups are right.
title: The 70 ways, by the number of right cups
x: 0..6
y: -4..42
bars 1, 16, 36, 16, 1 "0, 1, 2, 3, 4"
```

> [!PITFALL]
> "It wasn't luck" and "she's always right" are different things. The test only speaks against pure guessing. It doesn't tell you how good she is.

> [!TIP]
> Before you believe something surprising, do what Fisher did. Name the boring explanation, and work out how often it would give you the same result.

## Practice

1. How likely is it to find all four cups by guessing?
2. Now there are only 6 cups, 3 of each kind. How likely is a perfect result by guessing?
3. Would a perfect result with 6 cups convince you as much as one with 8?
4. How likely is it with 10 cups, 5 of each kind?

A friend says: "I can tell you before the toss how a coin will land."

5. How likely are 4 right answers in a row, if it's only luck?
6. How likely are 6 in a row?

Put it into words.

7. What's the verdict in court if there isn't enough evidence?
8. You think that a coin is loaded. What's the null hypothesis?
9. Can a rare result still be luck?

:::solution Answers
1. $`\dfrac{1}{70}`$
2. $`\dfrac{1}{20}`$
3. No
4. $`\dfrac{1}{252}`$
5. $`\dfrac{1}{16}`$
6. $`\dfrac{1}{64}`$
7. Not guilty
8. The coin is fair
9. Yes
:::

## Self-check

> [!CHECK]
> - What does a null hypothesis say?
> - Why do you calculate with the null hypothesis, and not with the claim?
> - What does it mean if a result would be rare under pure luck?

## Checkpoint

You've asked how rare a result would be. The answer to that question is the most used number in science. [ST65](/tracks/statistics/st65-the-p-value).
