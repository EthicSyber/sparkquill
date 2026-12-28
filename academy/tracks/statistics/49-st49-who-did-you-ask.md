---
title: "ST49: Who did you ask?"
group: "Unit 4: Samples and estimates"
summary: 2.4 million answers, and the wrong president.
---
## What you'll learn

- what bias is
- how a sample can be wrong before you ask the first question
- why a larger sample doesn't help against bias

## The largest poll that failed

In 1936, a magazine in the United States, the *Literary Digest*, wanted to know who would become president: Landon or Roosevelt. It sent out 10 million letters, and 2.4 million people answered. Nobody had ever asked so many.

The result: 57% for Landon. A clear win.

Then came the election. Roosevelt got 61% of the votes, and almost every state.

What went wrong? The addresses came from lists of car owners, telephone owners and readers of the magazine. In 1936, in the middle of a deep economic crisis, a car and a telephone were for people with money. And they liked Landon. Besides, three of four people didn't answer. Those who were angry with Roosevelt were more eager to write back.

At the same time, George Gallup asked about 50,000 people, chosen with more care. He was right.

> **A sample is biased if some people are more likely to be in it than others, and just these people think differently.**

## More of the wrong answers

Two things can go wrong with a sample. **Chance** makes it jump around the truth. With more people, that gets smaller. **Bias** moves it away from the truth, always in the same direction. With more people, you only get the wrong number more exactly.

```graph
alt: Two groups of dots on a number line around the truth at 0. The upper dots, a fair sample, lie on both sides of 0. The lower dots, a biased sample, are close together, but all of them lie near 4.
title: Off by chance, and off by bias
x: -5..7
y: -0.3..3
grid: none
segment (-5, 2) (7, 2)
segment (-5, 0.7) (7, 0.7)
dashed segment (0, 0.2) (0, 2.6)
text (0, 2.8) "the truth"
text (-2.9, 2.35) "small, but fair"
text (-2.9, 1.05) "huge, but biased"
point (-2.1, 2)
point (-1.2, 2)
point (-0.4, 2)
point (0.5, 2)
point (1.4, 2)
point (2, 2)
point (3.7, 0.7)
point (3.9, 0.7)
point (4, 0.7)
point (4.1, 0.7)
point (4.3, 0.7)
```

## Four ways to fool yourself

- **You ask whoever is near.** Friends, people at the station at noon, visitors of one website. They're easy to reach, but they aren't everybody.
- **People choose themselves.** Whoever writes a review is delighted or furious. Those in between stay silent.
- **Many don't answer.** The ones who don't pick up the phone may have less time, and other opinions.
- **You only see who's left.** In the Second World War, planes came back with holes in the wings and the body, but hardly any in the engines. Should you put armor where the holes are? The mathematician Abraham Wald said: no, where they aren't. The planes that were hit in the engine didn't come back.

The last one is called **survivorship bias**. "All these old houses are so solid. They knew how to build in the past!" The bad ones fell down long ago.

## How the question steers the answer

"Do you want to protect our children from fast cars?" and "Should you get a fine for driving 35?" ask about the same law. You'll get two very different results. So a good report always shows the exact question.

> [!PITFALL]
> "But we have 2 million answers!" says nothing about bias. Ask how people got into the sample, before you ask how many there are.

> [!TIP]
> To see how bad missing answers can be, try both extremes: what if all the silent ones had said yes, and what if all of them had said no? The truth is somewhere in between.

## Practice

A company sends a letter to 1000 customers. 300 answer, and 240 of these are happy.

1. What's the share of happy customers among the answers?
2. What would the share of all 1000 be if everybody who didn't answer is unhappy?
3. And if everybody who didn't answer is happy?

Is the sample biased?

4. You want to know how much people exercise, and you ask in front of a gym.
5. You draw 100 names from a list of all pupils by lot, and all of them answer.
6. You ask rich founders of companies what they did, to learn how to get rich.

Think it through.

7. A biased sample has 500 people. Does the bias go away if you ask 50,000 in the same way?
8. The *Digest* said that Roosevelt would get 43%. He got 61%. How many percentage points was it off?
9. In a town, 60% of the people have a landline phone. Half of them like a plan. Of the others, 25% like it. Which share of the whole town likes the plan? (If you only call landlines, you'll think it's 0.5.)

:::solution Answers
1. 0.8
2. 0.24
3. 0.94
4. Yes
5. No
6. Yes
7. No
8. 18
9. 0.4
:::

## Self-check

> [!CHECK]
> - What's the difference between chance and bias?
> - Why did 2.4 million answers give the wrong president?
> - What is survivorship bias?

## Checkpoint

So how do you stir the soup? You let chance choose. [ST50](/tracks/statistics/st50-drawing-lots).
