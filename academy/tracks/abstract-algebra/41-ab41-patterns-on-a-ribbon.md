---
title: "AB41: Patterns on a ribbon"
group: "Unit 3: Groups at work"
summary: A border on a vase, a row of footprints, a chain of letters. There are endlessly many, but only seven kinds.
---
## What you'll learn

- which moves a ribbon can have
- the seven kinds of ribbons
- how to find the kind of a pattern

## Symmetries that go on forever

A ribbon is a pattern that repeats along a line, forever in both directions. Take the letter F:

```text
F F F F F F F F
```

You can slide it by one letter, and it fits again. Or by two, or back by five. These slides are a copy of the whole numbers with $`+`$. So the group of a ribbon is infinite.

What else can keep a ribbon? It has to stay on its line. That leaves only five kinds of moves:

- a **slide** along the ribbon
- a **mirror across**, that swaps left and right, such as for the letter V
- a **mirror along** the middle line, that swaps top and bottom, such as for the letter E
- a **half turn**, such as for the letter S
- a **glide**: slide by half a step, and flip over the middle line. Your footprints in the snow do that.

## Seven kinds

You can't mix them freely. Two moves in a row are a move of the ribbon, too. A mirror across and a mirror along make a half turn. So whoever has both mirrors has the half turn for free. If you go through all cases, seven are left:

| Kind | Example | Mirror across | Mirror along | Half turn | Glide |
|---|---|---|---|---|---|
| 1 | `F F F F F F` | no | no | no | no |
| 2 | `p b p b p b` | no | no | no | yes |
| 3 | `V V V V V V` | yes | no | no | no |
| 4 | `S S S S S S` | no | no | yes | no |
| 5 | `p q b d p q b d` | yes | no | yes | yes |
| 6 | `E E E E E E` | no | yes | no | yes |
| 7 | `H H H H H H` | yes | yes | yes | yes |

In the last two rows, the glide is nothing new: it's a slide and the mirror along, one after the other.

> **Why aren't there more?** Four yes-or-no questions give 16 rows. But any two of the mirror across, the half turn and the glide make the third one, and the mirror along always brings a glide with it. Cross out what's impossible, and exactly these seven are left. ∎

## Forget the slides

The slides are a normal subgroup. Calculate with its cosets, as in [AB27](/tracks/abstract-algebra/ab27-calculate-with-whole-classes), and all that's left is the question which flips are there: across, along, or both at once, which is the half turn. For kind 1, the quotient group has only one member. For kinds 2, 3, 4 and 6, it's $`Z_2`$, and for kinds 5 and 7, it's $`Z_2 \times Z_2`$.

People have used all seven kinds for thousands of years, on pots, clothes and houses, long before anyone proved that there's no eighth.

> [!PITFALL]
> Look at the whole ribbon, and not at one letter. `p` has no symmetry at all, but `p b p b` has a glide.

> [!TIP]
> Type a row of letters and turn your phone around. If you can't tell the difference, the ribbon has half turns.

## Practice

Which kind is it? Write its number from the table.

1. `L L L L L L`
2. `A A A A A A`
3. `C C C C C C`
4. `N N N N N N`
5. `X X X X X X`
6. `q d q d q d`
7. `T T T T T T`
8. `b d p q b d p q`

And now:

9. How many of the seven kinds have half turns?

:::solution Answers
1. $`1`$. L has no symmetry.
2. $`3`$. A has a mirror across, like V.
3. $`6`$. C has a mirror along, like E.
4. $`4`$. N has a half turn, like S.
5. $`7`$. X has everything, like H.
6. $`2`$. A slide by one letter and a flip over the middle line turn q into d.
7. $`3`$. T has a mirror across.
8. $`5`$. It's the same ribbon as `p q b d`, seen from another place.
9. $`3`$. Kinds 4, 5 and 7.
:::

## Self-check

> [!CHECK]
> - Which five kinds of moves can a ribbon have?
> - What's a glide?
> - Why does a ribbon with both mirrors have half turns?
