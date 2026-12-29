/**
 * The names of the generated topics. The questions themselves are made in generate.js, which is
 * large, so a page that only lists the topics or checks an id imports this file. No DOM.
 */

/** Decks of this kind are played as play.html?deck=generate:<topic>. */
export const GENERATE_PREFIX = 'generate:';

export const TOPICS = Object.freeze([
  {
    id: 'subnetting',
    title: 'Endless subnetting',
    about: 'Masks, network and broadcast addresses, host ranges, sizing and summary routes.',
    tag: 'networking',
  },
  { id: 'wildcard', title: 'Endless wildcard masks', about: 'Wildcard masks and the ACL and OSPF lines that use them.' },
  { id: 'numbers', title: 'Endless binary and hex', about: 'Binary, decimal and hexadecimal, both ways, and powers of two.' },
  { id: 'routing', title: 'Endless route selection', about: 'Administrative distance, longest match, OSPF cost and the EIGRP metric.' },
  {
    id: 'four-operations',
    title: 'Endless four operations',
    about: 'Whole numbers from the ground up: places, rounding, adding, subtracting, multiplying, dividing, what comes first, and questions from real life.',
  },
  {
    id: 'fractions',
    title: 'Endless fractions',
    about: 'Fractions from the ground up: what they are, shortening, comparing, adding, subtracting, multiplying, dividing, and questions from real life.',
  },
  {
    id: 'decimals',
    title: 'Endless decimals',
    about:
      'Decimals from the ground up: places, comparing, rounding, fractions and decimals, all four operations, units, and questions about prices and speed.',
  },
  {
    id: 'negative-numbers',
    title: 'Endless negative numbers',
    about: 'Numbers below zero: comparing, distances, all four operations, powers, long calculations, and questions about cold nights and bank accounts.',
  },
  {
    id: 'ratios-and-percentages',
    title: 'Endless ratios and percentages',
    about: 'Ratios, sharing, prices for one, maps, percentages of all kinds, discounts, tips, interest, and what the news make of them.',
  },
  { id: 'arithmetic', title: 'Endless arithmetic', about: 'Order of operations, negative numbers, percentages, fractions and powers.' },
  {
    id: 'equations',
    title: 'Endless equations',
    about: 'Linear equations from one step to letters on both sides, inequalities and pairs of equations.',
    tag: 'math',
  },
  { id: 'quadratics', title: 'Endless factoring and quadratics', about: 'Multiplying out, factoring, and solving quadratic equations.' },
  { id: 'angles', title: 'Endless angles', about: 'Pairs of angles, lines that cross, parallel lines, and the angles of a triangle.' },
  { id: 'right-triangles', title: 'Endless right triangles', about: 'Pythagoras, distances, the altitude, special triangles, and sine, cosine and tangent.' },
  { id: 'circles', title: 'Endless circles', about: 'Chords, tangents, arcs, inscribed angles, and lengths around a circle.' },
  { id: 'area', title: 'Endless area and volume', about: 'Triangles, trapezoids, circles, and the surface and volume of solids.' },
  { id: 'coordinates', title: 'Endless coordinates', about: 'Midpoints, slopes and circles on a grid, and points that slide, flip, turn and grow.' },
  { id: 'functions', title: 'Endless functions', about: 'Values, domain and range, graphs that move, one function after another, and the way back.' },
  { id: 'complex', title: 'Endless complex numbers', about: 'Add, multiply and divide with i, powers of i, equations, sizes and turns.' },
  { id: 'rational', title: 'Endless zeros and fractions', about: 'Zeros, inequalities, fractions with letters, asymptotes and equations with roots.' },
  { id: 'logarithms', title: 'Endless logarithms', about: 'Logarithms and their rules, growth, domains, and equations with x in the exponent.' },
  { id: 'sequences', title: 'Endless sequences', about: "Rules for rows of numbers, sums with and without an end, and Pascal's triangle." },
  { id: 'unit-circle', title: 'Endless unit circle', about: 'Turns, radians, arcs, and exact values in all four quadrants.' },
  { id: 'waves', title: 'Endless waves', about: 'Amplitude, midline, period, shift, and formulas from pictures.' },
  { id: 'identities', title: 'Endless identities', about: 'Short forms, sums of angles, double angles, squares, products and beats.' },
  { id: 'trig-equations', title: 'Endless trigonometric equations', about: 'Inverse functions, all solutions, one turn, identities, stretches and tides.' },
  { id: 'triangles', title: 'Endless triangles', about: 'Laws of sines and cosines, two triangles or none, areas, circles and courses.' },
  { id: 'vectors', title: 'Endless vectors', about: 'Arrows and their lengths, the dot product, polar coordinates, and powers and roots of complex numbers.' },
  { id: 'conics', title: 'Endless conic sections', about: 'Centers, foci and asymptotes, dishes and orbits, and which curve an equation draws.' },
  { id: 'space', title: 'Endless curves and space', about: 'Points with a clock, wheels and throws, spheres, cross products and planes.' },
  { id: 'matrices', title: 'Endless matrices', about: 'Systems with three letters, products, moves, determinants, inverses and partial fractions.' },
  { id: 'limits', title: 'Endless limits', about: 'Limits at a place, from one side and far out, gaps, slopes, tangents, derivatives and areas.' },
  { id: 'derivatives', title: 'Endless derivatives', about: 'Powers, products, quotients, chains, waves, circles, inverse functions and second derivatives.' },
  {
    id: 'extremes',
    title: 'Endless hills and valleys',
    about: "Climbing and falling, bends, largest values, best shapes, related speeds, estimates and Newton's method.",
  },
  { id: 'integrals', title: 'Endless integrals', about: 'Antiderivatives, areas, limits, substitution, averages and rates that add up.' },
  { id: 'integration', title: 'Endless integration', about: 'By parts, waves, fractions, areas without end, volumes, lengths, work and balance.' },
  {
    id: 'series',
    title: 'Endless series',
    about: 'Endless sums, tests for convergence, power series, Taylor polynomials, errors, and e with an imaginary exponent.',
  },
  {
    id: 'differential-equations',
    title: 'Endless differential equations',
    about: 'Slope fields, growth, places of rest, separating letters, the helpful factor, springs and pushes from outside.',
  },
  {
    id: 'surfaces-and-slopes',
    title: 'Endless surfaces and slopes',
    about: 'Functions of two letters: cuts and level curves, partial derivatives, tangent planes, the gradient, slopes in every direction, and the chain rule.',
  },
  {
    id: 'peaks-and-valleys',
    title: 'Endless peaks and valleys',
    about:
      'Level places and what they are, the best line, the closest point, the best value in a region and on a curve, Lagrange multipliers, and gradient descent.',
  },
  {
    id: 'double-and-triple-integrals',
    title: 'Endless double and triple integrals',
    about: 'Volumes from slices, regions with any border, both orders, averages and balance points, round coordinates, solids, and the Jacobian.',
  },
  {
    id: 'curves-and-vector-fields',
    title: 'Endless curves and vector fields',
    about: 'Velocity and speed in space, lengths and bends, integrals along a wire and through a field, potentials, energy, divergence and curl.',
  },
  {
    id: 'flux-and-the-big-theorems',
    title: 'Endless flux and the big theorems',
    about:
      'Flux across curves and through surfaces, areas from an edge, normals, the size and weight of surfaces, and the theorems of Green, Stokes and Gauss.',
  },
  {
    id: 'rounding-and-errors',
    title: 'Endless rounding and errors',
    about: 'Absolute and relative errors, digits that count, base 2, the numbers in a computer, a machine with few digits, cancellation, condition and order.',
  },
  {
    id: 'solving-step-by-step',
    title: 'Endless solving step by step',
    about:
      'Brackets and bisection, tangents and secants, the order of a method, fixed points, polynomials without a zero, pivots, and systems solved round by round.',
  },
  {
    id: 'curves-through-points',
    title: 'Endless curves through points',
    about: 'Lines between two points, polynomials through many and their errors, broken lines, splines, Bézier curves, and the right degree for noisy data.',
  },
  {
    id: 'slopes-and-areas-from-numbers',
    title: 'Endless slopes and areas from numbers',
    about: 'Slopes from both sides, bends from three points, noise, better mixes, trapezoids, Simpson, Romberg, Gauss, and random points.',
  },
  {
    id: 'simulating-motion',
    title: 'Endless simulating motion',
    about: 'Steps by Euler, Heun, Runge and Kutta, springs, planets, pendulums, stiff problems, animals, epidemics, heat and chaos.',
  },
  {
    id: 'symmetry-and-groups',
    title: 'Endless symmetry and groups',
    about: 'Symmetries, permutations and their loops, even and odd, the rules of a group, clocks that add and multiply, and clocks side by side.',
  },
  {
    id: 'inside-a-group',
    title: 'Endless inside a group',
    about: 'Subgroups, cosets, sizes that fit, orders, conjugates, quotient groups, and maps that keep the rule.',
  },
  {
    id: 'groups-at-work',
    title: 'Endless groups at work',
    about: 'Orbits, solids, colored patterns, necklaces, ribbons, wallpaper, puzzles, and the laws of the cube.',
  },
  {
    id: 'rings-and-polynomials',
    title: 'Endless rings and polynomials',
    about: 'Zero divisors, whole numbers with i, polynomials over a clock, irreducible ones, ideals and quotients.',
  },
  {
    id: 'fields-and-codes',
    title: 'Endless fields and codes',
    about: 'Finite fields, codes that repair errors, numbers made of roots, ruler and compass, and the groups of equations.',
  },
  {
    id: 'limits-of-sequences',
    title: 'Endless limits of sequences',
    about: 'Upper and lower edges, fractions between numbers, distances, finding the place for epsilon, limit rules, recursive sequences and cluster points.',
  },
  {
    id: 'infinite-sums',
    title: 'Endless infinite sums',
    about: 'Partial sums, telescopes, which series converge, ratios and roots, changing signs, another order, products, digits that repeat and the Cantor set.',
  },
  {
    id: 'continuity',
    title: 'Endless continuity',
    about:
      'Delta for an epsilon, limits at a place, kinds of gaps, strange functions, open and closed sets, covers, values in between, one delta for all places, inverses and points that stay.',
  },
  {
    id: 'slopes-and-areas-with-proof',
    title: 'Endless slopes and areas with proof',
    about:
      'Slopes from both sides, the rules, Rolle and the mean value theorem, rests of Taylor polynomials, lower and upper sums, and why areas and slopes undo each other.',
  },
  {
    id: 'sequences-of-functions',
    title: 'Endless sequences of functions',
    about:
      'Limits point by point and everywhere at once, largest distances, roofs, power series, the exponential function and the waves from nothing, and curves without a slope.',
  },
  { id: 'data', title: 'Endless data', about: 'Shares, means, medians, quartiles, outliers, spread, samples and z-scores.' },
  { id: 'chance', title: 'Endless chance', about: 'Dice, bags, trees, what you already know, counting, expected values and spread.' },
  { id: 'distributions', title: 'Endless distributions', about: 'Hits and misses, waiting, rare events, chances as areas, bell curves and sums of them.' },
  {
    id: 'samples',
    title: 'Endless samples',
    about: 'Estimates from samples, standard errors, confidence intervals, two groups, small numbers and hidden sizes.',
  },
  {
    id: 'tests',
    title: 'Endless tests',
    about: 'Chances under pure luck, lines and errors, z-scores of tests, degrees of freedom, chi-squared and the size of an effect.',
  },
  {
    id: 'connections',
    title: 'Endless connections',
    about: 'Lines that predict, covariance, correlation, the best line, what it explains, and how sure it is.',
  },
  {
    id: 'vector-combinations',
    title: 'Endless vector combinations',
    about: 'Mixing vectors, finding the weights, spans, lengths and angles in many dimensions, and points in between.',
  },
  {
    id: 'matrix-machines',
    title: 'Endless matrix machines',
    about: 'What a matrix does with vectors: turns, shadows, chains, ways back, determinants, perspective, networks and factories.',
  },
  {
    id: 'spaces-and-bases',
    title: 'Endless spaces and bases',
    about: 'What a matrix loses and reaches, bases, dimensions, your own directions, polynomials as vectors, magic squares and codes.',
  },
  {
    id: 'lengths-and-right-angles',
    title: 'Endless lengths and right angles',
    about: 'Nearest points and shadows, straight bases, machines that keep lengths, least squares, projections, mirrors, waves and pictures.',
  },
  {
    id: 'eigenvalues',
    title: 'Endless eigenvalues',
    about:
      'Directions that a matrix only stretches, powers and sequences, steady states, turns and springs, bowls and saddles, singular values and the widest direction.',
  },
  {
    id: 'logic',
    title: 'Endless logic',
    about:
      'Truth tables, statements that mean the same, knights and knaves, valid arguments, for all and there is, proofs, induction, and things that never change.',
  },
  {
    id: 'sets',
    title: 'Endless sets and relations',
    about:
      'Members and subsets, unions and Venn diagrams, counting without doubles, kinds of functions, equivalence, orders, shortcuts, and sets that never end.',
  },
  {
    id: 'counting',
    title: 'Endless counting',
    about:
      'Codes and orders, teams and ways through a city, stars and bars, pigeonholes, wrong hats, groups, rules that go one step back, coins, and brackets that match.',
  },
  {
    id: 'networks',
    title: 'Endless networks',
    about:
      'Dots and lines with a drawing: degrees, steps, bridges, drawing in one stroke, trees, cheapest nets, shortest ways, colors, pairs, flows, and faces without crossings.',
  },
  {
    id: 'whole-numbers',
    title: 'Endless whole numbers',
    about: 'Rests, bases, gcd and lcm, whole solutions, primes and divisors, check digits, inverses, two clocks at once, huge powers, Fermat and Euler.',
  },
  {
    id: 'encryption',
    title: 'Endless encryption math',
    about:
      'Secret writing, XOR, prime tests, orders and logarithms, Diffie–Hellman, RSA, signatures, squares, splitting numbers, groups, curves and shared secrets.',
  },
]);
