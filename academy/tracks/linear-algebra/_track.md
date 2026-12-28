---
title: "Linear algebra from the ground up"
summary: "Lists of numbers that you can add and stretch, and machines that turn one list into another. From the first arrow to the math behind search engines, 3D games and artificial intelligence."
project: recipes, traffic, movie tastes, and pictures that move
school: Mathematics
order: 107
decks: [vectors-and-combinations, matrices-as-machines, spaces-and-bases, lengths-and-right-angles, eigenvalues]
quiz: linear-algebra-quiz
tags: [linear-algebra]
---
## How this track works

Linear algebra knows only two moves: add, and stretch. It's surprising how far you get with them. A color, a recipe, the traffic in a town and a text can all be written as lists of numbers, and then the same few ideas work for all of them.

As before, each lesson has one new idea and uses only what came before it. Most of it can be seen in the plane, where a list of two numbers is an arrow. Look at the picture first, and then at the numbers. After that, the same thing works in 100 dimensions, even though nobody can draw them.

## What you need

- **[Algebra from the ground up](/tracks/algebra)**: solving two equations with two letters.
- From [Trigonometry](/tracks/trigonometry), arrows and the dot product, and from [Precalculus](/tracks/precalculus), systems as tables. Lessons that use them link to the place, and repeat the most important things.

You don't need calculus. Only LA43 is about derivatives, LA60 and LA61 use integrals, and LA74 and LA75 are about motion. You can leave these five for later.

## How to use it

Do the practice problems on paper. The numbers are small on purpose, so that you see what's going on. Once you've eliminated a few tables by hand, let a machine do it.

The [math tools](/math) show every step. Write a vector in square brackets, such as `[1, 2, 3]`. Then `combine` mixes vectors, `weights` finds out how to mix a goal, `independent` tests if each of them brings something new, and `relation` finds a mix that gives zero. `norm`, `dist`, `dot`, `cosine` and `angle` measure. Press "Draw the graph" to see vectors with two numbers as arrows, with the grid that they make.

A matrix is a list of rows, such as `[[1, 2], [3, 4]]`. `use` lets it work on a vector, `sends` finds it from what it does, and `turn`, `mirror`, `shadow` and `shift` build the most useful ones. `*` puts two machines in a row, `inv` runs one backwards, `det` says how much larger things get, and `lu` takes one apart.

`nullspace`, `colspace` and `rowspace` show what a matrix loses, what it can make and what it looks at. `basis` keeps the vectors that you need, `coords` measures along your own directions, and `inbasis` translates a machine.

`onto` finds the nearest point of a span, `straighten` gives a basis right angles, and `qr` does the same for the columns of a matrix. If a system has no exact answer, `leastsquares` finds the best one, and if it has many, `shortest` finds the shortest. `polyfit` fits a line or a curve to points.

`eigen` finds the directions that a matrix only stretches, `diagonalize` writes the matrix in them, and `matpower` jumps many steps ahead. `steady` finds where everything settles down, `svd` takes any matrix apart, and `pca` finds the widest direction of your data.

After each lesson, take its quiz. [Endless vector combinations](/decks/generate:vector-combinations), [Endless matrix machines](/decks/generate:matrix-machines), [Endless spaces and bases](/decks/generate:spaces-and-bases), [Endless lengths and right angles](/decks/generate:lengths-and-right-angles) and [Endless eigenvalues](/decks/generate:eigenvalues) have new numbers on every run. In the decks [Vectors and combinations](/decks/vectors-and-combinations), [Matrices as machines](/decks/matrices-as-machines), [Spaces and bases](/decks/spaces-and-bases), [Lengths and right angles](/decks/lengths-and-right-angles) and [Eigenvalues](/decks/eigenvalues) you type your answers.

## The path

### Unit 1: Vectors and their combinations

| Lesson | The new idea |
|---|---|
| LA0 | In a list, every place has a meaning |
| LA1 | Add place by place, and stretch every place |
| LA2 | From A to B is B minus A |
| LA3 | Give each vector a number, and add |
| LA4 | Looking for the weights means solving a system |
| LA5 | A system is also a question about its columns |
| LA6 | The span is everything that you can reach |
| LA7 | "0 = something else" means out of reach |
| LA8 | A vector that is a mix of the others can go |
| LA9 | A leading number in every column means independent |
| LA10 | A balanced reaction is a mix that gives zero |
| LA11 | Pythagoras works in every dimension |
| LA12 | Compare directions, not lengths |
| LA13 | A dot product is never larger than both lengths multiplied |
| LA14 | Weights that add up to 1 stay between the points |
| LA15 | One solution, plus every mix that gives zero |

### Unit 2: Matrices as machines

| Lesson | The new idea |
|---|---|
| LA16 | A matrix times a vector mixes the columns |
| LA17 | Adding and stretching may come first or last |
| LA18 | The columns are the places where the unit vectors land |
| LA19 | A mirror is twice the shadow, less the identity |
| LA20 | A product of matrices is a chain of machines |
| LA21 | The transpose answers the opposite question |
| LA22 | A row move is a matrix from the left |
| LA23 | Elimination hides two triangles |
| LA24 | There's a way back only if no two inputs share an output |
| LA25 | One factor for all areas |
| LA26 | A triangle's determinant is its diagonal multiplied |
| LA27 | One more number, always 1, lets a matrix slide |
| LA28 | Far away means that you divide by more |
| LA29 | Powers of a network count the ways |
| LA30 | What's made, less what's used up, is what's left |
| LA31 | Without a bend, many layers are only one matrix |

### Unit 3: Spaces and bases

| Lesson | The new idea |
|---|---|
| LA32 | Adding and stretching never leads out of a subspace |
| LA33 | Two inputs with the same output differ by something that gets lost |
| LA34 | The outputs are the span of the needed columns |
| LA35 | A basis reaches everything and wastes nothing |
| LA36 | The dimension is the number of free choices |
| LA37 | What comes out and what's lost add up to what went in |
| LA38 | A machine loses what none of its rows look at |
| LA39 | Coordinates are the weights in a basis |
| LA40 | The basis vectors are the columns of the dictionary |
| LA41 | In a good basis, a machine only stretches |
| LA42 | Whatever you can add and stretch is a vector |
| LA43 | A linear operation on polynomials is a table of numbers |
| LA44 | Each point is one equation for the coordinates |
| LA45 | Three numbers decide a whole magic square |
| LA46 | The code word gets lost, and the mistake is left |
| LA47 | A low rank means a short recipe |

### Unit 4: Lengths and right angles

| Lesson | The new idea |
|---|---|
| LA48 | With right angles, a dot product finds each coordinate alone |
| LA49 | The nearest point on a line is the shadow |
| LA50 | In a plane, add the shadows on perpendicular directions |
| LA51 | Take away what the vectors before already cover |
| LA52 | The transpose undoes a machine that keeps lengths |
| LA53 | Any matrix is a straight one times a triangle |
| LA54 | The gap of the best answer is perpendicular to every column |
| LA55 | The best line is the shadow of the heights |
| LA56 | Any mix of known columns can be fitted |
| LA57 | A projection does nothing the second time |
| LA58 | The shortest solution has no part in the nullspace |
| LA59 | A mirror clears a column and never makes an error larger |
| LA60 | An integral is a dot product of functions |
| LA61 | Waves are perpendicular, so each one can be found alone |
| LA62 | In a good basis, most of a picture is nearly 0 |
| LA63 | Distances turn into a linear system |

### Unit 5: Eigenvalues

| Lesson | The new idea |
|---|---|
| LA64 | An eigenvector stays on its line |
| LA65 | A machine less its eigenvalue loses a direction |
| LA66 | In its own directions, a matrix is only a diagonal |
| LA67 | Powers of a matrix are powers of numbers |
| LA68 | The golden ratio is an eigenvalue |
| LA69 | The steady state is an eigenvector for 1 |
| LA70 | Importance is a steady state, too |
| LA71 | Complex eigenvalues say how a machine turns |
| LA72 | A symmetric matrix always has directions at right angles |
| LA73 | The signs of the eigenvalues tell a bowl from a saddle |
| LA74 | In an eigenvector, linked equations fall apart |
| LA75 | The rhythm of a swing is the root of an eigenvalue |
| LA76 | Multiply often enough, and the largest eigenvalue shows up |
| LA77 | Any matrix is a turn, a stretch and another turn |
| LA78 | The largest singular values make the best small picture |
| LA79 | The widest direction of data is an eigenvector |

### Where to go from here

That's the whole track. [Differential equations](/tracks/calculus) are the last unit of the calculus track, and with eigenvalues, you can solve whole systems of them. The best line and the widest direction are also at home in [Statistics and probability](/tracks/statistics). And if you want to use all this on real data, the [Python projects](/tracks/python-projects) are a good place to go on.
