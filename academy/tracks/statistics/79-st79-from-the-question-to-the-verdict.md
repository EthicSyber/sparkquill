---
title: "ST79: From the question to the verdict"
group: "Unit 5: Tests"
summary: Which test do you need? Three questions are enough.
---
## What you'll learn

- how to choose the right test
- a recipe that works for all of them
- how to go through one example from start to end

## Three questions

**1. What do you have for each person or thing?** Yes or no, a number, or one of several kinds?

**2. How many groups are there?** One and a claim, or two?

**3. Do the values come in pairs?**

| What you have | Groups | Test | Lesson |
|---|---|---|---|
| yes or no | one, and a claim | share test, or exactly with the binomial | [ST70](/tracks/statistics/st70-testing-a-share) |
| yes or no | two | two shares | [ST72](/tracks/statistics/st72-comparing-two-groups) |
| a number | one, and a claim | t-test | [ST71](/tracks/statistics/st71-testing-a-mean) |
| a number | two | t-test for two groups | [ST72](/tracks/statistics/st72-comparing-two-groups) |
| a number | pairs | t-test of the differences | [ST73](/tracks/statistics/st73-before-and-after) |
| better or worse | pairs | sign test | [ST73](/tracks/statistics/st73-before-and-after) |
| a number, few or wild values | two | shuffle the labels | [ST74](/tracks/statistics/st74-shuffle-the-labels) |
| several kinds | one, and a claim | chi-squared fit | [ST75](/tracks/statistics/st75-does-it-fit) |
| several kinds | two or more | chi-squared table | [ST76](/tracks/statistics/st76-are-they-connected) |

It looks like a lot. But behind each line, there's the same idea.

## The recipe

1. **Ask one question**, before you see the data.
2. **Name the boring explanation.** That's the null hypothesis.
3. **Choose the line** and the number of values, with enough power.
4. **Collect the data**, by lot.
5. **Measure how far off** the data are from the boring explanation.
6. **Work out how rare that is.** That's the p-value.
7. **Say how large the effect is**, with a net, and what it means.

> **Every test asks the same thing: how far is what I see from what I'd expect, and does luck go that far?**

```graph
alt: A bell curve for pure luck, with its middle at 0. A slider moves the result. The part at least as far out on both sides is filled, and it gets smaller, the further the result is from 0.
title: How far off, and how rare?
x: -4.5..4.5
y: -0.035..0.45
slider z = 1 (0..4 step 0.1)
bell 0, 1 from -9 to -z "Just as far on the left"
bell 0, 1 from z to 9 "This far or further"
```

## From start to end

*Does an app help to learn vocabulary?*

1. **The question.** After a month, do students with the app know more words than those without it?
2. **The boring explanation.** The app changes nothing. The mean is the same in both groups.
3. **The plan.** The line is 5%, on both sides. An effect of half a standard deviation would be worth it. For two groups, you need about $`\frac{16}{0.5^2} = 64`$ people in each one, for a power of 80%. To be safe, take 100.
4. **The data.** Chance deals out 200 students. With the app, they know 54 words on average, without it 50. The standard deviation is 8 in both groups.
5. **How far off?** The standard error of the difference is

```math
\sqrt{\frac{8^2}{100} + \frac{8^2}{100}} \approx 1.13
```

so the result is $`\frac{54 - 50}{1.13} \approx 3.54`$ standard errors away from 0.

6. **How rare?** The p-value is 0.0004. Luck alone does this in 1 of 2500 cases.
7. **How large?** 4 words more, and the net goes from 1.8 to 6.2. Cohen's d is 0.5, a medium effect.

The verdict: "Students with the app knew 4 words more on average (95% net: 1.8 to 6.2, $`p = 0.0004`$)." And then the question that no formula answers: are 4 words worth a month with the app?

## What a test can't do

- It doesn't repair bad data. A biased sample stays biased ([ST49](/tracks/statistics/st49-who-did-you-ask)).
- It doesn't tell you why ([ST76](/tracks/statistics/st76-are-they-connected)).
- It doesn't tell you how likely your idea is ([ST65](/tracks/statistics/st65-the-p-value)).
- It doesn't tell you if it matters ([ST78](/tracks/statistics/st78-significant-or-important)).

But it does one thing very well. It stops you from seeing patterns where there's only luck. People are terribly good at that.

> [!PITFALL]
> Don't start with "Which test gives me a small p-value?" Start with the question, and the test follows.

> [!TIP]
> If you're not sure, shuffle. Almost every test in this unit is a shortcut for: deal the labels out again, and look how often it gets that extreme.

## Practice

Which test do you need?

1. 500 people get letter A, 500 get letter B. You count who answers.
2. You measure the pulse of 30 people, before and after climbing the stairs.
3. A roulette wheel stops 1000 times. You want to know if all the numbers are equally likely.
4. You ask 300 people about their favorite season and their favorite of four drinks.
5. You weigh 12 loaves of bread. Each one should have 750 grams.
6. 25 people say which of two chairs is more comfortable.

Work it out.

7. You plan a study with two groups, and look for a large effect of one standard deviation. How many people do you need in each group? Use the rule of thumb $`\frac{16}{d^2}`$.
8. A difference is 6, and its standard error is 2. How many standard errors is it from 0?
9. A test says $`p = 0.4`$. Have you proved that there's no difference?

:::solution Answers
1. Two shares
2. A t-test of the differences
3. Chi-squared fit
4. A chi-squared table
5. A t-test
6. The sign test
7. 16
8. 3
9. No
:::

## Self-check

> [!CHECK]
> - Which three questions lead you to the right test?
> - What are the seven steps of the recipe?
> - What can't a test tell you?

## Checkpoint

That's the unit about tests. You can tell a discovery from a lucky day, and that's more than most headlines can. Next, you'll look at two things that you measure at the same time: how does one follow the other? Until then, take the quiz and the [Tests](/decks/tests) deck.
