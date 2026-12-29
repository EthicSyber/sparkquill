---
title: "RA41: Finitely many are enough"
group: "Unit 3: Continuity"
summary: If open intervals cover a closed, bounded interval, finitely many of them already do it.
---
## What you'll learn

- what a cover is, and what compact means
- the theorem of Heine and Borel, with proof
- why the blanket over [0, 1] can't be too short

## Covers

Think of open intervals as pieces of cloth. They **cover** a set if each point of the set is in at least one of them. There may be endlessly many pieces.

*An example:* cover $`(0, 1)`$ with the pieces $`(\frac{1}{n}, 1)`$ for $`n = 2, 3, 4, \dots`$ Each point of $`(0, 1)`$ is in one of them. Can you throw away all but finitely many? No. The largest one that you keep starts at some $`\frac{1}{n}`$, and everything to the left of it is bare.

With both end points, this can't happen:

> [!NOTE]
> **Heine and Borel.** If open intervals cover $`[a, b]`$, then finitely many of them already cover $`[a, b]`$.

> **Why?** Assume that finitely many are never enough. Cut $`[a, b]`$ in half. At least one of the halves needs endlessly many pieces, too. Take it, and cut again. You get nested intervals whose lengths go to 0, and each one needs endlessly many pieces. Exactly one number $`x`$ is in all of them ([RA11](/tracks/real-analysis/ra11-up-but-never-over)). This $`x`$ is in $`[a, b]`$, so it's in one of the pieces. The piece is open, so there's room around $`x`$. As soon as the nested interval is short enough, it's completely in this one piece. But it was supposed to need endlessly many. Contradiction. ∎

A set for which this always works is called **compact**.

> [!NOTE]
> A set of real numbers is compact exactly if it's closed and bounded.

One half is clear from the example: if a limit point is missing, or if the set never ends, there are covers that you can't cut down. For the other half, put the closed, bounded set $`A`$ into some $`[a, b]`$. Around each point outside of $`A`$, there's an interval without points of $`A`$. Add all of these to the cover of $`A`$, and you have a cover of $`[a, b]`$. Finitely many are enough, and the added ones don't help to cover $`A`$, so you can take them away again.

## The other face of compact

> [!NOTE]
> If $`A`$ is closed and bounded, each sequence in $`A`$ has a part that goes to a point **of** $`A`$.

That's Bolzano and Weierstrass ([RA14](/tracks/real-analysis/ra14-pick-and-choose)) together with "limits can't leave closed sets". In proofs, use whichever face fits: covers or sequences. Both say the same thing: compact sets behave nearly as if they were finite.

## A promise from unit 2

In [RA29](/tracks/real-analysis/ra29-a-blanket-for-all-fractions), a tiny blanket covered all fractions in $`[0, 1]`$. Could a short blanket cover the **whole** interval $`[0, 1]`$? It seems absurd, but the proof needs an idea, because there may be endlessly many pieces.

> [!NOTE]
> If open intervals cover $`[0, 1]`$, their lengths add up to more than 1.

> **Why?** By Heine and Borel, finitely many are enough. Now walk. The point 0 is in some piece $`(a_1, b_1)`$. If $`b_1 \le 1`$, then $`b_1`$ is in another piece $`(a_2, b_2)`$, with $`a_2 < b_1 < b_2`$. Go on until you pass 1. That happens after finitely many steps, because there are only finitely many pieces, and none is used twice. The pieces overlap, so their lengths add up to at least the last $`b`$ minus $`a_1`$. That's more than $`1 - 0`$. ∎

So $`[0, 1]`$ doesn't have length zero, and that's one more proof that it's uncountable: all countable sets have length zero.

> [!PITFALL]
> The theorem doesn't say "it can be covered by finitely many intervals". That's true for each bounded set, with one large piece. It says that **any** cover somebody gives you can be cut down.

> [!TIP]
> `subcover([[-1, 1/2], [0, 1/3], [1/4, 2]], 0, 1)` ([try it](/math#subcover%28%5B%5B-1%2C%201%2F2%5D%2C%20%5B0%2C%201%2F3%5D%2C%20%5B1%2F4%2C%202%5D%5D%2C%200%2C%201%29)) does the walk from the proof and tells you which pieces are enough.

## Practice

Is it compact?

1. $`[2, 7]`$
2. $`(2, 7]`$
3. all $`x \ge 0`$
4. $`\{0\}`$ together with all $`\frac{1}{n}`$
5. all $`\frac{1}{n}`$, without 0
6. the Cantor set

And now:

7. The pieces $`(-0.1, 0.4)`$, $`(0.3, 0.6)`$, $`(0.2, 0.7)`$ and $`(0.5, 1.2)`$ cover $`[0, 1]`$. How many do you need at least?
8. You cover $`(0, 1)`$ with all $`(\frac{1}{n}, 1)`$. You keep those with $`n \le 50`$. Which point is the largest one that's bare?
9. Can intervals of the total length $`\frac{9}{10}`$ cover $`[0, 1]`$?

:::solution Answers
1. Yes. It's closed and bounded.
2. No. The point 2 is missing.
3. No. It isn't bounded.
4. Yes. The only limit that could escape is 0, and it's in the set.
5. No. The sequence itself goes to 0, and 0 is missing.
6. Yes. It's closed, and it's in $`[0, 1]`$.
7. $`3`$. From 0.4 on, you need the third one, up to 0.7, and then the last one.
8. $`\frac{1}{50}`$. The pieces are open, so it isn't in any of them.
9. No. The total length has to be above 1.
:::
