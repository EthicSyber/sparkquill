---
title: "Abstract algebra"
summary: "Symmetry, groups, rings and fields: the rules behind numbers, puzzles and codes, from a cardboard triangle up."
project: shuffles, sliding puzzles and secret codes, all explained by the same few rules
school: Mathematics
order: 111
decks: [symmetry-and-groups, inside-a-group, groups-at-work, rings-and-polynomials, fields-and-codes]
quiz: abstract-algebra-quiz
tags: [abstract-algebra]
---
## How this track works

In algebra, a letter stands for a number. Here, a letter can stand for anything: the turn of a square, the shuffle of a deck, an hour on a clock, a whole polynomial. It turns out that these things calculate with each other, and that they follow the same few rules. If you prove something from the rules, it's true for all of them at once. That's abstract algebra.

It sounds dry, but it answers very concrete questions. Why can nobody solve a sliding puzzle with two swapped tiles? Why does a deck come back after eight perfect shuffles? How does a scratched disc still play? And why is there a formula for the zeros of a quadratic equation, but none for degree five?

Every lesson has one new idea, practice with full answers, and only uses what came before it. The proofs are short, and each one gets its own **Why?**

## What you need

- **[Algebra from the ground up](/tracks/algebra)**: letters, equations and powers.
- **[Discrete math](/tracks/discrete-math)** helps a lot: proofs, functions between sets, and the clocks from the unit about whole numbers. The lessons point to the right place when they need something from there.

## How to use it

Take things into your hands. Cut out a triangle and a square, number their corners, and turn them. Take a few cards and shuffle them. After a while, you won't need them any more, but at the start, your hands understand it faster than your head.

The [math tools](/math) do the long parts. `symmetries` lists the moves of a polygon. `cycles` and `mixup` go from a list to its loops and back, `compose` does two permutations after each other, and `undo`, `home`, `repeat` and `swaps` show the way back, the order, a power, and the swaps. `riffle` shuffles cards, and `fifteen` tests a sliding puzzle. `optable` and `isgroup` look at any set with any rule. For clocks, there are `around`, `generators`, `units`, `clockorders`, `samegroup` and `abelian`.

To look inside a group, start with `members` and `subgroups`. `makes`, `cosets`, `conjugates` and `center` follow single members and small parts, `isnormal` and `quotient` calculate with whole cosets, and `keepsrule`, `kernel`, `clockmaps` and `automorphisms` are for maps.

When groups move things, `orbits`, `groupsize` and `stabilizer` say where things go and what stays. `solid`, `patterns`, `necklaces`, `bracelets`, `paint`, `inventory` and `cycleindex` count what's really different. `farthest`, `fewestmoves` and `commutator` are for small puzzles, and `rubik` and `cubelaws` for the cube.

For plus and times together, `ring`, `zerodivisors` and `idempotents` look at a clock, and `gaussdivide`, `gaussgcd`, `gaussfactor` and `twosquares` at whole numbers with i. `polymod`, `zerosmod`, `dividemod`, `gcdmod`, `factormod` and `irreducibles` take polynomials over a clock, `irreducible` also takes them over the fractions, and `restring` and `restinverse` calculate with their rests.

For finite fields, there are `finitefield`, `powertable`, `restpower` and `minpoly`. `hamming`, `code`, `cycliccode`, `checkbits`, `repairbits`, `reedsolomon` and `rsrepair` build codes and repair broken words. `minimal` and `rulerandcompass` are for numbers made of roots, and `cardano`, `splittypes`, `galois` and `solvable` for equations and their groups.

After each lesson, take its quiz. [Endless symmetry and groups](/decks/generate:symmetry-and-groups), [endless inside a group](/decks/generate:inside-a-group), [endless groups at work](/decks/generate:groups-at-work), [endless rings and polynomials](/decks/generate:rings-and-polynomials) and [endless fields and codes](/decks/generate:fields-and-codes) have new questions on every run. In the decks [Symmetry and groups](/decks/symmetry-and-groups), [Inside a group](/decks/inside-a-group), [Groups at work](/decks/groups-at-work), [Rings and polynomials](/decks/rings-and-polynomials) and [Fields and codes](/decks/fields-and-codes), you type your answers.

## The path

### Unit 1: Symmetry and groups

| Lesson | The new idea |
|---|---|
| AB0 | A symmetry puts a shape back into its own outline |
| AB1 | Two symmetries in a row make a third one, and the order matters |
| AB2 | Two moves of a square make all eight |
| AB3 | Without a shape, every order is allowed |
| AB4 | Every permutation is made of loops |
| AB5 | It's home after the least common multiple of its loops |
| AB6 | Undo the last thing first |
| AB7 | No permutation is both even and odd |
| AB8 | Every slide is a swap, so half of all positions are out of reach |
| AB9 | Four rules are enough to call something a group |
| AB10 | Every row of the table has each member once |
| AB11 | On a clock, only the shared factor decides how far you get |
| AB12 | Numbers that can be undone form a group when you multiply |
| AB13 | A group that's made by one member is a clock |
| AB14 | Two clocks are one if they share no factor |
| AB15 | Groups with the same table are the same group |

### Unit 2: Inside a group

| Lesson | The new idea |
|---|---|
| AB16 | A part of a finite group is a group as soon as nothing leads out |
| AB17 | A few members can make everything |
| AB18 | A clock has one subgroup for each divisor |
| AB19 | The picture of all subgroups shows how a group is built |
| AB20 | Shifted copies of a subgroup fill the group like tiles |
| AB21 | So the size of a subgroup divides the size of the group |
| AB22 | Fermat's little theorem is one line now |
| AB23 | A divisor doesn't promise a subgroup, but a power of a prime does |
| AB24 | Conjugates are the same move, seen from elsewhere |
| AB25 | The sizes of the classes add up, and that proves things |
| AB26 | A normal subgroup looks the same from everywhere |
| AB27 | The cosets of a normal subgroup are a group themselves |
| AB28 | A good map doesn't care whether you multiply before or after |
| AB29 | The kernel says what a map forgets |
| AB30 | Ignore what a map forgets, and what's left is what it reaches |
| AB31 | The symmetries of a clock that adds are a clock that multiplies |

### Unit 3: Groups at work

| Lesson | The new idea |
|---|---|
| AB32 | The same group can move many different things |
| AB33 | An orbit is everything that a thing can reach |
| AB34 | Places times moves that stay gives the size of the group |
| AB35 | The turns of a cube are the permutations of its four long diagonals |
| AB36 | The number of patterns is the average of what each move keeps |
| AB37 | The turns of a necklace make loops of the same length |
| AB38 | Every turn of a cube says how many colors you can choose freely |
| AB39 | One formula counts every mix of colors at once |
| AB40 | A clock with a prime number of hours proves Cauchy's theorem |
| AB41 | There are only seven kinds of ribbons |
| AB42 | A pattern that repeats allows only four kinds of turns |
| AB43 | The positions of a puzzle are the members of a group |
| AB44 | A series of turns comes home after the least common multiple of its loops |
| AB45 | Three laws say which cubes can be solved |
| AB46 | Do, do, undo, undo moves only a few pieces |
| AB47 | A chain of subgroups solves a puzzle in small steps |

### Unit 4: Rings and polynomials

| Lesson | The new idea |
|---|---|
| AB48 | A ring has plus and times, and products spread over sums |
| AB49 | On some clocks, two numbers above 0 make 0 |
| AB50 | In a field, every number except 0 has a partner |
| AB51 | The norm says how large a whole number with i is |
| AB52 | Division with a rest works on the grid, too |
| AB53 | A prime number falls apart if it's a sum of two squares |
| AB54 | On a clock with p hours, (x + y)^p is x^p + y^p |
| AB55 | In a field, a polynomial has no more zeros than its degree |
| AB56 | Euclid's method works for polynomials without any change |
| AB57 | Irreducible polynomials are the primes among polynomials |
| AB58 | One clock can prove that a polynomial doesn't split |
| AB59 | In some rings, a number has two different factorizations |
| AB60 | An ideal swallows everything that you multiply it with |
| AB61 | Rests of polynomials build new numbers, such as i |
| AB62 | If two parts share nothing, the ring splits into both |
| AB63 | The rests of an irreducible polynomial are a field |

### Unit 5: Fields and codes

| Lesson | The new idea |
|---|---|
| AB64 | A finite field has a prime power of members |
| AB65 | The powers of one member are the whole field, without 0 |
| AB66 | There's exactly one field for each prime power |
| AB67 | Small fields sit inside large ones, as divisors do |
| AB68 | The distance between words says how many errors a code can take |
| AB69 | Three questions find one wrong bit out of seven |
| AB70 | A code that turns is an ideal |
| AB71 | A message sent as points of a curve survives scratches |
| AB72 | A new root and all fractions make a field of finite degree |
| AB73 | Degrees of fields on top of each other multiply |
| AB74 | Ruler and compass only reach degrees that are powers of 2 |
| AB75 | The symmetries of an equation swap its zeros |
| AB76 | The fields inside are the subgroups, upside down |
| AB77 | The formula for degree three needs i to find real zeros |
| AB78 | A formula with roots is a staircase of commutative steps |
| AB79 | The group of some equations of degree five has no such staircase |

### Where to go from here

That's the whole track. If you liked the codes and the fields, [the math behind encryption](/tracks/discrete-math) uses the same clocks to keep secrets. [Linear algebra](/tracks/linear-algebra) has more about bases and dimensions, which did so much work in this last unit. And if you'd like to see a program do it, build your own Hamming code or Rubik's cube solver in [Python](/tracks/python-projects): everything you need is in the lessons.
