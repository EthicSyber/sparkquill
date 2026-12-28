---
title: "ST77: Many tests, many false alarms"
group: "Unit 5: Tests"
summary: Search long enough, and luck will find you something.
---
## What you'll learn

- why many tests lead to false alarms
- a simple fix
- how honest people fool themselves

## Twenty colors of candy

Does candy make you better at math? Researchers test it. No effect. "Maybe only a certain **color** does it?" So they test twenty colors. Red: nothing. Blue: nothing. Yellow: nothing. Green: $`p = 0.03`$!

The headline: *"Green candy makes you smart!"*

What happened? None of the colors does anything. But each test sets off a false alarm with the chance 5%. The chance that all twenty stay silent is, as in [ST21](/tracks/statistics/st21-at-least-once):

```math
0.95^{20} \approx 0.358
```

So with the chance 64%, at least one color "works". And on average, you get $`20 \cdot 0.05 = 1`$ false alarm.

> **If you test often enough, you'll find something, even if there's nothing to find.**

```graph
alt: A curve for the chance of at least one false alarm. It starts at 5 percent for one test, passes 40 percent at 10 tests and 64 percent at 20, and gets close to 1.
title: The chance of at least one false alarm, by the number of tests
x: -4..64
y: -0.12..1.12
slider a = 0.05 (0.01..0.1 step 0.01)
y = 1 - (1 - a)^x for 0..64
point (20, 0.642)
text (28, 0.56) "20 tests at 5%"
```

In 2009, researchers put a salmon into a brain scanner, showed it photos of people, and asked it what these people felt. A few spots in its brain lit up. The salmon was dead. The scanner had tested thousands of spots, and some of them were just noise. That was the point: without a correction, you'll even find thoughts in a dead fish.

## The simple fix

Share the 5% among all your tests. With 20 tests, each one gets

```math
\frac{0.05}{20} = 0.0025
```

> **The Bonferroni correction: divide the line by the number of tests.**

Then the chance of even one false alarm stays below 5% for all of them together. The green candy, with $`p = 0.03`$, is far from that line.

The price is power. With a line that strict, you'll miss more real effects. There are finer methods, but they all do the same thing: they ask for more if you look at more.

## The garden of tricks

The candy researchers wrote down all twenty tests. The real problem is the ones nobody sees:

- **Try things out until it fits.** Leave out two strange people. Look at women only. Use the median and not the mean. Every try is another test.
- **Peek.** Test after 10 people, after 20, after 30, and stop as soon as it's significant. With ten looks, you get a false alarm in about 19% of the cases, and not in 5%.
- **Invent the question afterwards.** First see that the green ones did well, and then write: "We wanted to know if green candy helps."
- **Hide the rest.** Nineteen studies find nothing and stay in a drawer. The twentieth gets printed.

All this together is called **p-hacking**. Most people who do it aren't liars. They only believe a little too much in their idea.

What helps?

1. Write down the question, the test and the number of people **before** you start. That's a **preregistration**.
2. Say how many things you tested, and show all of them.
3. **Do it again**, with new data. Test only the green ones this time. If it was luck, it'll be gone.

> [!PITFALL]
> You may look for ideas in your data as much as you want. But you can't test an idea with the same data that gave it to you. Of course it fits there.

> [!TIP]
> If you read "significant", ask: "And how many other things did you try?"

## Practice

Nothing is going on, and you test at 5%.

1. You do 100 tests. How many false alarms do you expect?
2. How likely is it that 2 tests both stay silent?
3. And that at least one of the 2 rings?
4. How likely is at least one false alarm in 10 tests? Round to three places.

You do 10 tests, and use the Bonferroni correction for 5%.

5. Where's the line for each test?
6. One of them has the p-value 0.02. Does it count?
7. Another one has 0.001. Does it count?

Two more.

8. With 5 tests, where's the line for each one?
9. You find something surprising in your data, and test it with the same data. Does the p-value mean what it says?

:::solution Answers
1. 5
2. 0.9025
3. 0.0975
4. 0.401
5. 0.005
6. No
7. Yes
8. 0.01
9. No
:::

## Self-check

> [!CHECK]
> - Why do many tests lead to false alarms?
> - What does the Bonferroni correction do?
> - What's p-hacking?

## Checkpoint

Let's say it's a real effect, tested once, planned honestly. There's still one question left: does it matter? [ST78](/tracks/statistics/st78-significant-or-important).
