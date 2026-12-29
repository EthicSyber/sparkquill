# Changelog

All notable changes to SparkQuill are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and SparkQuill uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [2.96.0] - 2026-12-29

### Added

- **Real analysis, unit 5: sequences of functions.** 16 lessons, RA64 to RA79: point by point, everywhere at once, the largest distance, gaps can't appear, first the limit or the area, limits and slopes, a roof of numbers, how far a power series reaches, power series are smooth, the exponential from nothing, waves without triangles, flat but not zero, no slope anywhere, polynomials get everywhere, every start has a future, and why calculus works. The track is complete: 80 lessons, from the holes between the fractions to the solutions of differential equations, and every theorem comes with its proof.
- **Sequences of Functions**, a deck of 64 questions with typed answers, 64 more questions in the lesson quiz, and 18 achievements, one of them for the whole track.
- **Endless sequences of functions**: 48 kinds of questions with new numbers on every run, on the site and with `sparkquill generate sequences-of-functions`.
- **Eleven math tools for sequences of functions**: `pointlimit` finds limits place by place, `supnorm`, `distances` and `uniformfrom` measure how far apart functions are, `limitareas` compares areas, `mtest` looks for a roof over each term, `seriessolve` finds a power series from an equation, `blancmange` works out heights of a curve without a slope anywhere, `bernstein` copies a curve with a polynomial, `contraction` counts the rounds to a point that stays, and `picard` builds the solution of a differential equation.

### Fixed

- `extremes` and the tools built on it compare very small values correctly, such as those of x^32 between 0 and 1/2.

## [2.95.0] - 2026-12-29

### Added

- **Real analysis, unit 4: derivatives and integrals.** 16 lessons, RA48 to RA63: the slope exactly, smooth means no gaps, the rules with proof, flat at the top, level somewhere, the average is reached, what a slope tells, a race to zero, the rest of a polynomial, from above and from below, when both agree, what has an area, cut, add and compare, the two halves meet, slopes that jump, and a logarithm from an area. Every theorem comes with its proof.
- **Slopes and Areas with Proof**, a deck of 62 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless slopes and areas with proof**: 46 kinds of questions with new numbers on every run, on the site and with `sparkquill generate slopes-and-areas-with-proof`.
- **Ten math tools for slopes and areas**: `slopekind` says whether there's a slope, a corner or an upright tangent, `smoothglue` joins two pieces without a corner, `rolle`, `cauchymean` and `whereslope` find the places that the theorems promise, `restplace` finds the place in Lagrange's rest, `darboux`, `enoughpieces` and `cutsum` work with lower and upper sums, and `popcornsum` tames Thomae's function.

### Fixed

- `limit` from one side at a corner, such as the limit of (|x - 2| + 3x - 6)/(x - 2) at 2 from the left, gives the right number, and no longer infinity.

## [2.94.0] - 2026-12-29

### Added

- **Real analysis, unit 3: continuity.** 16 lessons, RA32 to RA47: a limit at a place, epsilon and delta, find the delta, no gap here, sequences decide, build new ones, kinds of gaps, strange functions, open and closed, finitely many are enough, nothing is skipped, highest and lowest, one delta for all, a limit on steepness, the way back has no gap, and a point that stays. Every theorem comes with its proof.
- **Continuity**, a deck of 64 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless continuity**: 42 kinds of questions with new numbers on every run, on the site and with `sparkquill generate continuity`.
- **11 math tools for continuity**: `delta` finds the largest delta for an epsilon, `kindofgap` names a gap, `glue` makes two pieces meet, `openclosed` looks at the edges of a set, `subcover` finds the few intervals that are enough, `thomae` and `stairs` work out two strange functions, `lipschitz` and `onedelta` find numbers that work everywhere, `farapart` shows where one delta isn't enough, and `staysin` finds fixed points.

### Fixed

- `solve` says "Turn both sides upside down" for an equation such as 1/x = 5, and no longer "Take the 1th root".

## [2.93.0] - 2026-12-29

### Added

- **Real analysis, unit 2: infinite sums.** 16 lessons, RA16 to RA31: add forever, almost all cancels, small isn't enough, compare with a friend, only the doubles count, each one a share, the largest limit, back and forth, without the signs, any number you like, multiply two sums, digits without end, add in any direction, a blanket for all fractions, not on any list, and dust. Every theorem comes with its proof.
- **Infinite sums**, a deck of 63 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless infinite sums**: 42 kinds of questions with new numbers on every run, on the site and with `sparkquill generate infinite-sums`.
- **12 math tools for sums and small sets**: `telescope` finds what cancels, `condense` keeps only the terms at 1, 2, 4, 8 and so on, `restafter` and `enoughterms` say how much a sum can still change, `rootratio` finds the limits for both tests, `greedy` and `reorder` put the same terms into another order, `seriesproduct` multiplies two series, `cantor` and `dust` take out the middle thirds, `offthelist` finds a number that isn't on your list, and `blanket` covers the fractions with short intervals.

## [2.92.0] - 2026-12-29

### Added

- **Real analysis, unit 1: numbers and limits**, the start of a new track about why calculus works. 16 lessons, RA0 to RA15: a gap between the fractions, nothing above, no holes left, no number is too large, fractions everywhere, the detour, close and staying close, find the place, only one limit, plus, times and over, caught in between, up but never over, where a recipe leads, a number called e, pick and choose, and close to each other. Every theorem comes with its proof.
- **Limits of sequences**, a deck of 63 questions with typed answers, a lesson quiz with 64 questions, and 17 achievements.
- **Endless limits of sequences**: 39 kinds of questions with new numbers on every run, on the site and with `sparkquill generate limits-of-sequences`.
- **Nine math tools for numbers and sequences**: `supremum` and `infimum` find the edges of a set and say whether they belong to it, `rising` says which way a sequence goes and from where on, `fromwhere` finds the place for an epsilon, `cauchyfrom` does it without the limit, `clusters` lists the numbers that a sequence keeps coming back to, `fractionin` finds the simplest fraction between two numbers, `babylon` takes a root step by step with exact fractions, and `ebounds` traps the number e.

## [2.91.3] - 2026-12-29

### Fixed

- The achievements page makes the cards of a set when you open it, and not before. 2.91.2 made them in quiet moments, and tens of thousands of folded elements still kept a slow phone busy as soon as something measured the page. On a slowed-down processor, the time it's blocked went from 370 to about 10 milliseconds. The browser's own search only finds achievements in sets that are open now.
- The browser tests on GitHub install the `sparkquill` command again. One of them makes a new site with it, and failed after the checks were split into parts.

### Changed

- The page speed check prints how long each page is blocked, and says which browser it needs to see what GitHub sees.

## [2.91.2] - 2026-12-29

### Fixed

- The achievements page made the cards of all its 1734 achievements before anyone could use it, which kept a slow phone busy and failed the page speed check on GitHub, so the site was not published. Now a set gets its cards when it opens or in a quiet moment, and the browser's search still finds all of them.
- The quizzes page lays out a card only when it comes near the screen, and reads your past runs once instead of once for each deck.
- The math page shows the form first, then works out the answer in the address, and lists the tools of a folded topic when it opens or in a quiet moment.

### Added

- `LIGHTHOUSE_CPU=8 npm run test:lighthouse` measures the pages with a processor twice as slow as usual, which is about what GitHub's machines are like.

## [2.91.1] - 2026-12-29

### Changed

- CI builds the site once and then checks that build in four jobs at the same time: the browser tests in three parts, and the page speed. They were one job with a limit of 20 minutes, and the browser tests grow with every lesson. Every test still runs, and the site is still published only when every job has passed.

### Fixed

- Removing the offline copy could start its download again, when an open page asked for the state of the copy at that moment. Now it stays removed.

## [2.91.0] - 2026-12-29

### Added

- **Abstract algebra, unit 5: fields and codes.** 16 lessons, AB64 to AB79: how many members, powers make everything, one field of each size, a field in a field, how far apart, seven bits for four, codes that turn, scratched discs, add a root, stack them up, ruler and compass, swap the zeros, two family trees, a formula for degree three, step by step down, and no formula for degree five. The track is complete: 80 lessons, from a square cut out of paper to the theorem of Abel and Ruffini.
- **Fields and codes**, a deck of 66 questions with typed answers, 64 more questions in the lesson quiz, and 18 achievements, one of them for the whole track.
- **Endless fields and codes**: 44 kinds of questions with new numbers on every run, on the site and with `sparkquill generate fields-and-codes`.
- **Seventeen math tools for fields, codes and equations**: `finitefield`, `powertable`, `restpower` and `minpoly` calculate in finite fields, `hamming`, `code`, `cycliccode`, `checkbits`, `repairbits`, `reedsolomon` and `rsrepair` are for codes, `minimal` finds the smallest polynomial of a number made of roots, `rulerandcompass` says which regular polygons can be drawn, and `cardano`, `splittypes`, `galois` and `solvable` take an equation apart.

## [2.90.0] - 2026-12-29

### Added

- **Abstract algebra, unit 4: rings and polynomials.** 16 lessons, AB48 to AB63: plus and times together, nothing from something, who has a partner, whole numbers with i, divide them anyway, primes that fall apart, polynomials on a clock, divide and count the zeros, what two polynomials share, no smaller pieces, from clocks to fractions, two ways apart, sets that swallow, rests of polynomials, split a ring, and when the rests are a field.
- **Rings and polynomials**, a deck of 64 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless rings and polynomials**: 42 kinds of questions with new numbers on every run, on the site and with `sparkquill generate rings-and-polynomials`.
- **Sixteen math tools for rings**: `ring`, `zerodivisors` and `idempotents` look at a clock that adds and multiplies, `gaussdivide`, `gaussgcd`, `gaussfactor` and `twosquares` are for whole numbers with i, `polymod`, `zerosmod`, `dividemod`, `gcdmod`, `factormod`, `irreducible` and `irreducibles` work with polynomials over a clock, and `restring` and `restinverse` calculate with rests of polynomials.

## [2.89.0] - 2026-12-29

### Added

- **Abstract algebra, unit 3: groups at work.** 16 lessons, AB32 to AB47: groups that do something, where can it go, what stays, how to hold a cube, take the average, necklaces, paint the cube, every color counted, a count that proves things, patterns on a ribbon, wallpaper, a puzzle is a group, turn a face, forty-three quintillion, there and back, and solve it step by step.
- **Groups at work**, a deck of 64 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless groups at work**: 40 kinds of questions with new numbers on every run, on the site and with `sparkquill generate groups-at-work`.
- **Fifteen math tools for groups that move things**: `orbits`, `groupsize` and `stabilizer` follow what moves reach, `solid` lists the turns of the regular solids, `patterns`, `inventory`, `cycleindex`, `necklaces`, `bracelets` and `paint` count what's really different, `commutator`, `farthest` and `fewestmoves` study small puzzles, and `rubik` and `cubelaws` are for Rubik's cube.

## [2.88.0] - 2026-12-29

### Added

- **Abstract algebra, unit 2: inside a group.** 16 lessons, AB16 to AB31: a group inside a group, what do they make, every subgroup of a clock, the family tree, shift it along, the size must fit, every member fits in, sizes that are missing, seen from elsewhere, sort them into classes, left and right agree, calculate with whole classes, maps that keep the rule, the kernel, one theorem ties it together, and from clock to clock.
- **Inside a group**, a deck of 67 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless inside a group**: 45 kinds of questions with new numbers on every run, on the site and with `sparkquill generate inside-a-group`.
- **Fifteen math tools for looking inside a group**: `members`, `whichgroup` and `center` describe a group, `makes`, `issubgroup` and `subgroups` find what's inside it, `cosets` shifts a subgroup along, `conjugates` and `commutes` look at one member from everywhere, `isnormal` and `quotient` calculate with whole cosets, and `clockmaps`, `keepsrule`, `kernel` and `automorphisms` study the maps between groups.

## [2.87.0] - 2026-12-29

### Added

- **Abstract algebra**, a new track about the rules behind numbers, puzzles and codes, with unit 1: symmetry and groups. 16 lessons, AB0 to AB15: back in its place, one after the other, eight moves of a square, mix it up, follow the loops, home again, the way back, even or odd, the puzzle that can't be solved, four rules, the whole table, round the clock, clocks that multiply, one makes them all, clocks side by side, and same group, other clothes.
- **Symmetry and groups**, a deck of 63 questions with typed answers, the lesson quiz of the new track with 64 questions, and 17 achievements.
- **Endless symmetry and groups**: 43 kinds of questions with new numbers on every run, on the site and with `sparkquill generate symmetry-and-groups`.
- **Fifteen math tools for symmetry and groups**: `symmetries` lists every move of a regular polygon, `mixup`, `undo`, `home`, `repeat` and `swaps` work with permutations and their loops, `riffle` counts perfect shuffles, `fifteen` says whether a sliding puzzle can be solved, `optable` and `isgroup` fill in the table of a set with a rule and test the rules of a group, `around`, `generators` and `clockorders` go round one or more clocks, `samegroup` compares two groups, and `abelian` lists every commutative group of a size.

## [2.86.0] - 2026-12-29

### Added

- **Numerical methods, unit 5: simulating motion.** 16 lessons, NM64 to NM79: state, rule and step, look ahead first, four looks, how far off is it, steps that fit, place and speed, the spring that won't stop, speed first, around the sun, the long swing, too stiff, rabbits and foxes, how an epidemic spreads, heat along a rod, a tiny push, and which step. The track is complete: 80 lessons, from the first rounding error to the last orbit.
- **Simulating motion**, a deck of 64 questions with typed answers, 64 more questions in the lesson quiz, and 18 achievements, one of them for the whole track.
- **Endless simulating motion**: 45 kinds of questions with new numbers on every run, on the site and with `sparkquill generate simulating-motion`.
- **Fifteen math tools for motion in small steps**: `heun`, `midstep`, `rungekutta` and `backward` follow an equation with a table of every look, `steprace` compares four methods, `stepfit` finds the length of each step, and `onestep` says whether a method explodes. `simulate` follows up to four letters that change together, `leapfrog` and `energyrace` watch the energy, `orbit` flies around a sun, `pendulum` times a large swing, `epidemic` counts the healthy, the ill and the recovered, `heatrod` lets heat creep, and `tinypush` shows chaos.

### Changed

- The Academy's full-text index leaves out a name from the code of a page when the text of the same page has it already. The index had reached its limit of 12 MB. It's 7 percent smaller now, and every page is still found by the same words.

## [2.85.0] - 2026-12-29

### Added

- **Numerical methods, unit 4: slopes and areas from numbers.** 16 lessons, NM48 to NM63: look both ways, the bend from three points, more neighbors, at the edge, noise eats slopes, two poor guesses and one good one, areas from a table, middle or edges, two parts and one part, halve, mix and repeat, choose your places, work where it's hard, endless ranges and walls, too many corners, throw darts, and which rule.
- **Slopes and areas from numbers**, a deck of 65 questions with typed answers, 64 more questions in the lesson quiz, and 16 achievements.
- **Endless slopes and areas from numbers**: 41 kinds of questions with new numbers on every run, on the site and with `sparkquill generate slopes-and-areas-from-numbers`.
- **Fifteen math tools for slopes and areas from numbers**: `bothsides` and `bendat` find a slope and a second derivative from neighbors, `stencil` makes your own formulas, `tableslope` and `tablearea` work on a table, `beststep` finds the step that noise leaves you, `richardson` mixes estimates, `middles`, `romberg`, `gausspoints`, `gaussarea` and `adaptive` find areas, `exactfor` tests a rule, `arearace` compares four of them, and `darts` throws random points in up to six dimensions.

## [2.84.0] - 2026-12-29

### Added

- **Numerical methods, unit 3: curves through points.** 16 lessons, NM32 to NM47: between two measurements, everyone gets a turn, one more point, no formula needed, how far off in between, more points and more trouble, crowd the edges, don't trust the outside, dot to dot, slopes count too, a ruler that bends, one sweep for every slope, pull and don't touch, line after line, too clever for the data, and which curve.
- **Curves through points**, a deck of 62 questions with typed answers, 64 more questions in the lesson quiz, and 16 achievements.
- **Endless curves through points**: 44 kinds of questions with new numbers on every run, on the site and with `sparkquill generate curves-through-points`.
- **Fourteen math tools for curves through points**: `between` goes part of the way on a line, `turns`, `divided` and `neville` find the polynomial through points in three ways, `howoff` and `howclose` measure how far a curve is from the truth, `chebyshev` finds the best places, `hermite`, `spline`, `clamped` and `splineat` make smooth pieces, `bezier` and `bezierat` work with Bézier curves, and `leaveout` finds the degree that guesses best.

## [2.83.0] - 2026-12-29

### Added

- **Numerical methods, unit 2: solving equations step by step.** 16 lessons, NM16 to NM31: is there a zero at all, cut it in half, aim with a line, twice as many digits, when Newton gets lost, two points and no slope, how fast is fast, what goes in comes out, will it settle, jump ahead, one zero at a time, swap before you divide, round by round, Newton for two, when to stop, and which way.
- **Solving step by step**, a deck of 62 questions with typed answers, 64 more questions in the lesson quiz, and 16 achievements.
- **Endless solving step by step**: 40 kinds of questions with new numbers on every run, on the site and with `sparkquill generate solving-step-by-step`.
- **Fourteen math tools for solving step by step**, all with a table of the steps: `signchanges` and `cuts` find a bracket and count the steps, `falseposition`, `secant` and `safenewton` find a zero, `fixedpoint` and `settles` go round and round, `speedup` jumps ahead, `pace` measures the order of a method, `deflate` takes a zero out of a polynomial, `newtonsystem` solves up to four equations at once, and `jacobi`, `seidel` and `dominant` work on linear systems round by round.

## [2.82.0] - 2026-12-29

### Added

- **Numerical methods**, a new track about how computers calculate, with unit 1: rounding and errors. 16 lessons, NM0 to NM15: almost three tenths, how wrong is it, digits that count, base two after the point, a machine with four digits, sixty-four bits, gaps between numbers, round every time, when digits vanish, write it another way, small ones first, touchy questions, errors that grow, not too small, fewer steps, and check what you get.
- **Rounding and errors**, a deck of 66 questions with typed answers, the lesson quiz of the new track with 64 questions, and 17 achievements.
- **Endless rounding and errors**: 37 kinds of questions with new numbers on every run, on the site and with `sparkquill generate rounding-and-errors`.
- **Fourteen math tools for rounding**: `precisely` shows up to 50 digits of a value, `sigfigs`, `offby` and `relerror` round and measure errors, `binary` and `frombinary` go to base 2 and back, `stored` and `spacing` look into the 64 bits of a number, `fewdigits` rounds after every step of a calculation, `addup` compares three ways to add, `condition` says how touchy a question is, `horner` saves steps, `orderof` measures how fast a method gets better, and `tinysteps` shows why a step can be too small.

### Fixed

- Rounding a number that's far too large, as in `floor(10^400)`, says so instead of failing with Python's own error.

## [2.81.0] - 2026-12-29

### Added

- **Calculus with several variables, unit 5: flux and the big theorems.** 16 lessons, MV64 to MV79: across the fence, what the edge knows, around the lake, count the taps, loops with holes, two letters for a surface, straight out of the surface, how much paint, a shell with weight, which side is out, through the net, the soap film, any film will do, shut the box, only what's inside counts, and one theorem for all. The track is complete: 80 lessons, from the first surface to the theorems of Green, Stokes and Gauss.
- **Flux and the big theorems**, a deck of 64 questions with typed answers, 64 more questions in the lesson quiz, and 18 achievements, one of them for the whole track.
- **Endless flux and the big theorems**: 40 kinds of questions with new numbers on every run, on the site and with `sparkquill generate flux-and-the-big-theorems`.
- **Ten math tools for flux and surfaces**, with steps: `fluxacross` for a curve, `enclosed` finds an area from its edge, `circulation` and `outflow` use what's inside a region or a solid, `surfacenormal`, `surfacearea`, `oversurface` and `flux` work with a surface, `stokes` adds up the curl on a film, and `laplacian` compares a point with its neighbors.

## [2.80.0] - 2026-12-29

### Added

- **Calculus with several variables, unit 4: curves and vector fields.** 16 lessons, MV48 to MV63: on the move in space, which way and how fast, unroll the spiral, tight bends, what pushes you, a wire with weight, arrows everywhere, tailwind and headwind, not every way is equal, only the ends count, the cross test, find the hidden hill, energy stays, sources and sinks, the little wheel, and read a field.
- **Curves and vector fields**, a deck of 59 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless curves and vector fields**: 41 kinds of questions with new numbers on every run, on the site and with `sparkquill generate curves-and-vector-fields`.
- **Eleven math tools for curves and fields**, with steps: `velocity`, `tangentline`, `curvelength` and `curvature` for a curve, `motion` finds a path from its acceleration, `alongcurve` integrates along a wire and `work` through a field, `potential` finds the function behind a field, `divergence` and `curl` find sources and whirls, and `drift` follows the arrows in small steps.

## [2.79.0] - 2026-12-29

### Added

- **Calculus with several variables, unit 3: double and triple integrals.** 16 lessons, MV32 to MV47: under the roof, slice the loaf, either way around, borders that bend, turn it around, the average height, round regions, petals and rings, the secret of the bell, where it balances, hard to turn, one more letter, cans and cones, the layers of a ball, the stretching factor, and which coordinates.
- **Double and triple integrals**, a deck of 62 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless double and triple integrals**: 44 kinds of questions with new numbers on every run, on the site and with `sparkquill generate double-and-triple-integrals`.
- **Eleven math tools for areas and solids**, all with steps: `double` and `triple` integrate one letter after the other, `swaporder` turns a double integral around, `inpolar`, `incylinder` and `insphere` use round coordinates, `areafactor` finds the determinant for new letters, `averageover` the average, `balance` the center of mass, `inertia` how hard something is to turn, and `gridsum` adds up boxes.

### Fixed

- **`integrate` with borders works if the function has other letters in it**, as in `integrate(k*cos(t), t, 0, 2pi)`. It used to say that the integral doesn't exist.

## [2.78.0] - 2026-12-29

### Added

- **Calculus with several variables, unit 2: peaks and valleys.** 16 lessons, MV16 to MV31: where it's level, peak, valley or pass, the number that decides, squares tell it all, a closer stand-in, when the test is silent, the line that fits best, the closest point, the best box, inside the fence, walk along the edge, where the curves touch, the price of the fence, two rules at once, small steps down, and the map of a landscape.
- **Peaks and valleys**, a deck of 58 questions with typed answers, 64 more questions in the lesson quiz, and 15 achievements.
- **Endless peaks and valleys**: 43 kinds of questions with new numbers on every run, on the site and with `sparkquill generate peaks-and-valleys`.
- **Six math tools for the best place**, all with steps: `critical` finds peaks, valleys and passes, `secondtest` looks at one point, `closeup` finds the quadratic that fits best there, `lagrange` searches on a curve or a surface, `within` in a region, and `descend` goes downhill in small steps.

### Changed

- **`solve` can do more systems.** If an equation is a product, it looks at each factor on its own, as in `solve(x*y = 0, x^2 + y^2 = 4)`.
- **`square` completes the square with two letters**, too, as in `square(x^2 + 4x*y + 5y^2)`.

## [2.77.0] - 2026-12-28

### Added

- **Calculus with several variables**, a new track, with unit 1: surfaces and slopes. 16 lessons, MV0 to MV15: two numbers in, one out, shapes from formulas, slice it, maps of mountains, every path must agree, only one letter moves, slopes of slopes, a plane that touches, good enough nearby, smooth enough, the arrow uphill, any direction you like, square on the level curve, every way counts, tied together, and a walk on the mountain.
- **Surfaces and slopes**, a deck of 57 questions with typed answers, the lesson quiz of the new track with 64 questions, and 16 achievements.
- **Endless surfaces and slopes**: 35 kinds of questions with new numbers on every run, on the site and with `sparkquill generate surfaces-and-slopes`.
- **Twelve math tools for functions of several variables**, all with steps: `partial`, `gradient`, `slopeto`, `steepest`, `tangentplane`, `nearby`, `errorof`, `hessian`, `level`, `cut`, `planelimit` and `chain`.
- **Drawings in space that you can turn.** A graph with a line such as `view: 35, 25` draws in space: `surface` for a formula or for a shape such as a sphere, `axes`, and points, segments, arrows, curves and polygons with three coordinates. Put a slider into `view`, and the drawing turns.
- **Maps in graphs**: `levels x^2 + y^2 at 1, 2, 3` draws level curves, and `arrows (2x, 2y)` puts an arrow at each place.

## [2.76.0] - 2026-12-28

### Added

- **Arithmetic, unit 5: ratios and percentages.** 16 lessons, AR64 to AR79: for every two, there are three, the same mix, share it by parts, what does one cost, twice as much, twice the price, more hands, less time, a world on paper, out of a hundred, three ways to write it, percent of a number, how many percent, back to the whole, up and down, one after the other, interest on interest, and percentages in the news. **With this unit, the arithmetic track is complete**: 80 lessons, from the ten digits to the door of algebra.
- **Ratios and percentages**, a deck of 59 questions with typed answers, 64 more questions in the arithmetic lesson quiz, and 16 achievements, one of them for the whole track.
- **Endless ratios and percentages**: 44 kinds of questions with new numbers on every run, on the site and with `sparkquill generate ratios-and-percentages`.
- **Math tools for ratios and percentages**, all with steps: `ratio` and `share`, `ruleofthree` and `tradeoff`, `percent`, `percentof` and `hundred` for the three questions, `percentchange`, `afterpercent` for changes in a row, and `interest` with a table for every year.
- **The math tools read a line as people say it**: `15% of 80`, `3/4 of 60`, `200 - 15% of 200` and `12 : 18`.

### Changed

- A mixed number in percent is written without brackets: 33 1/3%.

## [2.75.0] - 2026-12-28

### Added

- **Arithmetic, unit 4: negative numbers.** 16 lessons, AR48 to AR63: below zero, further left is less, how far from zero, walk the line, debts and money, past zero, take away a debt, across the zero, a row of signs, times a minus, minus times minus, divide with signs, brackets and powers, what comes first below zero, parts below zero, and below zero in words.
- **Negative numbers**, a deck of 57 questions with typed answers, 64 more questions in the arithmetic lesson quiz, and 15 achievements.
- **Endless negative numbers**: 38 kinds of questions with new numbers on every run, on the site and with `sparkquill generate negative-numbers`.
- **Math tools for signs**: `walk` goes along the number line, `gather` puts the pluses and the minuses apart, `signs` counts the minus signs of a product, `opposite` goes to the other side of zero, and `howfar` finds the distance of two numbers.

### Changed

- A short calculation below zero, such as `3 - 8`, `5 - (-3)` or `(-2)^4`, shows why the sign is what it is.

## [2.74.0] - 2026-12-28

### Added

- **Arithmetic, unit 3: decimals.** 16 lessons, AR32 to AR47: smaller than one, zeros that count, which decimal is larger, round the tail, from point to fraction, from fraction to point, digits that never stop, point under point, from ten to the price, move by a place, meters and millimeters, count the digits, share the cents, make the divisor whole, very large and very small, and decimals in words.
- **Decimals**, a deck of 60 questions with typed answers, 64 more questions in the arithmetic lesson quiz, and 15 achievements.
- **Endless decimals**: 37 kinds of questions with new numbers on every run, on the site and with `sparkquill generate decimals`.
- **Math tools for decimals**: `todecimal` divides until the digits end or repeat, and `tofraction` goes the way back, also for digits that repeat.

### Changed

- `places`, `words`, `compare`, `nearest` and `column` work with decimals, too, and `nearest(3.499, 0.01)` keeps the zero of 3.50.
- In a graph, `xstep: 0.1` writes decimals below the axis, and `xstep: 1/10` fractions, as before.
- A calculation with decimals, such as `10 - (3*1.85 + 2.4)`, shows every step.

## [2.73.0] - 2026-12-28

### Added

- **Arithmetic, unit 2: fractions.** 16 lessons, AR16 to AR31: cut into equal parts, a number between numbers, more than one whole, same amount in other pieces, as short as possible, which piece is larger, same pieces and just count, pieces that fit both, cut and then add, wholes and parts apart, a part of a number, a part of a part, shorten before you multiply, how often does it fit, turn it around, and fractions in words.
- **Fractions**, a deck of 61 questions with typed answers, 64 more questions in the arithmetic lesson quiz, and 15 achievements.
- **Endless fractions**: 36 kinds of questions with new numbers on every run, on the site and with `sparkquill generate fractions`.
- **Math tools for fractions**: `shorten`, `mixed`, `samebottom`, `partof` and `wholefrom`, each with its steps.

### Changed

- A calculation with fractions, such as `3/4 + 5/6` or `(2 1/2)/(3/4)`, shows every step, and the result as a mixed number.
- `compare` and `bysteps` work with fractions, too.

## [2.72.0] - 2026-12-28

### Added

- **Arithmetic from the ground up**, a new track for everything that comes before algebra, with unit 1: whole numbers. 16 lessons, AR0 to AR15: ten digits are enough, which one is larger, close enough, make a ten, carry the ten, how far apart, take a ten apart, rows and columns, fewer facts than you think, a zero at the end, cut it into boxes, share it out, digit by digit, what comes first, the same number again, and from words to numbers.
- **The four operations**, a deck of 65 questions with typed answers, the arithmetic lesson quiz with 64 questions, and 15 achievements.
- **Endless four operations**: 33 kinds of questions with new numbers on every run, on the site and with `sparkquill generate four-operations`.
- **Math tools that calculate by hand**: `column` adds, subtracts and multiplies in columns, with everything that's carried or regrouped, `longdiv` divides digit by digit, `boxes` cuts a product into easy parts, `places` and `words` take a number apart, `compare` and `nearest` compare and round, and `bysteps` does one operation at a time.
- `\square` in a formula is an empty box, for a missing number.

### Changed

- A calculation with whole numbers, such as `20 - 2*(1 + 3)^2/4`, shows every step in the right order.

## [2.71.0] - 2026-12-28

### Added

- **Discrete math, unit 6: the math behind encryption.** 16 lessons, DM80 to DM95: shift the alphabet, a key as long as the message, is it really a prime, one number makes them all, easy there, hard back, a secret in public, the lock anyone can close, why RSA comes back, sign here, numbers with a root, split it, if you can, same rules, other things, a field with 256 numbers, adding points on a curve, a secret in pieces, and prove it without telling. **With this unit, the discrete math track is complete**: 96 lessons.
- **The math behind encryption**, a deck of 78 questions with typed answers, 64 more questions in the discrete math lesson quiz, and 18 achievements, one of them for the whole track.
- **Endless encryption math**: 31 kinds of questions with new numbers on every run, on the site and with `sparkquill generate encryption`.
- **New math tools for encryption**, all with steps: `xor` and `affine` lock a message, `fermattest` and `millerrabin` test for primes, `dlog` finds an exponent on a clock, `diffie` and `rsa` make keys, `legendre`, `sqrtmod` and `squarerests` find squares on a clock, `fermatsplit` and `rho` split a number, `curvepoints`, `curveadd` and `curvetimes` calculate on an elliptic curve, `fieldmul` multiplies bytes, and `secret` puts a shared secret together. They show every secret number, so they're for learning only.

## [2.70.0] - 2026-12-28

### Added

- **Discrete math, unit 5: whole numbers and primes.** 16 lessons, DM64 to DM79: nothing left over, what's left over, other digits, Euclid's shortcut, two jugs of water, the sieve, one way only, every divisor, primes without end, around the clock, catch the typo, divide on a clock, two clocks at once, huge powers, Fermat's little theorem, and strangers to n.
- **Whole numbers and primes**, a deck of 75 questions with typed answers, 64 more questions in the discrete math lesson quiz, and 17 achievements.
- **Endless whole numbers**: 30 kinds of questions with new numbers on every run, on the site and with `sparkquill generate whole-numbers`.
- **New math tools for whole numbers**: `divisorcount` and `divisorsum`, `primecount`, `factpower` for a prime in a factorial, `goldbach`, `congruence` for equations on a clock, `dioph` for whole solutions of `ax + by = c`, `timestable`, and `luhn` and `ean` for check digits.
- `gcd`, `lcm`, `base`, `isprime`, `primefactors`, `divisors`, `mod`, `powmod`, `modinv`, `bezout`, `crt`, `totient` and `order` now show their steps.
- Formulas can cross out a sign: `\not\equiv`, `\not\in` and others.

## [2.69.0] - 2026-12-28

### Added

- **Discrete math, unit 4: graphs and networks.** 16 lessons, DM48 to DM63: dots and lines, same network, other drawing, famous networks, write it down, can you get there, ring by ring, every bridge once, every town once, no way around, the cheapest net, the shortest way, two teams, how many colors, without crossings, everybody gets a partner, and as much as fits.
- **Graphs and networks**, a deck of 75 questions with typed answers, 64 more questions in the discrete math lesson quiz, and 17 achievements.
- **Endless networks**: 26 kinds of questions with new numbers on every run, on the site and with `sparkquill generate networks`. Many of them come with a drawing of the network, which is new for questions with random numbers.
- **New math tools for networks**, written as a set of lines such as `{(a, b, 4), (b, c, 1)}`: `degseq`, `adjmatrix`, `walks`, `components`, `bridges`, `hops` for the fewest steps, `route` for the shortest way, `onestroke`, `roundtrip`, `spantree`, `treecount`, `twoteams`, `matching`, `colors`, `samenet`, `planar`, and `maxflow`. Each one shows its steps, and says why if something isn't possible.

## [2.68.0] - 2026-12-28

### Added

- **Discrete math, unit 3: counting.** 16 lessons, DM32 to DM47: multiply or add, count the rest, everybody in a row, divide by the doubles, choose a few, the sum of two, count it twice, stars and bars, more pigeons than holes, everybody gets the wrong hat, no box stays empty, split a number, one step back, jump to step n, powers that count, and brackets that match.
- **Counting**, a deck of 69 questions with typed answers, 64 more questions in the discrete math lesson quiz, and 17 achievements.
- **Endless counting**: 36 kinds of questions with new numbers on every run, on the site and with `sparkquill generate counting`.
- **New math tools for counting**: `choices` and `orders` list them all, `multichoose` counts choices with repeats, `pigeonhole` says what's certain, `derange` counts orders with nothing in its place, `stirling`, `bell` and `surjections` count groups and full boxes, `partitions` splits a number, `catalan` counts brackets that match, `change` counts the ways to pay, `unroll` follows a rule step by step, and `recur` finds its formula.

## [2.67.0] - 2026-12-28

### Added

- **Discrete math, unit 2: sets, functions and relations.** 16 lessons, DM16 to DM31: in or not in, boxes in boxes, both, either, only one, proofs with sets, don't count twice, in this order, from here to there, no arrow twice, there and back, who's linked to whom, the same in a way, first things first, friends of friends, a hotel with no end, more than endless, and the barber's problem.
- **Sets, functions and relations**, a deck of 67 questions with typed answers, 64 more questions in the discrete math lesson quiz, and 17 achievements.
- **Endless sets and relations**: 32 kinds of questions with new content on every run, on the site and with `sparkquill generate sets`.
- **New math tools for sets and relations**: `complement`, `symdiff`, `size`, `sameset` and `regions` for sets, `relate` makes a set of pairs out of a statement, `properties` asks whether a relation is reflexive, symmetric, antisymmetric and transitive, `classes` finds its classes, `closure` adds every shortcut, `hasse` leaves them all out, `toposort` finds an order for a to-do list, and `mapping` tells you what kind of function some arrows make.
- **Venn diagrams** in lessons and questions: the line `venn A and not B` in a graph draws two or three circles and fills the right part.
- **Typed answers can be sets of pairs and sets of sets**, such as `{(1, a), (2, b)}`. The order doesn't count.

### Changed

- Sets can hold pairs and other sets, and their members are always listed in the same order. `compose` and `inverse` work with sets of pairs, too.
- Formulas can show power sets, `mod` and more signs between two terms.

## [2.66.0] - 2026-12-28

### Added

- **Discrete math and number theory from the ground up**, a new track, with unit 1: logic and proofs. 16 lessons, DM0 to DM15: true or false, and, or, not, if and then, same meaning in other words, who tells the truth, logic in wires, for all and there is, turn it around, what follows, show it directly, from the other side, suppose it's false, case by case, dominoes, more dominoes, and what never changes.
- **Logic and proofs**, a deck of 68 questions with typed answers, the discrete math lesson quiz with 64 questions, and 17 achievements.
- **Endless logic**: thirty kinds of questions with new content on every run, on the site and with `sparkquill generate logic`.
- **New math tools for logic**: `negate` turns a statement around step by step, `follows` tests an argument and shows a counterexample, `satisfy` finds the cases that fit, `minimize`, `dnf` and `cnf` write a statement in its shortest and in its normal forms, `forall` and `exists` try a statement with many numbers, and `induction` does both steps of a proof for a sum.
- **Typed answers can be statements** such as `not p or q`. They're compared by their truth tables, and the form `inside` asks for a statement without arrows and with every "not" in front of a letter.

### Changed

- A truth table has a column for each part of the statement, and says in how many rows it's true. `equiv` names a case where two statements differ. `true` and `false` can be parts of a statement.
- A statement with two arrows is always shown with brackets.

## [2.65.0] - 2026-12-28

### Added

- **Linear algebra, unit 5: eigenvalues.** 16 lessons, LA64 to LA79: directions that don't turn, one equation for all, a machine that only stretches, a thousand steps at once, rabbits and the golden ratio, where everything settles down, sort the web, when everything turns, symmetric means straight, bowls and saddles, motion in its own directions, why bridges swing, just keep multiplying, turn, stretch, turn, the best small picture, and the widest direction. **With this unit, the linear algebra track is complete**: 80 lessons.
- **Eigenvalues**, a deck of 77 questions with typed answers, 64 more questions in the linear algebra lesson quiz, and 18 achievements, one of them for the whole track.
- **Endless eigenvalues**: forty kinds of questions with new numbers on every run, on the site and with `sparkquill generate eigenvalues`.
- **New math tools for eigenvalues**, all with steps: `diagonalize` and `spectral` write a matrix in its own directions, `matpower` finds a formula for its powers, `powermethod` finds the largest eigenvalue by multiplying, `steady` finds where shares settle down, `dsystem` solves linked differential equations, `quadform` tells a bowl from a saddle, `svd` takes any matrix apart, `lowrank` finds the best small picture of it, and `pca` finds the widest directions of a list of points.

### Changed

- `eigen` shows its steps, names complex eigenvalues, and gives decimals when there's no simple form.

## [2.64.0] - 2026-12-28

### Added

- **Linear algebra, unit 4: lengths and right angles.** 16 lessons, LA48 to LA63: streets at right angles, the nearest point, a shadow on the floor, straighten them up, machines that keep lengths, straight times triangle, no exact answer, the best line, any curve you like, the shadow machine, the shortest answer, one mirror for a column, functions at right angles, a sound in pieces, a picture in blocks, and where are you.
- **Lengths and right angles**, a deck of 70 questions with typed answers, 64 more questions in the linear algebra lesson quiz, and 17 achievements.
- **Endless lengths and right angles**: thirty-seven kinds of questions with new numbers on every run, on the site and with `sparkquill generate lengths-and-right-angles`.
- **New math tools for right angles**, all with steps: `onto` finds the nearest point of a span, `perp` finds everything that's perpendicular, `straighten` gives a basis right angles, `projector` and `flip` build the matrices of shadows and mirrors, `qr` takes a matrix apart, `leastsquares` finds the best answer to a system without an exact one, `shortest` finds the shortest of many answers, and `polyfit` fits a line or a curve to points.

### Changed

- `orthonormal` shows its steps, and takes the vectors one by one or as a list.

### Fixed

- `lu`, `cr` and `qr` without a bracket are products of letters again, so `pq + qr` works in the math tools and in typed answers.

## [2.63.0] - 2026-12-28

### Added

- **Linear algebra, unit 3: spaces and bases.** 16 lessons, LA32 to LA47: rooms inside rooms, what gets lost, what can come out, just enough vectors, counting directions, nothing disappears, the four rooms of a matrix, your own directions, a dictionary for numbers, the same machine in other words, polynomials as vectors, the derivative as a matrix, a curve through every point, magic squares, a code that heals, and the same table with fewer numbers.
- **Spaces and bases**, a deck of 73 questions with typed answers, 64 more questions in the linear algebra lesson quiz, and 17 achievements.
- **Endless spaces and bases**: twenty-nine kinds of questions with new numbers on every run, on the site and with `sparkquill generate spaces-and-bases`.
- **New math tools for bases**, all with steps: `basis` keeps the vectors that are needed, `coords` measures along your own directions, `inbasis` writes a machine in another basis, `colspace` and `rowspace` say what a matrix can make and what it looks at, `nullity` counts what it loses, `cr` takes out the needed columns, and `interpolate` finds the polynomial through given points.

### Changed

- `nullspace` shows its steps: the row moves, the free letters, and the vector for each of them.

## [2.62.0] - 2026-12-28

### Added

- **Linear algebra, unit 2: matrices as machines.** 16 lessons, LA16 to LA31: a machine for vectors, what makes it linear, where the arrows land, a gallery of turns, shears, shadows and mirrors, one after the other, rows become columns, row moves as machines, taking a matrix apart into two triangles, running it backwards, how much bigger things get, determinants without pain, sliding with a matrix, space on a flat screen, friends of friends, what a factory needs, and a machine that learns.
- **Matrices as machines**, a deck of 71 questions with typed answers, 64 more questions in the linear algebra lesson quiz, and 17 achievements.
- **Endless matrix machines**: twenty-nine kinds of questions with new numbers on every run, on the site and with `sparkquill generate matrix-machines`.
- **New math tools for matrices**, all with steps: `use` mixes the columns, `sends` finds the matrix from what it does with a few vectors, `turn`, `mirror`, `shadow` and `shift` build one, and `lu` takes one apart, with row swaps where they're needed.
- **A flag in graphs**: `flag (2, 1) (-1, 1)` shows what a matrix does with a picture, and `dashed flag` shows it before. The math page draws both for matrices with two rows and two columns, and the unit square for `det`.

### Changed

- `det` shows its steps for four rows and more, too: it eliminates down to a triangle.

## [2.61.0] - 2026-12-28

### Added

- **Linear algebra from the ground up**, a new track, with unit 1: vectors and their combinations. 16 lessons, LA0 to LA15: a list where every place has a meaning, add and stretch, arrows, linear combinations, finding the weights, a system seen by rows and by columns, everything you can reach, in or out of a span, one vector too many, the test with only zeros, balancing chemical reactions, length and distance in any dimension, how alike two lists are, the inequalities of Cauchy-Schwarz and of the triangle, points between points with Bézier curves, and traffic that adds up.
- **Vectors and combinations**, a deck of 71 questions with typed answers, the linear algebra lesson quiz with 64 questions, and 17 achievements.
- **Endless vector combinations**: twenty-six kinds of questions with new numbers on every run, on the site and with `sparkquill generate vector-combinations`.
- **New math tools for vectors**, all with steps: `combine` mixes them, `weights` finds out how to mix a goal, `independent` tests if each brings something new, `relation` finds a mix that gives zero, and `cosine` compares directions.
- **The grid of two arrows in graphs**: `lattice (2, 1) (-1, 1)`. With points that you drag, it follows them, and it shrinks to a line when both arrows are parallel. The math page draws it for `combine`, `weights`, `independent` and `relation`.

### Changed

- `rank` shows its steps now.

## [2.60.1] - 2026-12-28

### Fixed

- The tests for the lessons about connections run on Python 3.10 and 3.11, too. They used a way to work out Spearman's correlation that Python only has since 3.12, so the checks failed there and the site wasn't published. Lessons, decks and math tools are the same as in 2.60.0.

## [2.60.0] - 2026-12-28

### Added

- **Statistics and probability, unit 6: connections**, with 16 lessons, ST80 to ST95: two numbers for everybody, a line through the cloud, covariance, correlation and what it can't see, places instead of values, the line that misses least and a formula for it, what's left over, how much is explained, back to the middle, too far out, curves and logarithms, could the line be luck, how sure a forecast is, and why connected isn't caused. **With this unit, the statistics track is complete**: 96 lessons.
- **Connections**, a deck of 62 questions with typed answers, 64 more questions in the lesson quiz, and 18 achievements, one of them for the whole track.
- **Endless connections**: twenty-five kinds of questions with new numbers on every run, on the site and with `sparkquill generate connections`.
- **New math tools for two lists**, all with steps: `cov`, `rsquared`, `residuals`, `predict`, `spearman`, `slopetest`, `slopeinterval` and `forecast`, and for curves `expreg` and `powreg`.
- **Clouds of points in graphs**: `scatter` for the dots, `fit` for the line that fits best, with the correlation below, and `gaps` for how far the dots are from a line, with the sum of the squares below. Points that you drag can be part of all three. The math page draws them for every tool with two lists.

### Changed

- `linreg` and `corr` show their steps now, and a table with every pair.

## [2.59.0] - 2026-12-28

### Added

- **Statistics and probability, unit 5: tests**, with 16 lessons, ST64 to ST79: could it be luck, the p-value, one side or two, where to draw the line, false alarms and misses, the power of a test, testing a share and a mean, comparing two groups, before and after, shuffling the labels, chi-squared for counts and for tables, many tests at once, significant or important, and which test you need.
- **Tests**, a deck of 62 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless tests**: twenty-two kinds of questions with new numbers on every run, on the site and with `sparkquill generate tests`.
- **New math tools for tests**, all with steps and with the p-values for each side: `binomtest` and `proptest` for shares, `ztest` and `ttest` for means and two groups, `fisher` and `shuffle` for dealing out the labels again, `chisqfit` and `chisqtable` for counts, `testpower` and `testsize` for planning a study, and `chisqinv` for the chi-squared distribution.
- **The chi-squared curve in graphs**: `chisquare 3 from 7.81 to 60`. The math page draws it for `chisqcdf` and `chisqinv`, and the bars that count for `binomtest`.

### Changed

- Sums above a fraction bar no longer have brackets around them in the steps of `tinterval` and `wilson`.

## [2.58.0] - 2026-12-28

### Added

- **Statistics and probability, unit 4: samples and estimates**, with 16 lessons, ST48 to ST63: a few for everybody, bias, drawing lots, why every sample is different, the standard error of a mean and of a share, a net for the truth, what 95% means, shares with a margin, how many people you need, the t distribution, comparing two groups, small numbers, counting what you can't see, the bootstrap, and how to read a poll.
- **Samples and estimates**, a deck of 65 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless samples**: twenty-two kinds of questions with new numbers on every run, on the site and with `sparkquill generate samples`.
- **New math tools for estimates**, all with steps: `meanerror` and `properror` for standard errors, `zinterval`, `tinterval`, `propinterval` and `wilson` for confidence intervals, `meandiff` and `propdiff` for two groups, `meansize` and `propsize` for the size of a sample, `tinv` for the t distribution, `recapture` and `tanks` for sizes that nobody can count, and `bootstrap`.
- **Samples in graphs**: `student 9` draws a t curve, `means 170, 2 for 1000 from k` the means of 1000 random samples as bars, and `nets 170, 2, 1.96 for 20 from k` an interval around each of 20 means, with the ones that miss the truth in another color. The math page draws the t curve for `tcdf` and `tinv`.

## [2.57.0] - 2026-12-28

### Added

- **Statistics and probability, unit 3: distributions**, with 16 lessons, ST32 to ST47: all the chances at once, hits in n tries, at most and at least, the usual number of hits, waiting for the first one, rare events, chances as areas, how long until the next one, the bell curve, z-scores, from the chance back to the value, adding bells, bells from coins, why bells are everywhere, how to check for one, and how to choose a distribution.
- **Distributions**, a deck of 67 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless distributions**: twenty-one kinds of questions with new numbers on every run, on the site and with `sparkquill generate distributions`.
- **New math tools for distributions**: `binomial` lists the chance of each number of hits, `binombetween` adds a part of them, `geompdf` and `geomcdf` wait for the first hit, `poissoncdf` is for rare events, `expcdf` for the time until the next one, and `normbetween` for a part of a bell curve.
- `binompdf`, `binomcdf`, `poissonpdf`, `normcdf` and `norminv` show their steps.
- **Distributions in graphs**: `binomial 10, 1/2`, `geometric 1/6` and `poisson 3` draw bars, `bell 170, 8` draws a bell curve, and `from 160 to 180` fills a part and shows its chance. Sliders and points you can drag work in all of them. The math page draws them for the new tools.

### Changed

- `bars` in graphs takes up to 20 numbers.

## [2.56.0] - 2026-12-28

### Added

- **Statistics and probability, unit 2: chance**, with 16 lessons, ST16 to ST31: what a probability is, what happens in a long run, every possible result, or, and, not, trees, at least once, drawing without putting back, what you already know, turning it around with Bayes, orders, choices, chances by counting, expected values, how far off they are, adding up luck, and three surprises: birthdays, three doors and two children.
- **Chance**, a deck of 69 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless chance**: twenty-one kinds of questions with new numbers on every run, on the site and with `sparkquill generate chance`.
- **New math tools for chance**, each with its steps: `either`, `given` and `bayes` put chances together, `atleastone` turns a question around, `rearrange` counts the words from some letters, `draws` counts good ones in a sample, `dice` shows every sum, `birthday` finds shared birthdays, `expected`, `expvar` and `expsd` are for values with chances, and `tries` plays a game thousands of times. The same number for the luck always gives the same game.
- `comb` and `perm` show their steps.
- **Long runs in graphs**: `tries 1/6 for 500` draws how the share of hits settles, and a slider can choose the luck. The math page draws it for `tries`, and bars for `dice`, `expected`, `expvar` and `expsd`.

## [2.55.0] - 2026-12-28

### Added

- **Statistics and probability from the ground up**, a new track. **Unit 1, data**, has 16 lessons, ST0 to ST15: questions with many answers, counting and shares, the shape of a list, the mean, the median and the mode, which middle to choose, weights, speeds and growth, quartiles, box plots and outliers, the standard deviation, why a sample is divided by one less, moving and stretching a list, z-scores, pictures that mislead, and one list from start to finish.
- **Describing data**, a deck of 68 questions with typed answers, a lesson quiz with 64 questions, and 17 achievements.
- **Endless data**: twenty-four kinds of questions with new numbers on every run, on the site and with `sparkquill generate data`.
- **New math tools for data**: `summary` puts everything about a list on one page, `freq` and `bins` count, `wmean`, `geomean` and `harmean` are averages for weights, growth and speed, `iqr` and `outliers` use the quartiles, `percentile` finds a place in the line, and `zscore` says how unusual a value is.
- `mean`, `median`, `quartiles`, `range`, `var`, `stdev`, `pvar` and `pstdev` show their steps.
- **Data in graphs**: `dots`, `boxplot`, `histogram` and `bars` draw a list, and `mean`, `median` and `pstdev` can be used in a formula, so the balance point moves when you drag a value. The math page draws dots and a box plot, or a histogram, for a list you type.

## [2.54.0] - 2026-12-27

### Added

- **Calculus, unit 6: differential equations**, with 16 lessons, CA76 to CA91: what a differential equation is, slope fields, Euler's method, separating letters, growth and decay, cooling, logistic growth, places of rest, the integrating factor, tanks and circuits, new letters, two derivatives, springs with friction, pushes from outside, resonance, and a review of the whole track. The calculus track is complete, with 92 lessons.
- **Differential equations**, a deck of 63 questions with typed answers, 64 more questions in the lesson quiz, and 18 achievements, one of them for the whole track.
- **Endless differential equations**: twenty-four kinds of questions with new numbers on every run, on the site and with `sparkquill generate differential-equations`.
- **Differential equations in the math tools**: type `y' = 2x*y, y(0) = 3` or `y'' + 4y = 4cos(2x)`, and SparkQuill finds the function and explains each step. It separates letters, finds integrating factors, knows exact, Bernoulli and Cauchy-Euler equations and those with y/x, solves second order equations with a push from outside, and puts every solution back into the equation before you see it. `dy/dx` and `d^2y/dx^2` work, too.
- **New math tools**: `dsolve`, `issolution` checks whether a function solves an equation, `rests` finds the places of rest and says which are stable, and `euler` shows Euler's method as a table.
- `f'(2)` and `f''(x)` work for a function you've written down: `f(x) = x^3; f'(2)`.
- **Slope fields in graphs**: `slopes x - y` draws the field, and `follow x - y from (0, 1)` the solution through a point, which can be one you drag. The math page draws the field of an equation for you.

### Fixed

- A right answer could be called wrong when it was written with other numbers below the line, such as `1/(5(1 - x^2/5))` for `1/(5 - x^2)`: one of the places where answers are compared was too close to the root of 5.

## [2.53.0] - 2026-12-27

### Added

- **Calculus, unit 5: series**, with 16 lessons, CA60 to CA75: partial sums, terms that have to vanish, the integral test, comparing, alternating signs, the ratio and the root test, choosing a test, power series, new series from the geometric one, Taylor polynomials and Taylor series, how good they are, new series from old, the binomial series, Euler's formula, and a review.
- **Series**, a deck of 63 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless series**: twenty-three kinds of questions with new numbers on every run, on the site and with `sparkquill generate series`.
- **New math tools**: `converges` says whether a series settles, with the test that shows it, `interval` finds the x for which a power series does, `partialsums` lists the first sums, `powerseries` writes a function as a sum without an end, and `taylorerror` measures how far a Taylor polynomial is off, and how far it can be. Each one explains its steps.
- `sum` knows many more sums without an end, such as `sum(1/n^2, n, 1, inf)`, `sum(x^n/n!, n, 0, inf)` and `sum((-1)^n/(2n + 1), n, 0, inf)`. If there is none, it says why.
- `taylor` shows the table of derivatives that the polynomial is made from.
- Powers of e with an imaginary exponent are worked out when the angle is a well-known one: `e^(i*pi/3)` is `1/2 + i*sqrt(3)/2`.

### Fixed

- `limit(n!/n^n, n, inf)` said that there is no limit, although it is 0. Limits far out now compare how fast powers, exponentials, factorials and `n^n` grow.

### Changed

- Sums and products are drawn with their signs, Σ and Π, and with where they start and end.

## [2.52.0] - 2026-12-27

### Added

- **Calculus, unit 4: more ways to integrate, and what integrals are good for**, with 16 lessons, CA44 to CA59: integration by parts, once and again, powers of sines and cosines, triangles under roots, partial fractions, choosing a method, trapezoids and Simpson's rule, areas without end, walls and gaps, volumes from slices, rings and shells, the length of a curve, work, balance points, areas in polar coordinates, and a review.
- **Integrals at work**, a deck of 63 questions with typed answers, 64 more questions in the lesson quiz, and 17 achievements.
- **Endless integration**: twenty-three kinds of questions with new numbers on every run, on the site and with `sparkquill generate integration`.
- **New math tools**: `byparts` takes the derivative of the part you choose, `trapezoid` and `simpson` find an area from a few heights, `volume` and `shells` measure solids that a spinning shape sweeps out, `arclength` and `surface` measure curves and what they sweep out, `centroid` finds where a shape balances, and `polararea` measures the area inside a curve in polar coordinates. Each one explains its steps.
- `integrate` solves more powers of sines, cosines and tangents, and more areas that go on without end.

### Fixed

- `integrate(x*(x - ln(x)))` and a few integrals like it had no answer in Python, but had one on the site.
- `integrate` said that some areas without end are infinite although they are finite but settle very slowly, such as `integrate(1/(x*ln(x)^2), e, inf)`.
- `limit(1/ln(x), x, inf)` gives 0 now instead of a message that it has no value.
- `sinh`, `tanh` and `cosh` of a negative value are simplified, so `sinh(-1)` is `-sinh(1)`.

## [2.51.0] - 2026-12-27

### Added

- **Calculus, unit 3: integrals**, with 14 lessons, CA30 to CA43: the way back from a slope to its function, the rules in reverse, finding C, areas out of thin rectangles, the integral sign, cutting, flipping and mirroring, the area that grows, the fundamental theorem, substitution with and without limits, areas between curves, average values, rates that add up, and a review.
- **Integrals**, a deck of 69 questions with typed answers, 56 more questions in the lesson quiz, and 15 achievements.
- **Endless integrals**: twenty kinds of questions with new numbers on every run, on the site and with `sparkquill generate integrals`.
- `integrate` shows its steps: which rule it uses, what u is, how the parts are chosen, and what the two limits give. It also solves many more integrals.
- **New math tools about integrals**: `usub` substitutes the part you choose, `areabetween` finds where two curves cross and adds up the areas, `avgvalue` finds the average height of a curve, `fromslope` finds a function from its slope and one value, and `diffint` takes the derivative of an integral with x in its limits.
- **A new form for typed answers, `general`**, for questions about antiderivatives. Every way to write the answer counts, with any letter for the constant, and somebody who forgets the + C is told so and gets another try. The deck builder has it, too.
- Integrals you type are drawn with the integral sign and its limits.

### Fixed

- `integrate` could take many seconds before it gave up on an integral. Now it takes less than one.
- `solve` stopped with a crash instead of a message when a sine or cosine was multiplied by another function of the same angle, as in `atan(x^2 + 1)*ln(sin(x)) = cos(x)`.

## [2.50.0] - 2026-12-27

### Added

- **Calculus, unit 2: what derivatives are good for**, with 14 lessons, CA16 to CA29: up or down, hills and valleys, which way a curve bends, the highest of all, the whole picture, the mean value theorem, the best shape and the best price, cans and routes, speeds that depend on each other, estimates with a tangent, Newton's method, L'Hôpital's rule, marginal cost, and a review.
- **Derivatives at work**, a deck of 66 questions with typed answers, 56 more questions in the lesson quiz, and 15 achievements.
- **Endless hills and valleys**: seventeen kinds of questions with new numbers on every run, on the site and with `sparkquill generate extremes`.
- **New math tools about the shape of a curve**: `climbs` and `bends` make the table of signs, `sketch` puts everything about a curve into one table, `meanvalue` finds the place with the average slope, `linearize` estimates with a tangent, `newton` shows every step of Newton's method, and `lhopital` every round of L'Hôpital's rule.
- `extremes` takes two ends and gives the smallest and the largest value between them, with the list of places it compared: `extremes(x^3 - 3x, -3, 2)`.
- `solve` can do more equations with a common factor, such as `diff(x*e^x) = 0`.

### Fixed

- `solve` left out answers or gave wrong ones when an absolute value, a logarithm, a sine or a root had two terms with x inside, as in `abs(x^2 - 2x) = 3`. Now it goes on with the equation inside.
- `extremes` stopped with an error when the derivative was 0 at a place without a curve, as for `x^2 - 8ln(x)`. Now it leaves out such places.
- The note about n says so when some whole numbers would put a negative number under a root, as in `sin(x^2) = 0`.
- `limit(x*sin(1/x), x, inf)` is 1. The math tools took it for a wave that never settles.

## [2.49.0] - 2026-12-27

### Added

- **Calculus from the ground up**, a new track. **Unit 1, derivatives**, has 16 lessons, CA0 to CA15: the two questions of calculus, the power rule, term by term, roots and fractions as powers, products, quotients, waves, the chain rule, rules inside rules, the function that is its own slope, logarithms, curves where y hides, inverse functions, taking the logarithm first, slopes of slopes, and every rule on one page.
- **Derivatives**, a deck of 65 questions with typed answers, a lesson quiz with 64 questions, and 17 achievements.
- **Endless derivatives**: fifteen kinds of questions with new numbers on every run, on the site and with `sparkquill generate derivatives`.
- **New math tools about slopes**: `implicit` finds the slope of any curve with x and y, such as a circle, `normal` finds the line that crosses a curve at a right angle, and `logdiff` takes the logarithm first, for functions such as `x^x`.
- `diff` shows its steps: which rule comes first, what u and v are, and how the answer gets tidied up.
- `tangent` takes a curve with x and y and a point: `tangent(x^2 + y^2 = 25, (3, 4))`.

### Fixed

- Simplifying a long derivative with sines and cosines inside each other could take many seconds. Now the math tools stop looking for a shorter form when it gets out of hand.

## [2.48.0] - 2026-12-27

### Added

- **Precalculus, unit 4: limits and rates of change**, 15 lessons, PC39 to PC53: what a limit is, limits from one side, when you may put the number in, zero over zero, roots in the way, functions without a gap, zeros you can close in on, values without end, limits far out, a function squeezed between two others, the speed of one moment, tangents, a slope for every place, the area under a curve, and all of precalculus on one page. **The precalculus track is complete.**
- **Limits and Rates of Change**, a deck of 58 questions with typed answers, 60 more questions in the precalculus lesson quiz, and 17 achievements, one of them for the whole track.
- **Endless limits**: fourteen kinds of questions with new numbers on every run, on the site and with `sparkquill generate limits`.
- **New math tools about limits**: `near` makes a table of the values close to a place, `bisect` closes in on a zero, `diffquotient` finds a slope from the difference quotient, and `rectangles` adds up rectangles under a curve, also for any number n of them.
- `limit` shows its steps, takes `left` or `right` for one side, and says what happens on both sides when there is no limit.

### Changed

- `limit` gives exact answers for many more functions: fractions with roots, powers with x above and below, limits with other letters in them, and races between powers and exponentials.

### Fixed

- `limit(sin(1/x), x, 0, 1)` said 0, but the values go up and down without end. Now it says that there is no limit.
- `limit` could give a rounded guess where an exact value exists, and it stumbled over logarithms at 0.

## [2.47.0] - 2026-12-27

### Added

- **Precalculus, unit 3: systems and matrices**, 12 lessons, PC27 to PC38: three unknowns, a system as a table, no solution or endlessly many, matrices as tables that add, rows times columns, turning and mirroring a picture, determinants, inverses and a secret message, Cramer's rule, powers of a matrix and the weather in the long run, and partial fractions.
- **Systems and Matrices**, a deck of 49 questions with typed answers, 48 more questions in the precalculus lesson quiz, and 13 achievements.
- **Endless matrices**: thirteen kinds of questions with new numbers on every run, on the site and with `sparkquill generate matrices`.
- **Systems and matrices in the math tools**: `gauss` solves a system with row moves and shows each table, `cramer` uses determinants, `augmented` writes a system as a table, and `matmul` multiplies two matrices entry by entry. `det` and `inv` show their steps.
- `apart` takes a fraction apart into partial fractions, with all steps. Typed answers with the form `split` check that a fraction is taken apart.

### Changed

- The brackets of a matrix always reach from top to bottom, also on devices without a math font.

### Fixed

- A fraction with two brackets below, such as 5/((x - 2)(x + 3)), lost the brackets around its bottom in plain text, for example in the terminal.

## [2.46.0] - 2026-12-27

### Added

- **Precalculus, unit 2: curves that move and points in space**, 13 lessons, PC14 to PC26: a point with a clock, getting rid of the clock, lines, circles and ellipses with a clock, throwing something, wheels and loops, the third coordinate, spheres, arrows in space, the cross product, planes, lines in space, and distances.
- **Curves and Space**, a deck of 52 questions with typed answers, 52 more questions in the precalculus lesson quiz, and 14 achievements.
- **Endless curves and space**: fourteen kinds of questions with new numbers on every run, on the site and with `sparkquill generate space`.
- **Moving curves and space in the math tools**: `eliminate(x = 2t + 1, y = t^2)` gets rid of the clock with all the steps and says which part of the curve is drawn. `plane` finds a plane through three points, or through a point with a normal, and `sphere` finds a center and a radius.
- `dist` measures from a point to a line or to a plane, `line` and `area` take points in space, and `cross` shows its steps.

## [2.45.0] - 2026-12-27

### Added

- **Precalculus from the ground up**, a new track. **Unit 1, conic sections**, has 14 lessons, PC0 to PC13: cutting a cone, circles, parabolas and their focus, dishes and headlights, ellipses, orbits and whispering galleries, hyperbolas, finding a bang by ear, telling the curves apart, one rule for all of them, where curves meet, and turned curves.
- **Conic Sections**, a deck of 50 questions with typed answers, a lesson quiz with 56 questions, and 15 achievements.
- **Endless conic sections**: thirteen kinds of questions with new numbers on every run, on the site and with `sparkquill generate conics`.
- **Conic sections in the math tools**: `conic(4x^2 + 9y^2 = 36)` names the curve, completes the squares with all the steps, and finds the center, the vertices, the foci, the asymptotes and more, also for turned curves such as `x*y = 4`. `conic((0, 1), y = -1, 1)` builds the curve from a focus, a directrix and a ratio.
- `circle` takes an equation, `square` completes both squares, and `asymptotes` works for hyperbolas.
- `solve` finds every point where two conic sections meet.

### Fixed

- `solve` lost solutions when large numbers canceled out, for example in `6y^2 - 4/y^2 + 32 = 0`.

## [2.44.0] - 2026-12-27

### Added

- **Trigonometry, unit 6: vectors and polar form**, 14 lessons, TR57 to TR70: arrows, their length and direction, adding and stretching them, wind, currents and ropes, the dot product, shadows and work, polar coordinates, curves around a center, hearts, roses and spirals, complex numbers in polar form, De Moivre's formula, all the roots of a number, and all of trigonometry on one page. **The trigonometry track is complete.**
- **Vectors and Polar Form**, a deck of 51 questions with typed answers, 56 more questions in the trigonometry lesson quiz, and 16 achievements, one of them for the whole track.
- **Endless vectors**: thirteen kinds of questions with new numbers on every run, on the site and with `sparkquill generate vectors`.
- **Polar form in the math tools**: `polar` takes a point or a complex number, `frompolar(2, 60°)` goes back, `demoivre(1 + i, 10)` takes a power, and `roots(8i, 3)` finds every root, all with the steps.
- `solve` finds every solution of equations such as `z^3 = 8i` and `z^2 = 3 + 4i`.
- **Polar graphs**: `r = 1 + cos(t)` draws a curve around a center, and `grid: polar` gives a graph circles and rays instead of squares.

### Changed

- `dot`, `norm`, `unit`, `angle` and `proj` show their steps, and `|[3, 4]|` is the length of a vector.
- One `i` is written `i` and not `1i` in rounded complex numbers.

### Fixed

- An equation with `i` in it said "no solution" or "That is not a real number". Now you get the solutions, or a hint what `solve` can take.

## [2.43.0] - 2026-12-27

### Added

- **Trigonometry, unit 5: triangles without a right angle**, 10 lessons, TR47 to TR56: the law of sines, two triangles or none, the law of cosines, angles from three sides, which law to take, the circle around a triangle, a proof of Heron's formula, bearings, heights from far away, and shapes cut into triangles.
- **Triangles without a right angle**, a deck of 45 questions with typed answers, 40 more questions in the trigonometry lesson quiz, and 11 achievements.
- **Endless triangles**: twelve kinds of questions with new numbers on every run, on the site and with `sparkquill generate triangles`.
- **Any triangle in the math tools**: `triangle(a = 5, b = 7, C = 60°)` finds all sides, angles and the area from any three parts, with the steps. If two triangles fit, you get both, and if none does, it says why.
- `circumradius(5, 6, 7)` and `inradius(5, 6, 7)` give the circles around and inside a triangle.

### Changed

- `triangle(5, 6, 7)` shows its steps, and three sides that are exactly on one line, such as 0.1, 0.2 and 0.3, are no triangle anymore.

## [2.42.0] - 2026-12-27

### Added

- **Trigonometry, unit 4: inverse functions and equations**, 12 lessons, TR35 to TR46: from a value back to the angle, the range of each inverse function, there and back, values from a triangle, all solutions of an equation, solutions in one turn, more turns inside, algebra first, equations with identities, false solutions, inequalities, and the times when a ship can leave the harbor.
- **Trigonometric equations**, a deck of 53 questions with typed answers, 48 more questions in the trigonometry lesson quiz, and 13 achievements.
- **Endless trigonometric equations**: thirteen kinds of questions with new numbers on every run, on the site and with `sparkquill generate trig-equations`.
- **Trigonometric equations in the math tools**: `solve(sin(2x) = cos(x))` finds all solutions, with the identity it uses in the steps. Different functions, different angles, products, squares, and a sine and a cosine together all work.
- **A range for `solve`**: `solve(sin(x) = 1/2, 0 <= x < 2pi)` gives plain numbers. It works for every equation and inequality.
- **Inequalities with waves**: `solve(2sin(x) > 1)` gives `2pi*n + pi/6 < x < 2pi*n + 5pi/6`.
- `sin(acos(3/5))`, `cos(asin(x))` and the like are worked out without an angle, also for sums and multiples such as `cos(2asin(x))`.

### Changed

- Typed answers with all solutions of an equation count in every form: `x = 5pi/3 + 2pi*n` is as right as `x = -pi/3 + 2pi*n`, and so is another letter for the whole number.
- In the answer form `simplest`, `asin(1/2)` isn't finished yet, because it's `pi/6`.
- `solve` writes solutions that are equal steps apart on one line.

## [2.41.0] - 2026-12-27

### Added

- **Trigonometry, unit 3: identities**, 11 lessons, TR24 to TR34: equations that are always true, short forms, proofs, the cosine of a difference, sums of angles, the tangent of a sum and the angle between two lines, double angles, squares without squares, half angles, products and beats, and two waves that become one.
- **Identities**, a deck of 47 questions with typed answers, 44 more questions in the trigonometry lesson quiz, and 12 achievements.
- **Endless identities**: eleven kinds of questions with new numbers on every run, on the site and with `sparkquill generate identities`.
- **Identities in the math tools**: `verify(tan(x) + cot(x) = sec(x)csc(x))` proves an identity step by step, or finds a place where the two sides are different. `expandtrig` takes sums and multiples of angles apart, `jointrig` turns products and powers into sums, and `onewave` puts two waves with the same period together.
- Exact values for 15° and 75°, and for all angles that belong to them.

### Changed

- Formulas have a small space in front of `sin`, `ln` and the like, so that a product such as `sin a cos b` is easier to read.
- `simplify` knows the identities, too: `simplify(sec(x)^2 - tan(x)^2)` is `1`. `solve` says when an equation is true for every angle.
- `wave`, `amplitude` and `midline` accept waves with the same period that are added, and squares such as `sin(x)^2`.
- The answer forms `simplest`, `split` and `joined` work for sines and cosines. An answer such as `1 - sin(x)^2` isn't in simplest form, `split` asks for a sum without products and powers, and `joined` for a single function.
- A math tool can work with the result of another one in more places, as in `amplitude(onewave(8sin(x) + 6cos(x)))`.

## [2.40.0] - 2026-12-27

### Added

- **Trigonometry, unit 2: waves**, 11 lessons, TR13 to TR23: the circle that unrolls into a sine wave, the cosine, amplitude and midline, period, phase shift, a plan that draws any wave, formulas from pictures, the tangent, secant, cosecant and cotangent, tides, wheels and long days, and tones and sums of waves.
- **Waves**, a deck of 46 questions with typed answers, 44 more questions in the trigonometry lesson quiz, and 12 achievements.
- **Endless waves**: ten kinds of questions with new numbers on every run, on the site and with `sparkquill generate waves`.
- **Waves in the math tools**: `wave(3sin(2x - pi/2) + 1)` gives the amplitude, period, shift, midline, and highest and lowest value, with the steps. `amplitude`, `period` and `midline` answer one question each, and `period` works for a sum of waves, too.
- `asymptotes` finds the lines of `tan`, `cot`, `sec` and `csc`.

## [2.39.0] - 2026-12-27

### Added

- **Trigonometry from the ground up**, a new track in the Mathematics school. Unit 1, angles and the unit circle, has 13 lessons, TR0 to TR12: why triangles aren't enough, angles that turn, radians, arcs and sectors, the unit circle, quadrants, reference angles, exact values, the tangent as a slope, secant, cosecant and cotangent, the Pythagorean identity, mirrors and turns, and angular speed.
- **Angles and the Unit Circle**, a deck of 52 questions with typed answers, a trigonometry lesson quiz with 52 questions, and 14 achievements.
- **Endless unit circle**: ten kinds of questions with new numbers on every run, on the site and with `sparkquill generate unit-circle`.
- **The unit circle in the math tools**: `unitcircle(210°)` gives the point of an angle with its quadrant, reference angle, sine, cosine and tangent. `coterminal`, `quadrant` and `reference` answer one question each, and show the steps.
- A degree key next to the box where you type math, and `30 deg` counts the same as `30°`.
- `simplify` takes half and quarter turns out of the brackets: `sin(pi - x)` becomes `sin(x)`, and `cos(x + pi/2)` becomes `-sin(x)`.

## [2.38.0] - 2026-12-27

### Added

- **Algebra 2, unit 5: sequences and series**, 14 lessons, AT49 to AT62: rules for rows of numbers, recursive rules, equal steps and equal factors, differences, the big sigma, arithmetic and geometric sums, limits, sums without end, savings and loans, Pascal's triangle and the binomial theorem, proof by induction, and all of algebra 2 on one page. **The algebra 2 track is complete.**
- **Sequences and Series**, a deck of 53 questions with typed answers, 56 more questions in the algebra 2 lesson quiz, and 13 achievements, one of them for the whole track.
- **Endless sequences**: ten kinds of questions with new numbers on every run, on the site and with `sparkquill generate sequences`.
- **`sequence` in the math tools** finds the rule behind a row of numbers, with the steps, and says which numbers come next. It knows equal steps, equal factors, polynomials, fractions, signs that take turns, "times a number, plus a number", and rules that go two numbers back.
- **`terms`, `iterate` and `pascal`** list the numbers of a rule, use a rule again and again on its own result, and give a row of Pascal's triangle.
- `sum` can end at a letter: `sum(k^2, k, 1, n)` is `n(n + 1)(2n + 1)/6`. It shows its steps, adds up several geometric series at once, and works with a letter as the ratio.
- `sum`, `product` and `terms` work with tools inside, such as `sum(comb(5, k), k, 0, 5)`.

### Changed

- `expand` multiplies out a power of 4 or more with a row of Pascal's triangle, and shows that row.

### Fixed

- A list typed without spaces was read as one large number: `gcd(12,180)` said 12180, and `mean(100,200,300)` said 100200300. Now a comma divides two values in every tool that takes more than one, and in lists. `log(1,000)` is still 3, and `mean(1,000, 2,000)` now is 1500.
- `limit((-1)^n, n, inf)` said 1. Now it says that there's no limit, because the sign keeps changing.
- A tool inside another one could be refused, as in `decimal(comb(12, 9))` or `fibonacci(gcd(12, 18))`.

## [2.37.0] - 2026-12-27

### Added

- **Algebra 2, unit 4: exponentials and logarithms**, 12 lessons, AT37 to AT48: x in the exponent, doubling and half-lives, interest and the number e, what a logarithm is, its graph, the rules for products and powers, changing the base, equations with x in the exponent or in a logarithm, decibels, pH and bits, and how long something takes.
- **Exponentials and Logarithms**, a deck of 48 questions with typed answers, 48 more questions in the algebra 2 lesson quiz, and ten achievements.
- **Endless logarithms**: eight kinds of questions with new numbers on every run, on the site and with `sparkquill generate logarithms`.
- **`splitlogs` and `joinlogs` in the math tools** take logarithms apart and put them together, with the steps.
- Two more forms for typed math answers: `split` for logarithms taken apart, and `joined` for a single logarithm.
- `solve` handles equations with two logarithms, with different bases such as `2^(x + 1) = 3^x`, and with hidden quadratics such as `4^x - 5*2^x + 4 = 0`. It names every result that has no logarithm.
- `asymptotes` works for exponential functions and logarithms.

### Changed

- `simplify` puts together logarithms of any base, and knows that `log(8)/log(2)` is 3.
- An inequality that ends at a logarithm says what the number is as a decimal, too.

### Fixed

- `solve(log(x) < 2)` said `x < 100`. Now it says `0 < x < 100`, because a number has to be above 0 to have a logarithm. Only `ln` got that right before.
- `log2(8)` and `log10(1000)` were read as a product. Now the number behind `log` is the base, and `log_2(8)` works as well.
- `solve(x^x = 4)` gave an answer with x on both sides. Now it says that there's no exact method.
- `solve(x^2 - e*x + 5 = 0)` ended with an error. It has no solution.

## [2.36.0] - 2026-12-27

### Added

- **Algebra 2, unit 3: polynomials, fractions and roots**, 15 lessons, AT22 to AT36: counting zeros, what a graph does at a double zero, synthetic division, finding every zero, building a polynomial to order, inequalities, fractions with letters, equations with x below the line, work and speed, asymptotes and holes, drawing a rational function, and equations with one or two roots.
- **Zeros, Fractions and Roots**, a deck of 41 questions with typed answers, 60 more questions in the algebra 2 lesson quiz, and ten achievements.
- **Endless zeros and fractions**: eight kinds of questions with new numbers on every run, on the site and with `sparkquill generate rational`.
- **`asymptotes` in the math tools** finds the vertical, horizontal and slant asymptotes of a fraction of polynomials, and the holes in its graph.
- The math tools solve equations with several fractional powers of the same letter, such as `x^(2/3) - x^(1/3) - 2 = 0`.

### Changed

- For an equation with x in a denominator, the steps say which numbers x can't be, multiply by the common denominator, and name every result that isn't allowed.

### Fixed

- `solve((x^2 - 1)/(x - 1) = x + 1)` said "no solution". Now it says `x != 1`. When both sides are always equal, numbers where they have no value are left out of the answer, for inequalities, too.
- An inequality could include a number where a fraction has no value, when that number is only known as a decimal.
- `sparkquill math ... | head` no longer ends with an error message when the other program stops reading.

## [2.35.0] - 2026-12-27

### Added

- **Algebra 2, unit 2: complex numbers**, 9 lessons, AT13 to AT21: a root for minus one, real and imaginary parts, multiplying, powers of i, dividing with the conjugate, quadratic equations that always have a solution, the complex plane, why multiplying turns it, and zeros in pairs.
- **Complex Numbers**, a deck of 36 questions with typed answers, 36 more questions in the algebra 2 lesson quiz, and nine achievements.
- **Endless complex numbers**: seven kinds of questions with new numbers on every run, on the site and with `sparkquill generate complex`.
- **`zeros` in the math tools** finds every zero of a polynomial, complex ones included, with the steps, and says which ones count more than once.

### Changed

- The math tools write `i*sqrt(3)` instead of `sqrt(3)*i`, so that the i never seems to stand under the root, and show complex results as decimals, too. `isqrt(3)` is read as `i*sqrt(3)`.
- The bar over a formula, as in `\overline{a + bi}`, has the full width on devices without a math font, too.

## [2.34.0] - 2026-12-26

### Added

- **Algebra 2 from the ground up**, a new track in the Mathematics school. Unit 1, functions, has 13 lessons, AT0 to AT12: what a function is, reading graphs, domain, range, functions in pieces, sliding, flipping and stretching graphs, even and odd, rates of change, composition, inverse functions, one-to-one, and building a function for a question.
- **Functions**, a deck of 42 questions with typed answers, an algebra 2 lesson quiz with 52 questions, and ten achievements.
- **Endless functions**: eight kinds of questions with new numbers on every run, on the site and with `sparkquill generate functions`.
- **Functions in the math tools**: write `f(x) = 2x + 1, f(3)` and ask for a value, for `f(x) = 7`, for `f(g(x))` or for the inverse `f^-1(x)`. New tools: `domain`, `parity` and `rate`.
- Hollow points in graphs: `hollow point (1, 4)` marks an end that doesn't belong to the curve.
- Typed answers may start with a name, such as `f(x) = ...` or `f^-1(x) = ...`, and `8 != x` counts the same as `x != 8`.

### Fixed

- Two expressions with absolute values, such as `|x - 7| + 6` and `|x - 6| + 7`, could count as equal when they differ only far from 0. They're now compared on both sides of every corner, and far outside.
- Equal expressions with roots that need large numbers, such as `sqrt(9x - 90)` and `3sqrt(x - 10)`, are now recognized as equal.

## [2.33.0] - 2026-12-26

### Added

- **Geometry, unit 8: coordinates and moving shapes**, 13 lessons, GE62 to GE74: shapes on a grid, slope, lines and circles as equations, proofs with coordinates, slides, reflections, turns, one move after another, dilations, symmetry, the shortest way, and a review of all of geometry. **The geometry track is complete**: 75 lessons from a single point to a proof of your own.
- **Endless coordinates**: seven kinds of questions with new numbers on every run, on the site and with `sparkquill generate coordinates`.
- **Coordinates and Moves**, a deck of 36 questions with typed answers, 52 more questions in the geometry lesson quiz, and ten achievements, one of them for the whole track.

## [2.32.0] - 2026-12-26

### Added

- **Geometry, unit 7: area and volume**, 12 lessons, GE50 to GE61: rectangles, parallelograms, triangles, trapezoids and kites, Heron's formula, regular polygons, circles and their slices, prisms and cylinders, volume, pyramids and cones, spheres, and solids put together.
- **Endless area and volume**: eight kinds of questions with new numbers on every run, on the site and with `sparkquill generate area`.
- **Area and Volume**, a deck of 39 questions with typed answers, 48 more questions in the geometry lesson quiz, and eight achievements.
- **Dashed lines in drawings**: `dashed segment A B` for hidden edges and helper lines. `line`, `ray` and `curve` can be dashed, too.

## [2.31.0] - 2026-12-26

### Added

- **Geometry, unit 6: circles**, 9 lessons, GE41 to GE49: chords, arcs and central angles, inscribed angles, four points on a circle, tangents, the angles and the products where lines cross, pi and the length of an arc, and the circles of a triangle.
- **Endless circles**: seven kinds of questions with new numbers on every run, on the site and with `sparkquill generate circles`.
- **Circles**, a deck of 34 questions with typed answers, 36 more questions in the geometry lesson quiz, and seven achievements.

## [2.30.0] - 2026-12-26

### Added

- **Geometry, unit 5: right triangles**, 8 lessons, GE33 to GE40: the altitude and three similar triangles, the theorem of Pythagoras with two proofs, distances on a grid and in a box, the converse and Pythagorean triples, the two special triangles, and sine, cosine and tangent for sides and angles.
- **Endless right triangles**: six kinds of questions with new numbers on every run, on the site and with `sparkquill generate right-triangles`.
- **Right triangles**, a deck of 32 questions with typed answers, 32 more questions in the geometry lesson quiz, and six achievements.

## [2.29.0] - 2026-12-26

### Added

- **Geometry, unit 4: similar shapes**, 7 lessons, GE26 to GE32: ratios and proportions, the scale factor, similar triangles by their angles or their sides, how parallels and bisectors cut in a ratio, measuring a tree or a river from far away, and why twice as large needs four times the paint.
- **Similar shapes**, a deck of 30 questions with typed answers, 28 more questions in the geometry lesson quiz, and six achievements.

## [2.28.0] - 2026-12-26

### Added

- **Geometry, unit 3: four sides and more**, 7 lessons, GE19 to GE25: the angles of a polygon, parallelograms and four ways to recognize one, rectangles, rhombuses and squares, trapezoids and kites, the midsegment, and which shapes can cover a floor.
- **Quadrilaterals and polygons**, a deck of 30 questions with typed answers, 28 more questions in the geometry lesson quiz, and six achievements.
- **Endless angles** asks about polygons, too.

## [2.27.0] - 2026-12-26

### Added

- **Geometry, unit 2: congruent triangles**, 9 lessons, GE10 to GE18: the kinds of triangles, matching parts, the rules SAS, ASA, AAS, SSS and HL with the reason each one works, isosceles triangles, compass constructions, triangles with 30° and 60°, the longest side, and which three lengths make a triangle.
- **Congruent triangles**, a deck of 35 questions with typed answers, 36 more questions in the geometry lesson quiz, and seven achievements.
- **Endless angles** asks about isosceles triangles, too.

### Fixed

- `\triangle ABC` has no gap around the sign anymore.

## [2.26.0] - 2026-12-26

### Added

- **Geometry from the ground up**, a new track in the Mathematics school. Unit 1, points, lines and angles, has 10 lessons, GE0 to GE9: points, lines, segments and rays, lengths and midpoints, degrees, angles that add up, vertical angles, bisectors and perpendicular lines, parallel lines, the converse of a rule, a first proof, and why every triangle has 180 degrees.
- **Lines and angles**, a deck of 36 questions with typed answers, some with a drawing, a geometry lesson quiz with 40 questions, and eight achievements.
- **Endless angles**: new questions about angles on every run, on the site and with `sparkquill generate angles`.
- Drawings of shapes: `grid: none` leaves out the axes, `ray A B` draws a ray, `equal A B` and `parallel A B` mark sides that are equally long or parallel, and `angle 2 A B C` marks an angle with two arcs.
- `\overleftrightarrow` in formulas, for the name of a line.
## [2.25.1] - 2026-12-26

### Changed

- **Quizzes and labs open faster**, most of all on a phone. A quiz loads the math tools only when its deck has math in it, and the question generator only for endless questions. A lab asks for the list of labs once instead of twice, and loads the Share dialog when you press Share.
- A page names all of its scripts at the top, so the browser fetches them together instead of finding them one after another.

### Fixed

- The speed check on GitHub failed for the quiz page and the lab page, which scored 94 with a limit of 95, and that held back the site.

## [2.25.0] - 2026-12-26

### Added

- **Algebra, unit 7: quadratic equations**, 11 lessons, AL58 to AL68: taking the root, completing the square, the quadratic formula and where it comes from, the discriminant, choosing the shortest way, parabolas and their vertex, the largest and the smallest value, questions in words, and a review of all of algebra. **The algebra track is complete**, with 69 lessons.
- **Quadratic equations**, a deck of 42 questions with typed answers, 44 more questions in the algebra lesson quiz, and nine achievements, one of them for the whole track.
- The math tools `vertex(x^2 - 4x + 1)` and `discriminant(2x^2 - 4x - 1)`.
- `square(...)` takes an equation too, and solves it by completing the square.

### Changed

- An equation such as `2(x - 3)^2 + 1 = 19` is solved by taking the root, with every step, instead of multiplying out.
- `solve` shows the quadratic formula with the numbers in it, and how the result gets shorter.
- `square(...)` shows how an expression becomes a square, and names its lowest or highest value.

### Fixed

- `extremes(...)` showed long fractions that looked exact when a point could only be found as a decimal. It shows the decimals now.

## [2.24.0] - 2026-12-26

### Added

- **Algebra, unit 6: factoring**, 10 lessons, AL48 to AL57: what factoring is for, common factors, grouping, `x^2 + bx + c`, a number in front of the square, special forms, factoring completely, finding a zero first, solving equations by factoring, and shortening fractions with polynomials.
- **Factoring**, a deck of 44 questions with typed answers, 40 more questions in the algebra lesson quiz, and eight achievements.
- `factor(...)` shows its steps: the common factor, pairs of terms, the two numbers with the right product and sum, squares and cubes, or a zero to divide by.
- `simplify(...)` shows how a fraction with polynomials gets shorter, and names the values that stay forbidden.

### Changed

- `\dfrac` in a line of text draws a large fraction, so that exponents in it stay easy to read.
- `solve` shows how it factors an equation, not only the result.
- `factor` also finds common parentheses and pairs in expressions with several letters, such as `xy + 3x - 2y - 6`, and fractions with several letters are shortened completely.

### Fixed

- A definite integral with large values, such as `integrate(x^4, x, 0, 43)`, was refused as if the function had no value somewhere between the limits.

## [2.23.0] - 2026-12-26

### Added

- **Algebra, unit 5: polynomials**, 10 lessons, AL38 to AL47: what a polynomial is, adding and subtracting, multiplying by one term, two binomials, the square of a sum, a sum times a difference, longer products, dividing by one term, long division, and graphs and zeros.
- **Polynomials**, a deck of 41 questions with typed answers, 40 more questions in the algebra lesson quiz, and eight achievements.
- `expand(...)` shows its steps: every single product, then the like terms.
- `polydiv(...)` shows its steps: one line for each term of the quotient, and a check at the end.
- The math tools `degree(3x^4 - x + 2)` and `coefficients(3x^4 - x + 2)`.

### Changed

- An equation where the squares cancel out, such as `(x + 2)(x + 3) = x^2 + 16`, is solved with every step instead of in one jump.
- `solve` says when it brings everything to one side, no longer factors what is a product already, and takes the root of `x^2 = 49` instead of factoring it.
- Complex solutions are left out quietly when only real ones are asked for.

### Fixed

- A mistake in a lesson's graph is reported with its line, and no longer stops the build with an unrelated error.

## [2.22.0] - 2026-12-26

### Added

- **Algebra, unit 4: powers and roots**, 9 lessons, AL29 to AL37: what a power is, multiplying and dividing powers, powers of powers and products, zero and negative exponents, scientific notation, square roots, simplifying roots, roots as exponents, and growth and decay.
- **Powers and Roots**, a deck of 43 questions with typed answers, 36 more questions in the algebra lesson quiz, and eight achievements.
- The math tool `scientific(0.00042)` writes a number in scientific notation, with the steps. A question can ask for it with `"form": "scientific"`.
- Equations such as `4^x = 8` and `2^(2x - 1) = 8^x` are solved by writing both sides as powers of the same number.
- `4.2x10^-4` is read as a number times a power of ten.

### Changed

- `x^(3/2)` is written as `x*sqrt(x)`.
- With `"form": "simplest"`, an answer such as `(2x)^3`, `x^-2` or `sqrt(x^3)` isn't finished yet, and `x*sqrt(x)` is.

## [2.21.0] - 2026-12-26

### Added

- **Algebra, unit 3: inequalities**, 8 lessons, AL21 to AL28: reading and drawing inequalities, solving them, why the sign turns around, "and", "or" and chains, absolute values in equations and inequalities, half planes, and several limits at once.
- **Inequalities and Absolute Value**, a deck of 36 questions with typed answers, 32 more questions in the algebra lesson quiz, and seven achievements.
- The math tools solve chains such as `-3 <= 2x + 1 < 7`, parts joined with `and` or `or`, absolute values with x outside the bars too, and inequalities with two letters such as `2x - 3y <= 6`. The steps say what is done to all three parts, and when the signs turn.
- Graphs can be a **number line**: `number line: -5..5` and `mark -1 <= x < 3`, with filled and hollow ends. The math page draws one for every inequality, and shades the half plane of one with x and y.
- The tests now also check the inequalities, absolute values and number lines in the Mathematics school.

### Changed

- The steps for an equation such as `|x - 3| = 5` start from what was typed, instead of moving everything to one side first.

### Fixed

- `2x <= 2x` is true for every number. The math tools said that it has no solution.
- In Python, a typed answer such as `4 >= x > -3` lost the "or equal to" of its first sign. The website read it right.
- The bars in a formula such as `|x| < 3`, and a minus sign after words, have the right spaces around them.
- `sparkquill math "-2x + 1 >= 9"` works: a line of math may start with a minus sign.

## [2.20.0] - 2026-12-26

### Added

- **Algebra, unit 2: lines and systems**, 10 lessons, AL11 to AL20: points on a plane, slope, reading a line from its equation, finding the line through two points, intercepts, parallel and perpendicular lines, and systems of two equations on a graph, by substitution, by elimination and in words. Most have a graph with points or sliders to move.
- **Lines and Systems of Equations**, a deck of 36 questions with typed answers: points, slopes, whole equations of lines, and pairs. Any correct way to write a line counts.
- 40 more questions in the algebra lesson quiz, and nine achievements.
- The tests now also check the points, slopes, lines and systems in the Mathematics school.

### Fixed

- In lessons and docs, a numbered list that goes on after some text keeps its numbers instead of starting at 1 again.

## [2.19.0] - 2026-12-26

### Added

- **Mathematics**, a new school in the Academy, and its first track: **Algebra from the ground up**. Unit 1 has 11 lessons on solving equations, AL0 to AL10. It starts with the arithmetic you need and ends with turning a question in words into an equation. Each lesson has one new idea, worked examples with every step named, the mistake most people make, and practice with full answers. Graphs you can move show why the rules work.
- **Solving Equations**, a deck of 36 questions where you type the answer and it's compared as math, and a lesson quiz with 44 questions.
- Ten achievements for the unit.
- Lessons can link to a problem in the math tools (`/math#2x + 3 = 11`, encoded as in any link) and to endless practice (`/decks/generate:equations`).
- The tests solve every worked line and every practice answer of the Mathematics school again, so a wrong step can't be published.

## [2.18.0] - 2026-12-26

SparkQuill does math now: it shows it, marks it, draws it and works it out.

### Added

- **Math tools**, a new page behind Labs: type a line of math and get the exact answer, the steps, the decimal and the graph. It has 108 tools, from fractions, equations and factoring to geometry, trigonometry, calculus, matrices, statistics, number theory, logic, sets and a little abstract algebra. When there is no exact method for a problem, it says so. You can link to a problem.
- **`sparkquill math "2x + 3 = 11"`** does the same in the terminal, and `sparkquill.mathkit` in Python. It needs nothing installed.
- **Formulas** in questions, choices, explanations, lessons and docs, in the notation GitHub uses: `` $`\frac{1}{2}`$ ``. The terminal shows them as plain text.
- **Answers marked as math** (`"match": "math"`): `1/2`, `0.5` and `2/4` are the same, and so are `x + 3` and `3 + x`. A question can ask for the simplest, multiplied out or factored form, and can allow for rounding. The page shows how your text is read while you type, and has buttons for signs that are hard to type. Something that can't be read doesn't count against you.
- **Graphs and shapes** in questions and lessons: functions, areas, points, polygons, circles, vectors and angles, with sliders and with points you can drag or move with the arrow keys. Each has a description in words.
- **Three kinds of endless practice**: arithmetic, equations, and factoring and quadratics. That is 24 kinds of question, each with its working.
- The deck builder has fields for math answers and graphs, with a preview, and spreadsheets have the columns `form`, `tolerance` and `graph`.
- **Write math**, a guide on the Docs page.
- Eight error classes for math. `MathError` catches them all, and it is a `SparkQuillError` like every other.

### Changed

- "Data and databases" on the Labs page is called "Data and math".

## [2.17.0] - 2026-12-26

### Added

- **Docs**, a new page in the main menu that leads to every guide and reference: building a deck, sharing, the Python API, the command line, the deck and lab format, and the error codes. The last three were only on GitHub until now. All of them work offline, too.
- **Build your first deck**, a guide with pictures: from an empty page to a deck you've played and backed up, with every kind of question, what the messages in red mean, and writing questions in a spreadsheet.
- **Share a deck or lab**, a guide with pictures: a link, a short link with a Gist, or the file, how to open what somebody sent you, and what to do about each message when a link doesn't work.
- The builders, the Quizzes page, the Shared with you page and the Share dialog link to the guide that helps there. The README has a row of links to the docs at the top and a table of them at the end.
- Sites made with `sparkquill init` get the same docs pages.

### Changed

- The card on the home page that opened the Python API now opens the docs. The Python API stays in the main menu.
- The menu folds into its Menu button a little earlier, below 1120 pixels, because it has one more item.

### Fixed

- Two rows in the list of error classes were mixed up.

## [2.16.0] - 2026-12-26

Harder to guess: 412 multiple-choice questions now ask you to type the answer.

### Added

- **See it in action** in the README: six GIFs, of a quiz, the Terminal Lab, the Academy, the data dashboard, the deck builder and sharing a deck. `scripts/make_demos.mjs` records them from the built site, so they can be made again when the site changes.

### Changed

- **412 questions in 32 decks are typed now**, which takes typed questions from 190 to 602. You type the number, the command, the output or the name instead of picking it from a list. Most are in Security Foundations (69), Subnetting and IP Addressing (47), Ethical Hacking Techniques (29), Security Operations and Incident Response (25) and IP Routing and OSPF (23).
- **Fair ways to write an answer count.** For a term that means the abbreviation, British or American spelling, a hyphen or a space, and with or without "a" or "the": `DAC`, `discretionary access control` and `Discretionary Access-Control` are all right. For a prefix length, `/27`, `27` and `255.255.255.224` are. Cisco commands can be shortened as on a real switch. None of the old wrong choices is accepted.
- Some questions say what to type, such as "Type the first and the last address."
- The questions keep their ids, so your memory cards, flags and exam topics stay. A quiz you paused can't be resumed if one of these questions is in it, and SparkQuill asks you to start a new one.
- The four timed questions in Shells and Their Use Cases give you 25 seconds instead of 15, because typing takes longer.
- The README's two screenshots show the site as it is today, and it no longer links to the old QuizModel repository, which is gone.

Questions stay multiple choice when several answers would be fair or the answer is a whole sentence. So do the lesson quizzes, and the decks for eJPT, OSCP and CPENT are unchanged.

## [2.15.0] - 2026-12-25

### Added

- **C++ full scale, level 4: emberbraid**, six lessons (F4.1–F4.6), and with them the track is complete. You build a tool that runs a program with threads in every order that matters, and shows the one that breaks it. It finds in three runs what a million rounds with real threads showed twelve times. It names deadlocks and lost wake-ups, leaves out orders that only repeat others, and shows the old values that C++ allows but an x86 processor never lets you see. Its results were compared with herd7, a formal model of C++ memory, on a thousand random programs. Then it judges a stack and a queue without a lock: one small number less, and a value is lost in run 22,153. On the way, the clever search itself misses a deadlock and claims to have seen everything, until the simple one proves it wrong.
- 24 questions in the C++ full scale quiz, 88 in all, and eight achievements, from **One in a million** to **Built to be attacked**, for the whole track.

## [2.14.0] - 2026-12-25

### Added

- **Java full scale, level 4: forgequorum**, five lessons (F4.1–F4.5), and with it the track is complete. You build a ledger that four machines keep together, and that stays right even when one of them lies. A simulator runs thousands of worlds with lost messages, crashes and liars from one number, planted mistakes show that the first liars were too kind, and a thief finds what they had missed. At the end, four real servers keep paying while you kill one and take another one over, and the others name it with its own signatures.
- 20 more quiz questions, and seven achievements, among them **Lie-proof architect** for the whole track.

## [2.13.0] - 2026-12-25

### Added

- **C++ full scale, level 3: cinderbox**, six lessons (F3.1–F3.6). You build a runtime for WebAssembly, the kind of box in which browsers run programs from strangers. It reads the binary format, proves that a program is harmless before it runs, runs what Clang compiles from C++, limits its time and memory, and passes 18,644 official tests. On the way, seven bytes ask for four gigabytes, a program with an empty stack reads a password, a sum of 32 bits leads out of the box, and a helpful function prints other people's addresses. Then it gets about ten times faster, with a mistake that none of the official tests sees, but a random program does. At the end, a thousand random programs end the same way in cinderbox and in the engine of Chrome and Node.
- 24 questions in the C++ full scale quiz, 64 in all, and seven achievements, from **Seven-byte bomb** to **Box builder**.

## [2.12.0] - 2026-12-25

### Added

- **Java full scale, level 3: kilnscript**, five lessons (F3.1–F3.5). You build a small language whose scripts strangers may write: a parser that no bracket storm can crash, a checker, a tank of fuel that stops every endless script at the same place on every computer, and a compiler that makes real Java classes, about thirty times faster than the interpreter. Then ten thousand random scripts compare both, planted mistakes show how good your tests really are, and a test reads every call in the finished classes to prove that a script can only use the doors you've opened.
- 20 more quiz questions, and six achievements, from **Bracket storm weathered** to **Language founder**.

### Fixed

- Some excerpts of code in F2.2, F2.3 and F2.4 showed more lines than the text talks about.

## [2.11.0] - 2026-12-25

### Added

- **C++ full scale, level 2: emberlure**, five lessons (F2.1–F2.5). You build a decoy server that looks like an old camera and writes down what attackers try: which passwords, which commands, and where they get their programs from. It talks to thousands of visitors in one thread, with coroutines, a `Task` and a loop that you write yourself. On the way, one silent visitor stops a server for good, a reference points to a visitor who's gone, a real `echo` opens the computer, and `kill` empties a journal. Then 5000 invented storms run through it in under a second, and one of them finds a visitor who stayed 286 milliseconds too long. It ends as a service in a very small box.
- 20 questions in the C++ full scale quiz, 40 in all, and six achievements, from **Thousand conversations** to **Deception operator**.

## [2.10.0] - 2026-12-25

### Added

- **Java full scale, level 2: flamewarden**, five lessons (F2.1–F2.5). You build a service that signs people in and stays healthy for weeks while others attack it. In every lesson the obvious version fails for real, with numbers: a stopwatch shows who has an account, one password opens a hundred accounts, `kill -9` empties the file with all users, and a few hundred slow visitors silence a server for good. Then you build the version that holds: hashing with a limit on work, limits that don't lock honest people out, sessions that notice a thief, signed passes with a new key every day, a clean stop, a journal nobody can forge, real backups and a locked-down systemd service.
- 20 more quiz questions, and six achievements, from **Timing leak plugged** to **Siege breaker**.

## [2.9.0] - 2026-12-25

### Added

- **C++ full scale, level 1: cindersift**, five lessons (F1.1–F1.5) in a new track. You build a scanner that searches files with rules, in a part of YARA's language: a thousand words in one pass, a lexer and a parser with the line of every mistake, patterns with holes, whole folders with many threads, and one big table that makes it several times faster. On the way, a million parentheses crash a parser, a rule falls silent because of an overflow, a file name writes its own line into the report, and a file full of the letter A brings the scanner nearly to a halt. In the end it gives the same 587,608 answers as the real YARA, for 400 random rules and 3,684 files.
- A quiz with 20 questions for the lessons, and six achievements, from **One-pass hunter** to **Malware sweeper**.

## [2.8.0] - 2026-12-25

### Added

- **Java full scale, level 1: emberscope**, five lessons (F1.1–F1.5) in a new track. You build a scanner that tells you what a library can do to your computer: start programs, run scripts, open files, talk to others. It follows every call from your own code through all libraries, and finds the way to the famous Text4Shell hole by itself. It writes down what you've accepted, and stops the build when a library is swapped or can suddenly do more. On the way you defuse a two-gigabyte jar, find a crash in Java's own class reader with 100,000 broken files, and dig out code that hides in a second version of a class.
- A quiz with 20 questions for the lessons, and six achievements, from **Zip bomb technician** to **Library interrogator**.

### Fixed

- A long file name on a box that opens no longer makes a lesson wider than a phone's screen.

## [2.7.0] - 2026-12-25

### Added

- **C++ from the ground up**, part 3: files, threads and strangers. With these three lessons, the whole track of twelve is written. You build **pngpeek** (what's really inside this picture?) and let a fuzzer attack it, **hashhunt** (which files are here twice?) with threads that can't get in each other's way, and then ship both: CMake with presets, hardening flags that are checked in the finished program, `clang-tidy`, pinned libraries, CI, and releases that people can verify. The careless versions read 4 GB behind the end of a 20-byte file, lose count, and give away the code of a safe.
- 12 questions in the C++ lesson quiz, 48 in all, and five achievements, with **Defined behavior** for the whole track.
- A **C++ reference** shelf with 24 pages: glossary, syntax cheat sheet, standards and compilers, nine pages on the language, six on the standard library, building, debugging, secure C++, two how-tos, and what the errors mean. Every complete program on it was compiled and run with GCC and Clang.

## [2.6.0] - 2026-12-25

### Added

- **Java from the ground up, part 3: facing the internet**, six lessons (JV13–JV18). The track is complete with them. You open every account of a bank with one quotation mark, put a script into a guest book, sell a hundred seats almost ten thousand times, become an administrator with one extra field, guess a stolen password within seconds, and read a file through somebody's name and an old library. Each time you then build the version that holds. On the way you learn databases and transactions, web servers and clients, virtual threads and locks, strict JSON, password storage and encryption, and how to ship a release that others can check.
- 24 more questions in the lesson quiz, and eight achievements, up to **Attack-tested engineer** for the whole track.

## [2.5.0] - 2026-12-25

### Added

- **C++ from the ground up**, part 2: types you can trust. Four more lessons are written, nine of twelve so far. You build **gatelist** (who may come in?), **safetemp** (temporary files that nobody else can open and that always disappear), **emberconf** (settings that survive a crash at any moment) and **ringlog** (the last events before something broke), and learn classes, ownership and moving, exceptions and `std::expected`, templates and concepts on the way. Each one starts with a careless version that fails for real: an access list that lets everyone in, a log line that ends up in somebody's diary, settings lost halfway through saving, and a recorder that remembers the wrong event.
- 16 questions in the C++ lesson quiz, 36 in all, and five achievements, from **Implicit deny** to **Load bearing**.

## [2.4.1] - 2026-12-25

### Added

- 58 questions for the three hands-on pentesting decks, on the professional and defensive side: scope and permission, writing up findings, spotting attacks in logs, and fixing the weakness behind them. Penetration Testing Basics now has 58, Hands-on Pentesting 56, and Advanced Pentesting 53.
- Two exam topics for the eJPT: permission and reporting, and spotting and stopping attacks on hosts.

## [2.4.0] - 2026-12-25

### Added

- **Java from the ground up, part 2: real tools**, six lessons (JV7–JV12). You fill a login counter with made-up names until its program runs out of memory, ship orders past a security check that two empty braces switched off, climb out of a folder with a file name, find two mistakes that green tests had missed, freeze a log analyzer with one line of spaces, and keep a 15-minute link open for 75 minutes on the night the clocks go back. Each time you then build the version that holds. On the way you learn collections, exceptions, files and secrets, Maven and JUnit, streams and patterns, and dates and times.
- 24 more questions in the lesson quiz, and seven achievements, from **Resource warden** to **Hardened toolkit**.

## [2.3.0] - 2026-12-25

### Added

- **C++ from the ground up**, a new Academy track with secure and robust coding in every lesson. It assumes no other language. The first five of twelve lessons are written: CX0 sets up a compiler with three safety nets, and then you build **passcheck** (what's wrong with this password?), **splitbill** (shares a bill to the exact cent), **wordforge** (passphrases that can't be recreated) and **probewatch** (who is trying the doors of this web server?). In each one you break a careless version first, for real, and keep a habit from it. The other seven lessons are outlined.
- The **C++ Fundamentals** quiz deck with 24 questions, a lesson quiz with 20, and six achievements, from **Memory sentinel** to **Nothing trusted**.
- C++ code in lessons is highlighted (`cpp`), raw strings and digit separators included.

## [2.2.0] - 2026-12-25

### Added

- **Java from the ground up**, a new Academy track for people who have never programmed. Secure coding isn't a chapter at the end: in every lesson after the setup you attack a program that looks fine, see why it gives in, and build it properly. Part 1 has seven lessons (JV0–JV6): a workshop you can trust, a till that a big number makes pay its customer, a user name that forges a line in a log, a door that opens for a capital letter, a 16-character password worked out in a second, a gift card nobody can overdraw, and a badge reader where the compiler reports the case you forgot. Everything runs on Java 25.
- 28 quiz questions and eight achievements for it, from **Trusted toolchain** to **Secure by habit**.
- **Java Fundamentals**, a quiz of 26 questions. Many show code and ask what it prints, and every answer comes from a real run.
- Java code in lessons is highlighted, and `java` is a tag.

## [2.1.0] - 2026-12-25

### Added

- **Share a lab by link.** **Share** next to your own labs and in the lab builder packs the whole lab into a link, files and accepted answers included. Whoever opens it can read the briefing and the tasks, save the lab, and start it in the terminal. As with decks, there is no account and no server, and nothing is saved before you press a button.
- **Open a lab from GitHub.** The page for shared decks takes labs too: from a lab file in a public repository, or from a public Gist. It sees by itself which of the two it got.
- `sparkquill share` and `sparkquill import-link` work for labs as well. `sparkquill.share` has `pack_lab` and `unpack_lab`, and `read_link` returns a lab as a dict when the link holds one.

### Changed

- The page **Shared deck** is now called **Shared with you**. Links to decks made with 2.0.0 open as before.

## [2.0.0] - 2026-12-25

### Added

- **Share a deck by link.** **Share** next to your own decks and in the builder packs the whole deck into a link. Whoever opens it sees what is in the deck and can save it or start it, with no account and no server. The deck sits behind the `#` of the address, which browsers never send. A link that was cut off on the way says so instead of opening half a deck.
- **Open a deck from GitHub.** The new page **Shared deck** also takes the address of a deck file in a public repository, or of a public Gist. For a deck that is too big for a link, the Share dialog makes a short link to such an address. It asks GitHub only after you press a button.
- When you already have a different deck with the same id, you choose: save the new one as a copy, or replace yours.
- `sparkquill share DECK` prints a link in the terminal and `sparkquill import-link LINK` saves the deck in one, with `sparkquill.share` behind them.
- Two achievements: **Dead drop** and **Inbound connection**.
- `ShareError` with the codes `SQ_SHARE_LINK` and `SQ_SHARE_ADDRESS`.

### Removed

- `sparkquill convert`, `sparkquill.legacy`, `sparkquill.files.detect_legacy`, the `lenient` option of `read_json` and `parse_json`, and `scripts/import_legacy.py`, all for the old CCNA_STUDY and QuizModel files. They were deprecated in 1.6.0, and all of those questions are in `decks/`. An old file is refused as "not a SparkQuill deck". To convert one you still have, use the last 1.x version: `pip install "sparkquill<2"`.

### Security

- The build now refuses a page whose Content Security Policy allows another website. Only `shared.html` may read from one: three GitHub addresses, for data only.

Decks, labs, links, saved progress and backups from 1.x work as before.

## [1.25.56] - 2026-12-24

### Added

- **Linux full scale, level 4**: six lessons (F4.1–F4.6) that build **firebrick**, a self-updating system image that survives power cuts, in Bash. You pack a system into a read-only image and hand the kernel one root hash, so dm-verity refuses the first byte anyone changes. You write your own init that boots that image from a slot and hands the machine over with `switch_root`. You keep two slots, A and B, with boot counting and a fall back to the last good one, so a broken update can never leave the machine dead. You sign an image's root hash, so an update is taken only when its signature, its version (no rollback) and its content all check out. You pull updates from a server you have no reason to trust, over plain HTTP, and let it lie in every way it can without ever harming the running system. Finally you flip the boot slot atomically, cut the power at every point from a seed, hundreds of times, and prove the machine always comes back on a good, verified slot. This completes the Linux full scale track: four projects, 22 lessons, from a weak intermediate to the hard end of the craft.
- 24 quiz questions, six achievements, and the track's root achievement.

## [1.25.55] - 2026-12-24

### Added

- **Linux full scale, level 3**: six lessons (F3.1–F3.6) that build **emberjar**, your own container runtime in Bash and one small static C program. You escape a `chroot` and then build a box with no way out, using namespaces and `pivot_root`. You pull a real OCI image apart into layers and stack them back with overlayfs, whiteouts and all. You hold a box to a slice of memory, CPU and processes with cgroup v2, and watch a fork bomb and the OOM killer lose. You give a box its own network with a veth pair, a bridge and NAT, and publish a port. You drop its capabilities, screen its syscalls with seccomp, and watch an escape land as a powerless nobody. At the end you run boxes for weeks: detached, with logs, an init that forwards signals and reaps orphans, `exec` into a running box, a clean stop, and a garbage collector. Every output comes from a real Ubuntu 26.04 machine, and the finished runtime is compared against `runc`.
- 24 quiz questions and six achievements for it.

## [1.25.54] - 2026-12-24

### Added

- **NoSQL full scale, level 4: pyregrid** (F4.1 to F4.6). A memory of everything that sensors have seen, on Cassandra: a table for each question, a server that's cut off and still answers, decisions that nobody can overwrite, deleted rows that come back, and a second region that joins while the first one is running. In the last lesson, six versions of the program go through one storm on six servers, and a judge finds the five with a planted mistake. With this level, the track is complete: 23 lessons and four projects.
- 24 more questions in the lesson quiz, and eight achievements, from **Partition architect** to **Data at every scale**.

## [1.25.53] - 2026-12-24

### Added

- **NoSQL full scale, level 3: peatbed** (F3.1 to F3.6). A storage engine that you write yourself, with Python's standard library alone: a log that survives power cuts, sorted files, Bloom filters and levels, views of one moment, a server that speaks the language of Redis, and documents with indexes. The server gives the same answers as Redis to 50,000 random commands, and the documents the same as MongoDB to 3,000 random questions. A simulation puts it through 8,000 power cuts and broken disks, and finds all nine planted mistakes.
- 24 more questions in the lesson quiz, and seven achievements, from **Torn page survivor** to **Engine room clearance**.

## [1.25.52] - 2026-12-24

### Added

- **Linux full scale, level 2**: five lessons (F2.1–F2.5) that build **stokehold**, a program in Bash that keeps a group of servers the way you've described them. It changes only what's different, writes down the way back before every step, and undoes everything when a check fails. If you lock yourself out with a wrong firewall rule, the server lets you in again two minutes later. Servers fetch signed orders by themselves, refuse old and forged ones, and get a new version in waves, so that the worst mistake breaks one machine. At the end, a test sends a server through a bad year of crashes, bad versions and attacks. All outputs come from four real Ubuntu 26.04 machines.
- 20 quiz questions and five achievements for it.

## [1.25.51] - 2026-12-24

### Added

- **NoSQL full scale, level 2: flashgate** (F2.1 to F2.6). A gate that every request to an API has to pass, on Redis. It decides in one trip with a function inside the database, keeps limits that can't be tricked at the border of a minute, keeps a million bad addresses out with two megabytes, and bills every request once although the collector keeps dying. When a server dies, the gate goes on with what it knows. At the end, it runs on a cluster of six servers, and a program kills them while a judge checks five written promises.
- 24 more questions in the lesson quiz, and seven achievements, from **Single round trip** to **Front gate held**.

## [1.25.50] - 2026-12-24

### Added

- **KQL full scale, level 4: firedrill** (F4.1 to F4.5), a drill that attacks its own detection rules. It invents companies in which every attack is known, and counts what each rule catches, misses and reports for nothing. An attacker program tries every mixture of tricks to find the cheapest way past the rules. The same attacks go through pipes that double, lose and lie about the time. Limits are chosen within a budget of false alarms and checked on companies that weren't used for choosing. At the end, the drill plants 16 mistakes in the rules, one after the other, and its tests and promises notice all of them. It has 16 tests.
- 20 more questions in the lesson quiz of the track, five achievements, from **Detection scientist** to **Drill sergeant**, and **Trail master** for the whole track.
- With this level, the KQL full scale track is complete: 20 lessons, four projects and 80 quiz questions.

## [1.25.49] - 2026-12-24

### Added

- **SQL full scale**, a whole new track in the SQL school: 21 lessons (F1.1–F4.6) in PostgreSQL, from solid to expert, with one growing project per level:
  - **embertrail** turns a messy click log into visits, funnels, cohorts and totals, and finds a page that's better on every device and worse overall.
  - **flarepath** stores who has power over whom as a graph. It finds the shortest way to the crown, everybody who can get there, and the fewest rights to take away, with a proof.
  - **emberstat** is an extension for PostgreSQL with your own types and aggregates: percentiles that can be merged, and a way to count people in six kilobytes.
  - **coalcount** keeps totals right at every moment while many people write at once. A small machine tries every possible order, and planted bugs show that it works.
- Each project builds from nothing with a few commands and has its own tests. They run on PostgreSQL 16, 17, 18 and 19.
- 63 quiz questions and 24 achievements for it, from **Clock corrector** to **Source of truth** for the whole track.

## [1.25.48] - 2026-12-24

### Added

- **KQL full scale, level 3: sparktrail** (F3.1 to F3.5), an engine that links events into attacks. It finds a guessed password in the order of events, follows somebody from machine to machine, finds a program that calls home and is never on time, and turns 23 findings into cases, one of which tells the whole evening. A second, slow and simple implementation in Python checks each function in thousands of invented small worlds, and shrinks every difference to a few lines. In the last lesson, the engine goes through 2.5 million events, is stopped by a thousand logins, and gets a new heart without a single answer changing. It has 17 tests.
- 20 more questions in the lesson quiz of the track, and five achievements, from **Ground truth** to **Correlation engineer**.

### Changed

- The Academy's full-text index lists each name from the code of a page once, with the first section that has it, and not again in every section. The index had reached its limit of 8 MB. It's 11 percent smaller now, and every page is still found by the same words. The limit is 12 MB from now on, which is about 4 MB on the way to the browser, so that there's room for the tracks that are being written.

## [1.25.47] - 2026-12-24

### Added

- **Linux reference**, a new shelf of 37 pages. It covers the shell (how a command line is read, quoting, redirects, tests, arrays, errors), `grep`, `sed` and `awk`, files and disks, processes, services, timers, logs, users and packages, networking from `ip` and `ss` to SSH, nftables and `tcpdump`, and the parts of the kernel that containers are made of: namespaces, cgroups, capabilities and seccomp. Five how-to pages solve a job from start to finish, such as a slow server, a full disk or a server that doesn't start. Every output comes from real Ubuntu 26.04 machines.

## [1.25.46] - 2026-12-24

### Added

- **KQL full scale, level 2: emberflume** (F2.1 to F2.5), a log database that never stops. Every batch is stored exactly once, lines become events while they come in, events that were sent twice are counted once, and rules judge what came in since their last run, so that a ship without a network for seven hours hides nothing. At the end, the power fails, the engine is killed twice and a colleague deploys a mistake, and every event and every alert is still right. It has 15 tests.
- 20 more questions in the lesson quiz of the track, and five achievements, from **Exactly once** to **Storm-proof pipeline**.

## [1.25.45] - 2026-12-24

### Added

- **SparkQuill without its content.** A second package, `pip install sparkquill-core`, has all the code and none of the decks, labs, exam topics, achievements and lessons, so you can build a whole other site on it. `pip install sparkquill` stays the full version. Both install the same `sparkquill` command, so choose one of them.
- **`sparkquill init FOLDER`** starts a site of your own: the web app, a README and a workflow that publishes it to GitHub Pages. With `sparkquill` it comes with all the content, or with `--no-data` with one small example of each; with `sparkquill-core` always with the examples. `--name` puts your name on every page, and `--repo` links the site to its own GitHub repository.
- A site made this way has its own storage in the browser, keeps the MIT credit in the footer, and still builds after you upgrade the package.
- `sparkquill --version` says which package you have, and warns when both are installed.

### Changed

- The `sparkquill` package now also holds the web app and the Academy, which `init` needs. The download grows to about 8 MB.
- `sparkquill achievements` uses the `achievements/` folder of the site you are in.

## [1.25.44] - 2026-12-24

### Added

- **NoSQL full scale**, a new Academy track for people who know the basics of MongoDB and Redis. It has four levels, from solid to expert, and each level is one project on another kind of database.
- **Level 1: blazebook** (F1.1 to F1.5) is finished. It keeps the runbooks of a security team and a log of every incident in MongoDB. Old runs stay as they were when a book changes, twenty people can work on one run without losing a line, any run among 200,000 is found in about a millisecond, and a check at night compares every copy with its source.
- A lesson quiz for the new track, with 20 questions, and five achievements, from **Document architect** to **Runbook authority**.

## [1.25.43] - 2026-12-24

### Added

- **Linux full scale**, a new track of large projects from solid to expert. Level 1 is written: five lessons (F1.1–F1.5) that build **sootprint**, a tool in Bash that takes a print of each server every night and says what has changed. It has one plain format, rules that anybody can read, a memory that notices when it was bent, one SSH key that can do exactly one thing, and a locked-down service. At the end you plant twelve back doors on your own server and count how many it finds. Every output comes from real Ubuntu 26.04 machines.
- 20 quiz questions and five achievements for it.

## [1.25.42] - 2026-12-24

### Added

- **KQL full scale**, a new track from solid to expert, with one project per level. Level 1 is **blazelens** (F1.1 to F1.5): six kinds of log from one company become one shape, every address gets the person who held it at that moment, and a stolen password shows up as somebody who was in two places at once. It has 24 tests that are KQL queries themselves. The lessons show how a made-up user name puts a false address into a log, and how three common shortcuts blame the wrong person.
- A lesson quiz for the track with 20 questions, and six achievements, from **Raw line reader** to **One picture**.

## [1.25.41] - 2026-12-24

### Added

- **Install SparkQuill like an app, and use it without a connection.** The new [Install and offline](https://ethicsyber.github.io/sparkquill/offline.html) page saves the site in your browser: either the quizzes, labs and tools (about 2 MB to download) or everything with the whole Academy (about 14 MB). It shows the progress, goes on where a cut-off download stopped, and removes the copy again without touching your progress. Lesson examples run offline too, in the same sandbox.
- The site can be installed with its own icon and window from Chrome, Edge, Safari and phones. The installed app saves the small copy the first time it opens.
- An offline copy updates itself after a release and downloads only the files that changed. With a connection you always get the site itself, so nobody is stuck on an old version. Nothing is saved for visitors who don't ask.
- The achievement **Air-gapped**.
- For developers: the build writes `offline.json`, a list of every file with a hash of its content.

## [1.25.40] - 2026-12-24

### Added

- **Databases full scale, level 4: kilnvault.** Seven lessons (F4.1–F4.7) that build an evidence vault for many customers: row level security, sealed chains of entries, three PostgreSQL servers that confirm nothing until a second one has it, a warden that chooses a new primary, going back to one moment before a wrong `DELETE`, a MongoDB cluster over two regions, and a storm of accidents from a seed with a program that checks every promise. That completes the track.
- 28 quiz questions and eight achievements for it, with **Keeper of record** for the whole track.

### Fixed

- The check scripts of databases full scale levels 1 and 3 run with `bash check.sh`, also on GitHub. Copied from the lesson, the file isn't executable, and `./check.sh` was refused.

## [1.25.39] - 2026-12-24

### Added

- **Databases full scale, level 3: embertongue** (F3.1 to F3.6), a small language for detection rules that means the same in PostgreSQL, KQL and MongoDB. You decide what a rule means when something is missing, translate it in three ways, count attacks in a sliding window, and build a machine that makes up random rules until two databases disagree. It has 37 tests, and in its longest run all three databases agreed with the reference on 32,725 random rules. The lessons show the mistakes too: 22 translations that look right, how each one was found, and two that random rules missed.
- 24 more questions in the lesson quiz of the track, and six achievements, from **Rule linguist** to **Differential tester**.

## [1.25.38] - 2026-12-24

### Added

- **Django D19 to D22, and the track is complete.** Part 3 is four full-scale projects, each with all of its code, tests, a project with a solution, quiz questions and an achievement. D19 turns Emberdesk into a service for many organisations: roles, invitations by email that work once, PostgreSQL's row security as a second lock, and a test that tries every address as the wrong team. D20 is Kilnshop, a shop with a pretend payment company: a hundred people want forty mugs at the same moment, payment messages come late and twice, and the account book adds up to the cent. D21 is Cinderwatch, an uptime monitor with a status page: workers that may die, alarms without false alarms, and protection against addresses that lead into your own network (SSRF). D22 turns Emberdesk's job queue into a package for other people's projects, tested with twelve combinations of Python, Django and database. New achievements: Tenant isolation, Replay-proof, Night watch, Supply chain keeper, and Site warden for the whole track.

### Fixed

- Django D11: the test for cleaning up lost files refuses to run without the test settings. Before, `manage.py test` without `--settings config.test_settings` would have tidied away your real practice files.

## [1.25.37] - 2026-12-24

### Added

- **Databases full scale, level 2: smokebell** (F2.1 to F2.6), an alarm desk on PostgreSQL and Redis that never rests. It stores each event exactly once although the network loses answers, shares the work between workers that may be killed at any time, opens one alarm per attack, and lets people take and close alarms. You change a table with ten million rows while sensors write to it, turn it into one table per day, and at the end kill every part of the system within a minute and prove that nothing was lost. It has 37 tests and runs on PostgreSQL 16 to 19.
- 24 more questions in the lesson quiz of the track, and six achievements, from **Replay resistant** to **Storm survivor**.

## [1.25.36] - 2026-12-24

### Added

- **C# full scale, level 4: emberproof** (F4.1 to F4.5), and with it the track is complete: 20 lessons and four programs. emberproof is a log that nobody can secretly change, not even its owner. The five lessons build it step by step: a tree of hashes that's checked against the published roots of Certificate Transparency, proofs that an entry is in the log and that the log has only grown, a store that keeps its promises when the power goes out, witnesses that catch a log with two stories, and at last five real programs that get killed and robbed. The program has about 1,000 lines and 42 tests.
- Two simulations that repeat every accident from a seed: a disk that loses and mixes up writes, and a network with crashes, lost messages and traitors. Both also run with mistakes built in, to show that they find them.
- 20 more questions in the lesson quiz of the track, and seven achievements, from **Story notarized** to **Tamper evident** and **Chain of custody** for the whole track.

## [1.25.35] - 2026-12-24

### Added

- **C full scale, level 4: pyrewire** (F4.1 to F4.7), a TCP written from the standard, and the end of the C full-scale track. It opens and closes connections, repeats what gets lost, shares a narrow line with others, and withstands false resets, injected data and a flood of false visitors. In the last lesson, `curl` and the TCP of Linux talk to it.
- The project comes with a simulated network that loses, doubles, damages and delays packets, always the same way for the same seed. 20,000 such networks with 2.3 million accidents delivered every byte. The search found two real mistakes on the way, and the lesson shows how. The connection to Linux was tried in both directions, with and without losses. It hasn't been tried on a Mac, where the last lesson needs Docker.
- 27 questions for the lesson quiz, and eight achievements, from **Packet smith** to **Down to the wire** for the whole track.

## [1.25.34] - 2026-12-24

### Added

- **Rust full scale, level 4**: `ashkeep`, a store on several machines that keeps its promises while they die, in six lessons. It starts with a simulated world that follows from one seed and a store that loses data in it (F4.1), elects a leader (F4.2), keeps one log on all machines with Raft (F4.3), checks the answers of many clients for linearizability (F4.4), adds a journal and snapshots on a disk that loses power (F4.5), and ends with three real programs that `redis-cli` can talk to while their leader gets a `kill -9` (F4.6). With this, the track is complete: 23 lessons in four levels.
- 24 more questions in the track's quiz, and seven achievements, from Time loop to Consensus architect, the one for the whole track.

## [1.25.33] - 2026-12-24

### Added

- **C# full scale, level 3: hearthserve** (F3.1 to F3.5). A web server from bare sockets, built from the specification. The five lessons build it step by step: a parser that refuses what isn't exactly right, many requests on one connection, request smuggling and Slowloris and how to stop them, serving files without giving away the disk, a measured way to make it faster, HTTPS with certificates that change without a restart, and one small program that needs no .NET. The program has about 1,200 lines and 160 tests.
- A test that sends thousands of damaged requests to hearthserve and to Kestrel at once, and compares what both understood.
- 20 more questions in the lesson quiz of the track, and six achievements, from **Byte by byte** to **Bare socket engineer**.

## [1.25.32] - 2026-12-24

### Added

- **JavaScript full scale, level 4: hearthpad** (F4.1 to F4.6), an editor in which many people write at once, also without a connection, over a server that can't read the text: a CRDT, a simulator that plays random stories with crashes and lost messages, end-to-end encryption with Web Crypto, a small relay server, an editor for the browser that opens offline, and a list of what it doesn't promise. It has about 1,900 lines, 35 tests and no dependencies when it runs. 20,000 simulated stories broke no promise, and a real paper with 259,778 edits comes out right. It's tested on Linux with Node 24 and 26, and with two people in Chrome. The encryption hasn't been reviewed by anybody from outside. **The track is complete**, with 23 lessons and four programs.
- 24 questions in the lesson quiz of the track.
- Six achievements: **Split-brain surgeon**, **Seeded saboteur**, **Zero-knowledge courier**, **Key exfiltrator**, **Eventually consistent** and, for the whole track and its quiz, **Full-spectrum operator**.

## [1.25.31] - 2026-12-24

### Added

- **Django D13 to D18**, the second half of Part 2: Emberdesk is ready for real visitors. D13: ten attacks on your own site, and what stops each. D14: an API with tokens, limits and a schema. D15: a million tickets, query plans, indexes, real search and caching. D16: live updates with server-sent events and PostgreSQL notifications, tried with 500 open pages. D17: a new column, a rule, an index and a better name on a million rows, with no failed requests. D18: containers, HTTPS, updates without a gap, searchable logs, and a backup that proves every night that it can be restored. Each has a project with its solution, quiz questions and an achievement: Ten breaches, zero left, Token smith, Million-row hunter, Live wire, Hot swap and Proof of restore.

## [1.25.30] - 2026-12-24

### Added

- **Python full scale, level 4: hearthring** (F4.1 to F4.6), a small store on five servers that agree with each other while some of them fail. It uses the Raft method, and is written without a package. It has a simulated network that repeats any failure from its seed, a judge that checks whether the answers were possible, elections, a shared log, snapshots, real servers with a key, and a command that kills and freezes them. It has about 1,700 lines and 119 tests. One lesson plants eleven bugs and measures which ones the tests find.
- With it, the track is complete: four programs in 23 lessons. 24 more questions in its quiz, and six achievements, one of them for the whole track.

### Fixed

- The drawing of the tree in F3.2 fits on a phone.

## [1.25.29] - 2026-12-24

### Added

- **JavaScript full scale, level 3: smeltpack** (F3.1 to F3.6), a bundler written from scratch: a lexer and a parser for all of modern JavaScript, module resolution with the rules of Node, scope hoisting, tree shaking, source maps and a watch mode. It has about 3,700 lines, 56 tests and no dependencies when it runs, and it packs itself. It was compared with acorn (the same trees for 5,297 real files), with Node (13,737 imports, and thousands of random programs), and with Rollup and esbuild (size). It's tested on Node 24 and 26, on Linux.
- 24 questions in the lesson quiz of the track.
- Five achievements: **Grammar infiltrator**, **Import tracer**, **Namespace smuggler**, **Payload shrinker** and **Bootstrapped**.

## [1.25.28] - 2026-12-24

### Added

- **C full scale, level 3: ashpack** (F3.1 to F3.6), a library that reads and writes gzip files, built from the specification. The lessons go from single bits and Huffman codes over decompression bombs and the search for repeats to a shared library that others can install. The finished project has about 1,350 lines of library and program, and needs nothing but the C library.
- It builds without a warning in GCC and Clang, and its tests pass under the sanitizers. Two fuzzers compared it with zlib on 850,000 inputs and found no difference. On 10 MB of text it unpacks at 380 MB per second (zlib 1.3: 320), and packs a little smaller than zlib, but more slowly. It hasn't been tried on a Mac.
- 24 questions for the lesson quiz, and six achievements, from **Bit wrangler** to **Reference grade**.

## [1.25.27] - 2026-12-24

### Added

- **C# full scale, level 2: sparkrelay** (F2.1 to F2.5). A service that passes messages on to other systems and never loses one, even when they're slow, dead or hostile. The five lessons build it step by step: saying "yes" only when a message is safe on the disk, a lane of its own for each receiver, signatures in the format of Standard Webhooks, protection against addresses that lead into your own network, clean stops, group commit, back pressure, metrics, cleaning up, and a systemd service. The program has about 1,300 lines and 76 tests.
- Two tools that put it to the test: one kills the service again and again and counts what got lost, and the other one keeps it busy for as long as you like.
- 20 more questions in the lesson quiz of the track, and six achievements, from **Store and forward** to **Crashproof courier**.

## [1.25.26] - 2026-12-24

### Fixed

- The browser check of a whole quiz could run out of time on a busy machine and hold back the site. It's now three checks with a limit each, and still looks at the same 14 screens.
- The check that opens every deck has a time limit that grows with the number of decks, and so does the one that opens every lab.

## [1.25.25] - 2026-12-24

### Added

- **Rust full scale, level 3**: `cinderloop`, an async runtime of your own, in six lessons. It starts with a queue in raw memory and Miri (F3.1), passes values between threads without a lock and tries every order with loom (F3.2), takes futures and wakers apart (F3.3), runs tasks on many threads (F3.4), adds timers and TCP (F3.5), and ends with level 2's server running on it, about as fast as on tokio (F3.6).
- 24 more questions in the track's quiz, and six achievements, from Pointer provenance to Runtime forger.

## [1.25.24] - 2026-12-24

### Added

- **JavaScript full scale, level 2: cinderpost** (F2.1 to F2.6), a service that takes in webhooks and hands them on, day and night. It checks signatures, keeps every event in SQLite before it says yes, tries again for two days, keeps strangers' targets out of your network, measures itself, and stops without losing anything. The program has about 1,500 lines, 123 tests and no dependencies when it runs. It's tested on Node 24 and 26, with a full disk, and with 46 stops under load.
- 24 questions in the lesson quiz of the track.
- Five achievements: **Slowloris bouncer**, **Survived kill -9**, **SSRF shutdown**, **Leak hunter** and **Chaos operator**.

## [1.25.23] - 2026-12-24

### Added

- **C full scale, level 2: torchgate** (F2.1 to F2.5), a gateway that stands in front of web servers and shares the requests between them. One thread handles all connections. It refuses requests that two programs could read differently, throws out visitors who are slow on purpose, gets around dead servers, and stops without cutting anybody off. The program has about 1,750 lines and only needs the C library.
- It builds without a warning in GCC and Clang, and its tests pass under the sanitizers. In one run it answered 1.1 million requests while a server was killed four times and 300 slow attackers tried to block it. It hasn't been tried on a Mac.
- 20 questions for the lesson quiz, and five achievements, from **Flow controller** to **Edge gateway online**.

## [1.25.22] - 2026-12-24

### Added

- **Build your own compiler is complete**: CP7–CP12.
  - *A real language*: CP7 adds functions and recursion, and CP8 adds text and lists, with a check of every index that rules out buffer overflows.
  - *A good compiler*: CP9 puts a list of small steps between the tree and the assembly and optimizes it, CP10 hands out registers, CP11 invents thousands of programs and compares all versions of the compiler with each other, and CP12 turns the project into a command that can be installed.
- With the optimizer, a loop that took sixteen instructions in each round takes three, and a recursive function runs about twenty times as fast as in Python.
- Eighteen more questions in the lesson quiz, and seven more achievements, up to Toolchain architect for the whole track.

## [1.25.21] - 2026-12-24

### Added

- **Databases full scale**, a new Academy track for people who know the basics of SQL and want to build databases that others depend on. It has four levels, from solid to expert, and each level is one project that uses the database that suits it.
- **Level 1: cinderstock** (F1.1 to F1.5) is finished. It's a register of every machine in a company, built from three lists that disagree. It knows who had which address on which day, which programs have a known hole and for how long, and it refuses files that can't be true. It's tested on PostgreSQL 16 to 19 and measured with 5,000 machines.
- A lesson quiz for the new track, with 20 questions.
- Five achievements for the track, from **Dirty data handler** to **Asset intelligence**.

## [1.25.20] - 2026-12-24

### Added

- **Django D8 to D12**, the first half of Part 2: Emberdesk, a help desk built to last. D8: PostgreSQL, settings that refuse to start when something is missing, a user model of your own, and checks on every push. D9: rules inside the database, a race between two people and the lock that ends it, and a history that nobody can rewrite. D10: a live board with class-based views and template partials that also works without JavaScript. D11: uploads, and five attacks with their defences. D12: email and a job queue that loses nothing when a worker dies. Each has a project with its solution, quiz questions and an achievement: Fail closed, Race referee, Graceful fallback, Payload inspector and Dead man's queue.

## [1.25.19] - 2026-12-24

### Added

- **Python full scale, level 3: coaldb** (F3.1 to F3.7), an SQL database in one file, written from the bytes up without a package. It has a page format with checksums, a B+tree, a write-ahead log, an SQL parser, joins, groups, indexes and a planner with `explain`. It has about 3,100 lines and 126 tests. One cuts the power at every possible moment, and one compares random SQL with SQLite.
- 28 more questions in the lesson quiz of the track, and five achievements.

## [1.25.18] - 2026-12-24

### Added

- **Build your own compiler**, a new Academy track in *Assembly and compilers*. You write a compiler in Python for a small language called Flint, one idea at a time, and after each lesson it works. The first seven lessons are written:
  - *From text to a result*: CP0 compiles a single number, CP1 cuts text into tokens, CP2 builds a tree, CP3 runs the tree, and CP4 turns it into assembly for ARM64 and x86-64.
  - *A real language*: CP5 adds variables and a checker that finds mistakes before the program runs, and CP6 adds `if`, `while`, `and` and `or`.
- Each lesson lists everything that changes in the project, file by file, and comes with tests that run each program in the interpreter and compiled.
- A lesson quiz and seven achievements for the track, from Source to shell to Control flow operator.
- Flint code is highlighted in lessons, and *Compilers* is a subject you can filter by.

## [1.25.17] - 2026-12-24

### Added

- **Rust full scale, level 2**: `emberwire`, a server that real Redis clients can talk to, in six lessons. It starts with the protocol as plain functions (F2.1), then serves thousands of clients in a few megabytes (F2.2), lets values expire without a pause (F2.3), sends messages to listeners and drops those who don't keep up (F2.4), survives being killed in the middle of its work (F2.5), and ends with a password, logs, metrics, an honest load test and a locked-down service file (F2.6).
- 24 more questions in the track's quiz, and six achievements, from Wire speaker to Hardened service.

## [1.25.16] - 2026-12-24

### Added

- **Django D5 to D7**, which finish Part 1 of the track, the command vault. D5: tags, search, pages of results, and finding slow pages with 20,000 commands. D6: accounts, private commands, and closing the ways one user could get at another's data. D7: 22 tests, and a program that breaks the code in ten places to see whether the tests notice. Each has a project with its solution, quiz questions and an achievement: Query surgeon, Wrong door, Eve and Sabotage tested.

## [1.25.15] - 2026-12-24

### Changed

- The PyPI link in the menu has SparkQuill's own icon, a package with a spark coming out of it, in the colors of the theme.

## [1.25.14] - 2026-12-24

### Added

- **Assembly from the ground up is complete**: AS8–AS11, the part called *Fast and safe*.
  - AS8 `mandel`: numbers with a fraction, why 0.1 + 0.2 isn't 0.3, a square root by getting closer, and the Mandelbrot set in the terminal.
  - AS9 `lanes`: count and change 16 bytes with one instruction, choose without a branch, and measure the difference honestly.
  - AS10 `rescue`: four broken functions with four typical symptoms. Read each crash in the debugger, repair it, and see how compilers and systems protect programs against buffer overflows.
  - AS11 `tally`: a finished tool like `wc`, entirely in assembly, that counts lines and words 16 bytes at a time and is tested against the real `wc`.
- Sixteen more questions in the lesson quiz, and five more achievements for the track, up to Machine whisperer for all of it.

## [1.25.13] - 2026-12-24

### Added

- **JavaScript full scale**, a new Academy track for people who can write JavaScript and want to build large programs with TypeScript and Node.js. It has four levels, from solid to expert, and each level is one program that grows over several lessons.
- **Level 1: tinderlock** (F1.1 to F1.5) is finished. It checks what npm is about to put into a project: it reads the lockfile as a graph, applies your own policy, asks the registry about known holes, age and origin, opens packages without running them, and stops a bad update in CI. The program has about 1,700 lines and 108 tests, and it's tested on Node 24 and 26 and against the real npm registry.
- A lesson quiz for the new track, with 20 questions.
- Five achievements for the track, from **Lockfile forensics** to **Supply chain gatekeeper**.

## [1.25.12] - 2026-12-24

### Added

- The last four lessons of **Beautiful pages**, so the track is complete with twelve lessons:
  - B8 is about finding things, and builds a page of a manual: a menu that opens without a script, commands you can copy, a link to every option
  - B9 builds an HTML email that stays whole in mail programs that know little CSS, with a text version and a file you can open in your own mail program
  - B10 puts everything into one kit with five layers. One word changes its whole look, and a switch fills the page with difficult content
  - B11 builds a whole site with five pages: pictures that travel from page to page, everything the head needs, and a list to check before it goes online
- 16 more quiz questions for the track and five achievements, up to **Front-end operator** for the whole track.

### Fixed

- Links in a page preview work: a link inside the page scrolls to its place, and any other link says where it goes. Before, a click replaced the preview with "content is blocked".
- A page preview shows a page with a doctype the way a browser does. Before, it was shown in quirks mode, so some gaps and heights were a little off.

## [1.25.11] - 2026-12-24

### Added

- **C# full scale**, a new Academy track for people who can write small C# programs and want to build large ones. It has four levels, from solid to expert, and each level is one program that grows over several lessons.
- **Level 1: flarelock** (F1.1 to F1.5) is finished. It reads the lock files of your .NET projects, compares every package with nuget.org's live list of security advisories, says which of your choices brought a package in, remembers what's new, gone or back, prints the commands that close the holes, and writes a report for GitHub. The program has about 1,100 lines and 74 tests, and it finds the same holes as `dotnet package list --vulnerable`.
- A lesson quiz for the new track, with 20 questions.
- Five achievements for the track, from **Version fingerprinter** to **Supply chain sentry**.

## [1.25.10] - 2026-12-24

### Added

- **A theme button in the menu**: a spark with a T, on every page.
- **Icons in the menu**: a circuit chip for Home, a question for Quizzes, a lab flask for Labs and a graduation cap for the Academy. They take the colors of the theme.

### Changed

- The Python API link has SparkQuill's own snake, in the colors of the theme, instead of a recolored Python logo.
- The menu folds into the Menu button on tablets too, instead of wrapping to a second line.
- The theme link at the bottom of each page is gone, now that the button is in the menu. The list of keyboard shortcuts is still there.

## [1.25.9] - 2026-12-24

### Added

- **C full scale**, a new Academy track for people who can write small C tools and want to build large programs. It has four levels, from solid to expert, and each level is one program that grows over several lessons.
- **Level 1: sparkscope** (F1.1 to F1.5) is finished. It reads captured network traffic, puts the packets together into conversations, and finds port scans, beacons and data leaving through DNS, in a file or live from `tcpdump`. The program has about 1,400 lines. It builds without a warning in GCC and Clang, its tests pass under the sanitizers, it survived 1.3 million fuzzed inputs, and it agrees with Wireshark's decoder on every packet of the example. It hasn't been tried on a Mac.
- A lesson quiz for the new track, with 20 questions.
- Five achievements for the track, from **Trust boundary** to **Sensor online**.

## [1.25.8] - 2026-12-24

### Added

- **Python full scale, level 2: beaconwatch** (F2.1 to F2.5), a monitoring service that is meant to run for weeks. It checks thousands of web pages, ports and certificates at once with asyncio, keeps a steady schedule, raises the alarm only when a failure is real, survives `kill -9` without forgetting an outage, shows a live status page, and can be handed to systemd. It has about 900 lines and 62 tests, one of which plays a whole day in a second.
- 20 more questions in the lesson quiz of the track, and four achievements.

## [1.25.7] - 2026-12-24

### Added

- **Assembly from the ground up**, a new Academy track in a new school, *Assembly and compilers*. The first eight lessons are written:
  - *The machine*: AS0 your first instructions, AS1 `clock` (registers and arithmetic), AS2 `numbers` (comparing, loops, signed and unsigned) and AS3 `bytes` (memory, text and lists).
  - *Working with others*: AS4 `sorter` (the stack, saved registers, recursion, callbacks), AS5 `shout` (a whole tool that talks to the system and handles every error), AS6 `detective` (reading what a compiler wrote) and AS7 `crc` (bits, and the checksum in ZIP and PNG files).
- Every function comes in ARM64, for Apple silicon Macs and ARM64 Linux, and in x86-64, and both pass the same tests. No programming language is assumed. The Mac version was built in Apple's format and run in an emulator, not on a real Mac, and the track says so.
- An **Assembly Language** quiz deck (24 questions, some typed), a lesson quiz, and seven achievements for the track, from Register access to Binary detective.
- Assembly code is highlighted in lessons, and *Assembly* is a subject you can filter by.

## [1.25.6] - 2026-12-24

### Added

- **Rust full scale**, a new Academy track with four big projects that grow over many lessons, from small tools to expert work. Level 1 is here: `sift`, a search engine for web server logs, in five lessons. It covers parsing without copying (F1.1), filters and traits (F1.2), reports and percentiles (F1.3), profiling and using every core (F1.4), and adding a format without breaking anyone (F1.5). Each lesson also shows the obvious version and how it fails.
- A lesson quiz for the track with 20 questions, and five achievements, from Zero copy to Stable interface.

## [1.25.5] - 2026-12-24

### Added

- Two achievements for the site itself: **Polymorphic** for choosing another color theme, and **Living off the keyboard** for opening the list of shortcuts.

## [1.25.4] - 2026-12-24

### Added

- **Beautiful pages**, a new Academy track about design with HTML and CSS. Every lesson builds a complete page template that works on a phone, by keyboard, with large text and with other words in it. The first eight lessons:
  - B0 repairs an ugly invitation in five passes without touching its HTML
  - B1 is about space, and builds a page for a small business
  - B2 is about type, and builds a long article with notes in the margin, in light and dark
  - B3 is about colour, and builds a landing page for a security tool whose whole palette comes from one number. Visitors can change it, without JavaScript
  - B4 is about depth, and builds a pricing page with a monthly and yearly switch
  - B5 is about motion, and builds a dive to the ocean floor that follows the scroll bar
  - B6 is about calm on a full screen, and builds a security team's dashboard
  - B7 builds the small pages: sign in, after a mistake, not found, done
- **Phone width** and **Full screen** buttons on every page preview in the Academy.
- A lesson quiz for the new track (32 questions) and eight achievements, from **Noise floor** to **Checkpoint guard**.

## [1.25.3] - 2026-12-24

### Added

- **A Django track in the Academy**, for building real web applications in Python. It has 23 lessons in three parts: a private command vault, Emberdesk (a help desk that has to hold up under attack and load), and full-scale projects. The first five are written, each with practice, a project and its solution: setting up and the path of a request, pages from templates, the database, the admin site, and forms. The rest are outlined.
- **Achievements for the Django track**: Request tracer, Vault builder and Forgery blocker.
- **Django: lesson quiz**, a deck with questions for each written lesson.

## [1.25.2] - 2026-12-24

### Added

- **Python full scale**, a new Academy track for people who can write scripts and want to build large programs. It has four levels, from solid to expert, and each level is one program that grows over several lessons.
- **Level 1: flintcheck** (F1.1 to F1.5) is finished. It reads router and switch configurations into a tree, checks them against your own policy, remembers every version, fetches from many devices at once over SSH, and writes a nightly report. The program has about 1,000 lines and 90 tests, and it's tested on Python 3.12 to 3.14 and against real SSH servers.
- A lesson quiz for the new track, with 20 questions.
- Five achievements for the track, from **Config dissector** to **Night auditor**.

## [1.25.1] - 2026-12-24

### Added

- **Achievements for every track, lab and exam**, 318 in all, named for what you did in them: Spray spotter, Shell spawned, Masquerade spotted, Power-cut proof. They come in four tiers: foothold, escalation, root and zero-day, worth 15, 40, 100 and 200 XP.
- **An Achievements page** with what each one takes, how far you are, which are close, and the day you unlocked the rest. A track's page shows its own. Finishing a lesson, quiz, lab, speed run, SQL exercise or practice file shows what it unlocked. Work you did before counts: open the page once to collect it.
- Achievements are part of **Back up** and **Restore**, and of `sparkquill profile --export` and `--import`. Restoring keeps the earlier day.
- `sparkquill achievements [SET]` lists them in the terminal, where labs unlock the ones that need only labs.
- A track declares its own in `achievements/<track>.json`, checked by `sparkquill check`. The tests refuse a track, lesson, lab or exam without one.

## [1.25.0] - 2026-12-24

### Added

- **Eight color themes**: Neon Grid (the original), Synthwave, Green Phosphor, Amber Terminal, Black Ice, Ultraviolet, Hazard and High Contrast. Press `T` or use **Color theme** at the bottom of any page. The theme covers every page, lessons and highlighted code included, applies to other open tabs at once, and is remembered and saved by **Back up**.
- **A list of every keyboard shortcut**: press `?` or use **Keyboard shortcuts** at the bottom of any page. The ones for the page you are on come first.
- Keys for every page: `/` goes to the search box, and `G` then `H`, `Q`, `L` or `A` goes to Home, Quizzes, Labs or the Academy.
- Single-key shortcuts, the ones in quizzes included, can be turned off in the list, for people who use speech input.

### Changed

- Selected text is dark on the highlight color, which is easier to read than white.
- A backup that has a theme or shortcut setting in it can't be restored by an older version of the site.

## [1.24.12] - 2026-12-24

### Added

- **Four study guides** for the CCNA topics that had only questions: cables, fiber and interface faults; network settings on Windows, macOS and Linux; copying files with SCP and SFTP; and ways to manage a network. Every topic of CCNA v2.0 now links a guide, on the Exam topics page and in the exam map. There are 35 networking guides.

## [1.24.11] - 2026-12-24

### Added

- **Back up saves everything the browser keeps**, in one file: quiz history, memory cards, flags, paused quizzes and labs, lab results, speed-run leaderboards, solved SQL and data exercises, your own decks and labs, and builder drafts, next to the XP, badges, exam topics and notes it had before.
- **Restore** says what it brought in, and what it left alone because this browser has its own version.

### Changed

- Restoring merges, and never replaces something newer. Runs, flags and solved exercises add up. A memory card keeps the copy with the most answers, and a later miss still counts. A deck, lab, draft or paused run you have here stays as it is. A quiz you finished after the backup doesn't come back as paused.
- A restore is saved as a whole or not at all, also when the browser's storage is full. Damaged entries in a file are left out and counted.
- Backups may be up to 40 MB. Files from earlier versions and from `sparkquill profile --export` restore as before, and `sparkquill profile --import` accepts the new files (it reads only the profile).

## [1.24.10] - 2026-12-24

### Added

- **Ten study guides** for the new topics of CCNA v2.0: wireless networks, access points and controllers, virtual machines and containers, HSRP and VRRP, NAT and PAT, DNS records and faults, SNMP, syslog and the right time, automation with Ansible, and AI in network operations. Commands and defaults were checked against Cisco's and Ansible's documentation, and the `dig` and Ansible output is from the real tools. There are 31 networking guides now.
- **Labs link their study guides** in the briefing, and every topic on the Exam topics page links the guides that teach it.
- In `exams/*.json`, a topic can name its `guides`, and `sparkquill check` makes sure that they exist. In Python: `sparkquill.academy.lab_guides`.

### Changed

- The decks and labs added in 1.24.8, such as Access Lists and VPNs, have study guides now, and the exam map says which few topics still have none.

## [1.24.9] - 2026-12-24

### Added

- **Exam topics for eight more exams**: Security+, CySA+, PenTest+, SecAI+, CEH, eJPT, OSCP+ and CPENT, with the same levels, XP and badges as the CCNA. Topic lists follow each owner's published objectives.
- 447 questions, sorted by exam objective: Security Foundations now has 175, Security Operations and Incident Response 118, Penetration Testing Engagements 157, Securing AI Systems 106, and Ethical Hacking Techniques 130. Each of these decks can fill a full-length mock exam.
- Two investigation labs: **the payslip that wasn't** (a phishing mail and a proxy log) and **the shop that told too much** (a web attack in an access log).

The eJPT, OSCP+ and CPENT decks have no new questions. Their topics also count matching questions from the other decks.

## [1.24.8] - 2026-12-24

### Added

- **Exam topics** page: how much of every topic you have **covered** (every question answered, every lab cleared), **understood** (80% of your last answers right) and **mastered** (80% right again on later days). Each level gives XP and stays, and there are four badges to earn. It works for any exam with a topic list. The CCNA is the first, with the 29 topics of version 2.0 and 9 background topics.
- **Practice by topic**, and a CCNA **mock exam** over all its decks: 100 questions in 120 minutes, shared out by the weights of version 2.0. Cisco doesn't publish the real number of questions.
- 305 questions, and six decks: Cables, Clients and Troubleshooting; Wireless Networking; DHCP, DNS and NAT; Access Lists and VPNs; Network Devices, Virtualization and Services; Network Management, Automation and AI. The switching, routing and security decks grew too.
- 13 labs. Cisco: port faults, EtherChannel, ports for phones and access points, CDP and LLDP, DHCP relay, static routes with a backup, HSRP and VRRP, AAA with TACACS+, updates over SCP, extended access lists, and logs, time and SNMP. Also a Windows laptop on the wrong Wi-Fi, and Ansible with output from the real tool.
- `sparkquill exams [EXAM]`, and `sparkquill play topic:ccna/1.1` or `play exam:ccna --mock`. In Python: `sparkquill.exams`.
- Cisco labs know AAA, TACACS+ servers, VRRP, LLDP, SNMP hosts and traps, `boot system` and the SCP server.

### Changed

- A numbered access list in a Cisco lab prints its rules in order of their numbers.

## [1.24.7] - 2026-12-23

### Added

- **Filters by area, system and exam** on the Quizzes and Labs pages, and one for other topics. Each choice narrows the rest, and the address keeps it, so `quizzes.html?exam=ccna&area=routing` can be shared.
- Decks, labs and Academy pages show what they cover (such as Routing), what they are aimed at (such as Cisco IOS or Windows) and the exam they help with (such as CCNA). Searching the Academy finds these too.
- `sparkquill list --tag routing --tag ccna` and `sparkquill labs --tag linux`, and tags in `sparkquill info`. In Python: `sparkquill.tags`.

### Changed

- **Decks and labs are named for their subject**, not for a certification: "CCNA: Routing" is now "IP Routing and OSPF", and "CompTIA Security+ (SY0-801)" is "Security Foundations", tagged Security+. Ids and addresses are the same, so scores, review cards, flags and links still work.
- Fixed a missing import that would have stopped the 1.24.6 release checks.
- The description of the expert subnetting deck says what is in it. It said "every CCNA topic", but its questions are on subnets and route selection.

## [1.24.6] - 2026-12-23

### Added

- **Networking study guides**: 21 pages in the Academy, made from the CCNA day-by-day notes. They cover Cisco IOS, addressing and subnetting, switching, routing, OSPF, DHCP and security, and each topic ends with questions to check yourself.
- Every CCNA deck lists its **study guides** before a run, and again after a run with misses. Each guide links back to its decks and labs.
- An exam map shows what CCNA v2.0 asks from 3 February 2027, which guide covers what, and what isn't covered yet.
- Any reference page can name `decks` and `labs` in its front matter.

### Changed

- Checked against Cisco's pages, the guides correct a few points of the notes: /13 is `255.248.0.0`, SSH keys need 2048 bits, GRE is an open standard, and Cisco's per-VLAN spanning tree does work with other brands.

## [1.24.5] - 2026-12-23

### Added

- 50 more **Security+** questions, 90 in all. The mock exam now has the full length of the real one: 90 questions in 90 minutes, shared out over the five domains.

## [1.24.4] - 2026-12-23

### Added

- **Pictures in questions**, such as network diagrams. Each one comes with the same information in words, for screen readers and for `sparkquill play`, which prints the words.
- Five CCNA questions with a diagram: which port spanning tree blocks, a trunk that leaves a VLAN out, collision domains, the best OSPF path, and a wrong default gateway.
- `sparkquill check` looks after the pictures in `decks/images`: missing or unused files, size, and SVG files with anything but shapes and text.

## [1.24.3] - 2026-12-23

### Added

- **Mock exams** for Security+, CySA+, PenTest+, SecAI+, CEH and eJPT. Pick "Mock exam" before a run: it takes as many questions from each domain as the real exam would, runs at the real pace, and marks everything at the end, with a score per domain. Every mock draws its questions afresh when the deck has more than it needs.
- `sparkquill play DECK --mock` does the same in the terminal, and `sparkquill info DECK` shows the shares. In Python: `QuizSession.create(deck, mock=True)` and `mock_plan`.
- Your own decks can have one too: describe the exam in the builder under "Mock exam", or with `exam` in the deck file.

## [1.24.2] - 2026-12-23

### Added

- Four cert decks with 40 original questions each, shared out like the domains of the exam: **CompTIA Security+** (SY0-801, the version from November 2026), **CompTIA CySA+** (CS0-004, from June 2026), **EC-Council CEH** (v13) and **INE eJPT**.
- They use every kind of question: logs and tool output to read, steps to put in order, pairs to match and commands to type. The eJPT deck asks for 14 typed commands, because that exam is hands-on.

### Changed

- The decks on the Quizzes page list the security certificates from entry level up.

## [1.24.1] - 2026-12-23

### Added

- **Put in order** questions: drag the lines, or move them with the arrow buttons or the keyboard. They always start mixed up.
- **Match** questions: pick an option for each line. Extra options that go with nothing stop the last match from being free.
- **Typed answers with several lines**, for a Cisco configuration block or a short function. Each line is checked by the same rules as a one-line answer, and Python blocks count with any indentation width.
- 36 new questions of these kinds in the CCNA, OSI, Python, C#, SQL, web, HTTP and PenTest+ decks.
- All of it works in the builder, CSV files, `sparkquill play`, exam mode, flags and the statistics export.

### Changed

- Questions checked with a pattern now show a readable example answer after you answer, instead of the pattern (`example` in the deck format).

### Fixed

- The Linux recon question about listening sockets accepted `ss` without `-n`, `-t` or `-u`, although it asks for numeric ports and for both TCP and UDP.

## [1.24.0] - 2026-12-23

### Added

- **Endless practice** on the Quizzes page: new questions every run, with the right answer and the working for each. Subnetting (masks, network and broadcast addresses, host ranges, sizing, summary routes), wildcard masks (with the ACL and OSPF lines that use them), binary and hexadecimal, and routing (administrative distance, longest match, OSPF cost, the EIGRP metric). 38 kinds of question in all.
- Pick how you answer: typed, multiple choice or both. Difficulty, category, exam mode, flags, pause and resume work as in any deck.
- `sparkquill generate TOPIC` plays the same questions in the terminal, or writes them to a deck file with `-o`. In Python: `generate_deck`, `generate_questions` and `build_question`.

### Changed

- The statistics page says "deck answers": questions from Endless practice count as runs, but not towards weak spots or review days, because their numbers don't come back.

## [1.23.2] - 2026-12-23

### Added

- **Statistics page**, linked from Home, the Quizzes page and every result. It charts your scores over time for all decks, one deck or one category, lists each deck's categories from weakest to strongest with how they moved lately, and shows your streak, the time you take per question and how many questions sit in each memory box.
- **CSV export**: every run and every question from the statistics page, and one run with your answers from its results.

### Changed

- The browser keeps your last 500 quiz runs instead of 100, with the score per category and the time spent. Runs from before this version have neither, so they appear in the trend but not under a category.

## [1.23.1] - 2026-12-23

### Added

- **Spaced repetition.** Every question you answer goes into one of five memory boxes and comes back after 1, 3, 7, 14 or 30 days. A right answer on the day moves it one box up, a wrong one puts it back in box 1, and a right answer before the day changes nothing. The line under each explanation says when you'll see the question again.
- **Study cards on the Quizzes page.** *Due today* has the questions whose day has come, *Weak spots* the ones you miss most (three right answers in a row take one off), and *Flagged questions* everything you flagged. Each makes one run from all your decks, your own included, and can be narrowed to one deck or taken as an exam.
- The home page says how many questions are due today.

### Fixed

- Deleting one of your own decks left its paused run behind in the browser.

## [1.23.0] - 2026-12-23

### Added

- **Exam mode.** Choose Exam before a run and one clock covers all of it. Nothing says whether you were right until the end, there is no going back, and closing the page doesn't stop the clock. You choose the number of questions and the minutes; the suggestion is 72 seconds a question, about the pace of the CCNA exam. The results show the time you used and how many questions had no answer.
- `sparkquill play DECK --exam [MINUTES]` does the same in the terminal and lists your misses at the end. In Python: `QuizSession.create(…, exam_minutes=…)`, `exam_ends_at`, `finish()` and `Results.unanswered`.
- **Flag a question** with the button above it or the `F` key. The results list the questions you flagged, right or wrong, with a button to practise only those. A flag stays until you take it off.
- Every answer now keeps the seconds it took, ready for the statistics page.

## [1.22.4] - 2026-12-23

### Added

- A test that reads every question in every deck. It stops repeated questions, known typos, and answers such as "Both B and C" that point at the wrong line once the answers are shuffled.

### Changed

- **Duplicate questions replaced.** The OSI deck asked what RAM stands for, as Computing Trivia does; it now asks about the Transport layer. The Python deck asked for the same venv command twice; the typed one is now about `requirements.txt`. Its `__main__` question, which was also in a lesson quiz, now shows code to read.
- **Category names tidied**: "Base-# Scheme" is now "Number Bases", "NFLB Ranges" is part of "Subnetting / Ranges", and five categories that held a single question were merged into their neighbours.
- `scripts/import_legacy.py` needs an `--out` folder and no longer writes to `decks/`, because the decks now have corrections that the original projects lack. Its `--check` option is gone.

### Fixed

- **Two CCNA questions marked the wrong answer as right.** CCNA Routing q42 and CCNA Subnetting q46 both ask for the longest matching prefix, and the answer key had the second longest. Their explanations are rewritten too.
- The HTTP deck called status code 302 "Not Found". It is "302 Found".
- Answers that pointed at other answers by letter or position (CCNA Lab Commands q17, CCNA Routing q17, q23 and q35) are rewritten, so shuffling can't break them.
- CCNA Routing q56 showed a routing table that a router would never print, q58 had two right answers, and q65 had two valid ones. Each now has exactly one.
- Spelling and grammar mistakes in the HTTP, OSI and CCNA decks.

## [1.22.3] - 2026-12-23

### Added

- **Undo and redo in the deck builder**, with buttons, Ctrl+Z and Ctrl+Shift+Z (⌘ on a Mac). A burst of typing is one step, and 100 steps are kept until you leave the page. Even an import or a new deck can be undone.
- **Drag questions to reorder them** by the handle on each card, with a mouse or a finger. The arrow buttons still do the same.
- **Question cards fold** to one line with the question and what is left to fill in. A deck with more than eight questions opens folded, and a card with a problem unfolds by itself.
- **"Report a problem with this question"** after every answer and in the review. It opens a GitHub issue with the deck and question filled in; you decide whether to send it.

### Changed

- The builder keeps your place: after moving, duplicating or adding something, the keyboard focus stays where it was.

### Fixed

- The builder lost the last keystrokes when you left the page within half a second.

## [1.22.2] - 2026-12-23

### Changed

- ESLint and Prettier check every script and the stylesheet, in CI and with `npm run lint`; `npm run format` fixes what it can. All scripts now have one layout. Nothing on the site looks or works differently.

## [1.22.1] - 2026-12-23

### Added

- **Accessibility checks in CI.** axe checks every page, five kinds of Academy page, and a quiz, a lab, a speed run, the SQL console and the data dashboard while they are in use, at desktop and phone size. One problem of any kind fails the run.
- **A Lighthouse budget in CI** (`npm run test:lighthouse`): one page of each kind must score at least 95 for performance, accessibility and best practices on a simulated mid-range phone.
- CI opens every Academy page at phone width.

### Changed

- **Pages no longer jump while they load.** The menu, the footer and the parts below a list that is still loading keep their place. The lab pages went from a Lighthouse performance score of about 80 to 99.
- A table that is wider than the screen can be reached with Tab and scrolled with the arrow keys.
- Links in the contents lists are taller, so they are easier to tap.

### Fixed

- 57 Academy pages scrolled sideways on a phone because of one long name in the text. Long names now break.
- Screen readers: problems in the builders are read as a list, the results of a quiz and a lab have a heading, an error page has a main heading, callouts are notes instead of page regions, and an empty table corner is no longer called a heading.

## [1.22.0] - 2026-12-23

### Added

- **Browser tests in CI.** Every page, every deck and every lab is opened in a real browser, at desktop and phone size, and the main things you can do are done for real: search the library, play a full quiz, stop and resume it, write, export and import a deck, finish a lab, run SQL, open the practice files, take notes, and restore a backup. A page that logs an error, misses a file or scrolls sideways fails. Run them with `npm run test:browser`.
- **A page that can't start says so.** If one of its files didn't arrive, or belongs to another version of the site, you now see a message and a Reload button instead of an empty page.

### Changed

- **The site is published only when every check has passed**, on every Python version and in the browser, and what goes live is the same build the browser tests opened. Before, the site had its own workflow, which could publish while CI was failing.

## [1.21.5] - 2026-12-23

### Added

- **JavaScript and Go consoles** in the Terminal Lab, on the website and in the terminal. They look like `node` and `gore`, take code over several lines, and don't mind a semicolon at the end of a line.
- **Nine new labs:** JavaScript and Go first steps, Bash scripts that survive real files, PowerShell scripting, `ip` and `dig`, network checks with PowerShell, file forensics on Linux and on Windows, and a review of an Active Directory domain.
- Manual pages for 23 more commands, among them `strings`, `xxd`, `Resolve-DnsName`, `Get-ADUser` and `Format-Hex`.
- The JavaScript track in the Academy links to the JavaScript lab.
- Python: `labcode.plain_code`.

## [1.21.4] - 2026-12-23

### Added

- **`show running-config` shows what you typed.** Every Cisco lab now keeps a real running configuration: each configuration command changes it, `no` takes a line out, and `show running-config` prints it in the order IOS does, also with `interface g0/1`, `| section`, `| include`, `| exclude` and `| begin`. `copy running-config startup-config` saves it for `show startup-config`.
- **Six new Cisco labs**: NAT and PAT, IPv6 addresses and OSPFv3, port security and DHCP snooping, EIGRP with a second path, redistribution between OSPF and EIGRP, and BGP path attributes.
- Labs can have a `config`, and an objective a `section`, so a command counts only on the interface or router it belongs to. The lab builder has fields for both.
- Python: `sparkquill.iosconf`, `LabSession.config`.

### Changed

- In Cisco labs, interface names can be shortened in any way (`g0/1`, `gi 0/1`), and an interface the router doesn't have is refused.

### Fixed

- The terminal test could wait forever when the lab's answer and its next prompt arrived together, which left a CI run hanging.

## [1.21.3] - 2026-12-23

### Fixed

- **Pages that stayed empty just after an update.** GitHub Pages lets a browser keep each file for ten minutes, so a browser could mix old scripts with new ones, and the Labs page then stopped at its title. The build now puts a hash of the code in every script and stylesheet address, so a page only loads scripts from its own version. Quiz, lab and practice files are checked with the server on every load.
- **`sparkquill lab` and `sparkquill play` crashed on Python 3.10** when the terminal reported a width of 0. They now use a normal width, and text never wraps narrower than 20 columns.

## [1.21.2] - 2026-12-23

### Added

- **Speed run** (`speedrun.html`, from the Labs page): six ladders of 16 timed commands: Linux files and text, Linux services and network, CMD, PowerShell, Cisco IOS and Git. Right answers in a row multiply your points up to four times, a miss costs one of three lives and shows the answer, and the ten best runs of each ladder stay on a leaderboard in your browser. Practice runs have no clock. Each command earns 2 XP, and a new badge, Speed demon, goes to a whole ladder on the clock without losing a life.
- **Code on several lines** in Python labs, on the website and in the terminal: the console shows `...`, indents the next line for you and waits until the block is finished. You can paste a whole function, and Ctrl+C drops a block you started. Answers count whatever width you indent by.
- A new Python lab, "Loops and functions, line by line" (`python-functions`), which ends with `try`.
- **Rank, XP and streak on the Quizzes page**, above the deck library.
- Python: `sparkquill.speedrun`, `sparkquill.labcode`, `LabSession.needs_more`, `gamify.record_speedrun` and `gamify.streak_days`.

### Fixed

- The profile kept showing an old streak after you missed a day. It now shows 0 until you study again.

## [1.21.1] - 2026-12-23

### Added

- **Lab builder** (`lab-builder.html`): write a Terminal Lab in the browser, from nothing or from a published lab. It covers every field of the format, checks the rules while you type, tries each accepted answer the way a player would, and shows what a player sees. A terminal next to the form plays the lab as it is right now. Drafts save themselves; finished labs are saved in the browser or exported as a file for `labs/`.
- **Your labs** on the Labs page: play, edit and delete labs you made. They keep your best time but earn no XP.
- `after` on an objective: it counts only once another objective is solved, for checking a fix with the command that showed the problem.

### Fixed

- A command that fits two objectives now goes to the one that's still open. "No space left on device" and "Nobody can reach web1" had accepted answers for their last step that could never count.
- In labs with files, a search with no match no longer completes an objective, also when it's counted: `grep -c failed` and `| wc -l` that print 0.

## [1.21.0] - 2026-12-23

### Added

- **Labs with files.** A lab can carry a small read-only disk, and `ls`, `cd`, `cat`, `grep`, `find`, `sort`, `dir`, `findstr`, `Get-ChildItem`, `Select-String` and more answer from it, with pipes, wildcards and permissions. Bash basics, CMD basics, PowerShell basics, the Linux incident triage and the two Windows triage labs have files now, so you can look around anywhere in them.
- **Tab** completes commands, files and folders, on the website and in `sparkquill lab`. When there are several ways to go on, it lists them. It never uses the objectives, so it gives no answers away. Press Esc and then Tab to leave the terminal.
- **Manual pages**: `man grep`, `ls --help`, `dir /?` and `Get-Help Select-String` print a short page with the options that matter and examples.
- `LabSession.complete()` and the modules `sparkquill.labfs` and `sparkquill.labman`.

### Changed

- In a lab with files, an accepted command counts only when it finds something: `cat notes.txt` in the wrong folder no longer completes an objective. The same command with its path written another way (`cat ./notes.txt`) now does.
- CMD basics accepts `findstr error app.log` only with `/i`, because the log says ERROR and the real `findstr` cares about capitals.

## [1.20.17] - 2026-12-22

### Added

- **J32: Firewall, a game in the browser** (JavaScript): a complete little arcade game with canvas that you can play in the lesson. It shows why games run too fast on some screens and why balls fly through walls, and a bot plays it for an hour to check the rules.
- **H22: A portfolio that prints well** (HTML & CSS): one page that's a dark portfolio on the screen and a black and white CV on paper, with page breaks, link addresses, unfolded text and page numbers.
- Eight questions for the two lesson quizzes. With this, every language has its extra project, and v1.20 is complete.

## [1.20.16] - 2026-12-22

### Added

- **N11: What's near me?** (NoSQL): the nearest scooters, racks and rules around a place, with 2dsphere indexes in MongoDB and live positions in Redis. It measures the mistakes that maps invite: distances in degrees, swapped numbers, and filtering after the limit.
- **K12: Adding up small things** (KQL): ten weak signals from three tables, points for each, and a score for any 24 hours. Four accounts cross the line, and all four were really taken over. It also shows which one the list can't see.
- Eight questions for the two lesson quizzes.

## [1.20.15] - 2026-12-22

### Added

- **C11: chip8, a computer inside your computer** (C): an emulator for the games computer of 1977 in 400 lines, with a terminal screen, a small game to read byte by byte, a bot that plays it, and 20,000 damaged programs that must not get outside the memory.
- **S11: Rooms that can't be booked twice** (SQL): time ranges and exclusion constraints in PostgreSQL, free gaps with multiranges, weekly meetings across the change to summer time, and eight clients booking at once.
- Eight questions for the two lesson quizzes.

## [1.20.14] - 2026-12-22

### Added

- **P12: A search engine for your notes** (Python): an index with positions, BM25, exact phrases, and 24 questions that measure whether the order is any good. It goes from 2 right first answers to 13.
- **R11: kiln, a store that survives a crash** (Rust): a key-value store in one file, with an append-only log, checksums, compaction and locks. Its tests cut the file at every byte and kill the program 30 times.
- Eight questions for the two lesson quizzes.

## [1.20.13] - 2026-12-22

### Added

- **Small C# tools**, a new track in the Academy. Six command-line programs, one for each lesson, in any order, each with tests and a challenge:
  - **T1: Find files you have twice**: three sieves from cheap to expensive, so only a quarter of the bytes are read.
  - **T2: Stop passwords before they reach Git**: a secret scanner that runs as a Git hook and keeps quiet about ordinary code.
  - **T3: Find the broken links on a website**: a crawler with a team of workers, polite retries, and a fake web for its tests.
  - **T4: Keep your passwords in a vault**: AES-GCM, a key made slowly on purpose, and saving that can't lose the old file.
  - **T5: A spreadsheet in the terminal**: a parser, C# 15 unions, and working out only the cells that changed.
  - **T6: A chat server**: lines from a stream of bytes, and a queue for each guest so that one sleeper doesn't hold up the rest.
- A lesson quiz for the track, with 24 questions.

## [1.20.12] - 2026-12-22

### Added

- **Cinderdeep** is complete, with six more lessons:
  - **D5: Finding the way**: distance maps with Dijkstra and `PriorityQueue`, floors that burn, and a key that explores for you.
  - **D6: Drones with a mind**: patrol, hunt and search as a C# 15 union, eyes in front, noise that goes round corners, and sneaking up from behind.
  - **D7: Things to use**: pulses, decoys and charge cells, and three kinds of drone read from a strictly checked JSON file.
  - **D8: Saved games and replays**: save the commands instead of the state, fingerprints that notice a different game, and crash reports you can play.
  - **D9: A bot that plays all night**: hundreds of games in parallel, a bug that 61 tests missed, and difficulty as something you measure.
  - **D10: Ship it**: draw only the lines that changed, and publish the game with native AOT as one 2.8 MB file.
- 24 lesson-quiz questions for the new lessons.

## [1.20.11] - 2026-12-22

### Added

- **Cinderdeep**, a new C# track: a turn-based stealth game for the terminal that grows with every lesson. The first five lessons:
  - **D0: A window of your own**: take over the terminal, read keys without Enter, and give the window back even after a crash.
  - **D1: A map is a grid**: points, tiles and levels read from a text picture, in a core that never touches the console.
  - **D2: Turns, and something that hunts you**: one method that plays one turn, and tests written as pictures.
  - **D3: New levels for ever**: rooms and corridors from a seed, dice that never change, and a test that walks through 10,000 levels.
  - **D4: What you can see**: line of sight with symmetric shadowcasting, colours, and a promise tested on every pair of tiles.
- A lesson quiz deck for the track, with 20 questions.

## [1.20.10] - 2026-12-22

### Added

- The last three **robust code** lessons, so every language in the Academy has one now:
  - **N10: A box office that can't sell a seat twice** (NoSQL): conditions in the filter, two traps with missing fields, holds that run out by themselves, answers that get lost, killing MongoDB in the middle of a sale, a page that works without Redis, and Hypothesis playing the customers.
  - **K11: Rules that notice they've gone blind** (KQL): break the logs inside a query, one function per source, `column_ifexists`, late logs with `ingestion_time()`, and canaries that prove every hour that a rule could see an attack.
  - **LX12: A release you can pull the plug on** (Bash): prepare out of sight, switch in one step, check from the outside and go back by itself, tested by killing the script before every single command.
- Twelve lesson-quiz questions for the new lessons.

## [1.20.9] - 2026-12-22

### Added

- Two more **robust code** lessons:
  - **J31: Keep, a form that never loses your words** (JavaScript): drafts that survive a reload, reports that arrive exactly once however often you press Send, saved data that may be old or damaged, blocked storage, errors reported from other people's browsers, and fast-check tests that invent bad days.
  - **S10: A ledger that can't be wrong** (SQL, PostgreSQL): gift cards that eight tills at once can't overdraw. Lost updates, constraints, a history that can't be edited, transfers that are safe to repeat, deadlocks and a trap with foreign keys, one function as the only door, and load tests with pgbench.
- Eight lesson-quiz questions for the new lessons.

## [1.20.8] - 2026-12-22

### Added

- Two more **robust code** lessons:
  - **C10: settle** (C): a settings file loader and saver. Strict number parsing, safe defaults, one way out of each function, settings that change completely or not at all, and a test that makes every single system call fail in turn and checks what's left.
  - **M31: When the other side lets you down** (C#): a client for a web service that is slow, down or wrong. Checked replies, two time limits, retries only where they help, old answers that say they're old, and tests with a pretend service, a pretend clock and CsCheck.
- Eight lesson-quiz questions for the new lessons.

## [1.20.7] - 2026-12-22

### Added

- Two **robust code** lessons in the Academy, each about a program that keeps its promises when the input is wrong:
  - **P11: Code that holds up** (Python): a delivery-file importer. Break a ten-line version five ways, then rebuild it with strict checks at the edge, all-or-nothing saves, imports that are harmless to repeat, files that are never half written, log lines that can't be faked, and tests with Hypothesis that invent their own hostile files.
  - **R10: tagwire** (Rust): a decoder for packets from strangers that never panics, with types that can't hold illegal values, errors that name the byte, Clippy lints that refuse risky code, tracing, proptest and cargo-fuzz.
- Eight lesson-quiz questions for the new lessons.

## [1.20.6] - 2026-12-22

The third security dashboard: Sentinel, the C# project, gets a live web page. This completes the set.

### Added

- **Extra: A live dashboard**, a new lesson at the end of the Sentinel track. Alerts appear on the page as they happen, with counts by severity, alerts per hour, open cases, and buttons to acknowledge and resolve that everyone with the page open sees at once.
- It covers what a security page needs: analysts trade their API key for a cookie scripts can't read, requests from other sites are refused, text written by attackers is shown without ever running, and an open connection ends when the key does.
- The page says when its numbers are old, so a dashboard that froze doesn't look like a quiet night.
- A program sends a made-up day of attacks to your own Sentinel, so there's something to watch. 15 new tests, 108 in all.
- 4 more questions in the track's lesson quiz.

## [1.20.5] - 2026-12-22

The second security dashboard: a live page over web server and SSH logs, in Python.

### Added

- **P10: Log dashboard**, a new project at the end of the Python track. `logdash` follows growing log files into SQLite, puts break-ins, scans and server errors at the top, draws its own charts, and shows everything one address did.
- It covers what makes such a page trustworthy: no line lost or counted twice after a restart or log rotation, a warning when a log stops arriving, and log text written by attackers shown without ever running it. The page uses no JavaScript.
- A script writes practice logs with a break-in hidden in them, and can keep adding lines so the page changes while you watch. 18 tests.
- 4 more questions in the track's lesson quiz.

## [1.20.4] - 2026-12-22

The first of three security dashboards: sign-ins and alerts in KQL, as a Microsoft Sentinel workbook.

### Added

- **K10: A security dashboard**, a new module at the end of KQL threat hunting. Nine panels show what changed, which incidents are waiting, which addresses mostly fail and whether every log still arrives. The queries stay in files, and a script builds a Sentinel workbook and its deployment template from them.
- A local preview draws the same dashboard as a web page from the sample data, so the module needs no Sentinel workspace. `check.sh` runs every query in the finished workbook and compares the results.
- Sample `SecurityAlert` and `SecurityIncident` tables, with alerts from the K6 rules and what a small team did about them.
- 4 more questions in the track's lesson quiz.

## [1.20.3] - 2026-12-22

The last part of the Linux track: networks, logs and defence. All twelve modules are written.

### Added

- **LX8: Networking** follows a connection from your own address to the web server's answer, with `ip`, `dig`, `ss`, `nc`, `curl` and `tcpdump`, and covers SSH keys, `rsync` and tunnels. Project: `netcheck.sh`, which names the first thing that's broken.
- **LX9: Logs** covers the journal, `/var/log`, rotation and sending logs to a second machine, then solves a break-in from two log files. Project: `sshreport.sh`, which finds logins that came after guessing and can't be fooled by a made-up user name.
- **LX10: Hardening** closes a server down: SSH with keys only, a firewall, narrow `sudo` rules, Fail2ban and audit rules, tested from a second machine. Project: `hardcheck.sh`, which reports when something changes back.
- **LX11: Ship it** builds a complete server with one script: a guestbook behind nginx with HTTPS, nightly backups, a health check and an alarm. Then the server is thrown away and rebuilt from its backup.
- Three Terminal Labs: **Nobody can reach web1**, **The quiet break-in** and **The server somebody else set up**, with outputs captured from real machines.
- 16 more questions in the track's lesson quiz.

## [1.20.2] - 2026-12-22

The second part of the Linux track: a running system.

### Added

- **LX4: Processes** starts four badly behaved programs, then tracks them down with `ps`, `top`, `/proc` and `lsof`: one in a hidden folder, one that won't stop, a zombie, and a deleted log that still fills the disk. Project: `procwatch.sh`.
- **LX5: Bash scripts that fail safely** shows how a careless script loses data, and builds `keep.sh`, a backup script with checks, rotation, a lock and 11 tests.
- **LX6: Services and timers** turns a small web server into a systemd service that restarts after a crash and can touch almost nothing, and runs the backup every night.
- **LX7: Disks, packages and updates** adds a disk, fills it in two different ways and rescues it, then installs, inspects and undoes a package. Project: `diskcheck.sh`.
- Three Terminal Labs: **What's eating app01?**, **Bash scripting drills** and **No space left on device**, with outputs captured from a real machine.
- 16 more questions in the track's lesson quiz.

## [1.20.1] - 2026-12-22

A new school in the Academy: Linux, learned by looking after a real machine.

### Added

- **Linux from the ground up**, a 12-lesson track. The first part, *The shell*, is written:
  - **LX0** sets up a small Ubuntu 26.04 machine on a Mac, Windows or Linux computer, with a way back when it breaks.
  - **LX1** tidies a server somebody left behind: finding a 40 MB log, a hidden password file and files with awkward names, then packing up what matters.
  - **LX2** turns a web server's log into a one-page report with `grep`, `sort`, `uniq`, `sed` and `awk`, and finds the backup that should never have been public.
  - **LX3** builds a shared team folder with groups, setgid, the sticky bit and an access list, and proves who can do what.
- LX4 to LX11 (processes, scripts, services, disks, networking, logs, hardening, ship it) are outlined.
- Two Terminal Labs: **The full disk and the lost config** and **Lock down a shared folder**. Their outputs were captured from a real machine.
- A lesson quiz deck for the track, with 16 questions so far.

### Changed

- The home page and the Academy's description name every school.

## [1.20.0] - 2026-12-22

A new tool: open almost any data file, see what is in it, and practise finding answers.

### Added

- **Data dashboard** (`data.html`, from Labs and the home page): open a file from your computer, or drop it on the page, to filter it, chart it and read its rows. It reads CSV and other separated text, JSON, JSON Lines, logs (syslog, web server, application, key=value, IIS and Zeek), Excel workbooks, SQLite databases, Parquet and XML, also gzipped or zipped. Other files open as plain lines or raw bytes. Files are read in the page and never sent anywhere.
- **Charts** by category, over time, by hour of day or day of week, or as a histogram, measuring row counts, different values, totals, averages, medians, smallest or largest. Split by a second column, click a bar to filter by it, use the arrow keys to read the values, or show the numbers as a table. Save the rows that are left as CSV.
- **Nine practice files with 27 questions**: an SSH attack, a web shop with a broken checkout, a password spray, game sales, server health, a guild's database, a home lab budget, a port scan and a game library. Every question has a hint and **Show me how**.
- Academy pages can link to a practice file with `/data-dashboard#<id>`.
- `DataFileError` (`SQ_DATA_FILE`) in both exception toolkits.

### Known limits

- Files up to 100 MB and the first 250,000 rows of a table. Parquet files with Zstandard compression open only in browsers that can unpack it.

## [1.19.43] - 2026-12-22

Soft cyber touches, kept away from anything you read or answer.

### Added

- **Drifting sparks** on the home page: a few faint cyan and magenta embers rise slowly behind the heading. They rest when the heading is off screen.
- **Spark burst**: one short flash of sparks when a quiz, lab or lesson earns you a new badge or a new rank.
- All of it is off when your device is set to reduce motion.

### Changed

- **Neon hover**: buttons and cards get a soft inner glow when you point at them. The old card glow was cut off by the angled corners, and buttons no longer fill with solid colour.

## [1.19.42] - 2026-12-22

### Added

- Main menu: **EthicSyber**, a button on every page that links to the author's [profile site](https://ethicsyber.github.io/cyber-profile/).

### Changed

- Main menu: GitHub and PyPI are now icons (their own logos, with the name as a tooltip and for screen readers), and Python API is a Python logo in blue and cyan followed by **API**. On phones the two icons share one row, and narrow windows switch to the Menu button a little sooner so labels never wrap.

## [1.19.41] - 2026-12-22

The last two outlined lessons, both about C# 15 unions. Every lesson in the Academy is now written.

### Added

- **Pocket Quest L8: Items as unions (C# 15)**: `Item` is a weapon, a potion or a key; exhaustive `switch` expressions with no `_` line; type, property, `var` and list patterns; the empty default value; `closed` records, and how to choose between an enum, a union, a closed base and an interface. Enemies drop more than weapons, and locked chests rattle. The challenge adds a fourth kind and follows the compiler to every place that needs it.
- **Sentinel S8: Findings as unions**: rules return facts instead of sentences, so every alert gets a next step and the severity policy sits in one place. A new impossible travel rule, added by letting the compiler list what's missing, and a pitfall that turned "nothing to report" into an empty finding. The challenge finds web probes with list patterns.
- Both lessons are side quests on a copy of the project, because L9 and S9 carry on from L7 and S7. They need .NET 11.
- Eight quiz questions, four for each lesson (1,517 in all).

### Changed

- The check that a lesson without questions shows no quiz link no longer needs an unwritten lesson in the Academy.

## [1.19.40] - 2026-12-22

Pocket Quest leaves the terminal: a web server with a database, logs and a container, and a native game. Arc 5 is finished.

### Added

- **Pocket Quest L21, Quest Server**: a minimal API on top of the same rules, `GET /heroes` and `POST /battle`, binding, status codes, contracts, locking shared state, and tests that run the whole server in memory.
- **Pocket Quest L22, Persistence**: EF Core with SQLite, migrations, the N+1 problem measured (51 queries against 1), a JSON column, a concurrency token that stops two fights from overwriting each other, and a unique index instead of check-then-insert.
- **Pocket Quest L23, Middleware and logging**: a request log, structured messages with `[LoggerMessage]`, ProblemDetails for every error, validation on the contract, and why the order of middleware matters.
- **Pocket Quest L24, Ship it**: four ways to publish, measured, a Native AOT build that starts in 15 ms and what had to change for it, and the server in a locked-down chiseled container with a health check.
- 16 quiz questions for the four lessons (1,509 in all).

## [1.19.39] - 2026-12-22

Pocket Quest grows up: tests, a solution with three projects, and the generic host. Arc 4 is finished.

### Added

- **Pocket Quest L18, Tests**: the characters are handed their dice, and `LoadedDice` make luck testable. 21 xUnit tests for combat, the dungeon and saved games, one of which finds a real bug from an earlier lesson: enemies never paid their `MaxGold`.
- **Pocket Quest L19, Real project structure**: `PocketQuest.Core`, a console app and tests in one solution, `internal` and `InternalsVisibleTo`, an `Adventure` class that owns the last rules from `Program.cs`, and coloured health bars from a NuGet package.
- **Pocket Quest L20, Dependency injection and configuration**: the generic host, the three lifetimes with one scope for each adventure, settings from `appsettings.json` that are checked before the game starts, and the autosaver as a hosted service.
- **A C# console lab, "Pocket Quest: errors, saves and async (Arc 4)"**: 19 steps, with every output captured from a real console.
- 12 quiz questions for the three lessons (1,493 in all).

## [1.19.38] - 2026-12-22

Pocket Quest starts its robustness arc: maps in files, saved games and an autosaver. These lessons use .NET 11.

### Added

- **Pocket Quest L15, Errors**: the map moves to a text file, and a mistake in it is explained with its line and column. Catch order, filters, `finally`, `throw` against `throw ex`, your own exception type, and a `MoveResult` union for outcomes that aren't errors.
- **Pocket Quest L16, Save game**: the game saves to JSON and continues where you left off. `using` and `IDisposable`, writing safely with a second file and a move, a version number in the format, and a clear message for damaged, foreign and newer saves.
- **Pocket Quest L17, Async**: an autosaver that runs beside the game. `Task`, `async` and `await`, `PeriodicTimer`, cancellation, snapshots instead of shared objects, and what's wrong with `async void` and `.Result`.
- 12 quiz questions for the three lessons (1,481 in all).

## [1.19.37] - 2026-12-22

Arc 3 of Pocket Quest: questions, events and an endless dungeon.

### Added

- **Pocket Quest L12: LINQ loot queries**: loops into one-line queries, grouping, `First` against `FirstOrDefault` and `Single`, query syntax, and deferred execution shown step by step. The game gets an inventory sorted by value and a report of every victory.
- **Pocket Quest L13: Lambdas, delegates, events**: `Func` and `Action`, closures, `Damaged` and `Died` events, achievements that the rest of the game doesn't know about, and commands that know when they're allowed. A forgotten `-=` shows one hit twice and keeps an object in memory, both demonstrated.
- **Pocket Quest L14: Iterators**: `yield return`, what `foreach` does underneath, late argument checks, and stairs behind the throne that lead down for ever. The solution finds the nearest rooms with a breadth-first search.
- **A C# console lab, "Pocket Quest: collections and LINQ (Arc 3)"**: 20 steps, with every output captured from a real console.
- 12 quiz questions for L12 to L14 in the Pocket Quest lesson quiz.

## [1.19.36] - 2026-12-22

Pocket Quest becomes a dungeon.

### Added

- **Pocket Quest L9: Generic inventory**: `Inventory<T>` with a constraint, generic methods and type inference, and what `List<object>` costs (a fish in the bag that only fails when it's used, and 3.2 MB instead of 0.4 MB for 100,000 numbers). The hero now has a bag and a weapon pack made from the same class.
- **Pocket Quest L10: Extension members**: C# 14 extension blocks with methods and properties, the older `this` form, why a type's own members win, calling one on `null`, and when an extension is the wrong tool. Fights get health bars.
- **Pocket Quest L11: The world has stuff**: `List`, `Dictionary` with tuple keys, `HashSet` and collection expressions, and why removing inside `foreach` throws. The endless fights become a dungeon with a map that fills in as you explore, a camp, treasure and a Skeleton King.
- 12 quiz questions for L9 to L11 in the Pocket Quest lesson quiz.

## [1.19.35] - 2026-12-22

The JavaScript track is complete.

### Added

- **J28: TypeScript essentials**: annotations and inference, interfaces and types, unions and narrowing, `unknown` against `any`, generics, typing code that touches the page, `strict`, and why Vite doesn't check types. The project converts the todo app, and the guards for saved data fix a real bug: one damaged entry used to lose every job.
- **J29: Testing JavaScript**: Vitest, reading a failure, making code easy to test by passing in what it depends on, mocks, fake timers, the page in jsdom, what coverage does and doesn't tell you, and what to test. The project gives the todo app 31 tests, then breaks the app in eight ways to see which ones notice.
- **J30: Capstone: a front end for your API**: a complete TypeScript client for the ASP.NET track's Expense Tracker (A21), with the HTML track's pages (H21). Screens with addresses, a typed API client that checks every reply, loading, empty and error states, form errors from the page and the server in one place, an optimistic delete that puts the row back if the server refuses, an SVG chart, 30 tests, and one container for the page and the API.
- 12 quiz questions for J28 to J30 in the JavaScript lesson quiz.

## [1.19.34] - 2026-12-22

Better collections, patterns for text, and the tools of a real project.

### Added

- **J25: Map, Set, iterators and generators**: `Map` against objects (a word counter that trips over "constructor"), `Map.groupBy`, `Set` with its comparison methods (20,000 lookups were over 20 times faster than with an array), the iteration protocol by hand, generators, lazy sequences with iterator helpers (three results after checking 21 of a million numbers), and `WeakMap`. The project is a word frequency analyzer that shows ten more words at a time.
- **J26: Regular expressions**: classes, quantifiers, greedy and lazy matching, named groups, `matchAll`, `replace` with a function, flags and the `g` surprise, `RegExp.escape`, patterns that freeze a page (measured), and when not to use one. The project parses a web server's log and reports every line it can't read, including 30 February, which JavaScript's `Date` quietly turns into 2 March.
- **J27: npm, Vite and tooling**: `package.json`, version ranges and the lock file, choosing packages with care, Vite 8's dev server and build with real output, ESLint 10 and Prettier, and why `VITE_` settings are never secret. The project moves the todo app to Vite: 8 requests in development became 3 in the build, and it behaves the same.
- 12 quiz questions for J25 to J27 in the JavaScript lesson quiz.

## [1.19.33] - 2026-12-22

Code that fails, code that waits, and code that talks to a server.

### Added

- **J22: Errors and debugging**: the built-in error types with real messages, `try`, `catch` and `finally`, guards, custom errors with `cause`, when to throw and when to return a list of problems, why `try` misses errors in timers, reading a real stack trace, and the DevTools debugger (stepping, pausing on exceptions, conditional breakpoints, logpoints). The project is a contact importer that reports every problem in pasted JSON, imports what it can, and never blames the file for a bug in its own code.
- **J23: Asynchronous JavaScript**: the event loop with tasks and microtasks, a blocked page measured, callbacks, promises, `async` and `await`, the missing-`await` bug, running things together (300 ms one after another, 100 ms together), `Promise.all`, `allSettled`, `race` and `any` on the same three jobs, and stopping work with `AbortController`. The project is a task runner with a limit on jobs at once, retries with growing pauses, a progress bar and Cancel.
- **J24: fetch and web APIs**: requests, responses and status codes, `response.ok`, a small plants API in Node to practise GET, POST, PUT and DELETE on, one `api()` function for every call, timeouts, late replies that overwrite newer ones, CORS with the real console error, and the loading, error, empty and loaded states. The project is a weather explorer on the free Open-Meteo API, with a Try again button that repeats exactly what failed.
- 12 quiz questions for J22 to J24 in the JavaScript lesson quiz.

## [1.19.32] - 2026-12-22

A complete app, then deeper JavaScript: closures, classes and modules.

### Added

- **J18: Building a small app**: one state object and a `render()` that draws the page from it, pure functions for the logic (tested with `console.assert`), values worked out instead of stored, event delegation with `data-action`, saving with J17's approach, and putting focus back after a redraw (the focused button no longer exists afterwards). The project, the capstone of Part 3, is a garden jobs todo app with editing, filters, counts and Clear done, played through with the keyboard: focus stays on a ticked box, returns to Edit after saving or Escape, and moves to the next job after a delete. Ticking one box among 300 jobs took about 15 ms.
- **J19: Scope, closures and hoisting**: function, block, script and module scope, shadowing, closures (with J15's `debounce` explained), hoisting and the temporal dead zone, the `var` loop bug with `setTimeout`, and private state with the module pattern. The project writes `once`, `memoize`, `debounce` with `cancel`, and a `rateLimit` tested with a pretend clock.
- **J20: this, prototypes and classes**: how `this` is decided (including the lost-`this` bug, in a classic script and in a class), `call`, `apply` and `bind`, arrows and `this`, prototypes and `Object.hasOwn`, classes with `#private` fields, getters, setters, `static` members and factories, `extends` and `super`, and when to use a class at all. The project is a bank account that counts in pence (so £0.10 plus £0.20 is exactly £0.30), with a custom `InsufficientFundsError` and a savings subclass with interest and a monthly withdrawal limit.
- **J21: Modules**: named and default exports, the rules for modules in the browser (own scope, strict, deferred, top-level `await`, loaded once, exact paths, and the CORS error from `file://`), `import()` for code loaded on demand, ES modules and CommonJS in Node, and organising modules by job. The project splits the todo app into `logic`, `storage`, `view` and `main` modules, tests `logic.js` with `node --test`, and loads a JSON download module only on first use.
- 12 quiz questions for J18 to J21 in the JavaScript lesson quiz.

## [1.19.31] - 2026-12-22

JavaScript in the browser: the DOM, events, forms and storage.

### Added

- **J14: The DOM**: the tree of nodes, finding elements with `querySelector` and `closest`, creating and inserting with `createElement`, `append` and `replaceChildren`, `textContent` against `innerHTML` (a pasted `<img onerror>` ran its code through `innerHTML` and stayed plain text through `textContent`), classes, `dataset` and attributes, and rendering a list from data. The project is a live product list for a garden shop with search, sorting with `toSorted`, prices in pounds with `Intl.NumberFormat`, and a count read out to screen readers.
- **J15: Events**: `addEventListener` and `once`, the event object, capturing and bubbling (with the order printed), event delegation, `preventDefault`, keyboard events and shortcuts that ignore typing, and debouncing. The project is the number guessing game 2.0: seven guesses, a history, Escape to clear, an N shortcut for a new game, and focus moved to the New game button at the end, played through with the keyboard in Chrome.
- **J16: Forms and validation**: `FormData` (unticked boxes aren't sent, and `Object.fromEntries` keeps only the last value of a repeated name), the validation attributes and the `validity` object, `setCustomValidity`, accessible errors with `aria-describedby`, `aria-invalid` and focus, and why the server must check everything again (removing `min` in DevTools made a bad value valid). The project is a sign-up form with an error summary that links to each field, errors that clear as they're fixed, and a strength meter that values length over symbols.
- **J17: Browser storage**: storage that may be blocked or full (the Academy's own runner blocks it, which the first example shows), `localStorage` and `sessionStorage`, saving state as JSON and loading it safely, version numbers for stored data, the `storage` event between tabs, cookies, and why tokens and secrets never go in storage. The project is a garden notes widget with a remembered theme switch for H15's `data-theme`, a draft that survives a reload of its tab, and tabs that keep each other up to date, tested with reloads, two tabs, damaged data and a full store.
- 12 quiz questions for J14 to J17 in the JavaScript lesson quiz.

## [1.19.30] - 2026-12-22

Real pages: accessibility, components, organisation, and the capstone. The HTML & CSS track is now complete.

### Added

- **H18: Accessibility in practice**: WCAG's four principles, keyboard testing, VoiceOver and the accessibility tree, colour and contrast, accessible forms with linked hints and errors, the first rule of ARIA (with a `div` that Tab skipped and a `button` that worked), live regions, and an audit routine. The project is a community garden sign-up page with twenty problems: axe-core found 11 of them, and the keyboard and Chrome's accessibility tree found the rest (including fields labelled only by placeholders, which axe accepted). The fixed page passes all three.
- **H19: Styling forms and UI components**: fields in the page's font with 44px targets and 3:1 borders, `accent-color` and `appearance: none`, `:user-invalid` against `:invalid` (measured), a button system, alerts and badges from one `--tone`, and `details` and `dialog` with `::backdrop`. Practice builds a switch from a real checkbox with `role="switch"`. The project is a UI kit page in light and dark with no axe problems and every text at 5.46:1 or more.
- **H20: Organizing CSS**: a small modern reset, files for tokens, base, layout, components and utilities, BEM names, `:where()` to stop a component beating its own modifier, utility classes and frameworks (Tailwind 4.3, Bootstrap 5.3), cascade layers, Blazor's scoped `.razor.css` (from a real .NET 10 build), and Stylelint 18 with Prettier. The project reorganises the UI kit and proves a utility beats a more specific component rule with layers, and loses without them; Stylelint's first run found 24 problems, 19 of them BEM names its standard config didn't expect.
- **H21: Capstone: the Expense Tracker interface**: planned from real responses of the A21 API (expenses, category and month reports, and a ProblemDetails error), with a dashboard, a CSS bar chart, an expense list that turns into cards by container query (a media query first made the dashboard overflow to 790px at 768px wide), add and edit forms named after the API's fields with an error summary, and loading, empty and error states switched by one attribute. Six pages with no axe problems in light or dark, and no sideways scrolling from 320px.
- 16 quiz questions for H18 to H21 in the HTML & CSS lesson quiz.

## [1.19.29] - 2026-12-22

Polish and modern CSS: themes, motion, and the features that changed how CSS is written.

### Added

- **H15: Custom properties and theming**: declaring and using custom properties, fallbacks, inheritance, what happens when a value is the wrong type (both boxes in the example got no padding at all), design tokens named by role, dark mode with `color-scheme` and `light-dark()`, a `data-theme` attribute ready for a JavaScript switch, `prefers-contrast` and forced colours, and `@property` for custom properties that animate. The project puts the personal site on tokens with automatic dark mode and a high-contrast theme, with the lowest contrast ratio measured in each theme; checking it found light-mode links at 6.94 to 1, just under AAA, and fixed them.
- **H16: Transitions, transforms and animation**: transforms (measured to show they don't move anything else), transitions and timing functions compared half-way through, keyframes and fill modes, why `transform` and `opacity` animate cheaply (a `width` change pushed its neighbour 32px; `scaleX` didn't), reduced motion, and view transitions briefly. The project is a grid of project cards with a lift on hover and focus, a CSS spinner and a staggered entrance, checked with and without reduced motion.
- **H17: Modern CSS**: `:has()` (including a label that turns red only after someone has typed an invalid address), `:is()` and `:where()` specificity, nesting, logical properties in right-to-left text, cascade layers, scroll snap, and checking support with Baseline, caniuse.com and `@supports`. The project is a scroll-snap photo carousel with no JavaScript, written with layers, nesting and logical properties, with snap points and link jumps measured at 360 and 700px.
- 12 quiz questions for H15 to H17 in the HTML & CSS lesson quiz.

## [1.19.28] - 2026-12-22

Layout: flexbox, grid, and pages that work at every width.

### Added

- **H12: Flexbox**: the main and cross axes, `justify-content`, `align-items` and `gap`, wrapping, and `flex-grow`, `flex-shrink` and `flex-basis` with measured widths (why `flex: 1` gives equal columns and `flex: auto` doesn't), the `min-width: 0` fix for items that won't shrink, auto margins, and why `order` doesn't change reading order. The project is a navbar and three pricing cards whose buttons line up exactly, checked at 360, 640 and 1000px; building it found that a thicker border on the featured card moved its button by a pixel.
- **H13: Grid**: tracks, lines and `fr`, `repeat()` and `minmax()`, placing items by line and span, named areas, `auto-fill` against `auto-fit` (measured), the `min()` guard that stops overflow, `subgrid`, and when to choose grid or flexbox. The project is a garden sensor dashboard that goes from one card column to four without a media query, with readings lined up by subgrid and nothing overflowing down to 240px.
- **H14: Responsive design**: the viewport tag, mobile first, breakpoints taken from the content, `prefers-color-scheme`, `prefers-reduced-motion`, `hover` and `pointer` (checked with Chrome's emulation), container queries, fluid sizes with `clamp()`, images with `object-fit`, scrolling tables and code, and testing. The project makes the H6 personal site work from 320px up, with project cards that lay themselves out by their container's width. A practice makes the H13 dashboard's alert card span two columns only when there's room, after showing that `span 2` alone pushed a phone page to 407px wide.
- 12 quiz questions for H12 to H14 in the HTML & CSS lesson quiz.

## [1.19.27] - 2026-12-22

The rest of CSS foundations, and the start of layout.

### Added

- **H9: The box model**: content, padding, border and margin, each example measured in Chrome; `box-sizing: border-box`; block, inline and inline-block boxes; why fixed heights break text; margin collapsing, including margins escaping their parent and how `display: flow-root` stops it; `overflow` and `text-overflow`; centring with `margin-inline: auto`; outlines that take no space. The project is a profile card that passes a long-name test at 320px and 800px.
- **H10: Units, colour and typography**: every unit measured, `em` compounding, why `rem` respects the reader's font-size setting, colours in hex, `rgb()`, `hsl()` and `oklch()`, WCAG contrast with real ratios, font stacks and self-hosted web fonts with `font-display: swap`, line height, line length and a type scale, and `text-wrap: balance`. The project is an article set in Atkinson Hyperlegible with every colour pair passing AAA. Checking it showed that `ch` is the width of the font's zero, so `60ch` gave 91 characters a line in that font.
- **H11: Normal flow, display and positioning**: normal flow, `display`, relative, absolute, fixed and sticky positioning and the containing block, stacking contexts (why `z-index: 9999` loses to `2`), floats and `flow-root`, and three ways of hiding with what screen readers get. The project is a tide pool article with a sticky header, a floated figure, badges pinned to cards and a fixed "Back to top" link; building it found badges drawn over the header and a "Back to top" link that couldn't scroll to a sticky element.
- 12 quiz questions for H9 to H11 in the HTML & CSS lesson quiz.

## [1.19.26] - 2026-12-22

The end of the ASP.NET track: testing, deployment, and a capstone that uses all of it.

### Added

- **A19: Testing web apps**: a test suite for the A11 Books API: unit tests for the token service on in-memory SQLite and a fake clock, and integration tests with `WebApplicationFactory` that give each test class its own environment, settings, migrated database and clock. They cover registration, lockout, refresh-token rotation, forged tokens (wrong key, `alg: none`, no expiry, changed signature) and ProblemDetails, with real logins and with a test authentication handler. The first run found two real bugs in the API (books were never validated, and anyone could delete anyone's book) and that JwtBearer checked expiry on the system clock, all fixed in the lesson. Practices: a locked-out user can't refresh, why tests need their own environment, and a test that no password or token ever reaches the logs.
- **A20: Deployment**: the A9 Library API on PostgreSQL behind HTTPS in Docker Compose: the three ways to publish (with real sizes), moving from SQLite (including the quoting problem in raw SQL), settings and secret files with `AddKeyPerFile`, a two-stage `Dockerfile` on the chiseled runtime image, a one-off migration service, live and ready health checks used by Compose, Caddy as a reverse proxy with forwarded headers trusted only from Docker's networks, JSON logs, and where to run it. Every step was run for real, including the database stopping and coming back, and a secret file the non-root API couldn't read. Practices: what the app sees with and without forwarded headers, why secrets don't belong in environment variables, and a backup restored into an empty volume.
- **A21: Capstone: full-stack Expense Tracker**: an API with Identity's ready-made account endpoints, an owner check in every query, validation with field errors, ProblemDetails, logs without personal data, and month and category reports computed by PostgreSQL; a JavaScript front end served by the API with a content security policy, a `HttpOnly`, `Secure`, `SameSite=Strict` cookie, and user text shown only with `textContent`; 24 integration tests on a real PostgreSQL database per test class; and deployment with Compose and Caddy, driven in Chrome over HTTPS. The tests found a report query EF Core couldn't translate, and a cookie the test client threw away because of the fake clock. Practices: a CSV export that spreadsheets can't run as formulas, cookies or tokens, and deleting an account with its expenses.
- 12 quiz questions for A19 to A21 in the ASP.NET lesson quiz.
- `dockerfile` and `caddyfile` labels for code blocks.

## [1.19.25] - 2026-12-22

Pages that update themselves, and work that happens after the response.

### Added

- **A17: Real-time with SignalR**: a chat room with a strongly typed hub, rooms as groups, a live member list, the last 20 messages for whoever joins, and a plain JavaScript client that shows messages as text and rejoins after reconnecting; the hub validates everything, limits message size and rate, and reports reasons with `HubException`; tests with the .NET client playing several people at once; and two servers run with and without a Redis backplane, showing that it shares messages but not each server's state. Practices add a typing indicator and private messages.
- **A18: Background work**: an email queue where the endpoint answers `202 Accepted` and a `BackgroundService` sends from a bounded `Channel<T>`, one scope per email; retries after 2, 4 and 8 seconds for transient failures and none for permanent ones; a `PeriodicTimer` scheduler; `503` with `Retry-After` when the queue is full; and stopping and starting without losing an email, each shown in a real run and tested on a fake clock. Two real bugs found while building it are in the lesson: the read loop didn't notice shutdown while emails were waiting, and recovery raced with the first requests and sent an email twice. Practices add a cleanup job and several workers that claim each email in one `UPDATE`.
- 8 quiz questions for A17 and A18 in the ASP.NET lesson quiz.

### Changed

- Longer wrong answers for some A15 and A16 quiz questions, so the right answer isn't the longest.

## [1.19.24] - 2026-12-22

Two more ways to build pages with ASP.NET Core.

### Added

- **A15: MVC controllers and views**: a recipe site with controllers, actions and the results they return; attribute routing with constraints and a permanent redirect to each recipe's one address; views, partials and view models (and why a view never gets an entity); a form with model binding, validation across fields, the antiforgery token and Post/Redirect/Get; a filter that adds a `Server-Timing` header to every action; friendly 404 pages; an API controller next to the pages, compared with minimal APIs; and tests through HTTP. Practices add editing with a shared partial and move the API's reads to minimal APIs with the tests unchanged.
- **A16: Blazor**: an expense dashboard with a static overview, an interactive server dashboard (filters, a clickable and keyboard-friendly SVG bar chart, a table) and a static form with validation; parameters, `EventCallback` and component binding; the four render modes and when each fits; prerendering; where state lives; live updates across tabs from a shared store, safely through `InvokeAsync` and unsubscribed on close; and bUnit tests for the components with HTTP tests for the static pages. Three real problems found while building it are in the lesson: numbers written with a German culture break SVG, form fields bound through a copy of the model bind nothing, and an enhanced form post can lose the query string on the next page. Practices keep the filter in the address and add budgets to the chart.
- 8 quiz questions for A15 and A16 in the ASP.NET lesson quiz.

## [1.19.23] - 2026-12-22

The last Sentinel lesson that today's C# can teach.

### Added

- **Extra: Hashing and IOC matching**: `sentinel hash` (SHA-256 in `sha256sum`'s format); an IOC list of file hashes and addresses, refused whole if any line is wrong; `sentinel ioc` matching files by hash and log logins by address, with what each listed address did; `sentinel sign` and `verify` with HMAC-SHA256 and a key from the environment; a script that measures SHA-256 against PBKDF2 and stores a password properly; and the portal parser rewritten with spans, measured before and after (856 to 216 bytes allocated per line, results identical on every sample log). The challenge adds a hash-chained HIGH alert file with `verify-chain`, the tamper-evident log S22 promised.
- 6 quiz questions for the extra in the Sentinel lesson quiz.

### Changed

- The Sentinel lesson quiz spreads its right answers across A to D. Most were B, which could be guessed without reading.

## [1.19.22] - 2026-12-22

Sentinel defends itself, and leaves the developer's machine.

### Added

- **S23: Securing Sentinel itself**: starts from a real leak (in Development, a broken JSON body returned the developer exception page with the API key in it) and closes it: problem details for every error in every environment, with crashes logged but never described to clients; security events with fixed event ids for unknown keys (as a fingerprint, never the key) and refused requests; a request log without headers or bodies; a 64 KB body limit with 1 MB for `/ingest`; HTTPS only, with the development certificate checked by curl; security headers on every response; a STRIDE threat model with what's still open; and tests for each promise, including that no key ever reaches the log. The challenge makes keys expire, tested on a fake clock.
- **S24: Ship it**: the scanner as a 4.6 MB Native AOT program, after the AOT analyzers find reflection-based JSON that crashed the first native build; a comparison of framework-dependent, self-contained and native publishing; the service in a chiseled, non-root image run read-only with no capabilities, secrets as files (`AddKeyPerFile`), a real certificate and the database in a volume; live and ready health checks; and a runbook for the IT team (install, health, backup and restore, upgrade, key rotation, every warning), with each procedure run while writing it. The challenge tests the log health check and serves health on its own port.
- 6 quiz questions for S23 and S24 in the Sentinel lesson quiz.

## [1.19.21] - 2026-12-22

Sentinel's service gets an API, and a record of everything the team does.

### Added

- **S21: The Alerts API**: the service becomes a web app with `POST /ingest` for log shippers and `GET`/`PATCH /alerts` for analysts; API keys kept as secrets, checked in constant time by an authentication handler, with two roles and route-group policies; a per-key rate limit with `Retry-After`; bounded input; and a curl session showing 401, 403, 404, 409, 415, 429 and validation problem details. Detection is shared safely between the log worker and the API. The challenge adds `WebApplicationFactory` integration tests (kept away from user secrets) and a result limit.
- **S22: Cases and audit trail**: EF Core with SQLite for alerts, cases and an audit trail; migrations, including one that adds triggers refusing `UPDATE` and `DELETE` on the audit table; scoped contexts for requests and a context factory for the alert sink; cases that group alerts and close with a summary; every change audited in the same transaction, with the actor taken from the API key. The challenge lists cases with alert counts and tests both guards on the audit trail.
- 6 quiz questions for S21 and S22 in the Sentinel lesson quiz.

## [1.19.20] - 2026-12-22

Sentinel becomes a library, a command-line app and a service.

### Added

- **S19: Project structure**: a solution with a `Sentinel.Core` class library, the command-line app and the tests; implementation details made `internal` (with `InternalsVisibleTo` for the tests); setup code (log formats, rules and lists from the settings, read problems) moved into the library, which returns problems instead of printing; and a System.CommandLine app with `scan`, `follow`, `report` and `rules` commands, validation and help, including the clash between two types called `ParseResult`. Every sample log gives the same alerts as before. The challenge scans several logs in one command and shrinks the library's public surface.
- **S20: DI and options**: a `Sentinel.Service` worker on the generic host, the follow loop as a `BackgroundService`, settings bound from `appsettings.json` and validated before anything starts (every problem reported at once), alerts as log entries, HIGH alerts paged to a webhook through its own queue, and the webhook address kept in user secrets and never logged. The challenge tests the validators and adds the JSON export to the service.
- 6 quiz questions for S19 and S20 in the Sentinel lesson quiz.

### Fixed

- S18's `LogTail` tests now pass the test run's cancellation token, so they build without the xUnit1051 warning.

## [1.19.19] - 2026-12-22

Sentinel watches a log as it's written, and gets a test suite.

### Added

- **S17: Tailing live logs**: `--follow` reads new lines as they're written, through an async iterator that yields only complete lines (a line written in two halves isn't counted as malformed) and starts again when the log is truncated or rotated; a bounded `Channel<string>` between the reading task and the rules for backpressure; Ctrl+C that stops reading, checks every line already read, flushes the exports and prints the summary; and a HIGH alert when the log goes quiet, on a `TimeProvider` clock with `PeriodicTimer` and a `Lock`. The challenge adds `--from-start` and a status line showing how many lines are waiting.
- **S18: Testing detection rules**: an xUnit v3 test project next to Sentinel, with rule tests for each attack and its closest normal behaviour, golden tests that replay every sample log against saved expected alerts (and an hour of normal traffic that must raise none), an accept switch for intended changes, the quiet-log alert tested in no time with `FakeTimeProvider`, tests for the CSV, log-escaping, parsing and redaction helpers, and a one-character bug caught by nine tests. The challenge adds a VPN golden test and tests for `LogTail`'s partial lines and rotation.
- 6 quiz questions for S17 and S18 in the Sentinel lesson quiz.

## [1.19.18] - 2026-12-22

Sentinel tells broken input from normal input, and takes its settings from a file.

### Added

- **S15: Errors and results**: a closed `ParseResult` family (`Parsed`, `Ignored`, `Malformed` with a reason) returned by every parser, so sshd's `Connection closed` line and the VPN header stop counting as malformed; malformed lines counted by reason and written to a quarantine file; `LogFormatException` when most of the first 20 lines are malformed; exception filters that catch read problems and let bugs crash; and `ForLog` escaping against log injection (a line that clears the analyst's terminal), also applied to user agents in alerts. The challenge adds a check on every 1,000 lines and a reversible `FromLog`.
- **S16: Rule config and export**: a commented `sentinel.json` read into records with strict options (misspelt settings and impossible values refused, all problems reported at once), rule windows as constructor parameters, disabled rules checked by name, JSON and CSV export sinks, and CSV injection shown with a `HYPERLINK` user name and defused. The challenge adds `--config FILE` and source-generated JSON, which turns out to overwrite defaults for `init` properties.
- 6 quiz questions for S15 and S16 in the Sentinel lesson quiz.

## [1.19.17] - 2026-12-22

Sentinel reports alerts as they happen and scans a month of logs in one pass.

### Added

- **S13: Alert events**: `RuleEngine.AlertRaised` as a C# event, listeners as lambdas and closures (sinks, a HIGH counter, the alert list), an `AlertDeduplicator` that holds back and counts repeats of the same alert about the same subject within 15 minutes (six credential-stuffing alerts become one, "x5"), and the `for`-loop closure trap with real output. The challenge makes publishing survive a failing listener and adds a pager that unsubscribes itself.
- **S14: Streaming big logs**: a 1.8-million-line month log, a lazy pipeline of `yield return` stages written as extension members (parse, recent-only duplicate removal, enrichment, counting, a 5-minute reorder buffer with late events counted), `--stream` and `--measure` (same 91 alerts, 172 MB instead of 607 MB), and a `Covers` bug that only logs longer than a day reveal. The challenge adds a `Tap` stage for a streaming hourly chart and a log with late lines.
- 6 quiz questions for S13 and S14 in the Sentinel lesson quiz.

## [1.19.16] - 2026-12-22

Sentinel takes on a realistic day of logs.

### Added

- **S11: Collections for detection state**: a seeded generator (`tools/makeday.cs`, run with `dotnet run --file`) for a 59,737-line day of portal logs, `HashSet`-based allowlist and blocklist files that refuse to half-load, a HIGH rule for successful logins from blocklisted addresses, per-address statistics in a `Dictionary` with `TryGetValue`, and pruning of rule state (1,140 keys down to 212), with each rule reporting what it holds. The challenge adds blocklisted networks and `user@address` allowlisting.
- **S12: LINQ reports**: top attacking addresses, accounts failing from many addresses, a 24-hour failure chart and "how many of each" reports as LINQ queries with stable ordering, and deferred execution measured on the day log (three counts parsed the file three times). The challenge ranks addresses by their worst minute and exports the hourly numbers as CSV.
- 6 quiz questions for S11 and S12 in the Sentinel lesson quiz.

## [1.19.15] - 2026-12-22

Sentinel's rules can't be dodged by pacing, and its reports stop leaking.

### Added

- **S9: Sliding windows with generics**: a paced attack that the fixed-window rules miss, `ITimestamped`, a generic `SlidingWindow<T>` with a constraint and a generic `CountDistinct` method, `KeyedWindows<TKey, T>`, the three counting rules rebuilt on them (every earlier log still gives the same alerts), explicit interface implementation on `Alert`, and the busiest 15 minutes of alerts. The challenge reuses the window for web requests.
- **S10: Extension members for security helpers**: C# 14 extension blocks on `IPAddress` (`IsPrivate`, `Normalized`, and a static `IPAddress.TryParseNormalized` that every parser now uses, fixing the VPN parser's mapped addresses), user names that look like passwords hidden in everything Sentinel prints, and when an extension is hiding a missing type. The challenge adds masked networks for shareable reports and short durations.
- 6 quiz questions for S9 and S10 in the Sentinel lesson quiz.

## [1.19.14] - 2026-12-22

Sentinel reads more than one log format.

### Added

- **S7: Parsers and sinks as interfaces**: `ILogParser` with a default `CanParse`, a portal parser and an OpenSSH `sshd` parser (a `[GeneratedRegex]`, with the missing year and time zone written down as assumptions), the parser chosen by sniffing the first line, and `IAlertSink` with a default `Flush`, a console sink and an append-only tab-separated file sink. Every rule fires unchanged on a new SSH log. The challenge adds a VPN CSV parser with a header line and a decorator sink that passes on only HIGH alerts.
- 3 quiz questions for S7 in the Sentinel lesson quiz.

## [1.19.13] - 2026-12-22

Sentinel handles missing data and gets a proper rule engine.

### Added

- **S5: Missing data**: a portal log with optional user-agent and country fields, where an attacker sends `method=unknown` on purpose. `Method`, `UserAgent` and `Country` become nullable, missing, empty and invalid values all turn into `null` at the parser, a `GeoLookup` built on `IPNetwork` may return nothing, enrichment uses `??`, and `ScanSummary` tracks the time range with `DateTimeOffset?`. It covers `int?` against `string?`, lifted operators (`null < 5` and `null >= 5` are both false), and never letting `null` mean two things. The challenge adds failures by country.
- **S6: The DetectionRule base class**: an abstract `DetectionRule` (abstract `Name`, `Severity` and `Evaluate`, a virtual `Describe`, a protected `Raise`), `BruteForceRule` split into a MEDIUM rule and a HIGH `SuccessAfterFailuresRule` that share a `FailureStreaks` component, the credential-stuffing rule joining the family, and a `RuleEngine` that runs any list of rules with identical output to S5. The challenge adds a scripted-client rule without touching the engine.
- 6 quiz questions for S5 and S6 in the Sentinel lesson quiz.

Every snippet was built and run on .NET 10, and the outputs in the lessons are copied from those runs.

## [1.19.12] - 2026-12-22

Sentinel starts detecting attacks.

### Added

- **S3: The first detection rule**: an `Alert` record with severities, a `BruteForceRule` that keeps a per-user streak in a dictionary, MEDIUM alerts when failures cross the threshold and HIGH "possible account takeover" alerts when a success follows, events sorted by time, and an exit code of 2 when something was found. It covers `const` against `static readonly`, time arithmetic with `TimeSpan`, and why thresholds are a business decision. The challenge makes the threshold configurable and shows what a threshold of 1 and a slow attack do.
- **S4: Keys, identity and value equality**: an evasion log where an attacker varies the case of the user name and a proxy writes IPv4 addresses the IPv6 way, while a log shipper sends lines twice. Sentinel normalizes IPs, compares user names ignoring case, drops duplicate events with a `HashSet` of records, and reports failures per `LoginKey` record struct. An equality lab compares class, record struct and tuple keys, and shows the Turkish dotless i. The challenge adds the credential-stuffing rule from S0.
- 6 quiz questions for S3 and S4 in the Sentinel lesson quiz.

Every snippet was built and run on .NET 10, and the outputs in the lessons are copied from those runs.

## [1.19.11] - 2026-12-22

Pocket Quest finishes inheritance and moves on to interfaces.

### Added

- **L6 Part 3: sealed, and when not to inherit**: `sealed` classes and `sealed override` (with the real CS0509 and CS0239 errors), the virtual methods every class gets from `object`, why `Equals` and `GetHashCode` go together (a `HashSet` lab, warning CS0659), the is-a test and its limits, and the fragile base class problem. Slimes now poison the hero through a `StatusEffects` component on every character, instead of a `PoisonedHero` subclass. The challenge adds bleeding skeletons and stacking effects.
- **L7: Interfaces**: `IAttackable` for anything that takes a hit (characters and new smashable crates share one `Hero.Strike`), `IUsable` for potions and antidotes in a new bag menu, explicit implementation, default interface methods, and how to choose between an interface and an abstract class. The challenge adds a bandage and a heavy door.
- 6 quiz questions for L6 Part 3 and L7 in the Pocket Quest lesson quiz.

Every snippet was built and run on .NET 10, and the compiler messages and game output are copied from those runs.

## [1.19.10] - 2026-12-22

The JavaScript track finishes Part 1, Language foundations.

### Added

- **J5 Strings and template literals**: quotes, escapes and template literals, `at()` and `slice`, searching, `trim`, `padStart`, `split` and `join`, `replace` against `replaceAll`, immutability, `localeCompare` with its options, Unicode and emoji (`[...s]`, `Intl.Segmenter`, `normalize`) and a first tagged template that escapes HTML. The project is a live password strength checker that scores length first.
- **J6 Decisions and loops**: `if`/`else`, truthiness, guard clauses, `switch` and fall-through, `for`, `while` and `do…while`, `for…of` against `for…in`, `break`, `continue` and labels. The project is a number guessing game in the page.
- **J7 Functions**: declarations, expressions and arrows, hoisting, missing arguments, defaults, rest and spread, returning several values, functions as values (lookup tables, callbacks, functions that return functions), and pure functions against side effects. The project is a calculator with memory, driven by tables of operators and commands.
- **J8 Arrays and array methods**: adding and removing, mutating methods against copying ones (`toSorted`, `toSpliced`, `with`), searching, `map`, `filter` and `reduce`, sorting numbers and objects with tie-breaks, spread, destructuring and `structuredClone`. The project is a grade book report.
- **J9 Objects and JSON**: literals, bracket access and computed keys, `Object.hasOwn`, methods, destructuring and options objects, spread updates, references, `Object.entries`/`fromEntries`/`groupBy`, and JSON with its limits and the need to check parsed data. The project is a contact book (the Part 1 capstone) with search, grouping, and JSON export and import that validates what it reads.
- 15 quiz questions for J5 to J9 in the JavaScript lesson quiz.

Every example's output in these lessons was taken from Chrome, running the code the way the Academy runner does.

## [1.19.9] - 2026-12-22

HTML & CSS moves from single pages to whole sites, and into CSS.

### Added

- **H6 Page structure and semantics**: landmarks and what they look like in the accessibility tree (taken from Chrome), `section` against `article` against `div`, navigation with `aria-current`, a skip link, the `head` in depth (description, canonical, Open Graph link previews, favicons, `theme-color`), `details` accordions and `dialog` opened with `commandfor` and `command`. The project is a two-page personal site skeleton.
- **H7 CSS basics and selectors**: rules and declarations, linking a stylesheet, type, class, ID and attribute selectors, combinators, pseudo-classes (`:focus-visible`, `:nth-child()`, `:not()`), pseudo-elements (`::marker`, `::before`), default styles and the Styles pane. The project styles the H2 recipe.
- **H8 The cascade, specificity and inheritance**: the cascade's tests in order, specificity as (IDs, classes, types) with worked examples, `!important`, what inherits (with values computed in Chrome), `inherit`, `initial`, `unset` and `revert`, `:is()` and `:where()`, and debugging styles that don't apply. The project is a specificity detective page with twelve conflicting rules, every answer checked in Chrome, and its refactor to classes only.
- 11 quiz questions for H6 to H8 in the HTML & CSS lesson quiz.

## [1.19.8] - 2026-12-22

Three more ASP.NET Core modules: who may do what, how sites get broken into, and pages built on the server.

### Added

- **A12 Authorization**: a multi-user notes API. Closed by default with a fallback policy, roles and per-user claims from Identity in the token, named policies, resource-based rules in one authorization handler ("owner, shared with me, or admin"), 404 against 403, why claims are a snapshot, and tests of the rules both as a table and through HTTP. Practices add an auditor role and revoke tokens at once with Identity's security stamp.
- **A13 Web security essentials**: a security review of a feedback board with ten real bugs, each exploited with `curl` and fixed: SQL injection, stored XSS, CSRF, CORS with credentials, path traversal, an open redirect, the developer error page in production, a password in settings, unlimited login guessing, and plain HTTP without security headers. Mapped to the OWASP Top 10:2025, with a written review and a test per finding.
- **A14 Razor Pages**: a guestbook. Razor syntax and encoding, page models and handlers (named handlers, route parameters), forms with tag helpers and validation on the server and in the browser, partials, layouts and sections, Post/Redirect/Get with `TempData`, a friendly 404 page, and tests that read the HTML.
- 12 quiz questions for A12 to A14 in the ASP.NET lesson quiz.

## [1.19.7] - 2026-12-22

The C# Guide is complete: its last seven modules take one Expense Tracker from a tested library to an app that ships in containers.

### Added

- **M24 Unit testing**: xUnit v3 facts and theories, the test runner, assertions that say what went wrong, code designed for testing, fakes and stubs, and `TimeProvider` with `FakeTimeProvider`. The project tests the toolbox from earlier modules.
- **M25 Solutions, libraries and NuGet**: a solution with Core, command-line and test projects, folders and namespaces, an `IExpenseStore` interface, `public` and `internal` with `InternalsVisibleTo`, NuGet packages with central package management (exact versions; floating ones are refused), shared settings and analyzers in `Directory.Build.props`. Expense Tracker step 1.
- **M26 DI, configuration and logging**: the service container and lifetimes, the generic host, configuration sources and their order, the options pattern with validation on start, user secrets, structured logging, and a JSON file store. Step 2.
- **M27 Web APIs with ASP.NET Core**: minimal API endpoints and binding, typed results, problem details for every error, middleware and its order, OpenAPI, and `.http` files. Step 3.
- **M28 Databases with EF Core**: a Data project on SQLite, the `DbContext`, migrations (read before applying), queries, `Include` and projections against N+1, a concurrency token, and tests against real SQLite. Step 4.
- **M29 A web UI with Blazor**: a typed `HttpClient`, components and parameters, prerendering and `[PersistentState]`, events and binding, forms with validation that also shows the API's errors, and tests for the client. Step 5.
- **M30 Capstone: ship the Expense Tracker**: errors from Core to the screen with an error boundary, integration tests with `WebApplicationFactory`, the OWASP API Security Top 10 applied to the app (an API key compared in fixed time, rate-limited writes, secrets in user secrets and environment variables), publishing framework-dependent, self-contained and as a container image, compose, a migration bundle, and a production checklist. The finished solution has 43 tests.
- 22 quiz questions for M24 to M30 in the C# Guide's lesson quiz.
- Razor and INI code labels in lessons.

### Fixed

- M20's payment example made charge ids with `HashCode.Combine`, which .NET seeds randomly in each run, so the ids never matched the output shown. They now count up from a private field (`ch_00001`, `ch_00002`, ...), the same every run.
- HTML and Razor highlighting dropped text it couldn't read as an attribute, such as the `app.css"]"` in `href="@Assets["app.css"]"`; it now keeps every character.

## [1.19.6] - 2026-12-22

Notes can be written in Markdown, and everything you have earned and written fits in one backup file.

### Added

- **Notes in Markdown**: bold, italic, inline code, fenced code blocks, bullet and numbered lists, quotes, headings and links, with a **Preview** button in the notes box. Notes are untrusted text, so they are parsed into a small tree and built with text nodes only: no HTML ever reaches the page, and links keep only `http`, `https` and `mailto` addresses. Notes written before keep working: plain text and backticks mean the same as before.
- **Download as Markdown** on the Academy home: every note in one `.md` file, lesson by lesson in Academy order, with a link back to each lesson.
- **Back up and Restore** on the home page: one file (`sparkquill.backup/1`) with your XP profile, finished lessons and every Academy note. Restoring merges it with what the browser has (the larger XP, every badge, lab and lesson, newer notes win), so restoring a backup twice changes nothing.
- `sparkquill profile --export FILE` and `--import FILE` read and write the same backup file in the terminal, so progress moves between the site and the terminal both ways.
- `gamify.merge_profiles`, `export_backup` and `check_backup` in Python, and `mergeProfiles` in JavaScript, checked against shared fixtures (`tests/fixtures/gamify.json`, `tests/fixtures/backup.json`).
- ROADMAP: a new v1.20 milestone, "Academy, wider": a data dashboard for practice files of many types, security dashboards as projects, robust-code lessons in every language, more projects in each school, more C# and game projects, and a Linux track. Later milestones move up by one.

## [1.19.5] - 2026-12-22

The Academy can now be searched by everything it says, not only by titles.

### Added

- **Full-text search** on the Academy home: every lesson, reference page and doc, including the names used in their code (`TryParse`, `NotNullWhen`, `summarize`, `EXPLAIN`). Every word must match, and "quoted phrases" match as a whole. Each result links straight to the best-matching section and quotes it with the matches highlighted; a match that is only in code says so. Results show at once from titles and summaries, and switch to the full text as soon as it loads.
- `academy.html?q=...` opens the Academy with a search filled in, and the address follows what you type, so a search can be bookmarked or shared.
- `sparkquill build` writes `academy/search.json` (schema `sparkquill.academy-search/1`): one entry per `##` section, with the prose stripped of Markdown marks and the distinct names in its code blocks. It is fetched only when someone searches (about 2.4 MB, much less compressed).
- `SearchIndexError` (`SQ_SEARCH_INDEX`) in both error toolkits: the build refuses an index over 8 MB, and the web app falls back to titles and summaries if the index doesn't load.
- `render_markdown` returns `sections` (`mdhtml.Section`) and `mdhtml.search_text` strips inline Markdown marks.

## [1.19.4] - 2026-12-22

The Pocket Quest and Sentinel projects get C# console labs: one for each arc written so far.

### Added

- **Pocket Quest: objects first (Arc 1)** (`pocket-quest-objects-first`): 20 steps with the hero, enemies, stats and weapons as lesson L5 leaves them. Private setters and guard clauses, the Try pattern, computed properties, records and `with`, value against reference (a struct copy and a class copy), and `?.` and `??` against a null crash.
- **Pocket Quest: abstractions (Arc 2)** (`pocket-quest-abstractions`): 20 steps with the abstract `Character` base class from L6.1 and L6.2. Why an abstract class can't be created, virtual calls through a `Character` variable, what the variable type hides, type patterns, a `List<Character>` party with LINQ, `protected set`, `base.Describe()`, and a subclass that forgets its abstract member.
- **Sentinel: events and parsing (Arc 1)** (`sentinel-events-and-parsing`): 20 steps with `AuthEvent`, its `TryParse` and `ScanSummary` from S1 and S2. Record equality and `with`, init-only properties, `IPAddress` validation, `Split` with options and ranges, the Try pattern on good and bad lines, format strings, culture and UTC.
- Every output in the three labs is real: captured from a `dotnet script` session with the project's classes loaded. The briefings say how to run the same session at home.
- Lessons L5, L6.2 and S2 and both track pages link to their lab.

### Changed

- 35 terminal labs in all (from 32).

## [1.19.3] - 2026-12-22

Every Academy track now has a lesson quiz, and every written lesson links to its own questions.

### Added

- **Lesson quizzes**: twelve new decks, one per track (`sql-foundations-quiz`, `csharp-guide-quiz` and so on), with 420 multiple-choice questions in all: at least two for each of the 122 written lessons. Most are built from the lesson's own self-check, with the self-check's answer as the explanation; lessons without a self-check got new questions. Each question's category is its lesson's title.
- **Quiz on this lesson**: a link in every written lesson's "Practice in SparkQuill" box that opens the track's quiz with only that lesson's questions selected. Each track's index page links to the whole quiz.
- `quiz` in a track's `_track.md` names its lesson quiz deck; `sparkquill check` refuses a deck id that doesn't exist.
- The play page reads `?category=` and preselects that category.
- Tests: every written lesson has at least two questions, every question belongs to a written lesson, and the right answer isn't usually the longest choice.

### Changed

- 37 decks and 1,170 questions in all (from 25 and 750).

## [1.19.2] - 2026-12-21

The KQL track is complete: K5 to K9 are written, so all ten modules of "KQL threat hunting" are now full lessons. 122 of 219 lessons are written.

### Added

- **K5: SSH on Linux** (k5-ssh-on-linux). What `Syslog` holds, pulling fields out of `sshd` messages with `parse`, `parse-where` and `extract` (and why a capturing group of your own breaks `parse kind=regex`), a brute force on `web-01` that ends in a password login, and the `sudo` that read `/etc/shadow` a minute later, as one timeline. Seven hunts.
- **K6: Hunts into detections** (k6-detections). Six scheduled rules as YAML files in the Microsoft Sentinel format: query frequency and period, one alert per attack, entity mappings, custom details, alert names built from the results, a threshold backed by a distribution query, and suppression. `backtest.py` replays every rule over the two weeks, window by window, and every attack raises exactly the expected alerts.
- **K7: A hunting library** (k7-library). Stored functions with parameters and defaults: a trusted address list, an SSH parser, one authentication view over Entra ID, Windows and Linux in the style of ASIM, and brute force, spray, process tree and beacon hunts built on them; `deploy.py` that creates or updates every function, and tests that check each one's output.
- **K8: Baselines and anomalies** (k8-anomalies). `make-series` and `series_decompose_anomalies()` per source and per account, first-seen detections for countries, logon sources and SSH login methods after a learning period, rarity across devices, and new busy destinations: eight hunts with no names or addresses in them that between them find every attack, and the trap of a baseline that learned an attack.
- **K9: Ship it** (k9-ship-it). An incident report for the whole two weeks where every claim cites one of eight evidence queries, with a check that every citation has a query and every query is cited; the K6 rules and backtest as a detection repository; `build_arm.py`, which turns the rules into one ARM template of `Microsoft.SecurityInsights/alertRules` for deployment with `az deployment group what-if` and `create`; a GitHub Actions workflow that runs the Kusto emulator as a service container, loads the sample data from the v1.18.3 tag and runs every check; and a review checklist for new rules.
- Every module has practice tasks with tested solutions, the full project with a passing `check.sh` against the Kusto emulator, a quick-reference table and a self-check. All quoted output is real.

## [1.19.1] - 2026-12-21

The NoSQL track is complete: N5 to N9 are written, so all ten modules of "NoSQL from the ground up" are now full lessons. 117 of 219 lessons are written.

### Added

- **N5: A data layer in Python** (recipebox). The N1 recipe box as a command-line tool on pymongo and redis-py: one module that owns every query and key, checks every value from outside for its type (so a JSON file can't smuggle in `{"$gt": 0}`), escapes user text before it reaches `$regex`, turns duplicate keys into clear errors, stores dates in UTC, and caches the top-rated list in Redis with cache-aside and invalidation. Seven tests on a fresh database each, and a scripted session.
- **N6: Changing the shape** (recipe-migrations). Schema versions in each document, a migration runner with a lock and checksums, update pipelines that rename, convert units and move ratings into their own collection, a validator that accepts both shapes while a migration runs, and app code that reads every version. Eight tests, including a migration interrupted half-way and run again.
- **N7: A million events** (hunt-at-scale). A million SSH events generated identically every time; nine hunt queries timed and explained before and after; compound indexes in ESR order, partial indexes, reading `explain` (keys and documents examined, `SORT` stages), the bucket pattern with `$merge`, time series collections and TTL indexes, and bulk writes. The benchmark checks every answer, so an index that changes a result fails.
- **N8: Live updates** (alertd). A watcher that follows failed logins with a MongoDB change stream on a one-member replica set and saves its resume token after each change; counting in an idempotent Lua script, so a replay after a crash counts nothing twice; alerts in a Redis stream delivered by a consumer group with `XACK`, `XAUTOCLAIM` for a crashed worker's alerts, and a dead-letter stream; pub/sub for live viewers. Tests crash the watcher and a worker on purpose and check that every alert arrives exactly once.
- **N9: Ship it** (the recipe box, shipped). Settings only from the environment, refused in production when unsafe, with passwords never printed; TLS-only MongoDB and Redis with a development CA; a custom MongoDB role for the app (find, insert and update on one collection), an owner and a backup user; Redis ACLs with the `default` user switched off; `maxmemory` and eviction policies shown filling up a real Redis; `mongodump` backups that are restored into a scratch database and compared after every run; a health check, MongoDB's slow query log and Redis's `SLOWLOG`; and a GitHub Actions workflow on Python 3.12 and 3.14 that starts the same locked-down servers and runs everything.
- Every module has practice tasks with tested solutions, the full project with a passing `check.sh` against real MongoDB 8 and Redis 8, a quick-reference table and a self-check. All quoted output is real.

## [1.19.0] - 2026-12-21

The SQL track is complete: S5 to S9 are written, so all ten modules of "SQL from the ground up" are now full lessons. 112 of 219 lessons are written.

### Added

- **S5: Migrations and a data layer** (libdesk). Numbered migrations with a small runner (`migrate.py`) that applies each one in its own transaction, records it with a SHA-256 checksum and refuses files edited after they ran; a table rebuild for a change `ALTER TABLE` can't make; a Python data layer with parameters, `BEGIN IMMEDIATE` transactions and its own errors; 13 unit tests on a fresh database each; and a scripted desk session.
- **S6: PostgreSQL for an app** (library-pg). The library moved to PostgreSQL with identity columns and `timestamptz`; an owner role and three login roles with only the rights each needs, down to single columns; timeouts per role; row-level security so a member sees only their own loans; `jsonb` preferences with a `CHECK` and a GIN index; and a connection pool. `prove.sh` logs in as every role and shows each allowed action working and every other one refused.
- **S7: A million rows** (shop-at-scale). A million orders and two million order lines generated identically in both engines; ten everyday report queries timed before and after; reading `EXPLAIN QUERY PLAN` and `EXPLAIN ANALYZE`; multi-column, expression, partial and covering indexes; sargable conditions, keyset paging, `NOT EXISTS` and set-based updates; a summary table and a materialized view; fast loading with one transaction, `executemany` and `COPY`. The benchmark hashes every answer, so a fix that changes a result fails.
- **S8: Search a document library** (notesearch). Full-text search over 24 Markdown notes with SQLite FTS5 (external content table, triggers, `bm25()` with column weights, `snippet()`, a trigram index for substrings) and PostgreSQL (a generated `tsvector` column, GIN, `ts_rank()`, `ts_headline()`, `websearch_to_tsquery()`, `pg_trgm` for substrings and typos), with safe handling of whatever the user types and the cases where the two engines give different answers explained.
- **S9: Ship it** (library-release). Consistent backups of a live database (`.backup`, `pg_dump -Fc`) that check themselves, restores that never overwrite and are tested (the restored PostgreSQL database must match the original dump for dump and pass S6's role checks), a deploy script that backs up, migrates and smoke-tests as the app's own role, a test that a failing migration leaves nothing behind, a GitHub Actions workflow with a PostgreSQL service container on PostgreSQL 15 and 19 and Python 3.12 and 3.14, `pg_stat_statements` and the slow-query log, and a production checklist.
- Every module has practice tasks with tested solutions, the full project with a passing `check.sh` (on both engines where both apply), a quick-reference table and a self-check. All quoted output is real.

## [1.18.4] - 2026-12-21

The SQL console: real SQLite in your browser. This finishes "Databases and query languages".

### Added

- **SQL console** (`sql.html`, on the Labs page): write SQL against the shop sample database and see the real result, with no install. It runs SQLite 3.54.1 compiled to WebAssembly, the database lives in the page, and nothing is sent anywhere. Changes you make (`INSERT`, `CREATE TABLE` and so on) stay until you reset the database. A schema panel lists every table with its columns and row count.
- **16 SQL exercises** in the console, from `SELECT` and `WHERE` through `NULL`, `GROUP BY` and `HAVING`, joins and `LEFT JOIN`, `NOT EXISTS`, dates, a self join and a window function. Your answer is checked by running it and the model solution on fresh copies of the database and comparing the rows: column names don't matter, row order only matters where the exercise says so. Each has a hint, a solution to reveal and a link to the matching reference page; solved exercises and drafts are saved in your browser.
- Lessons can link to the console with `/sql-console` (or `/sql-console#<exercise>`); the SQL shelf, the sample database page and S0 now do.
- `SqlConsoleError` (`SQ_SQL_CONSOLE`) in both error toolkits.
- `sparkquill check` validates `web/assets/sql/exercises.json` and runs every model solution on the shop database with Python's `sqlite3`, so a broken exercise fails the build.

### Third-party code

- SparkQuill now ships its first third-party code: **sql.js 1.17.0** (MIT, Copyright (c) 2017 sql.js authors), copied unchanged into `web/assets/vendor/sql.js/` with its `LICENSE.txt` and a `VENDOR.txt` recording the source and SHA-256 hashes (checked by the tests). SQLite itself is public domain. Only `sql.html` loads it.

### Security

- `sql.html` has its own pinned Content Security Policy (`sparkquill.build.SQL_CONSOLE_CSP`): the usual policy plus `'wasm-unsafe-eval'`, which lets the page compile WebAssembly but still blocks JavaScript `eval`. Every other page keeps the old policy, and the build fails if any of them allows `wasm-unsafe-eval`.
- Query results are shown with `textContent` only, and a query that returns more than 100,000 rows is stopped.

## [1.18.3] - 2026-12-21

KQL arrives: the last part of "Databases and query languages", with the Kusto Query Language used by Microsoft Sentinel, Defender XDR, Azure Monitor and Azure Data Explorer, taught through threat hunting.

### Added

- **KQL reference**, a new 27-page shelf. Start here: a glossary, a cheat sheet, how a query reads, where KQL runs (with the free Azure Data Explorer cluster and the Kusto emulator as two free ways to practise), and the sample data. Querying: filtering and the string operators (and why `has` is faster than `contains`), shaping columns, sorting, `take`, `top` and `distinct`, `summarize` and aggregations, dates, times and `bin`, parsing strings (including decoding encoded PowerShell), dynamic values and JSON, joins, `lookup` and `union` (and the `innerunique` trap), `let`, functions and `materialize`, row order with `prev` and `next`, time series and anomalies, and charts. Threat hunting: sign-in attacks, processes and persistence, network activity and beacons, and turning a hunt into a detection rule. Doing it well: fast queries, and safe queries with parameters. How to: query KQL from Python, build an incident timeline, and investigate an IP address. And an errors page with the real messages.
- **A security dataset for KQL** in `datasets/kql/`: two weeks of logs from a made-up company in six tables shaped like the real Sentinel and Defender ones (`SigninLogs`, `SecurityEvent`, `DeviceProcessEvents`, `DeviceNetworkEvents`, `DeviceRegistryEvents`, `Syslog`), with a few attacks hidden in it. Documentation-only IP addresses and `example` domains throughout. Load it into the free cluster with the web UI, or into the emulator with `load_kql.py`.
- Every query on the shelf was run on the Kusto engine against that data, and the output under it is the real output.
- **KQL threat hunting**, a new track in a new KQL school: K0 set up your hunting lab (the free cluster or the emulator, loading the data, first queries, and `kqlcheck`), K1 password spray and brute force, K2 the stolen account (sessions, baselines, impossible travel and a containment list), K3 a server break-in (RDP brute force, the attacker's commands, a new administrator, a scheduled task and a cleared log, as one timeline), and K4 from phishing to beacon (a macro document, decoded PowerShell, the process tree, a Run key and a beacon found from its timing). K5 to K9 are outlined. Every investigation ships its hunts as `.kql` files with the expected output and a `check.sh`.
- **KQL Fundamentals** deck: 36 questions, including four where you type the query. Typed questions can now use `kql` as their language.

### Changed

- 107 of 219 track lessons are written (was 102 of 209).

## [1.18.2] - 2026-12-21

NoSQL arrives: the second part of "Databases and query languages", with MongoDB for document databases and Redis for key-value stores. KQL follows next.

### Added

- **NoSQL reference**, a new 27-page shelf. Start here: a glossary, a cheat sheet for `mongosh` and `redis-cli`, the kinds of NoSQL (document, key-value, wide-column, graph) and when to choose which, versions, licences and tools, and the shop sample database as MongoDB documents. MongoDB: documents and BSON types, `find` and the query operators, projection, sorting and keyset paging, insert, update, delete and upserts, arrays and embedded documents, the aggregation pipeline, `$lookup` and `$unwind`, indexes and `explain`, schema design (embed or reference), schema validation, and transactions and write concern. Redis: the basics, every core data type, caching patterns, counters and rate limits, and streams and pub/sub. Safety: NoSQL injection (operator and regex injection, with a vulnerable and a fixed Python program) and securing MongoDB and Redis. How to: query MongoDB from Python, import and export, and cache with Redis from Python. And an errors page with the real messages.
- Every example on the shelf was run on **MongoDB 8 and Redis 8**, and the output under it is the real output. The shop database holds the same customers, products and orders as the SQL shelf, so the totals match.
- **NoSQL from the ground up**, a new track in a new NoSQL school: N0 setup (MongoDB and Redis in Docker, `mongosh` and `redis-cli` made comfortable), N1 a recipe box (documents, queries, updates, arrays and indexes), N2 the shop's sales report (aggregation pipelines for monthly revenue, top customers and product shares, matching the SQL track's answers), N3 a game's leaderboard and sessions (sorted sets, hashes with expiry, a rate limiter and an atomic match result in Redis), and N4 hunting in an SSH log (a generated log with documentation-only addresses and five detections written as aggregation pipelines). N5 to N9 are outlined. Every project ships its scripts and a `check.sh` that rebuilds the data and checks the answers.
- **NoSQL Fundamentals** deck: 35 questions, including four where you type the command.

### Changed

- 102 of 209 track lessons are written (was 97 of 199).
- The SQL shelf's introduction no longer describes "thinking in sets" as a page for programmers.

## [1.18.1] - 2026-12-21

Every lesson and reference page now stands on its own: nothing assumes you already know Python, C# or another language.

### Changed

- The "compared with Python" boxes (84 of them across the C# reference, the C# Guide, Pocket Quest, Sentinel, ASP.NET, JavaScript, the web reference and the SQL reference) are gone. Each one became a plain note, tip or pitfall that keeps the useful fact, or was removed when it only made sense to someone who knew Python.
- Lessons no longer explain ideas as "like C#'s…" or "as in Python", and tables no longer have a Python column (C# types, the Pocket Quest project files, access modifiers). The SQL "thinking in sets" page shows the loop as plain pseudocode instead of C#.
- Track introductions for Python, Rust, C and SQL no longer start with "Coming from C#?" tips. The Rust and C comparison pages are kept for readers who want them, retitled as optional, and no longer listed as a first step.
- JavaScript and Python projects no longer describe themselves as the twin of a C# Guide module, and the Python Expense Tracker no longer asks you to compare it with the C# one.
- The HTML forms project (H5) stands alone: the form now submits to a thanks page you write yourself, instead of needing the ASP.NET track's API.
- The authoring guide has a new "Write for someone new" section, the `[!PYTHON]` and `[!RUST]` callouts are no longer documented, and a test fails if one comes back.

## [1.18.0] - 2026-12-21

SQL arrives: the first part of "Databases and query languages", with a reference shelf, a new track and a quiz deck. NoSQL and KQL follow in the next releases.

### Added

- **SQL reference**, a new 29-page shelf. Start here: a glossary, a syntax cheat sheet, dialects and versions, thinking in sets, and the shop sample database with its scripts for both engines. Querying: SELECT and WHERE, sorting and keyset paging, NULL, aggregates and GROUP BY, joins, subqueries and recursive CTEs, window functions, set operations, and functions and expressions. Changing data and schema: insert, update, delete and upserts, transactions, tables, types and constraints, schema design, indexes and query plans, views and triggers, and JSON. Databases and safety: SQL injection and parameters, SQLite, PostgreSQL, and migrations and backups. How to: import and export CSV, find slow queries, and query from code. And an errors page that decodes the messages you'll meet.
- Every SQL example on the shelf runs against the shop database on **both SQLite and PostgreSQL** (unless the page says it's for one of them), and the output under it is the real output. Where the engines disagree (`LIKE` and case, integer casts, dates, double-quoted strings, errors inside transactions), the page shows both results.
- **SQL injection and parameters** has a complete lookup program in Python (`sqlite3` and psycopg), C# (Microsoft.Data.Sqlite), Rust (rusqlite) and C (the SQLite C API), each one run against the attack input.
- **SQL from the ground up**, a new track in a new SQL school: S0 setup (SQLite, PostgreSQL, `sqlite3` and `psql` made comfortable), S1 a library catalogue (tables, keys and constraints, SELECT, UPDATE and DELETE), S2 members and loans (joins, LEFT JOIN, GROUP BY and HAVING, dates, CTEs, and a checkout that can't lend a book that's out), S3 the monthly sales report (months, CASE, running totals, rankings and shares with window functions, CSV output), and S4 hunting in an SSH log (a generated log with documentation-only addresses, detection rules, time buckets, `LAG`, a correlated subquery that finds the login after the brute force, an index and a view). S5 to S9 are outlined. Every project ships `.sql` files and a `check.sh` that rebuilds the database and checks the answers.
- **SQL Fundamentals** deck: 35 questions, including six where you type the query or the shell command.
- SQL and KQL syntax highlighting in lessons.

### Changed

- 97 of 199 track lessons are written (was 92 of 189).
- ROADMAP: v1.18 is in progress. The SQL reference, the first SQL lessons and the SQL deck are done; a SQL console lab in the browser needs a decision first, because it would mean shipping SQLite compiled to WebAssembly, the site's first third-party code.

## [1.17.0] - 2026-12-21

Twelve more lessons: the rest of Part 4 of the C# Guide, three ASP.NET modules, and the next HTML, JavaScript and Pocket Quest lessons.

### Added

- **C# Guide M19 iterators**: `foreach` under the hood, `yield return`, lazy pipelines, argument checks that run on time, `finally` in iterators, `Chunk` and `Zip`, and the multiple-enumeration trap. Project: LogStream, which filters a 5-million-line log in 49 MB where `ReadAllLines` runs out of memory.
- **C# Guide M20 exceptions**: the hierarchy, `when` filters, `throw` versus `throw ex`, custom exceptions, `finally` and `using`, and the Result pattern for expected failures. Project: an order processor with retries and a clean crash for real bugs.
- **C# Guide M21 files, streams and JSON**: `File`, `Path` and streams, `IDisposable`, CSV done properly (and CSV injection), System.Text.Json with options, attributes and source generation, and crash-safe saves. Project: a journal app.
- **C# Guide M22 dates, times and time zones**: `DateTime` versus `DateTimeOffset`, `DateOnly` and `TimeOnly`, `TimeSpan` and month-end arithmetic, culture-safe parsing and formatting, IANA time zones, times that don't exist or happen twice, `Stopwatch` and `TimeProvider`. Project: a meeting planner that catches the week when Europe and the USA are out of step.
- **C# Guide M23 async and await**: what `await` does, `Task` and `ValueTask`, `WhenAll` and `WhenAny`, throttling, cancellation, async streams, `Channel<T>`, and the classic pitfalls. Project: a parallel downloader with a concurrency limit, retries with backoff, progress and clean Ctrl+C, against a fake HTTP server so it works offline.
- **ASP.NET A9 relationships, queries and performance**: one-to-many and many-to-many, `Include` versus projection, keyset pagination, the N+1 problem shown with a query-count header (26 queries against 1), indexes, reading EF Core's SQL, and optimistic concurrency. Project: a Library API whose loans stay correct when two requests race.
- **ASP.NET A10 caching and performance**: measuring with a small load tester and percentiles, `HybridCache` (with stampede protection: 50 simultaneous requests, one query), output caching, tag-based invalidation and response compression, with real before-and-after numbers.
- **ASP.NET A11 authentication**: cookies versus tokens, password hashing, ASP.NET Core Identity with lockout, JWTs (signed, not encrypted), validation settings that matter, and refresh tokens with rotation and reuse detection. Project: a Books API with register, login, refresh and protected writes.
- **HTML H4 tables** (captions, header scope, merged cells, numbers, scrolling on phones; project: a league table) and **H5 forms and inputs** (GET and POST, labels, every input type, fieldsets, validation, `autocomplete`; project: a registration form that posts to the A3 API).
- **JavaScript J4 operators and expressions**: integer maths, `&&` and `||` returning values, `??` versus `||`, `?.`, logical assignment, comparison traps and the `Math` object. Project: the change maker from C# M4, in integer cents.
- **Pocket Quest L6 part 2, virtual and override**: one `Describe()` on `Character`, overridden by heroes and enemies, `base.Describe()`, `ToString()`, polymorphism over a `List<Character>`, the CS0114 hiding trap, and an abstract `RollAttack()`.
- Every C# example was run on .NET 10 and every project built and run (the ASP.NET ones with EF Core 10 and real `curl` requests); every JavaScript example was run in Node. Quoted output is real.

### Changed

- 92 of 189 track lessons are written (was 80).
- ROADMAP: v1.17 is done. Its other items (per-track quiz decks, C# code labs, Markdown notes, lesson search) and the remaining outlines move to a new v1.19 "Academy, more"; v1.18 is still Databases and query languages, and later milestones move up by one (Offline and installable is now v1.24).

## [1.16.0] - 2026-12-21

The C track is complete: C5 to C9 are written.

### Added

- **C5 `minish`**, a tiny Unix shell: `fork`, `execvp` and `waitpid`, exit statuses, a tested parser for quotes, `$VARIABLES` and `$?`, the `cd`, `exit` and `export` built-ins, redirection with `dup2`, pipelines of any length (and the hang you get from one unclosed pipe end), Ctrl+C with `sigaction`, and why `system()` with user input is command injection.
- **C6 `portcheck`**, a TCP port checker for your own machines: `getaddrinfo`, open, closed and filtered ports, non-blocking connects with `poll` and `SO_ERROR`, up to 1,024 connections in flight from one thread, sanitised service banners, `SIGPIPE`, and a private-address guard (`--i-own-this` for anything else). The Rust track's R5 builds the same tool with threads, for comparison.
- **C7 `bmpfilter`**, an image filter: the BMP format byte by byte, little-endian reads, why `fread` into a struct breaks, overflow-proof bounds checks before any allocation, greyscale, brightness, blur, flip and mirror filters, and a libFuzzer harness that runs 10 million inputs a minute (and finds a deliberately removed check almost at once).
- **C8 an arena allocator**: what `malloc` costs, alignment with `alignof` and `max_align_t`, blocks that never move, ASan poisoning with redzones so overflows inside the arena are still caught, and an honest benchmark (2.9 times faster than `malloc` once reset keeps its blocks; 1.1 times before).
- **C9 Ship it**: every C tool in one CMake project with CTest, `compile_commands.json`, clang-tidy and clang-format, hardening flags checked with `checksec`, GitHub Actions on Linux (GCC and Clang) and macOS with sanitizer, Valgrind, lint and fuzz jobs, a man page, install rules, and tag-triggered release archives with checksums.
- Every project builds warning-free with GCC 14 and Clang, and its tests pass under ASan, UBSan and Valgrind; quoted output is real.

### Changed

- 80 of 189 track lessons are written (was 75).
- ROADMAP: v1.16 "C, continued" is done, and a new v1.18 "Databases and query languages" plans SQL, NoSQL and KQL references, lessons and decks; later milestones move up by one (Offline and installable is now v1.23).

### Fixed

- Bugs the stricter C9 builds found in earlier C lessons: `logwatch` called `qsort` with a null array when a log had no logins (undefined behaviour), and the C6 address check broke at `-O2` because of a strict-aliasing violation (its tests now also run optimised).

## [1.15.0] - 2026-12-21

The Rust tools track is complete: R5 to R9 are written.

### Added

- **R5 `portprobe`**, a TCP port checker for your own machines: `std::net` and connection timeouts, open, closed and filtered ports, a worker pool of threads fed by a channel (with an atomic-index alternative), scoped threads, and why the compiler rejects a data race. It refuses public addresses unless you say `--i-own-this`.
- **R6 `uptime`**, a website checker: async Rust with tokio, one shared reqwest client, `JoinSet` with a `Semaphore`, a timeout around each whole request, a TOML site list, p50 and p95, JSON output and a Ctrl+C-aware watch mode. Tests run against tiny local HTTP servers.
- **R7 `tripwire`**, a file integrity monitor: streaming SHA-256 with sha2, a versioned JSON baseline, `BTreeMap` diffs, globset ignore rules, rayon (with a measured speed-up), and where to keep a baseline an attacker can't edit.
- **R8 notes API** with axum and SQLite: extractors, shared state, `spawn_blocking`, parameterised SQL, an error enum that becomes JSON responses, API-key middleware with a constant-time comparison, graceful shutdown, and tests that call the router with `oneshot`.
- **R9 Ship it**: R4's `seek` with doc tests, lints in `Cargo.toml`, a release profile, CI on Linux, macOS and Windows with an MSRV job and `cargo audit`, and a tag-triggered release that builds five platforms, writes checksums and publishes to crates.io with trusted publishing.
- Every project solution passes its tests and `cargo clippy --all-targets -- -D warnings`; quoted output is real (network examples use local servers).

### Changed

- 75 of 189 track lessons are written (was 70).
- ROADMAP: v1.15 is "Rust, continued" and v1.16 "C, continued"; later milestones move up by two (Academy, next is now v1.17 and Offline and installable v1.22).

## [1.14.0] - 2026-12-21

C arrives: a reference shelf, a track of real tools, and a quiz deck. Stage 4 of "continue C#, then Python, then Rust and C".

### Added

- **C reference** (`academy/c-reference/`, a new shelf with its own card on the Academy home), 27 pages:
  - Start here: a glossary, a syntax cheat sheet, standards and compilers (C17 and C23, GCC and Clang), and C for C#, Python and Rust developers.
  - Language: types and variables; operators and control flow; functions; arrays and strings; pointers; structs, unions and enums; dynamic memory; the preprocessor; headers and multiple files; undefined behaviour; bit manipulation.
  - Standard library: a tour of the headers; stdio and files; `string.h` in practice; errors and `errno`; POSIX files and processes (descriptors, `stat`, directories, `fork`/`exec`/`wait`, pipes, signals).
  - Tools and safety: compiler flags, Make and CMake; debugging with AddressSanitizer, UBSan, Valgrind and gdb/lldb (with real reports) and fuzzing; secure C (the bug classes attackers look for, safe replacements, and hardening flags).
  - How to: write a command-line tool; C and Rust (calling each from the other, with working examples); test C code (a one-header test framework, sanitizers in tests, CI). Troubleshooting: warnings, linker errors and crashes, with the real messages.
- **C from the ground up** track (a new C school on the Academy home): C0 Set up your workshop, C1 `hexview` (a hex viewer whose output matches `hexdump -C`), C2 `wordfreq` (a word counter on your own hash table), C3 `strbuf` (a growable string library with tests, a Makefile and Valgrind) and C4 `logwatch` (an SSH password-guessing spotter that parses untrusted log lines safely) are written, each with practice, a full project solution with tests, a quick-reference table and a self-check. C5–C9 are outlined (a tiny shell, a TCP port checker, an image filter, an arena allocator, ship it).
- **C Fundamentals** quiz deck (`c-lang`, 33 questions): types and `printf`, pointers, arrays and strings, memory, structs, macros, bits, undefined behaviour, tools and security, with typed compiler and Valgrind commands. Every "what does this print" answer was checked by compiling and running it.
- A CMake label for code blocks.
- Every C example on the shelf and in the track compiles with GCC 14 and `-Wall -Wextra` (123 standalone blocks, plus the multi-file projects), and every project solution builds without warnings under GCC and Clang, passes its tests under AddressSanitizer and UBSan, and is clean under Valgrind. Sample output in the pages is real.

### Changed

- The Rust shelf's "Unsafe and FFI" page links to the new C and Rust page.
- 70 of 189 track lessons are written (was 65 of 179).
- 22 decks and 644 questions in total.

## [1.13.0] - 2026-12-21

Rust arrives: a reference shelf, a track of real tools, and a quiz deck. Stage 3 of "continue C#, then Python, then Rust and C".

### Added

- **Rust reference** (`academy/rust-reference/`, a new shelf with its own card on the Academy home), 36 pages:
  - Start here: a glossary, a syntax cheat sheet, versions, editions and toolchains (with what each release from 1.85 to 1.100 added), and Rust for C# and Python developers.
  - Language: variables and types; functions and control flow; ownership and borrowing; lifetimes; structs, enums and methods; pattern matching; traits and generics; error handling; closures and iterators; collections; strings; modules and crates; smart pointers; threads; async; macros; unsafe and FFI; testing.
  - Standard library and tools: a tour of `std`; files, I/O and paths; processes and the environment; Cargo; Clippy, rustfmt and docs.
  - Crates: a map of the most useful crates by job, then serde, clap, tokio and reqwest, and anyhow and thiserror.
  - How to: build a command-line tool; publish a crate (with trusted publishing); cross-compile and release binaries. Troubleshooting: the compiler errors you'll meet most, with the real messages.
- **Rust tools** track (a new Rust school on the Academy home): R0 Set up your workshop, R1 `tally` (a word counter), R2 `todo` (a task list with clap, serde, thiserror and anyhow), R3 `authscan` (an SSH brute-force and suspicious-login detector) and R4 `seek` (your own grep, with CLI tests) are written, each with practice, a full project solution with tests, a quick-reference table and a self-check. R5–R9 are outlined (port checker, website checker, file integrity monitor, notes API, ship it).
- **Rust Fundamentals** quiz deck (`rust`, 33 questions): ownership, borrowing, Option and Result, matching, traits, iterators, threads, async and Cargo, with typed Cargo commands. Every "what does this print" and "what does the compiler say" answer was checked against the compiler.
- Syntax highlighting for C (`c`, `h`), and labels for TOML and Makefile code blocks.
- Every example on the Rust shelf (141 blocks) compiles on Rust 1.100 with the 2024 edition, and every project solution builds, passes its tests and is clean under `cargo clippy -- -D warnings`. Sample output in the lessons is real.

### Changed

- 65 of 179 track lessons are written (was 60 of 169).
- 21 decks and 611 questions in total.

## [1.12.0] - 2026-12-21

More Python: the rest of the Python projects track. Stage 2 of "continue C#, then Python, then Rust and C".

### Added

- **Python projects P4–P9**, written from their outlines:
  - P4 Weather CLI: `requests` against the free Open-Meteo forecast and geocoding APIs, a file cache with a time limit, settings from environment variables, and a Rich table.
  - P5 Expense tracker: SQLite with money stored in cents, CSV import that skips duplicates, auto-categories by whole words, monthly reports and export.
  - P6 Web scraper: a polite scraper (robots.txt, a delay between requests, retries that honour `Retry-After`) with `httpx` and Beautiful Soup, saving to CSV and JSON.
  - P7 Tasks API: FastAPI with Pydantic models, SQLite, an API key checked in constant time, partial updates with PATCH, and tests with `TestClient`.
  - P8 Daily report: pandas summaries sent as a plain text and HTML email with a CSV attachment, SMTP settings from the environment, a dry-run mode, a rotating log and a schedule.
  - P9 Ship it: package the P2 folder organizer with a `src` layout, ruff, strict mypy, pytest with coverage, a GitHub Actions test matrix and a release workflow that publishes to PyPI with trusted publishing.
- Every solution was run on Python 3.13 and its tests pass; the sample output in each lesson is real.

### Changed

- 60 of 169 track lessons are written (was 54).
- The Python reference's packaging page uses `actions/checkout@v7` and `astral-sh/setup-uv@v7`.

### Fixed

- `sparkquill check` no longer flags a `style="…"` that appears inside a code sample as an inline style attribute; it now checks real tags only.

## [1.11.0] - 2026-12-21

More C#: seven Academy lessons written out from outlines. Stage 1 of "continue C#, then Python, then Rust and C".

### Added

- **C# Guide, Part 3 (collections and functional C#)**: M15 Generics (project: a generic repository for books, members and loans), M16 Collections (a library system with waitlist queues and set queries), M17 Delegates, lambdas and events (stock price alerts with lambda rules and disposable subscriptions) and M18 LINQ (sales analytics: 12 business questions over 200 seeded orders). Each has explanations, hints, practice with hidden solutions, a full project solution with its real output, a quick-reference table and a self-check.
- **ASP.NET Core**: A6 Error handling and ProblemDetails (an Order API mapping domain exceptions to 404/409/422 with `IExceptionHandler`, and no leaked secrets on 500), A7 Logging, health checks and observability (structured and JSON logs, `[LoggerMessage]`, liveness and readiness checks, metrics, OpenTelemetry) and A8 EF Core basics (the Books API on SQLite with migrations, seeding, paging, search and a unique ISBN index).
- Every project solution compiles with no warnings and was run; the three API projects were tested with curl, and the responses shown in the lessons are the real ones.

### Changed

- 54 of 169 track lessons are written (was 47).

## [1.10.0] - 2026-12-21

A Python reference and a Python projects track. Stage 4 of the Academy expansion, and the last one.

### Added

- **Python reference** (`academy/python-reference/`, a new shelf with its own card on the Academy home), 32 pages:
  - Start here: a glossary, a syntax cheat sheet, every built-in function, and what each Python version from 3.10 to 3.15 added.
  - Language: strings and f-strings; lists, tuples and slicing; dicts and sets; comprehensions and generators; functions and arguments; classes and dataclasses; exceptions; type hints; modules, packages and virtual environments (pip and uv).
  - Standard library: a tour of the batteries by job; pathlib and files; collections and itertools; dates, times and time zones; JSON, CSV and SQLite; regular expressions; os, sys, subprocess and shutil; argparse and logging; asyncio; HTTP with urllib.
  - Libraries: a map of the most useful packages from PyPI by job, then requests and httpx, pytest, FastAPI and pandas in depth.
  - How to: build a command-line tool; automate file chores; package and publish a project; schedule a script (cron, launchd, Task Scheduler).
- **Python projects** track (a new Python school on the Academy home): P0 Set up your workshop, P1 Password generator CLI, P2 Downloads folder organizer (dry run, no overwrites, undo log) and P3 Security log analyzer (brute-force burst detection) are written, each with practice, a full project solution with tests, a quick-reference table and a self-check. P4–P9 are outlined.
- A **PyPI** link in the main menu, next to GitHub, on every page (it goes to https://pypi.org/project/sparkquill/).
- Every "Try it" example, and every project solution with its tests, was run on Python 3.13; library examples were run against current releases (requests, httpx, pytest, FastAPI, pandas 3, Pydantic, Rich, Typer).

### Changed

- 47 of 169 track lessons are written (was 43 of 159).

### Fixed

- In lessons, a numbered or bulleted list written straight after a line of text (as in most project briefs: "It prints three sections:" then "1. …") ran together into one paragraph. It now renders as a real list, as in other Markdown tools. Fifteen existing lessons look better for it; the docs renderer is unchanged.

## [1.9.0] - 2026-12-20

A JavaScript, HTML and CSS reference. Stage 3 of the Academy expansion.

### Added

- **JavaScript, HTML and CSS reference** (`academy/web-reference/`, a new shelf with its own card on the Academy home), 31 pages:
  - Start here: a web glossary of about 90 terms, and one-page cheat sheets for JavaScript, HTML and CSS.
  - JavaScript: values, types and equality; strings and `Intl` formatting; arrays; objects and classes; functions, scope and closures; modules; promises and async/await; errors and debugging; the DOM; events; fetch, JSON and APIs; storage.
  - HTML: semantic HTML and page structure; forms; an accessibility checklist.
  - CSS: selectors, the cascade and specificity; the box model and sizing; flexbox; grid; responsive design and container queries; custom properties and theming; transitions and animations.
  - How to: center anything; build a form with validation; fetch data and render a list; add a dark mode toggle; debug in DevTools.
- 40 runnable examples on these pages: press Run (or Edit, then Run) to try them in the sandbox. Every one was run in Chrome with no errors.

## [1.8.0] - 2026-12-20

More C#: eight Academy lessons written out from outlines. Stage 2 of the Academy expansion.

### Added

- **C# Guide, Part 2 (object-oriented C#)**: M9 Classes and objects, M10 Properties and encapsulation, M11 Structs, records and enums, M12 Null safety, M13 Inheritance and polymorphism, and M14 Interfaces. Each lesson has explanations, hints, practice exercises with hidden solutions, a project (Grade book 2.0, Bank account, Inventory system, Contacts lookup, Shape studio, Notification center) with step-by-step hints and a full solution, a quick-reference table and self-check questions.
- **ASP.NET Core**: A4 Dependency injection and configuration (refactoring the Books API behind `IBookRepository` with validated options) and A5 Middleware and the request pipeline (a request inspector with correlation IDs, timing and ProblemDetails errors).
- Every project solution compiles with no warnings, and the two API projects were run and tested with curl.

### Changed

- 43 of 159 track lessons are written (was 35).

### Fixed

- The shared XP test fixture (`tests/fixtures/gamify.json`) included a quiz with an invalid date, which counts as "today", so `make_fixtures.py --check` and the Python and JavaScript XP tests failed on any day other than the one the fixture was made. That case now has its own date-independent tests.

## [1.7.0] - 2026-12-20

The C# and .NET reference, much bigger: terms, syntax and how-to. Stage 1 of the Academy expansion (C# lessons, a web reference and a Python track follow).

### Added

- **C# and .NET reference: 29 new pages** (49 in all), grouped into Start here, Basics, Control flow and patterns, Types and objects, Collections and LINQ, Robustness, .NET platform, How to and Troubleshooting:
  - Start here: a **glossary** of about 130 terms, a one-page **syntax cheat sheet**, every **keyword** with a one-line meaning, and **C# and .NET versions** (what each version added, up to C# 15 and .NET 11).
  - Language: methods and parameters, tuples and deconstruction, namespaces and usings, iterators and `yield`, C# 15 **union types and closed hierarchies**, extension members (including C# 14 extension blocks and C# 15 extension indexers), operator overloading and indexers, attributes and reflection, regular expressions.
  - .NET platform: NuGet and project files, dependency injection, configuration and options, logging, HttpClient, EF Core, unit testing with xUnit, minimal APIs, background services and timers.
  - How to: read console input, read and write CSV, call a REST API, build a console menu app, build a command-line tool, publish an app, debug a program.
- **Reference shelves**: besides `academy/reference/`, the Academy accepts `<lang>-reference/` folders (for the web and Python references to come). Each shelf has a `_shelf.md` with a title, summary, order and intro, its own card on the Academy home and its own index page.
- `sparkquill academy reference` lists a shelf's pages, and `sparkquill academy` lists the shelves after the tracks.
- `academy.Shelf`, `Academy.shelves` and `Academy.shelf(id)`.

### Changed

- The C# reference pages are renumbered into groups. Slugs are unchanged, so page addresses, progress and notes all carry over.
- `Academy(tracks, docs, reference)` is now `Academy(tracks, docs, shelves)`. `Academy.reference` still returns the C# shelf's pages.
- `academy/index.json` lists reference pages under `shelves` (one entry per shelf) instead of `reference`.

## [1.6.0] - 2026-12-20

The Academy: the CodingAcademy lesson tracks move into SparkQuill, so lessons, quizzes and labs live on one site.

### Added

- **Academy** (`academy.html`, new in the main menu): six lesson tracks in two schools. C# and .NET: The C# Guide, Pocket Quest, Sentinel (a security log analyzer) and ASP.NET Core. Web: JavaScript and HTML & CSS. Plus the 20-page C# reference and five Academy docs: 184 pages in all, with 35 lessons written and 124 outlines. Moved from the CodingAcademy Blazor app with their slugs unchanged.
- Lesson pages are built as plain HTML: an "On this page" list, callouts (`> [!TIP]`, `[!PITFALL]`, `[!PYTHON]` and more), click-to-reveal hints and solutions, highlighted code with Copy buttons, and previous/next links. They work without JavaScript.
- **Runnable examples**: `js run` and `html run` blocks get Run and Edit buttons, console output and a resizable live preview. Code runs in `runner.html`, a sandboxed frame with no network and no access to the site or your data.
- **Practice in SparkQuill**: lessons and tracks list the quiz decks and Terminal Labs that test them (`decks:` and `labs:` in front matter). 54 lessons and every track are linked.
- **Progress and notes**: Mark as done (10 XP the first time, plus the *Class is in* and *Bookworm* badges), notes on every page, progress bars on track cards and pages, search across every lesson, and notes export and import on the Academy home. All kept in the browser.
- `sparkquill academy [TRACK]` lists the tracks, or one track's lessons.
- `sparkquill.academy` (load, check and render the Academy), `sparkquill.highlight` (build-time syntax highlighting), `gamify.record_lesson()`, and `LessonValidationError` with the new code `SQ_LESSON_INVALID`, in Python and the web app.

### Deprecated

- `sparkquill convert` and `sparkquill.legacy` (converting old CCNA_STUDY and QuizModel files). All 308 old questions are already in `decks/`. They still work in 1.x, with a notice, and will be removed in 2.0.

### Changed

- Main menu: Home, Quizzes, Labs, **Academy**, Python API, GitHub. The home page has an Academy card and a lessons count, and About describes the Academy.
- `sparkquill check` and `build` check every Academy file and every generated page: front matter keys, file names, deck and lab ids, links between lessons, and each page's CSP and links. `runner.html` is the one page allowed inline code, and only with the exact policy in `build.RUNNER_CSP`.
- `mdhtml.render_markdown()` takes `extended=True` for the Academy syntax and `resolve_link` for links between lessons, and reports problems in `Rendered.problems`. The Python API page renders exactly as before.
- The XP profile has a `lessons` list. Older profiles load unchanged.

## [1.5.1] - 2026-12-20

### Fixed

- Python API page: long code lines (mostly the `# comments` at the end of examples) were cut off at the edge of their box. Code now wraps inside the panel, and the page uses more of a wide screen.
- Python API page: inline code no longer has a green background behind its green text, which made it glow too much. It has a thin outline instead.

## [1.5.0] - 2026-12-20

Cisco networking labs for CCNA and CCNP, and the Python reference on the website.

### Added

- **Cisco IOS labs**: a new lab platform and shell (`"platform": "cisco", "shell": "ios"`). The prompt follows IOS modes (`R1>`, `R1#`, `R1(config)#`, `R1(config-if)#`, sub-interfaces, ranges, router, line, VLAN, ACL, DHCP pool and route-map modes). Every IOS lab understands `enable`, `disable`, `configure terminal`, `end`, `exit` and the sub-mode commands; global commands work from sub-modes, `do` runs EXEC commands from config mode, `hostname` renames the prompt, and unknown input gets IOS's own `% Invalid input detected at '^' marker.`
- **10 Cisco labs** (32 labs in total). CCNA: Cisco IOS first steps, VLANs and trunks, spanning tree, router-on-a-stick and DHCP, single-area OSPF, troubleshooting a down branch, SSH and access lists. CCNP: multi-area OSPF, eBGP to two providers, EtherChannel and HSRP. All but the first are timed.
- **Python API page** (`api.html`) with a contents list you can filter and copy buttons on every example. It is `docs/PYTHON.md`, rendered when the site is built, so it never drifts from the docs.
- `sparkquill.mdhtml`: a small Markdown renderer that escapes everything and keeps only safe links. `build.render_api_page()` fills the page; `check_project` makes sure the page keeps its two slots.
- `labs.ios_navigate()` and `labs.IOS_SUBMODES`, shared with the web app through the lab fixtures.

### Changed

- Main menu: Home, Quizzes, Labs, **Python API**, GitHub. The home page has a Python API card too.
- README and About now say SparkQuill is built on the QuizModel project, which included study notes for networking.
- `labs.not_found()` takes optional `mode` and `pad` for IOS.

## [1.4.1] - 2026-12-20

A clearer site: one menu on every page, a real home page, and quizzes on their own page.

### Added

- **Main menu** on every page: Home, Quizzes, Labs and GitHub (the project repository). On phones it folds into a Menu button (Escape closes it); without JavaScript the links simply stay visible.
- **Home page**: site stats, three ways in (Quizzes, Labs, Build a deck), your operator profile (rank, XP, badges, streak) and the last five quiz and lab runs to pick up again.
- **Quizzes page** (`quizzes.html`): the deck library with search, tag filters and your own decks.
- Footer links to About, the deck builder, the changelog and the issue tracker.
- `tests/test_site_nav.py` checks that every page has the same menu with the right page marked as current.

### Changed

- Builder and About moved out of the main menu: the builder is on the home page, the Quizzes page ("+ New deck") and the footer; About is in the footer. The quiz runner and builder mark Quizzes as the current section.
- "Back to library" links now go to the home page or the Quizzes page.

## [1.4.0] - 2026-12-20

Code labs and XP: practise Python, C# and Rust in simulated consoles, run Linux and macOS admin and scheduling labs, and earn XP, ranks and badges.

### Added

- **Language consoles in the Terminal Lab**: labs can run in a Python (`>>>`), C# (`>`, like `csi` or `dotnet script`) or Rust (`>>`, like `evcxr`) console, with `"platform": "any"`. Unknown names get each language's own error (`NameError`, `CS0103`, `E0425`).
- **15 new labs** (22 in total):
  - Python: REPL first steps, log and data drills, the analyst's standard library (hashlib, base64, ipaddress, re, json)
  - C#: interactive first steps, LINQ drills, building an app with the dotnet CLI
  - Rust: vectors, strings and iterators in evcxr, building a project with cargo
  - Linux: pipes and text tools, users, groups and permissions, a "site is down" service and disk drill, cron jobs and systemd timers
  - Windows: Task Scheduler from PowerShell (hunt a malicious task, then create a backup task)
  - macOS: launchd agents and daemons, scripting the Mac (osascript, defaults, mdfind, pbcopy, shortcuts)
- **XP, ranks, badges and streaks.** Labs earn XP per objective with bonuses for clearing, no hints, no wrong commands and beating half the clock; quizzes earn XP per correct answer. Seven ranks (Newbie to Root), eleven badges and a daily streak. The site shows an operator profile on the Terminal Lab page and an XP panel after every lab and quiz. `src/sparkquill/gamify.py` and `web/assets/js/core/gamify.js` score identically (shared fixtures).
- `sparkquill profile [--json] [--reset]`, and `--no-xp` on `play` and `lab`. The terminal profile lives in `~/.sparkquill/profile.json` (or `$SPARKQUILL_HOME`); a damaged file only warns.
- Lab results include `timed` and `misses` (lines the lab did not recognise), shown as "wrong commands" in the report.

### Changed

- ROADMAP: v1.4 shipped; the next lab milestone is v1.5 and later milestones moved up one.

## [1.3.0] - 2026-12-20

Terminal Lab: practise the command line in a simulated shell, and learn before you answer.

### Added

- **Terminal Lab** (`terminal.html` and `sparkquill lab`). A lab is a simulated bash, zsh, CMD or PowerShell session: read a short briefing, then complete objectives by typing real commands. Outputs are written in the lab file, so nothing runs on your machine. Hints, command history (Up/Down), a lab timer with a one-minute warning, pause and resume, best times, and a report that shows the answer to anything you missed.
- Seven labs in the new `labs/` folder: three untimed basics labs (Bash, CMD, PowerShell) and four timed triage labs (Linux incident triage, macOS persistence hunt, Windows CMD triage, Windows PowerShell triage).
- A new lab format, `sparkquill.lab/1` (`schema/lab.schema.json`), validated the same way in Python and JavaScript, with shared fixtures. `sparkquill labs` lists labs; `validate`, `check` and `build` cover them; the site gets `labs/index.json`.
- **Lessons before questions**: an optional `lesson` on any question, shown as a briefing before it. Turn it off with "Lesson before each question" or `sparkquill play --no-lessons`.
- **Timed challenges**: an optional `timeLimit` (5–900 seconds) on any question. With "Timed challenge" on (or in `sparkquill play`, unless `--no-timer`), a countdown runs and a late answer counts as wrong and is marked "time ran out". The builder and CSV (`lesson`, `time_limit` columns) support both fields.
- Four decks (44 questions) with lessons and timers: System recon on Linux, macOS and Windows (finding processes, connections, logins, persistence and logs from the command line), and Shells and their use cases (bash, zsh, CMD, PowerShell).
- Error codes `SQ_LAB_NOT_FOUND`, `SQ_LAB_INVALID` and `SQ_LAB_STATE` (`LabValidationError`, `LabStateError`).
- A "Terminal Lab" link on every page and a lab section on the home page.
- **Python reference** (`docs/PYTHON.md`): every command and option, the whole library API, which errors each function raises, and recipes. A test runs every example in it and fails if a public name or command is left out.

### Changed

- 20 decks and 578 questions in total.
- Every `sparkquill` command option now has help text, and `sparkquill --help` links to the reference.
- ROADMAP: v1.3 Terminal Lab shipped; v1.4 (lab builder, virtual file system, tab completion, speed runs) added; later milestones renumbered.

## [1.2.1] - 2026-12-20

SparkQuill can be installed from PyPI: `pip install sparkquill`.

### Added

- **Release workflow** (`.github/workflows/release.yml`): pushing a `vX.Y.Z` tag runs every check, builds the package, publishes it to PyPI with trusted publishing (no stored token), and creates a GitHub release with the changelog notes and the wheel and sdist attached. It refuses a tag that doesn't match the package version.
- The package ships with all the built-in decks, so `sparkquill play oscp` works anywhere after `pip install sparkquill`, not just inside the repository.
- `sparkquill list` shows the decks you can play (`--json` for scripts).
- `scripts/release_notes.py` prints a version's changelog section and checks release tags.

### Changed

- README links and images are absolute, so they also work on the PyPI project page, and the badges include PyPI.

## [1.2.0] - 2026-12-20

Typed answers: type a command or a line of code and SparkQuill checks it. Plus seven new decks for cybersecurity certs and coding.

### Added

- **Typed-answer questions** (`"type": "command"`). The player types at a terminal-style prompt (`R1#`, `$`, `PS>`, `>>>`) instead of picking a choice. A question lists its `accept`ed answers and picks a `match` mode:
  - `command`: extra spaces and case are forgiven
  - `abbrev`: Cisco-style abbreviations (`sh ip int br`, `copy run start`)
  - `code`: spaces around symbols are forgiven, strings and case are kept (`print( 'hi' )` matches `print('hi')`)
  - `exact` and `regex` for everything else
  Optional `caseSensitive`, `shell` and `language` (Cisco IOS, Bash, PowerShell, Python, C#, JavaScript, HTML, CSS, SQL, text). Documented in `docs/SCHEMA.md`.
- `sparkquill.matching` and `matching.js`: one set of matching rules in both languages, kept identical by 33 shared cases in `tests/fixtures/matching.json`. Regex patterns that Python and JavaScript would read differently are refused.
- Web player: a terminal input for typed questions, with the accepted answers and your input shown after you run it, and typed answers in the results review.
- Builder: a **Typed answer (command line)** question type with shell, language, matching and case settings, accepted answers one per line, and a box to test an answer before you save.
- Terminal quiz (`sparkquill play`): typed questions show their shell prompt; `:q` or Ctrl-D quits them (since `q` can be an answer).
- CSV: `shell`, `accept` (one answer per line in the cell), `match`, `case_sensitive` and `language` columns.
- **Cybersecurity certification decks**: CompTIA PenTest+ (PT0-003, 37 questions), CompTIA SecAI+ (CY0-001, 30), OffSec OSCP+ (PEN-200, 36) and EC-Council CPENT v2 (33). Original questions mapped to each exam's public objectives, each with an explanation. Not affiliated with the exam vendors.
- **Coding decks**: Python Fundamentals (32), C# Fundamentals (27) and Web Development Fundamentals (31), with code exhibits and secure-coding questions.
- 22 typed-answer questions across six of the new decks (Nmap, dig, smbclient, find, ssh -L, hashcat modes, binwalk, venv, f-strings, LINQ, `querySelector`, flexbox and more).

### Changed

- The library lists the cybersecurity decks after the CCNA decks, then the coding decks.
- The README now uses the site's neon look: a banner, matching badges and a terminal preview.
- `choices` and `answer` are required for every type except `command`. Existing decks are unaffected.
- CSV import only requires the `prompt` column; each row is still validated as a whole question.

## [1.1.0] - 2026-12-20

SparkQuill becomes a Python project with a strict website build, laid out like the other EthicSyber projects.

### Added

- **`sparkquill` Python package** (Python 3.10+, standard library only) with a `sparkquill` command: `validate`, `check`, `build`, `serve`, `play`, `info`, `new`, `convert`, `import-csv`, `export-csv` and `schema`.
- **Python half of the SparkQuill exceptions toolkit** (`sparkquill.errors`): the same classes and `SQ_*` codes as the web app, plus `BuildError` (`SQ_BUILD_FAILED`), `wrap_error`, `ensure` and `attempt`. A test fails if the two lists drift.
- **Canonical deck schema** `schema/deck.schema.json` (JSON Schema 2020-12), shipped in the package and the built site. Deck files carry a `$schema` hint so editors check them as you type.
- Typed, immutable models (`Deck`, `Question`, `Choice`) and a Python `QuizSession` that mirrors the web engine.
- **Strict site build** (`sparkquill build`): refuses to write `_site/` if any deck is invalid, a stray file sits in `decks/`, a page lacks a CSP or links to a missing file, inline code isn't pinned by a hash, JavaScript uses an HTML-injection sink, or the version numbers disagree. Writes `build-info.json` with a SHA-256 for every file.
- **Terminal quiz** (`sparkquill play`) in the neon theme, with exhibits, multi-select, a results breakdown, and `NO_COLOR` support.
- CSV import and export (an open TODO from QuizModel), with errors reported by spreadsheet row.
- Python/JavaScript parity tests: shared fixtures in `tests/fixtures/` must produce identical issues and normalised decks in both validators.
- `scripts/import_legacy.py` reproduces `decks/` from the original projects (`--check` proves they still match).
- Docs: QUICKSTART, CLI, SCHEMA, ERRORS, TESTING and RELEASING, plus `examples/quickstart.py` and `decks/README.md`.
- CI on Python 3.10–3.14 (pyflakes, pytest, `sparkquill check`, package build) and Node 22.

### Changed

- **Only `sparkquill.deck/1` is accepted**, everywhere. Unknown fields are now errors, difficulty must be an exact tier (`easy`/`hard` are converter-only), and a single-answer question with an array answer gets a clear message. The web builder's **Import JSON** now refuses old CCNA_STUDY and QuizModel files and says to run `sparkquill convert`.
- Repository layout: `site/` became `web/` (source) and `_site/` (built output); decks moved to `decks/` at the top level; `index.json` is generated by the build and no longer committed.
- Deck files are rewritten canonically (`$schema` first, stable key order). Their content is unchanged: 308 questions, verified against the original files.
- The web app's legacy converter and the Node tools (`catalog`, `validate-decks`, `import-legacy`, `serve`) are replaced by the Python package.
- The Pages workflow runs both test suites and publishes `_site/` from `sparkquill build`.

## [1.0.0] - 2026-12-20

First release. SparkQuill replaces the Flask **QuizModel** app and the terminal **CCNA_STUDY** trainer with one static site.

### Added

- Static site for GitHub Pages: Library, Play, Builder, About and 404 pages, with no build step, backend or runtime dependencies.
- **SparkQuill exceptions toolkit** (`core/errors.js`): `SparkQuillError` base class, nine specific subclasses, stable `SQ_*` error codes, `wrapError`, `ensure` and `attempt` helpers, plus fault panels, toasts and global handlers in the UI.
- Deck schema `sparkquill.deck/1` with full validation that reports every problem at once, and size limits for untrusted files.
- Quiz engine with difficulty and category filters, question limits, seeded shuffling, save and resume, per-category and per-difficulty results, and "retry missed".
- Select-all-that-apply questions alongside multiple choice and true/false.
- Exhibits: device output shown in a monospace block apart from the question text.
- Builder with live per-question validation, autosaved drafts, local save, JSON export, and import of SparkQuill, CCNA_STUDY and QuizModel files.
- "Remix" any built-in deck into an editable copy.
- Keyboard play (`1`–`8`, `Enter`) and a cyber theme that respects reduced motion, high contrast, forced colours and print.
- Nine decks, 308 questions: CCNA Subnetting (67), Switching (40), Routing (90), Security (25), Lab Commands (30), Expert Mixed Bag (15), OSI Model (10), HTTP Status Codes (21), Computing Trivia (10).
- Node tooling for importing, cataloguing and validating decks, and a dev server (replaced in 1.1.0).
- 46 tests (`node:test`), a CI workflow, and a Pages deploy workflow that refuses to publish if checks fail.
- README, ROADMAP, CLAUDE.md, deck format and error code docs.
- MIT licence (`LICENSE`, Copyright (c) 2026 EthicSyber); author, licence and repository in `package.json`; licence badge and credit in the README and the site footer.

### Fixed (compared with the old projects)

- `routing.json` had a trailing comma that made the whole file unreadable. All 90 routing questions now load.
- Routing question 48 ("choose two") had the answer `"B, C"`, which could never be marked correct. It is now a select-all-that-apply question.
- HTTP question 6 expected `"100"` but the choice was `"100 Continue"`, so nobody could get it right.
- HTTP question 21 expected `"401 Unathorized"` (typo) while the choice read `"401 Unauthorized"`, and it listed `"400 Bad Request"` twice.
- Answer shuffling no longer mutates the question bank.
- The score no longer divides by zero when a quiz has no questions; empty filters now explain what to change.
- Quiz progress belongs to each visitor's browser instead of one global object shared by everyone using the Flask server.

### Removed

- Flask server, WTForms, `python-dotenv` and the `SECRET_KEY` requirement. A static site needs no secrets.
- Committed `__pycache__` and `.DS_Store` files.

### Security

- Strict Content Security Policy on every page: no inline scripts or styles, same-origin only.
- No HTML injection sinks anywhere in the code, enforced by tests.
- `referrer` set to `no-referrer`; no third-party requests of any kind.

[Unreleased]: https://github.com/EthicSyber/sparkquill/compare/v2.96.0...HEAD
[2.96.0]: https://github.com/EthicSyber/sparkquill/compare/v2.95.0...v2.96.0
[2.95.0]: https://github.com/EthicSyber/sparkquill/compare/v2.94.0...v2.95.0
[2.94.0]: https://github.com/EthicSyber/sparkquill/compare/v2.93.0...v2.94.0
[2.93.0]: https://github.com/EthicSyber/sparkquill/compare/v2.92.0...v2.93.0
[2.92.0]: https://github.com/EthicSyber/sparkquill/compare/v2.91.3...v2.92.0
[2.91.3]: https://github.com/EthicSyber/sparkquill/compare/v2.91.2...v2.91.3
[2.91.2]: https://github.com/EthicSyber/sparkquill/compare/v2.91.1...v2.91.2
[2.91.1]: https://github.com/EthicSyber/sparkquill/compare/v2.91.0...v2.91.1
[2.91.0]: https://github.com/EthicSyber/sparkquill/compare/v2.90.0...v2.91.0
[2.90.0]: https://github.com/EthicSyber/sparkquill/compare/v2.89.0...v2.90.0
[2.89.0]: https://github.com/EthicSyber/sparkquill/compare/v2.88.0...v2.89.0
[2.88.0]: https://github.com/EthicSyber/sparkquill/compare/v2.87.0...v2.88.0
[2.87.0]: https://github.com/EthicSyber/sparkquill/compare/v2.86.0...v2.87.0
[2.86.0]: https://github.com/EthicSyber/sparkquill/compare/v2.85.0...v2.86.0
[2.85.0]: https://github.com/EthicSyber/sparkquill/compare/v2.84.0...v2.85.0
[2.84.0]: https://github.com/EthicSyber/sparkquill/compare/v2.83.0...v2.84.0
[2.83.0]: https://github.com/EthicSyber/sparkquill/compare/v2.82.0...v2.83.0
[2.82.0]: https://github.com/EthicSyber/sparkquill/compare/v2.81.0...v2.82.0
[2.81.0]: https://github.com/EthicSyber/sparkquill/compare/v2.80.0...v2.81.0
[2.80.0]: https://github.com/EthicSyber/sparkquill/compare/v2.79.0...v2.80.0
[2.79.0]: https://github.com/EthicSyber/sparkquill/compare/v2.78.0...v2.79.0
[2.78.0]: https://github.com/EthicSyber/sparkquill/compare/v2.77.0...v2.78.0
[2.77.0]: https://github.com/EthicSyber/sparkquill/compare/v2.76.0...v2.77.0
[2.76.0]: https://github.com/EthicSyber/sparkquill/compare/v2.75.0...v2.76.0
[2.75.0]: https://github.com/EthicSyber/sparkquill/compare/v2.74.0...v2.75.0
[2.74.0]: https://github.com/EthicSyber/sparkquill/compare/v2.73.0...v2.74.0
[2.73.0]: https://github.com/EthicSyber/sparkquill/compare/v2.72.0...v2.73.0
[2.72.0]: https://github.com/EthicSyber/sparkquill/compare/v2.71.0...v2.72.0
[2.71.0]: https://github.com/EthicSyber/sparkquill/compare/v2.70.0...v2.71.0
[2.70.0]: https://github.com/EthicSyber/sparkquill/compare/v2.69.0...v2.70.0
[2.69.0]: https://github.com/EthicSyber/sparkquill/compare/v2.68.0...v2.69.0
[2.68.0]: https://github.com/EthicSyber/sparkquill/compare/v2.67.0...v2.68.0
[2.67.0]: https://github.com/EthicSyber/sparkquill/compare/v2.66.0...v2.67.0
[2.66.0]: https://github.com/EthicSyber/sparkquill/compare/v2.65.0...v2.66.0
[2.65.0]: https://github.com/EthicSyber/sparkquill/compare/v2.64.0...v2.65.0
[2.64.0]: https://github.com/EthicSyber/sparkquill/compare/v2.63.0...v2.64.0
[2.63.0]: https://github.com/EthicSyber/sparkquill/compare/v2.62.0...v2.63.0
[2.62.0]: https://github.com/EthicSyber/sparkquill/compare/v2.61.0...v2.62.0
[2.61.0]: https://github.com/EthicSyber/sparkquill/compare/v2.60.1...v2.61.0
[2.60.1]: https://github.com/EthicSyber/sparkquill/compare/v2.60.0...v2.60.1
[2.60.0]: https://github.com/EthicSyber/sparkquill/compare/v2.59.0...v2.60.0
[2.59.0]: https://github.com/EthicSyber/sparkquill/compare/v2.58.0...v2.59.0
[2.58.0]: https://github.com/EthicSyber/sparkquill/compare/v2.57.0...v2.58.0
[2.57.0]: https://github.com/EthicSyber/sparkquill/compare/v2.56.0...v2.57.0
[2.56.0]: https://github.com/EthicSyber/sparkquill/compare/v2.55.0...v2.56.0
[2.55.0]: https://github.com/EthicSyber/sparkquill/compare/v2.54.0...v2.55.0
[2.54.0]: https://github.com/EthicSyber/sparkquill/compare/v2.53.0...v2.54.0
[2.53.0]: https://github.com/EthicSyber/sparkquill/compare/v2.52.0...v2.53.0
[2.52.0]: https://github.com/EthicSyber/sparkquill/compare/v2.51.0...v2.52.0
[2.51.0]: https://github.com/EthicSyber/sparkquill/compare/v2.50.0...v2.51.0
[2.50.0]: https://github.com/EthicSyber/sparkquill/compare/v2.49.0...v2.50.0
[2.49.0]: https://github.com/EthicSyber/sparkquill/compare/v2.48.0...v2.49.0
[2.48.0]: https://github.com/EthicSyber/sparkquill/compare/v2.47.0...v2.48.0
[2.47.0]: https://github.com/EthicSyber/sparkquill/compare/v2.46.0...v2.47.0
[2.46.0]: https://github.com/EthicSyber/sparkquill/compare/v2.45.0...v2.46.0
[2.45.0]: https://github.com/EthicSyber/sparkquill/compare/v2.44.0...v2.45.0
[2.44.0]: https://github.com/EthicSyber/sparkquill/compare/v2.43.0...v2.44.0
[2.43.0]: https://github.com/EthicSyber/sparkquill/compare/v2.42.0...v2.43.0
[2.42.0]: https://github.com/EthicSyber/sparkquill/compare/v2.41.0...v2.42.0
[2.41.0]: https://github.com/EthicSyber/sparkquill/compare/v2.40.0...v2.41.0
[2.40.0]: https://github.com/EthicSyber/sparkquill/compare/v2.39.0...v2.40.0
[2.39.0]: https://github.com/EthicSyber/sparkquill/compare/v2.38.0...v2.39.0
[2.38.0]: https://github.com/EthicSyber/sparkquill/compare/v2.37.0...v2.38.0
[2.37.0]: https://github.com/EthicSyber/sparkquill/compare/v2.36.0...v2.37.0
[2.36.0]: https://github.com/EthicSyber/sparkquill/compare/v2.35.0...v2.36.0
[2.35.0]: https://github.com/EthicSyber/sparkquill/compare/v2.34.0...v2.35.0
[2.34.0]: https://github.com/EthicSyber/sparkquill/compare/v2.33.0...v2.34.0
[2.33.0]: https://github.com/EthicSyber/sparkquill/compare/v2.32.0...v2.33.0
[2.32.0]: https://github.com/EthicSyber/sparkquill/compare/v2.31.0...v2.32.0
[2.31.0]: https://github.com/EthicSyber/sparkquill/compare/v2.30.0...v2.31.0
[2.30.0]: https://github.com/EthicSyber/sparkquill/compare/v2.29.0...v2.30.0
[2.29.0]: https://github.com/EthicSyber/sparkquill/compare/v2.28.0...v2.29.0
[2.28.0]: https://github.com/EthicSyber/sparkquill/compare/v2.27.0...v2.28.0
[2.27.0]: https://github.com/EthicSyber/sparkquill/compare/v2.26.0...v2.27.0
[2.26.0]: https://github.com/EthicSyber/sparkquill/compare/v2.25.1...v2.26.0
[2.25.1]: https://github.com/EthicSyber/sparkquill/compare/v2.25.0...v2.25.1
[2.25.0]: https://github.com/EthicSyber/sparkquill/compare/v2.24.0...v2.25.0
[2.24.0]: https://github.com/EthicSyber/sparkquill/compare/v2.23.0...v2.24.0
[2.23.0]: https://github.com/EthicSyber/sparkquill/compare/v2.22.0...v2.23.0
[2.22.0]: https://github.com/EthicSyber/sparkquill/compare/v2.21.0...v2.22.0
[2.21.0]: https://github.com/EthicSyber/sparkquill/compare/v2.20.0...v2.21.0
[2.20.0]: https://github.com/EthicSyber/sparkquill/compare/v2.19.0...v2.20.0
[2.19.0]: https://github.com/EthicSyber/sparkquill/compare/v2.18.0...v2.19.0
[2.18.0]: https://github.com/EthicSyber/sparkquill/compare/v2.17.0...v2.18.0
[2.17.0]: https://github.com/EthicSyber/sparkquill/compare/v2.16.0...v2.17.0
[2.16.0]: https://github.com/EthicSyber/sparkquill/compare/v2.15.0...v2.16.0
[2.15.0]: https://github.com/EthicSyber/sparkquill/compare/v2.14.0...v2.15.0
[2.14.0]: https://github.com/EthicSyber/sparkquill/compare/v2.13.0...v2.14.0
[2.13.0]: https://github.com/EthicSyber/sparkquill/compare/v2.12.0...v2.13.0
[2.12.0]: https://github.com/EthicSyber/sparkquill/compare/v2.11.0...v2.12.0
[2.11.0]: https://github.com/EthicSyber/sparkquill/compare/v2.10.0...v2.11.0
[2.10.0]: https://github.com/EthicSyber/sparkquill/compare/v2.9.0...v2.10.0
[2.9.0]: https://github.com/EthicSyber/sparkquill/compare/v2.8.0...v2.9.0
[2.8.0]: https://github.com/EthicSyber/sparkquill/compare/v2.7.0...v2.8.0
[2.7.0]: https://github.com/EthicSyber/sparkquill/compare/v2.6.0...v2.7.0
[2.6.0]: https://github.com/EthicSyber/sparkquill/compare/v2.5.0...v2.6.0
[2.5.0]: https://github.com/EthicSyber/sparkquill/compare/v2.4.1...v2.5.0
[2.4.1]: https://github.com/EthicSyber/sparkquill/compare/v2.4.0...v2.4.1
[2.4.0]: https://github.com/EthicSyber/sparkquill/compare/v2.3.0...v2.4.0
[2.3.0]: https://github.com/EthicSyber/sparkquill/compare/v2.2.0...v2.3.0
[2.2.0]: https://github.com/EthicSyber/sparkquill/compare/v2.1.0...v2.2.0
[2.1.0]: https://github.com/EthicSyber/sparkquill/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/EthicSyber/sparkquill/compare/v1.25.56...v2.0.0
[1.25.56]: https://github.com/EthicSyber/sparkquill/compare/v1.25.55...v1.25.56
[1.25.55]: https://github.com/EthicSyber/sparkquill/compare/v1.25.54...v1.25.55
[1.25.54]: https://github.com/EthicSyber/sparkquill/compare/v1.25.53...v1.25.54
[1.25.53]: https://github.com/EthicSyber/sparkquill/compare/v1.25.52...v1.25.53
[1.25.52]: https://github.com/EthicSyber/sparkquill/compare/v1.25.51...v1.25.52
[1.25.51]: https://github.com/EthicSyber/sparkquill/compare/v1.25.50...v1.25.51
[1.25.50]: https://github.com/EthicSyber/sparkquill/compare/v1.25.49...v1.25.50
[1.25.49]: https://github.com/EthicSyber/sparkquill/compare/v1.25.48...v1.25.49
[1.25.48]: https://github.com/EthicSyber/sparkquill/compare/v1.25.47...v1.25.48
[1.25.47]: https://github.com/EthicSyber/sparkquill/compare/v1.25.46...v1.25.47
[1.25.46]: https://github.com/EthicSyber/sparkquill/compare/v1.25.45...v1.25.46
[1.25.45]: https://github.com/EthicSyber/sparkquill/compare/v1.25.44...v1.25.45
[1.25.44]: https://github.com/EthicSyber/sparkquill/compare/v1.25.43...v1.25.44
[1.25.43]: https://github.com/EthicSyber/sparkquill/compare/v1.25.42...v1.25.43
[1.25.42]: https://github.com/EthicSyber/sparkquill/compare/v1.25.41...v1.25.42
[1.25.41]: https://github.com/EthicSyber/sparkquill/compare/v1.25.40...v1.25.41
[1.25.40]: https://github.com/EthicSyber/sparkquill/compare/v1.25.39...v1.25.40
[1.25.39]: https://github.com/EthicSyber/sparkquill/compare/v1.25.38...v1.25.39
[1.25.38]: https://github.com/EthicSyber/sparkquill/compare/v1.25.37...v1.25.38
[1.25.37]: https://github.com/EthicSyber/sparkquill/compare/v1.25.36...v1.25.37
[1.25.36]: https://github.com/EthicSyber/sparkquill/compare/v1.25.35...v1.25.36
[1.25.35]: https://github.com/EthicSyber/sparkquill/compare/v1.25.34...v1.25.35
[1.25.34]: https://github.com/EthicSyber/sparkquill/compare/v1.25.33...v1.25.34
[1.25.33]: https://github.com/EthicSyber/sparkquill/compare/v1.25.32...v1.25.33
[1.25.32]: https://github.com/EthicSyber/sparkquill/compare/v1.25.31...v1.25.32
[1.25.31]: https://github.com/EthicSyber/sparkquill/compare/v1.25.30...v1.25.31
[1.25.30]: https://github.com/EthicSyber/sparkquill/compare/v1.25.29...v1.25.30
[1.25.29]: https://github.com/EthicSyber/sparkquill/compare/v1.25.28...v1.25.29
[1.25.28]: https://github.com/EthicSyber/sparkquill/compare/v1.25.27...v1.25.28
[1.25.27]: https://github.com/EthicSyber/sparkquill/compare/v1.25.26...v1.25.27
[1.25.26]: https://github.com/EthicSyber/sparkquill/compare/v1.25.25...v1.25.26
[1.25.25]: https://github.com/EthicSyber/sparkquill/compare/v1.25.24...v1.25.25
[1.25.24]: https://github.com/EthicSyber/sparkquill/compare/v1.25.23...v1.25.24
[1.25.23]: https://github.com/EthicSyber/sparkquill/compare/v1.25.22...v1.25.23
[1.25.22]: https://github.com/EthicSyber/sparkquill/compare/v1.25.21...v1.25.22
[1.25.21]: https://github.com/EthicSyber/sparkquill/compare/v1.25.20...v1.25.21
[1.25.20]: https://github.com/EthicSyber/sparkquill/compare/v1.25.19...v1.25.20
[1.25.19]: https://github.com/EthicSyber/sparkquill/compare/v1.25.18...v1.25.19
[1.25.18]: https://github.com/EthicSyber/sparkquill/compare/v1.25.17...v1.25.18
[1.25.17]: https://github.com/EthicSyber/sparkquill/compare/v1.25.16...v1.25.17
[1.25.16]: https://github.com/EthicSyber/sparkquill/compare/v1.25.15...v1.25.16
[1.25.15]: https://github.com/EthicSyber/sparkquill/compare/v1.25.14...v1.25.15
[1.25.14]: https://github.com/EthicSyber/sparkquill/compare/v1.25.13...v1.25.14
[1.25.13]: https://github.com/EthicSyber/sparkquill/compare/v1.25.12...v1.25.13
[1.25.12]: https://github.com/EthicSyber/sparkquill/compare/v1.25.11...v1.25.12
[1.25.11]: https://github.com/EthicSyber/sparkquill/compare/v1.25.10...v1.25.11
[1.25.10]: https://github.com/EthicSyber/sparkquill/compare/v1.25.9...v1.25.10
[1.25.9]: https://github.com/EthicSyber/sparkquill/compare/v1.25.8...v1.25.9
[1.25.8]: https://github.com/EthicSyber/sparkquill/compare/v1.25.7...v1.25.8
[1.25.7]: https://github.com/EthicSyber/sparkquill/compare/v1.25.6...v1.25.7
[1.25.6]: https://github.com/EthicSyber/sparkquill/compare/v1.25.5...v1.25.6
[1.25.5]: https://github.com/EthicSyber/sparkquill/compare/v1.25.4...v1.25.5
[1.25.4]: https://github.com/EthicSyber/sparkquill/compare/v1.25.3...v1.25.4
[1.25.3]: https://github.com/EthicSyber/sparkquill/compare/v1.25.2...v1.25.3
[1.25.2]: https://github.com/EthicSyber/sparkquill/compare/v1.25.1...v1.25.2
[1.25.1]: https://github.com/EthicSyber/sparkquill/compare/v1.25.0...v1.25.1
[1.25.0]: https://github.com/EthicSyber/sparkquill/compare/v1.24.12...v1.25.0
[1.24.12]: https://github.com/EthicSyber/sparkquill/compare/v1.24.11...v1.24.12
[1.24.11]: https://github.com/EthicSyber/sparkquill/compare/v1.24.10...v1.24.11
[1.24.10]: https://github.com/EthicSyber/sparkquill/compare/v1.24.9...v1.24.10
[1.24.9]: https://github.com/EthicSyber/sparkquill/compare/v1.24.8...v1.24.9
[1.24.8]: https://github.com/EthicSyber/sparkquill/compare/v1.24.7...v1.24.8
[1.24.7]: https://github.com/EthicSyber/sparkquill/compare/v1.24.6...v1.24.7
[1.24.6]: https://github.com/EthicSyber/sparkquill/compare/v1.24.5...v1.24.6
[1.24.5]: https://github.com/EthicSyber/sparkquill/compare/v1.24.4...v1.24.5
[1.24.4]: https://github.com/EthicSyber/sparkquill/compare/v1.24.3...v1.24.4
[1.24.3]: https://github.com/EthicSyber/sparkquill/compare/v1.24.2...v1.24.3
[1.24.2]: https://github.com/EthicSyber/sparkquill/compare/v1.24.1...v1.24.2
[1.24.1]: https://github.com/EthicSyber/sparkquill/compare/v1.24.0...v1.24.1
[1.24.0]: https://github.com/EthicSyber/sparkquill/compare/v1.23.2...v1.24.0
[1.23.2]: https://github.com/EthicSyber/sparkquill/compare/v1.23.1...v1.23.2
[1.23.1]: https://github.com/EthicSyber/sparkquill/compare/v1.23.0...v1.23.1
[1.23.0]: https://github.com/EthicSyber/sparkquill/compare/v1.22.4...v1.23.0
[1.22.4]: https://github.com/EthicSyber/sparkquill/compare/v1.22.3...v1.22.4
[1.22.3]: https://github.com/EthicSyber/sparkquill/compare/v1.22.2...v1.22.3
[1.22.2]: https://github.com/EthicSyber/sparkquill/compare/v1.22.1...v1.22.2
[1.22.1]: https://github.com/EthicSyber/sparkquill/compare/v1.22.0...v1.22.1
[1.22.0]: https://github.com/EthicSyber/sparkquill/compare/v1.21.5...v1.22.0
[1.21.5]: https://github.com/EthicSyber/sparkquill/compare/v1.21.4...v1.21.5
[1.21.4]: https://github.com/EthicSyber/sparkquill/compare/v1.21.3...v1.21.4
[1.21.3]: https://github.com/EthicSyber/sparkquill/compare/v1.21.2...v1.21.3
[1.21.2]: https://github.com/EthicSyber/sparkquill/compare/v1.21.1...v1.21.2
[1.21.1]: https://github.com/EthicSyber/sparkquill/compare/v1.21.0...v1.21.1
[1.21.0]: https://github.com/EthicSyber/sparkquill/compare/v1.20.17...v1.21.0
[1.20.17]: https://github.com/EthicSyber/sparkquill/compare/v1.20.16...v1.20.17
[1.20.16]: https://github.com/EthicSyber/sparkquill/compare/v1.20.15...v1.20.16
[1.20.15]: https://github.com/EthicSyber/sparkquill/compare/v1.20.14...v1.20.15
[1.20.14]: https://github.com/EthicSyber/sparkquill/compare/v1.20.13...v1.20.14
[1.20.13]: https://github.com/EthicSyber/sparkquill/compare/v1.20.12...v1.20.13
[1.20.12]: https://github.com/EthicSyber/sparkquill/compare/v1.20.11...v1.20.12
[1.20.11]: https://github.com/EthicSyber/sparkquill/compare/v1.20.10...v1.20.11
[1.20.10]: https://github.com/EthicSyber/sparkquill/compare/v1.20.9...v1.20.10
[1.20.9]: https://github.com/EthicSyber/sparkquill/compare/v1.20.8...v1.20.9
[1.20.8]: https://github.com/EthicSyber/sparkquill/compare/v1.20.7...v1.20.8
[1.20.7]: https://github.com/EthicSyber/sparkquill/compare/v1.20.6...v1.20.7
[1.20.6]: https://github.com/EthicSyber/sparkquill/compare/v1.20.5...v1.20.6
[1.20.5]: https://github.com/EthicSyber/sparkquill/compare/v1.20.4...v1.20.5
[1.20.4]: https://github.com/EthicSyber/sparkquill/compare/v1.20.3...v1.20.4
[1.20.3]: https://github.com/EthicSyber/sparkquill/compare/v1.20.2...v1.20.3
[1.20.2]: https://github.com/EthicSyber/sparkquill/compare/v1.20.1...v1.20.2
[1.20.1]: https://github.com/EthicSyber/sparkquill/compare/v1.20.0...v1.20.1
[1.20.0]: https://github.com/EthicSyber/sparkquill/compare/v1.19.43...v1.20.0
[1.19.43]: https://github.com/EthicSyber/sparkquill/compare/v1.19.42...v1.19.43
[1.19.42]: https://github.com/EthicSyber/sparkquill/compare/v1.19.41...v1.19.42
[1.19.41]: https://github.com/EthicSyber/sparkquill/compare/v1.19.40...v1.19.41
[1.19.40]: https://github.com/EthicSyber/sparkquill/compare/v1.19.39...v1.19.40
[1.19.39]: https://github.com/EthicSyber/sparkquill/compare/v1.19.38...v1.19.39
[1.19.38]: https://github.com/EthicSyber/sparkquill/compare/v1.19.37...v1.19.38
[1.19.37]: https://github.com/EthicSyber/sparkquill/compare/v1.19.36...v1.19.37
[1.19.36]: https://github.com/EthicSyber/sparkquill/compare/v1.19.35...v1.19.36
[1.19.35]: https://github.com/EthicSyber/sparkquill/compare/v1.19.34...v1.19.35
[1.19.34]: https://github.com/EthicSyber/sparkquill/compare/v1.19.33...v1.19.34
[1.19.33]: https://github.com/EthicSyber/sparkquill/compare/v1.19.32...v1.19.33
[1.19.32]: https://github.com/EthicSyber/sparkquill/compare/v1.19.31...v1.19.32
[1.19.31]: https://github.com/EthicSyber/sparkquill/compare/v1.19.30...v1.19.31
[1.19.30]: https://github.com/EthicSyber/sparkquill/compare/v1.19.29...v1.19.30
[1.19.29]: https://github.com/EthicSyber/sparkquill/compare/v1.19.28...v1.19.29
[1.19.28]: https://github.com/EthicSyber/sparkquill/compare/v1.19.27...v1.19.28
[1.19.27]: https://github.com/EthicSyber/sparkquill/compare/v1.19.26...v1.19.27
[1.19.26]: https://github.com/EthicSyber/sparkquill/compare/v1.19.25...v1.19.26
[1.19.25]: https://github.com/EthicSyber/sparkquill/compare/v1.19.24...v1.19.25
[1.19.24]: https://github.com/EthicSyber/sparkquill/compare/v1.19.23...v1.19.24
[1.19.23]: https://github.com/EthicSyber/sparkquill/compare/v1.19.22...v1.19.23
[1.19.22]: https://github.com/EthicSyber/sparkquill/compare/v1.19.21...v1.19.22
[1.19.21]: https://github.com/EthicSyber/sparkquill/compare/v1.19.20...v1.19.21
[1.19.20]: https://github.com/EthicSyber/sparkquill/compare/v1.19.19...v1.19.20
[1.19.19]: https://github.com/EthicSyber/sparkquill/compare/v1.19.18...v1.19.19
[1.19.18]: https://github.com/EthicSyber/sparkquill/compare/v1.19.17...v1.19.18
[1.19.17]: https://github.com/EthicSyber/sparkquill/compare/v1.19.16...v1.19.17
[1.19.16]: https://github.com/EthicSyber/sparkquill/compare/v1.19.15...v1.19.16
[1.19.15]: https://github.com/EthicSyber/sparkquill/compare/v1.19.14...v1.19.15
[1.19.14]: https://github.com/EthicSyber/sparkquill/compare/v1.19.13...v1.19.14
[1.19.13]: https://github.com/EthicSyber/sparkquill/compare/v1.19.12...v1.19.13
[1.19.12]: https://github.com/EthicSyber/sparkquill/compare/v1.19.11...v1.19.12
[1.19.11]: https://github.com/EthicSyber/sparkquill/compare/v1.19.10...v1.19.11
[1.19.10]: https://github.com/EthicSyber/sparkquill/compare/v1.19.9...v1.19.10
[1.19.9]: https://github.com/EthicSyber/sparkquill/compare/v1.19.8...v1.19.9
[1.19.8]: https://github.com/EthicSyber/sparkquill/compare/v1.19.7...v1.19.8
[1.19.7]: https://github.com/EthicSyber/sparkquill/compare/v1.19.6...v1.19.7
[1.19.6]: https://github.com/EthicSyber/sparkquill/compare/v1.19.5...v1.19.6
[1.19.5]: https://github.com/EthicSyber/sparkquill/compare/v1.19.4...v1.19.5
[1.19.4]: https://github.com/EthicSyber/sparkquill/compare/v1.19.3...v1.19.4
[1.19.3]: https://github.com/EthicSyber/sparkquill/compare/v1.19.2...v1.19.3
[1.19.2]: https://github.com/EthicSyber/sparkquill/compare/v1.19.1...v1.19.2
[1.19.1]: https://github.com/EthicSyber/sparkquill/compare/v1.19.0...v1.19.1
[1.19.0]: https://github.com/EthicSyber/sparkquill/compare/v1.18.4...v1.19.0
[1.18.4]: https://github.com/EthicSyber/sparkquill/compare/v1.18.3...v1.18.4
[1.18.3]: https://github.com/EthicSyber/sparkquill/compare/v1.18.2...v1.18.3
[1.18.2]: https://github.com/EthicSyber/sparkquill/compare/v1.18.1...v1.18.2
[1.18.1]: https://github.com/EthicSyber/sparkquill/compare/v1.18.0...v1.18.1
[1.18.0]: https://github.com/EthicSyber/sparkquill/compare/v1.17.0...v1.18.0
[1.17.0]: https://github.com/EthicSyber/sparkquill/compare/v1.16.0...v1.17.0
[1.16.0]: https://github.com/EthicSyber/sparkquill/compare/v1.15.0...v1.16.0
[1.15.0]: https://github.com/EthicSyber/sparkquill/compare/v1.14.0...v1.15.0
[1.14.0]: https://github.com/EthicSyber/sparkquill/compare/v1.13.0...v1.14.0
[1.13.0]: https://github.com/EthicSyber/sparkquill/compare/v1.12.0...v1.13.0
[1.12.0]: https://github.com/EthicSyber/sparkquill/compare/v1.11.0...v1.12.0
[1.11.0]: https://github.com/EthicSyber/sparkquill/compare/v1.10.0...v1.11.0
[1.10.0]: https://github.com/EthicSyber/sparkquill/compare/v1.9.0...v1.10.0
[1.9.0]: https://github.com/EthicSyber/sparkquill/compare/v1.8.0...v1.9.0
[1.8.0]: https://github.com/EthicSyber/sparkquill/compare/v1.7.0...v1.8.0
[1.7.0]: https://github.com/EthicSyber/sparkquill/compare/v1.6.0...v1.7.0
[1.6.0]: https://github.com/EthicSyber/sparkquill/compare/v1.5.1...v1.6.0
[1.5.1]: https://github.com/EthicSyber/sparkquill/compare/v1.5.0...v1.5.1
[1.5.0]: https://github.com/EthicSyber/sparkquill/compare/v1.4.1...v1.5.0
[1.4.1]: https://github.com/EthicSyber/sparkquill/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/EthicSyber/sparkquill/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/EthicSyber/sparkquill/compare/v1.2.1...v1.3.0
[1.2.1]: https://github.com/EthicSyber/sparkquill/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/EthicSyber/sparkquill/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/EthicSyber/sparkquill/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/EthicSyber/sparkquill/releases/tag/v1.0.0
