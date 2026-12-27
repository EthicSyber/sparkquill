---
title: "CA29: Derivatives at work"
group: "Unit 2: What derivatives are good for"
summary: The whole unit on one page: which question needs which idea.
---
## What you'll learn

- which tool fits which question
- how the ideas of this unit hang together
- how to work on mixed problems

## Which tool for which question?

| The question | What you do | Lesson |
|---|---|---|
| Where does it climb? | solve $`f'(x) > 0`$ | [CA16](/tracks/calculus/ca16-up-or-down) |
| Where are hills and valleys? | $`f'`$ changes its sign | [CA17](/tracks/calculus/ca17-hills-and-valleys) |
| Which way does it bend? | the sign of $`f''`$ | [CA18](/tracks/calculus/ca18-which-way-it-bends) |
| The largest value from a to b? | level places, corners, ends | [CA19](/tracks/calculus/ca19-the-highest-of-all) |
| What does it look like? | the checklist | [CA20](/tracks/calculus/ca20-the-whole-picture) |
| Average speed or slope? | it's reached somewhere in between | [CA21](/tracks/calculus/ca21-somewhere-in-between) |
| The best shape, price or route? | a function of one letter | [CA22](/tracks/calculus/ca22-the-best-you-can-do), [CA23](/tracks/calculus/ca23-cans-fences-and-routes) |
| How fast does the other one change? | the derivative by the time | [CA24](/tracks/calculus/ca24-one-change-drives-another) |
| About how much? | the tangent | [CA25](/tracks/calculus/ca25-close-enough) |
| An equation without a formula? | Newton's method | [CA26](/tracks/calculus/ca26-newtons-shortcut) |
| Zero over zero? | derivatives above and below | [CA27](/tracks/calculus/ca27-when-limits-fight) |
| Is one more worth it? | $`R'(x) = C'(x)`$ | [CA28](/tracks/calculus/ca28-one-more) |

## One idea behind it all

Almost everything in this unit comes from one picture: **near a point, a curve is its tangent**. If the tangent climbs, the curve climbs. If you can still go up, you're not at the top. A small step changes the value by slope times step. Two curves that meet at 0 are compared by their tangents.

## One function, many questions

Take $`f(x) = x^3 - 6x^2 + 32`$.

```math
\begin{aligned}
\begin{aligned}
f'(x) &= 3x^2 - 12x = 3x(x - 4) \\
f''(x) &= 6x - 12
\end{aligned}
\end{aligned}
```

- It climbs for $`x < 0`$ and for $`x > 4`$, and falls in between.
- The hill is at $`(0, 32)`$, and the valley at $`(4, 0)`$.
- The bend changes at $`(2, 16)`$.
- From $`-1`$ to $`5`$, the largest value is $`f(0) = 32`$, and the smallest is $`f(4) = 0`$.
- Near 1, where $`f(1) = 27`$ and $`f'(1) = -9`$, it's about $`27 - 9(x - 1)`$.

```graph
alt: The curve y = x cubed minus 6 x squared plus 32 with the hill (0, 32), the inflection point (2, 16) and the valley (4, 0), and the dashed tangent at (1, 27).
title: Hill, inflection point and valley
x: -4..7
y: -10..45
xstep: 1
ystep: 5
y = x^3 - 6x^2 + 32
dashed segment (-0.5, 40.5) (3, 9)
point (0, 32)
point (1, 27)
point (2, 16)
point (4, 0)
```

> [!PITFALL]
> In word problems, check at the end what was asked: the place or the value, one side or the area, a speed or a time.

## Practice

1. Where does $`f(x) = x^3 - 27x`$ fall?
2. How high is the hill of $`f(x) = x^3 - 27x`$?
3. Where is the inflection point of $`f(x) = x^3 + 6x^2 - x`$?
4. What's the largest value of $`f(x) = x^4 - 8x^2`$ from $`-1`$ to $`3`$?
5. Where does $`f(x) = x^2 + x`$ have its average slope from 1 to 5?
6. A rectangle has the perimeter 60. How large can its area be?
7. The radius of a circle grows by 0.5 cm per second. How fast does the area grow at the radius 8 cm, in cm² per second?
8. Estimate $`\sqrt{25.4}`$ with a tangent.
9. $`f(x) = x^2 - 7`$. Start at 3 and take one step of Newton's method.
10. $`\lim_{x \to 0} \dfrac{\ln(1 + 4x)}{x}`$

:::solution Answers
1. $`-3 < x < 3`$
2. $`54`$
3. $`-2`$
4. $`9`$, at the end $`x = 3`$.
5. $`3`$
6. $`225`$
7. $`8\pi`$
8. $`5.04`$
9. $`\dfrac{8}{3}`$
10. $`4`$
:::

## Self-check

> [!CHECK]
> - Which idea is behind almost everything in this unit?
> - For which questions do you need the second derivative?
> - Which kind of problem do you want to practice more?

## Checkpoint

Play the [Derivatives at work](/decks/derivatives-at-work) deck, where you type the answers, and [Endless hills and valleys](/decks/generate:extremes) for new functions on every run. Then go through the [whole quiz](/decks/calculus-quiz) once more.
