---
title: "AR35: Round the tail"
group: "Unit 3: Decimals"
summary: Round a decimal to one or two places, or to a whole number, and see when that's not enough.
---
## What you'll learn

- how to round after the point
- why a rounded 3.0 keeps its zero
- when you have to look at the story, not at the rule

## The same rule

A calculator says that each of you has to pay 14.2857142 euros. Nobody has a coin for that. You need two digits after the point.

It works exactly as in [AR2](/tracks/arithmetic/ar02-close-enough): look only at the digit **to the right** of the place that you want.

> [!NOTE]
> - 0 to 4: the place stays as it is.
> - 5 to 9: the place goes up by 1.
>
> Everything after the place disappears. You don't need zeros there.

*14.2857142 to two places:* the hundredths are 8, and the digit after them is 5. So it goes up to 14.29.

*To one place:* the tenths are 2, and then comes an 8. That makes 14.3.

*To a whole number:* the ones are 4, then comes a 2. So it's 14.

| Rounded to | The digit to its right | Result |
|---|---|---|
| ones | 2 | 14 |
| tenths | 8 | 14.3 |
| hundredths | 5 | 14.29 |
| thousandths | 7 | 14.286 |

## Nine goes up

*2.96 to one place:* the tenths are 9, and the 6 sends them up. Ten tenths are a whole one, so it's 3.0.

Write the 0! "3.0" says that you've looked at the tenths. "3" would only say that it's something from 2.5 up to 3.5.

> [!PITFALL]
> Round only once, and from the number that you started with. 7.449 to a whole number is 7. If you round to 7.45 first, then to 7.5 and then to 8, you've walked away from the truth in small steps.

## Round at the end

If you round in the middle of a calculation, small mistakes add up. Three friends share 20 euros. That's 6.6666… for each one. With 6.67, three of them pay 20.01 euros. Keep all the digits as long as you calculate, and round the result.

And somebody has to pay the last cent. 6.67, 6.67 and 6.66 is right.

## When the rule is wrong

- You need 2.3 cans of paint. Rounded, that's 2. But then a part of the wall stays gray. Buy 3: here, you always round **up**.
- An elevator can carry 6.8 people of average weight. Rounded, that's 7. Better let 6 go in: here, you round **down**.

The rule for rounding asks what's closest. Real life sometimes asks something else.

> [!TIP]
> `nearest(14.2857142, 0.01)` ([try it](/math#nearest%2814.2857142%2C%200.01%29)) rounds to hundredths, and `nearest(2.96, 0.1)` ([try it](/math#nearest%282.96%2C%200.1%29)) keeps the zero.

## Practice

1. Round 6.382 to one digit after the point.
2. Round 0.0758 to two digits after the point.
3. Round 49.5 to a whole number.
4. Round 5.997 to two digits after the point.
5. Round 0.04 to one digit after the point.
6. What's the smallest number that becomes 3.4 when you round it to one digit after the point?
7. 14.7 tons of sand have to be moved with a truck that takes 4 tons. The calculator says 3.675. How many trips are needed?
8. A ribbon of 5 m is cut into pieces of 0.8 m. The calculator says 6.25. How many whole pieces do you get?
9. Round 1.4499 to a whole number.

:::solution Answers
1. $`6.4`$. After the 3 comes an 8.
2. $`0.08`$. After the 7 comes a 5, so it goes up.
3. $`50`$. The middle goes up.
4. $`6.00`$. The 9 hundredths go up and take the tenths and the ones with them.
5. $`0.0`$. It's closer to 0 than to 0.1.
6. $`3.35`$. It's exactly in the middle between 3.3 and 3.4, so it goes up.
7. $`4`$. After three trips, there's still sand.
8. $`6`$. The rest is too short.
9. $`1`$. Look only at the first 4 after the point.
:::

## Self-check

> [!CHECK]
> - Which digit do you look at when you round to hundredths?
> - Why do you write 3.0 and not 3?
> - When do you round up although the rule says down?

## Checkpoint

You can cut a long tail off. In [AR36](/tracks/arithmetic/ar36-from-point-to-fraction), you look closer at the numbers themselves: every decimal that ends is a fraction in other clothes.
