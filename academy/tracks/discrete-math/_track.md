---
title: "Discrete math and number theory from the ground up"
summary: "The math of separate things: true and false, sets, counting, networks and whole numbers. From the first truth table to the locks that keep your messages secret."
project: puzzles, circuits, stamps, and proofs of your own
school: Mathematics
order: 108
decks: [logic-and-proofs, sets-functions-relations, counting, graphs-and-networks, whole-numbers-and-primes, math-behind-encryption]
quiz: discrete-math-quiz
tags: [discrete-math]
---
## How this track works

Calculus is about things that flow. Discrete math is about things that you can count one by one: statements, sets, ways to choose, networks, whole numbers. It's the math inside every computer.

It starts with logic, because everything else is built on it. You'll learn what a statement is, how to say its opposite, and what follows from it. After that, you'll prove things yourself. That's a new kind of math for many people: the answer isn't a number any more, but a reason that nobody can argue with.

As before, each lesson has one new idea and uses only what came before it.

## What you need

**[Algebra from the ground up](/tracks/algebra)** is enough. You should be able to multiply out $`(2k + 1)^2`$ and to take out a common factor. You need neither geometry nor calculus.

## How to use it

Do the practice problems on paper. For a proof, write whole sentences, and read them aloud. If a step sounds like "and then it somehow works", there's a gap.

The [math tools](/math) know logic. Type `and`, `or`, `not`, `->` and `<->` between letters, such as `p -> (q or r)`, and you get the truth table. `equiv` compares two statements, `negate` turns one around, and `follows` tests an argument. `satisfy` finds the cases that make all of your statements true, and `minimize` finds the shortest form. `dnf` and `cnf` write a statement in the two normal forms.

`forall` and `exists` try a statement with many numbers, and `induction` does both steps of a proof for a sum. They find counterexamples in a moment. A proof is still up to you.

For sets, there are `union`, `intersect`, `difference` and `powerset`, and `regions` fills a Venn diagram. A set of pairs is a relation. `properties` tests it, `closure` and `hasse` add or remove its shortcuts, and `mapping` says what kind of function it is.

For counting, `choices` and `orders` write down every case, so you can check a formula with small numbers. `multichoose`, `derange`, `stirling`, `partitions` and `catalan` show the steps for the famous numbers, and `recur` turns a rule into a formula.

A network is a set of lines, such as `{(a, b, 4), (b, c, 1)}`. `route` finds the shortest way in it, `spantree` the cheapest net, and `maxflow` the largest flow, always with the steps. `colors`, `matching` and `planar` also tell you why it can't be done better.

For whole numbers, `gcd`, `bezout` and `primefactors` show every line of the work. `powmod`, `modinv`, `congruence` and `crt` calculate on a clock, and `timestable` draws one.

For encryption, `diffie` and `rsa` make keys with small numbers, `millerrabin` tests for primes, `rho` splits a number, and `curveadd` adds points on a curve. They show every secret, so they're for learning only.

After each lesson, take its quiz. [Endless logic](/decks/generate:logic), [Endless sets and relations](/decks/generate:sets), [Endless counting](/decks/generate:counting), [Endless networks](/decks/generate:networks), [Endless whole numbers](/decks/generate:whole-numbers) and [Endless encryption math](/decks/generate:encryption) have new questions on every run. In the decks [Logic and proofs](/decks/logic-and-proofs), [Sets, functions and relations](/decks/sets-functions-relations), [Counting](/decks/counting), [Graphs and networks](/decks/graphs-and-networks), [Whole numbers and primes](/decks/whole-numbers-and-primes) and [The math behind encryption](/decks/math-behind-encryption), you type your answers.

## The path

### Unit 1: Logic and proofs

| Lesson | The new idea |
|---|---|
| DM0 | A statement is true or false, and "not" turns it around |
| DM1 | A table shows every case of "and", "or" and "not" |
| DM2 | An arrow is a promise with only one way to break it |
| DM3 | "Not" swaps "and" with "or" on its way in |
| DM4 | "Ada says it" means that she and it are true together |
| DM5 | Every table can be built from three gates |
| DM6 | One example proves "there is" and breaks "for all" |
| DM7 | "Not for all" is "there is one that doesn't" |
| DM8 | A valid argument has no row that breaks it |
| DM9 | Translate, calculate, translate back |
| DM10 | The contrapositive is the back door |
| DM11 | If the opposite leads to nonsense, the statement is true |
| DM12 | A few cases can cover infinitely many numbers |
| DM13 | One domino falls, and each one knocks over the next |
| DM14 | Lean on all the smaller cases |
| DM15 | What no move can change shows what can't be reached |

### Unit 2: Sets, functions and relations

| Lesson | The new idea |
|---|---|
| DM16 | A set only knows what's in it |
| DM17 | n members make 2 to the power of n subsets |
| DM18 | Every word of logic has a sign for sets |
| DM19 | Follow one member, and logic proves the rest |
| DM20 | Take away what you counted twice |
| DM21 | All pairs of two sets fill a rectangle |
| DM22 | A function is one arrow from each member |
| DM23 | Injective never hits twice, surjective never misses |
| DM24 | Only a bijective function can run backward |
| DM25 | Four questions describe any set of arrows |
| DM26 | An equivalence relation sorts everything into drawers |
| DM27 | A partial order needs only a few lines |
| DM28 | A closure adds every shortcut that's forced |
| DM29 | Pairing up compares sets that never end |
| DM30 | No list can hold all the real numbers |
| DM31 | Not every rule makes a set |

### Unit 3: Counting

| Lesson | The new idea |
|---|---|
| DM32 | "And" multiplies, "or" adds |
| DM33 | The opposite is often easier to count |
| DM34 | n things have n! orders |
| DM35 | If everything was counted d times, divide by d |
| DM36 | A team is a subset |
| DM37 | With Ada or without her |
| DM38 | Two answers to one question make a proof |
| DM39 | Bars between the stars turn a box into a row |
| DM40 | More things than places means a shared place |
| DM41 | Plus and minus take turns until it's right |
| DM42 | Ask if you can tell the boxes apart |
| DM43 | Dots turned on their side are a proof |
| DM44 | The last step gives you the rule |
| DM45 | Powers fit a rule, and a mix fits the start |
| DM46 | Multiplying brackets counts for you |
| DM47 | One mirror turns bad rows into easy ones |

### Unit 4: Graphs and networks

| Lesson | The new idea |
|---|---|
| DM48 | The degrees add up to twice the lines |
| DM49 | A drawing isn't the network |
| DM50 | Everybody with everybody makes n(n - 1)/2 lines |
| DM51 | A table with 0 and 1 is a network, too |
| DM52 | A line outside every circle is a bridge |
| DM53 | Go out one ring at a time |
| DM54 | Only the start and the end may be odd |
| DM55 | Easy to check, hard to find |
| DM56 | A tree has one line less than dots |
| DM57 | Take the cheapest line that closes no circle |
| DM58 | The nearest open dot is final |
| DM59 | Only odd circles are in the way |
| DM60 | A coloring shows that it's enough, a group shows that it's needed |
| DM61 | Dots minus lines plus faces is 2 |
| DM62 | If you're stuck, swap along a zigzag |
| DM63 | The largest flow is the smallest cut |

### Unit 5: Whole numbers and primes

| Lesson | The new idea |
|---|---|
| DM64 | A divisor of two numbers divides every mix of them |
| DM65 | There's exactly one rest, and it's never negative |
| DM66 | The last digit is a rest |
| DM67 | Swap the larger number for the rest |
| DM68 | The gcd is a mix of the two numbers |
| DM69 | It's enough to try up to the root |
| DM70 | Every number has one list of primes |
| DM71 | Choose the exponents, and you have all divisors |
| DM72 | About 1 number in ln(n) is prime |
| DM73 | Swap a number for its rest at any time |
| DM74 | One more digit catches your typos |
| DM75 | Coprime numbers can be undone |
| DM76 | Two rests are as good as the number |
| DM77 | Square and multiply, and the rests go in circles |
| DM78 | For a prime p, the power p - 1 always gives 1 |
| DM79 | Count the coprime numbers, and you have the exponent |

### Unit 6: The math behind encryption

| Lesson | The new idea |
|---|---|
| DM80 | A cipher is a function, and only its key is secret |
| DM81 | The same key used once is perfect, used twice it's gone |
| DM82 | A prime has only two square roots of 1 |
| DM83 | The powers of one number reach all the others |
| DM84 | Finding the exponent is hard, taking the power is easy |
| DM85 | It doesn't matter which power you take first |
| DM86 | One key locks, another one opens |
| DM87 | Fermat, once for each prime |
| DM88 | Sign with the private key, check with the public one |
| DM89 | Half of the numbers are squares |
| DM90 | Two squares with the same rest split a number |
| DM91 | Four rules, and one proof covers all groups |
| DM92 | Bits are polynomials with 1 + 1 = 0 |
| DM93 | A line through two points finds a third one |
| DM94 | Two points fix a line, and one point tells nothing |
| DM95 | You can prove that you know something and tell nothing else |

### Where to go from here

That's the whole track. Groups and fields go well with [Linear algebra](/tracks/linear-algebra), because matrices follow the same rules. Chances, hashes and birthdays are at home in [Statistics and probability](/tracks/statistics). And if you want to see the locks from the other side, try the security [labs](/labs/linux-hardening) or build something in the [Python projects](/tracks/python-projects).
