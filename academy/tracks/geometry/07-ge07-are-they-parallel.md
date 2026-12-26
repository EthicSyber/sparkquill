---
title: "GE7: Are they parallel?"
group: "Unit 1: Points, lines and angles"
summary: You can't follow two lines forever to see whether they meet. One pair of angles tells you.
---
## What you'll learn

- how to show that two lines are parallel
- what the converse of a statement is
- why a statement can be true and its converse false

## The question turned around

[GE6](/tracks/geometry/ge06-parallel-lines) started from parallel lines and ended with angles. In real life you often need the other direction. You paint lines for a parking lot. Are they parallel? You can't walk along them forever to see whether they meet. But you can measure angles.

> **If corresponding angles are equal, the lines are parallel.**

Why? Say that angle 2 at the upper crossing and angle 6 at the lower one are both 60°. Through the lower crossing goes exactly one line that is parallel to the upper one. From GE6 you know that this parallel makes an angle of 60° in the place of angle 6. But your line makes 60° in that place too, and there's only **one** direction that does. So your line is the parallel.

Tilt the lower line. The lines only stay apart when both angles are the same:

```graph
alt: A level line at the top and a line below that a slider tilts. A transversal crosses both. The angle at the top is 60 degrees. The lines are parallel only when the angle at the bottom is 60 degrees too.
grid: none
x: -5..8
y: -2.5..5
slider s = 10 (-20..20 step 5)
point A = (tan(30°)*3, 3)
point B = (0, 0)
line (-3, 3) (6, 3)
line B A
line (0, 0) (4*cos(s°), 4*sin(s°))
angle (6, 3) A (tan(30°)*6, 6)
angle (4*cos(s°), 4*sin(s°)) B A
show "Angle at the top" = 60
show "Angle at the bottom" = 60 - s
```

The other two pairs work as well:

- If **alternate interior** angles are equal, the lines are parallel.
- If **same-side interior** angles add up to 180°, the lines are parallel.

One pair is enough. You never have to check all eight angles.

## A statement and its converse

Both lessons have sentences of the form "if this, then that". When you swap the two halves, you get the **converse**.

| | If | then |
|---|---|---|
| GE6 | the lines are parallel | corresponding angles are equal |
| GE7 | corresponding angles are equal | the lines are parallel |

Here both are true. But that's not automatic! *If it's raining, then the street is wet.* That's true. The converse is: *if the street is wet, then it's raining.* Somebody may have washed a car.

And in geometry: *if two angles are vertical, then they're equal.* True, you've proved it. The converse says that two equal angles are always vertical. That's false: two angles of 50° on different pages are equal, and they aren't vertical.

To show that a statement is false, **one** example like this is enough. It's called a **counterexample**. To show that a statement is true, no number of examples is enough. You need a reason that covers every case.

> [!PITFALL]
> Never use the converse of a rule just because the rule is true. It needs a reason of its own.

## Use it

*A transversal crosses two lines. Two same-side interior angles are 108° and 73°. Are the lines parallel?*

```math
108 + 73 = 181
```

No. It would have to be 180. The lines look parallel, but they meet somewhere far away.

*Two corresponding angles are $`7x - 5`$ and $`4x + 31`$. For which $`x`$ are the lines parallel?*

```math
\begin{aligned}
7x - 5 &= 4x + 31 && \text{subtract } 4x \\
3x - 5 &= 31 && \text{add 5} \\
3x &= 36 && \text{divide by 3} \\
x &= 12
\end{aligned}
```

For $`x = 12`$ both angles are $`7 \cdot 12 - 5 = 79`$ degrees, and the lines are parallel.

> [!TIP]
> Here's a short way to draw parallel lines: draw two lines that are both perpendicular to a third one. The corresponding angles are both 90°, so the two are parallel. It's how you use a carpenter's square.

## Practice

A transversal crosses two lines. Are the lines parallel?

1. Two corresponding angles are both 83°.
2. Two alternate interior angles are 65° and 66°.
3. Two same-side interior angles are 112° and 68°.
4. Two same-side interior angles are both 85°.
5. Two vertical angles at the first crossing are both 70°.

Now find $`x`$, so that the lines are parallel.

6. Two alternate interior angles are $`3x + 4`$ and $`5x - 40`$.
7. Two same-side interior angles are $`2x`$ and $`3x + 15`$.

Say the converse. Is it true?

8. If an angle is 90°, then it's a right angle.
9. If two angles are both 45°, then they're complementary.

:::solution Answers
1. Yes. Corresponding angles are equal.
2. No. They'd have to be exactly equal.
3. Yes, because $`112 + 68 = 180`$.
4. No, because $`85 + 85 = 170`$, and it would have to be 180.
5. You can't tell. Vertical angles are always equal, and they say nothing about the second line.
6. $`x = 22`$, from $`3x + 4 = 5x - 40`$. Both angles are $`3 \cdot 22 + 4 = 70`$ degrees then.
7. $`x = 33`$, from $`2x + 3x + 15 = 180`$. The angles are $`2 \cdot 33 = 66`$ and $`3 \cdot 33 + 15 = 114`$ degrees then.
8. If an angle is a right angle, then it's 90°. That's true, because it's what "right angle" means.
9. If two angles are complementary, then they're both 45°. That's false. 30° and 60° are a counterexample.
:::

## Self-check

> [!CHECK]
> - Which three things can show you that two lines are parallel?
> - What is the converse of "if A, then B"?
> - How many counterexamples do you need?

## Checkpoint

You've read a few short proofs by now. In [GE8](/tracks/geometry/ge08-your-first-proof) you write one.
