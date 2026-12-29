<p align="center">
  <img src="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/banner.svg" alt="SparkQuill: strike a spark, prove what you know. A quiz builder and study terminal." width="100%">
</p>

<p align="center">
  <a href="https://github.com/EthicSyber/sparkquill/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/EthicSyber/sparkquill/ci.yml?branch=main&style=for-the-badge&label=CI&labelColor=0a0e17&color=3dff9a&logo=githubactions&logoColor=3dff9a"></a>
  <a href="https://ethicsyber.github.io/sparkquill/"><img alt="Site" src="https://img.shields.io/website?url=https%3A%2F%2Fethicsyber.github.io%2Fsparkquill%2F&style=for-the-badge&label=Site&labelColor=0a0e17&up_color=00e5ff&logo=github&logoColor=00e5ff"></a>
  <a href="https://pypi.org/project/sparkquill/"><img alt="PyPI" src="https://img.shields.io/pypi/v/sparkquill?style=for-the-badge&label=PyPI&labelColor=0a0e17&color=ff2e97&logo=pypi&logoColor=ff2e97"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-00e5ff?style=for-the-badge&labelColor=0a0e17&logo=python&logoColor=00e5ff">
  <img alt="No dependencies" src="https://img.shields.io/badge/dependencies-0-3dff9a?style=for-the-badge&labelColor=0a0e17">
  <a href="https://github.com/EthicSyber/sparkquill/blob/main/LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-ffb020?style=for-the-badge&labelColor=0a0e17"></a>
</p>

<p align="center"><code>// knowledge terminal online</code></p>

<p align="center">
  <a href="https://ethicsyber.github.io/sparkquill/docs.html"><b>Docs</b></a> ·
  <a href="https://ethicsyber.github.io/sparkquill/docs/build-a-deck.html">Build a deck</a> ·
  <a href="https://ethicsyber.github.io/sparkquill/docs/sharing.html">Share a deck or lab</a> ·
  <a href="https://ethicsyber.github.io/sparkquill/api.html">Python API</a> ·
  <a href="https://ethicsyber.github.io/sparkquill/docs/cli.html">Command line</a>
</p>

<img src="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/divider.svg" alt="" width="100%">

## ⚡ What it is

SparkQuill is a quiz builder and study tool in two halves:

| | |
|---|---|
| **`>_` Python package** | `sparkquill` handles the data: strict validation of the one deck format, conversion of old files, CSV import and export, a terminal quiz, and the website build (including every Academy lesson page). Standard library only. |
| **`</>` Static website** | HTML, CSS and JavaScript, no frameworks, for GitHub Pages: a home page with your progress, the Academy's lesson tracks, a quiz library and runner, a simulated Terminal Lab and an in-browser deck builder, in a neon cyber theme. |

SparkQuill grew out of my earlier QuizModel project, which included study notes for networking and is now part of it. All 308 of its questions are here, and SparkQuill adds cybersecurity cert, command-line, coding and Cisco networking practice: **71 decks, 4,211 questions and 76 terminal labs**. The **Academy**, which started as my CodingAcademy app, adds **thirty-three lesson tracks** for C#, ASP.NET Core, JavaScript, HTML & CSS, page design, Python, Rust, C, C++, Java, SQL, NoSQL, KQL and Linux.

<p align="center">
  <img src="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/screenshot-library.png" alt="The SparkQuill deck library: a search box, filters by area, system, exam and topic, and cards for the networking decks." width="49%">
  <img src="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/screenshot-typed.png" alt="A typed-answer question: the player typed the command w at a Bash prompt and got ACCESS GRANTED." width="49%">
</p>

## 🎬 See it in action

Six short recordings of the site. Click one to see it full size, or its name to try that part yourself.

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-quiz.gif"><img src="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-quiz.gif" alt="Searching the quiz decks for Linux, starting a run, and typing uptime and w as answers. Both get ACCESS GRANTED." width="100%"></a><br>
      <strong><a href="https://ethicsyber.github.io/sparkquill/quizzes.html">Quizzes</a></strong><br>Find a deck, read the short lesson, then type the answer before the clock runs out.
    </td>
    <td width="50%" valign="top">
      <a href="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-lab.gif"><img src="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-lab.gif" alt="A Linux lab in a simulated terminal: seven commands complete seven objectives, and the report says ROOT ACCESS." width="100%"></a><br>
      <strong><a href="https://ethicsyber.github.io/sparkquill/terminal.html">Terminal Lab</a></strong><br>Investigate a hacked server in a simulated shell. Seven objectives, ten minutes.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-academy.gif"><img src="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-academy.gif" alt="Searching the Academy for console.log, opening the JavaScript lesson, running its example and marking it as done." width="100%"></a><br>
      <strong><a href="https://ethicsyber.github.io/sparkquill/academy.html">Academy</a></strong><br>Search every lesson, run the code on the page, and mark the lesson done for XP.
    </td>
    <td width="50%" valign="top">
      <a href="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-data.gif"><img src="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-data.gif" alt="The data dashboard charts a server log by time and by IP address, filters it to failed passwords, and accepts the attacker's address." width="100%"></a><br>
      <strong><a href="https://ethicsyber.github.io/sparkquill/data.html">Data dashboard</a></strong><br>Open a log, chart it, filter it, and find the address behind an SSH attack.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-builder.gif"><img src="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-builder.gif" alt="Writing a deck called My home network in the builder, with one question about DNS, then playing it." width="100%"></a><br>
      <strong><a href="https://ethicsyber.github.io/sparkquill/builder.html">Deck builder</a></strong><br>Write a question, mark the right answer, and play your own deck.
    </td>
    <td width="50%" valign="top">
      <a href="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-share.gif"><img src="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/demo-share.gif" alt="Copying the share link of a deck, then opening it as someone else, looking at the questions and saving the deck." width="100%"></a><br>
      <strong><a href="https://ethicsyber.github.io/sparkquill/shared.html">Sharing</a></strong><br>Copy a link that holds the whole deck. Whoever opens it can look, save and play.
    </td>
  </tr>
</table>

## `{}` Academy

Lessons that teach, linked to the quizzes and labs that prove it stuck. Each lesson follows the same shape (why, pseudocode, step-by-step code, how it works, a challenge and a self-check) with hints and solutions you reveal when you're ready.

| School | Tracks |
|---|---|
| **C# and .NET** | C# full scale (F1.1–F4.5): four large programs from solid to expert, namely a scanner that finds vulnerable packages in your projects, a relay that never loses a message, a web server from bare sockets and a log that nobody can secretly change · The C# Guide (M0–M31) · Pocket Quest, a console RPG that becomes a web API · **Sentinel**, a SIEM-lite security log analyzer with an alerts API and a live dashboard · ASP.NET Core (A0–A21) · **Cinderdeep** (D0–D10), a stealth roguelike for the terminal with random levels, drones that hunt by sight and sound, replays and a bot that checks the balance · **Small C# tools** (T1–T6): a duplicate finder, a secret scanner for Git, a link checker, a password vault, a spreadsheet and a chat server |
| **Web** | JavaScript full scale (F1.1–F4.6): four large programs from solid to expert, with a checker for npm packages, a webhook service that loses nothing, a bundler that packs itself and an encrypted editor for many people at once · JavaScript (J0–J32) · HTML & CSS (H0–H22) |
| **Python** | Python full scale (F1.1–F4.6): four large programs from solid to expert: a network configuration auditor, a monitoring service, an SQL database, and a store on five servers that survives failures; Python projects (P0–P12): build a password generator, a folder organizer, a security log analyzer, a weather CLI, an expense tracker, a web scraper, a REST API, a live log dashboard, a file importer that holds up, a search engine for your notes and more · **Django** (D0–D22): a private command vault, then a help desk built to last, then full-scale projects for many teams |
| **Rust** | Rust full scale (F1.1–F4.6): four large programs from solid to expert, with a log search engine that reads 1 GB in under a second, a server that real Redis clients talk to, an async runtime of your own and a replicated store that keeps its promises while its machines die; Rust tools (R0–R11): build a word counter, a to-do list, an SSH attack detector, your own grep, a port checker, a website checker, a decoder that strangers can't crash, a small database that survives a crash and more |
| **C** | C full scale (F1.1–F4.7): four large programs from solid to expert, starting with a network traffic analyzer, a gateway that shares requests between web servers, a library for gzip files, and a TCP of its own that talks to Linux; C from the ground up (C0–C11): build a hex viewer, a word counter on your own hash table, a string library, an SSH log analyzer, a tiny shell, a settings file whose every failure is tested, an emulator for a games computer of 1977 and more |
| **C++** | C++ full scale (F1.1–F4.6): large programs from solid to expert, starting with a scanner that searches files with rules like YARA, with its own language, many threads, and the same answers as the real one, a decoy server that holds thousands of conversations in one thread and writes down what attackers try, a WebAssembly runtime that runs strangers' programs and passes the official tests, and a tool that runs a program with threads in every order that matters and shows the one that breaks it; C++ from the ground up (CX0–CX11): modern C++ from the first line, with security in every lesson. Break a careless version of each tool first, then build a password checker, a bill splitter that never loses a cent, a passphrase maker nobody can replay, a watcher for the visitors who try the doors of a web server, an access list, private temporary files, settings that survive a crash, a recorder for the last events, a look inside pictures that lie, a search for duplicate files with many threads, and a release with its protections proven |
| **Java** | Java full scale (F1.1–F4.5): large programs from solid to expert: a scanner that tells what a library can do to your computer, how your code gets there, and when a library was swapped, a sign-in service that stays up for weeks while others attack it, a small language that strangers may write scripts in, compiled to real Java classes, and a ledger on four machines that stays right when one of them lies; Java from the ground up (JV0–JV18), with secure coding in every lesson: build a till, a door lock, a password generator, a gift card, a badge reader, a box of notes, a tested Maven project, a log analyzer, links that work once, a bank with a database, a guest book, a ticket desk, a safe for secrets and a release that others can check, attack each one, and close the hole |
| **SQL** | SQL full scale (F1.1–F4.6): four large projects from solid to expert, all in PostgreSQL. A click log that answers who comes back and who pays, a map of who could take over a company, an extension with your own types and aggregates, and totals that stay right while everybody writes at once, checked in every possible order; SQL from the ground up (S0–S11): build a library catalogue and lending desk, a monthly sales report and an SSH attack hunt, in SQLite and PostgreSQL side by side, then a gift card ledger that eight tills at once can't break, and meeting rooms that can't be booked twice |
| **NoSQL** | NoSQL from the ground up (N0–N11): build a recipe box and the shop's sales report in MongoDB, a game leaderboard with sessions and rate limits in Redis, and an SSH attack hunt with aggregation pipelines, then a box office that can't sell a seat twice, and a map search for scooters that finds what's near you. NoSQL full scale (F1.1–F4.6): four large projects from solid to expert. Runbooks and incident logs in MongoDB, for people who work on them at the same time, a gate in front of an API on Redis that decides in a millisecond and never loses a count, a storage engine of your own that survives a power cut and speaks Redis's protocol, and a Cassandra cluster in two regions that goes on when one of them is cut off |
| **KQL** | KQL full scale (F1.1–F4.5): four large projects from solid to expert: one picture from six kinds of messy logs, a log database that takes in lines day and night and survives a killed engine, an engine that links small signs into the story of an attack, and a drill that attacks its own rules and measures what they catch, miss and cost; KQL threat hunting (K0–K12): investigate a password spray, a stolen account, a server break-in and a phishing email that became a beacon, in Microsoft Sentinel and Defender style logs, then turn the hunts into detections, a Sentinel dashboard and a risk score that adds up weak signals |
| **Databases** | Databases full scale (F1.1–F4.7): four large projects from solid to expert. A register of every machine in a company, an alarm desk on PostgreSQL and Redis that survives when every part of it is killed, a language for detection rules that means the same in PostgreSQL, KQL and MongoDB, and an evidence vault on eleven servers that keeps its promises while servers fail |
| **Linux** | Linux full scale (F1.1–F4.6): four large projects from solid to expert, starting with a tool that notices every change on a group of servers and finds eleven of twelve back doors, and one that keeps servers the way you've described them and lets you in again when you've locked yourself out, and your own container runtime that pulls a real OCI image apart, stacks it, boxes it, limits it with cgroups, gives it a network and drops its rights so an escape gains nothing, and a system image that verifies itself block by block, updates only from a source it can prove, and comes back from a power cut at any instant; Linux from the ground up (LX0–LX12): tidy a server somebody left behind, turn a web log into a report, build a shared folder with the right permissions, catch runaway processes, write a backup script and run it as a locked-down service, rescue a full disk, find out why a site can't be reached, solve a break-in from its logs, harden a server, then build a whole one from a script and restore it from its backup, every output from a real Ubuntu 26.04 machine |
| **Assembly and compilers** | Assembly from the ground up (AS0–AS11): start with a program of two instructions, find primes, sort a list, write a command-line tool that talks to the system, work out what four unknown functions do, build the checksum in ZIP files, find out why a program crashed, and finish with a tool like `wc` that handles 16 bytes at a time, in ARM64 for Apple silicon Macs and in x86-64, side by side; and Build your own compiler (CP0–CP12): turn a small language with types, functions and lists into fast programs for both processors, with an optimizer, register allocation and a fuzzer that hunts for your bugs |
| **Mathematics** | Arithmetic from the ground up (AR0–AR79), everything that comes before algebra. Unit 1, whole numbers: places, comparing, rounding, adding and subtracting in the head and on paper, the times table, long multiplication, long division, what comes first, powers, and questions in words. Unit 2, fractions: what they are, mixed numbers, shortening, comparing, all four operations, and a reason for every rule. Unit 3, decimals: places after the point, comparing, rounding, fractions and decimals, all four operations, units, very large and very small numbers, and prices. Unit 4, negative numbers: below zero, distances and opposites, all four operations with signs, powers, and what comes first. Unit 5, ratios and percentages: sharing, prices for one, maps, percentages in every direction, discounts, interest, and percentages in the news. Algebra from the ground up (AL0–AL68). Unit 1, solving equations: the arithmetic you need, keeping the balance, letters on both sides, fractions, formulas, and turning words into equations. Unit 2, lines and systems: points, slope, the equation of a line, parallel and perpendicular lines, and two equations at once. Unit 3, inequalities: number lines, the sign that turns around, and, or, absolute values, half planes, and several limits at once. Unit 4, powers and roots: the rules for exponents, scientific notation, square roots, and growth. Unit 5, polynomials: adding, multiplying, squaring and dividing them, and what their graphs show. Unit 6, factoring: common factors, pairs of numbers, special forms, and how to solve equations and shorten fractions with them. Unit 7, quadratic equations: completing the square, the quadratic formula, parabolas, and the largest and smallest value, with every step explained and graphs you can move. Geometry from the ground up (GE0–GE74). Unit 1, points, lines and angles: lengths, degrees, angles that add up, crossing and parallel lines, your first proof, and the angles of a triangle. Unit 2, congruent triangles: which three parts are enough, isosceles and right triangles, and the longest side. Unit 3, four sides and more: the angles of polygons, parallelograms, rectangles, rhombuses, trapezoids and kites, midsegments, and tilings. Unit 4, similar shapes: ratios, scale factors, similar triangles, measuring by shadows, and what happens to areas and volumes. Unit 5, right triangles: the theorem of Pythagoras with two proofs, distances, special triangles, and sine, cosine and tangent. Unit 6, circles: chords, arcs, inscribed angles, tangents, pi, and the circles of a triangle. Unit 7, area and volume: from rectangles and Heron's formula to prisms, cones and spheres. Unit 8, coordinates and moving shapes: slope, proofs with coordinates, slides, reflections, turns, symmetry and the shortest way, with proofs and pictures you can move. The track is complete. Algebra 2 from the ground up (AT0–AT62). Unit 1, functions: reading graphs, domain and range, functions in pieces, moving and stretching graphs, even and odd, rates of change, one function after another, and the way back. Unit 2, complex numbers: a root for minus one, calculating with i, every quadratic equation solved, and the plane that turns when you multiply. Unit 3, polynomials, fractions and roots: every zero, inequalities, fractions with letters, asymptotes, and equations with false solutions. Unit 4, exponentials and logarithms: growth, interest and e, what a logarithm is, its rules, equations with x in the exponent, and scales that count zeros. Unit 5, sequences and series: rules for rows of numbers, sums with and without an end, savings and loans, Pascal's triangle, and proof by induction. Trigonometry from the ground up (TR0–TR70). Unit 1, angles and the unit circle: angles that turn, radians, arcs and sectors, sine, cosine and tangent for every angle, exact values, and the speed of wheels and gears. Unit 2, waves: the graphs of all six functions, amplitude, midline, period and shift, formulas from pictures, tides and daylight, and what makes a tone. Unit 3, identities: short forms and proofs, sums and differences of angles, double and half angles, products, beats, and two waves in one. Unit 4, inverse functions and equations: back from a value to the angle, all solutions and those in one turn, equations with identities, inequalities, and questions that begin with "when". Unit 5, triangles without a right angle: the laws of sines and cosines, two triangles or none, areas, the circle around, courses at sea, and mountains from far away. Unit 6, vectors and polar form: arrows, wind and ropes, the dot product, polar coordinates, hearts and roses, De Moivre's formula, and all the roots of a number. Precalculus from the ground up (PC0–PC53). Unit 1, conic sections: circles, parabolas, ellipses and hyperbolas, dishes and headlights, orbits and whispering galleries, finding a bang by ear, one rule for all of them, and where curves meet. Unit 2, curves that move and points in space: a formula with a clock, wheels and throws, spheres, arrows in space, the cross product, planes and distances. Unit 3, systems and matrices: three unknowns, row moves, products, turning and mirroring pictures, determinants, inverses, the weather in the long run, and partial fractions. Unit 4, limits and rates of change: getting as close as you like, zero over zero, gaps and jumps, walls, far, far out, the speed of one moment, tangents, a slope for every place, and the area under a curve. Calculus from the ground up (CA0–CA91). Unit 1, derivatives: powers, products and quotients, waves, gears inside gears, the function that is its own slope, logarithms, curves where y hides, inverse functions, and slopes of slopes. Unit 2, what derivatives are good for: hills and valleys, bends, the highest of all, whole pictures, the mean value theorem, best shapes and prices, speeds that depend on each other, estimates, Newton's method, limits that fight, and one more piece. Unit 3, integrals: the way back from a slope, finding C, areas out of thin rectangles, the fundamental theorem, substitution, areas between curves, averages, and rates that add up. Unit 4, more ways to integrate: by parts, powers of waves, triangles under roots, fractions taken apart, trapezoids and Simpson's rule, areas without end, volumes, lengths, work, balance points, and areas around the pole. Unit 5, series: sums without an end, the tests that tell whether they settle, power series, Taylor polynomials and how good they are, the binomial series, and Euler's formula. Unit 6, differential equations: slope fields, step by step, separating letters, growth, cooling, crowds, places of rest, the integrating factor, tanks and circuits, springs, pushes from outside, and resonance. Statistics and probability from the ground up (ST0–ST95). Unit 1, data: categories and numbers, shares, the shape of a list, mean, median and mode, weights, growth and speed, quartiles, box plots and outliers, standard deviation, samples, z-scores, and pictures that mislead. Unit 2, chance: counting results, long runs, or and and, trees, at least once, drawing without putting back, what you already know, Bayes, orders and choices, expected values, variance, and three famous surprises. Unit 3, distributions: hits in n tries, at most and at least, waiting for the first one, rare events, chances as areas, the bell curve, z-scores, adding bells, why bells are everywhere, and when they aren't. Unit 4, samples and estimates: bias, drawing by lot, standard errors, confidence intervals for means and shares, how many people you need, the t distribution, two groups, small numbers, counting what you can't see, the bootstrap, and how to read a poll. Unit 5, tests: the null hypothesis, p-values, false alarms and misses, power, tests for shares and means, pairs, shuffled labels, chi-squared, many tests at once, and how large an effect is. Unit 6, connections: scatter plots, covariance, correlation and what it can't see, ranks, the line that fits best, residuals, how much is explained, regression to the mean, curves, forecasts, and why connected isn't caused. Linear algebra from the ground up (LA0–LA79). Unit 1, vectors and their combinations: lists where every place has a meaning, adding and stretching, linear combinations, finding the weights, rows and columns, the span, independence, chemical reactions, length and distance in any dimension, cosine similarity, two inequalities, points between points and Bézier curves, and traffic in a network. Unit 2, matrices as machines (LA16–LA31): mixing the columns, what makes a machine linear, landing places, turns, shears, shadows and mirrors, products as chains, the transpose, row moves as matrices, LU, the inverse, determinants as volumes and by elimination, sliding with one more number, perspective, networks, the economy, and a neural network that you can check by hand. Unit 3, spaces and bases (LA32–LA47): subspaces, what a matrix loses and what it can reach, bases, dimension, rank and nullity, the four spaces of a matrix, your own coordinates, change of basis, similar matrices, polynomials as vectors, the derivative as a matrix, curves through every point and shared secrets, magic squares, a code that finds and fixes a wrong digit, and tables of low rank. Unit 4, lengths and right angles (LA48–LA63): coordinates from dot products, nearest points on lines and planes, straightening a basis, matrices that keep lengths, QR, least squares, the best line and the best curve, projection matrices, the shortest solution, mirrors, functions and sound waves as vectors, how a photo gets small, and how a phone finds its place. Unit 5, eigenvalues (LA64–LA79): directions that a machine doesn't turn, diagonal matrices, a thousand steps at once, Fibonacci numbers, steady states, how the web is sorted, complex eigenvalues, symmetric matrices, bowls and saddles, linked equations, why bridges swing, the power method, the singular value decomposition, pictures with few numbers, and the widest direction in a table of data. Discrete math and number theory from the ground up (DM0–DM95). Unit 1, logic and proofs: statements, truth tables, if and then, De Morgan's rules, knights and knaves, circuits that add, for all and there is, valid arguments, direct proofs, proofs by contraposition, by contradiction, by cases and by induction, and things that never change. Unit 2, sets, functions and relations: subsets and power sets, Venn diagrams, proofs with sets, counting without counting twice, pairs, functions as arrows, injective and surjective, inverses, equivalence classes, orders and to-do lists, shortcuts through a network, endless sets of different sizes, and the barber who can't exist. Unit 3, counting: when to multiply and when to add, orders, teams, Pascal's triangle, proofs that count something twice, stars and bars, pigeonholes, wrong hats, groups and sums, rules that go one step back and the formulas behind them, generating functions, and brackets that match. Unit 4, graphs and networks: degrees, bridges, walks that a matrix counts, breadth-first search, Euler and Hamilton, trees, Kruskal and Dijkstra, two teams, colors, drawings without crossings, matchings, and the largest flow. Unit 5, whole numbers and primes: divisors and rests, number bases, Euclid and Bézout, the sieve, prime factors, perfect numbers, the prime number theorem, clocks, check digits, inverses, the Chinese remainder theorem, fast powers, Fermat and Euler. Unit 6, the math behind encryption: secret writing, XOR and the one-time pad, prime tests, primitive roots, discrete logarithms, the Diffie–Hellman key exchange, RSA, signatures and hashes, squares on a clock, splitting numbers, groups, finite fields, elliptic curves, shared secrets, and proofs that give nothing away. Calculus with several variables (MV0–MV79). Unit 1, surfaces and slopes: cuts and level curves, limits in the plane, partial derivatives, tangent planes, errors, the gradient, slopes in every direction, the chain rule, and equations that tie letters together. Unit 2, peaks and valleys: level places, the test with second derivatives, completing the square, the stand-in of second degree, the best line, the closest point, the best box, regions with an edge, Lagrange multipliers, and gradient descent. Unit 3, double and triple integrals: volumes from slices, both orders, regions with any border, averages, round coordinates, balance points, turning, solids, balls layer by layer, and the Jacobian. Unit 4, curves and vector fields: paths in space, speed, lengths, bends, integrals along a wire and through a field of arrows, potentials, energy, divergence and curl. Unit 5, flux and the big theorems: what crosses a curve, Green's theorem, areas from an edge, surfaces with two letters, normals, the size and weight of a surface, flux through a net, and the theorems of Stokes and Gauss. Numerical methods (NM0–NM79). Unit 1, rounding and errors: absolute and relative errors, digits that count, base 2 after the point, the 64 bits of a number, cancellation and how to avoid it, long sums, touchy questions, stable and unstable ways, the best step, and how to check a result. Unit 2, solving equations step by step: brackets and bisection, false position, Newton's method and how it fails, the secant method, the order of a method, fixed points, a way to jump ahead, zeros of polynomials, pivots, large systems round by round, several equations at once, and when to stop. Unit 3, curves through points: lines between measurements, Lagrange, Newton and Neville, how far off a curve can be, Runge's wild edges and Chebyshev's places, why forecasts fail, broken lines, splines, Bézier curves, and curves that learn the noise. Unit 4, slopes and areas from numbers: slopes from both sides, bends, noise that eats slopes, mixes in which errors cancel, trapezoids, middles, Simpson, Romberg and Gauss, short pieces where it's hard, endless ranges, and darts for many letters. Unit 5, simulating motion: steps by Euler, Heun, Runge and Kutta, steps that fit, springs, planets, pendulums, stiff problems, rabbits and foxes, epidemics, heat, and chaos. Abstract algebra (AB0–AB79). Unit 1, symmetry and groups: the moves of a square, permutations and their loops, even and odd, the sliding puzzle that can't be solved, the four rules of a group, clocks that add and multiply, and groups that are the same. Unit 2, inside a group: subgroups and family trees, cosets, why the sizes have to fit, Fermat and Euler, Cauchy and Sylow, conjugates, normal subgroups, quotient groups, and maps that keep the rule. Unit 3, groups at work: orbits, the turns of the solids, counting patterns, necklaces and dice, cycle indexes, Cauchy's theorem, ribbons and wallpaper, and Rubik's cube. Unit 4, rings and polynomials: zero divisors and units, whole numbers with i, polynomials over a clock, irreducible ones, unique factors and where they fail, ideals, and new fields. Unit 5, fields and codes: every finite field, codes that find and repair errors, scratched discs, numbers made of roots, what ruler and compass can't draw, the symmetry of an equation, and why there's no formula for degree five. Real analysis (RA0–RA79). Unit 1, numbers and limits: the holes between the fractions, supremum and infimum, what a limit really is, finding the place for epsilon, the rules for limits with their proofs, recursive sequences, the number e, and Cauchy sequences. Unit 2, infinite sums: telescopes, tests with their proofs, changing signs, sums in another order, products, 0.999... = 1, a tiny blanket for all fractions, and the Cantor set. Unit 3, continuity: epsilon and delta, kinds of gaps, strange functions, open, closed and compact sets, the theorems about closed intervals with their proofs, the devil's staircase, and fixed points. Unit 4, derivatives and integrals: slopes from the definition, the rules with proof, Rolle, the mean value theorem, L'Hôpital, rests of Taylor polynomials, lower and upper sums, which functions have an area, the fundamental theorem, and a logarithm made from an area. Unit 5, sequences of functions: point by point and uniform convergence, largest distances, swapping limits with areas and slopes, the M-test, power series, the exponential function and the waves from nothing, a curve without a slope anywhere, Bernstein's polynomials, and why differential equations have solutions. |

Plus a 49-page C# and .NET reference (a glossary of terms, a syntax cheat sheet, every keyword, the .NET platform from DI to EF Core, and step-by-step how-to pages), a 31-page JavaScript, HTML and CSS reference with runnable examples, a 32-page Python reference (built-ins, the standard library and the most useful libraries from PyPI), a 36-page Rust reference (ownership and borrowing, every core language topic, the standard library, Cargo, the most useful crates, and the compiler errors you'll meet most), a 27-page C reference (pointers and memory, the standard library and POSIX, Make and CMake, sanitizers and debuggers, secure C, and C with Rust), a 24-page C++ reference (types, ownership and lifetimes, templates, the standard library, threads, build tools, secure C++, and what the errors mean), a 29-page SQL reference (querying to window functions, transactions, schema design, indexes and query plans, JSON, SQL injection with tested code in four languages, and SQLite and PostgreSQL side by side, with every example's real output), a 27-page NoSQL reference (MongoDB documents, queries, aggregation, indexes, schema design and transactions; Redis data types, caching, rate limits and streams; NoSQL injection and locking both servers down, all run on MongoDB 8 and Redis 8 with real output), a 27-page KQL reference (filtering, summarize, time, parsing, JSON, joins, time series and charts, hunting patterns for sign-ins, processes and beacons, detection rules, and fast and safe queries, every query run on the real Kusto engine against a Sentinel-style security dataset you can load into a free cluster), a 37-page Linux reference (the shell, grep, sed and awk, disks, services, logs, SSH, firewalls, and the namespaces, cgroups and capabilities behind containers, every command run on real Ubuntu 26.04 machines), 35 networking study guides for the CCNA (cables, addressing, switching, wireless, routing, NAT, DNS, security, monitoring, automation and AI, linked from the CCNA decks, labs and exam topics), and setup docs. JavaScript and HTML examples run right in the page (in a sandboxed frame with no network), and HTML previews can be dragged narrower to test responsive CSS. Mark lessons done for XP, take the **quiz on each lesson** (every track has a lesson quiz deck, 8229 questions in all, built from the lessons' self-checks), keep notes on every page, and export them as JSON. All 1719 lessons are written. For what comes next, see the [ROADMAP](https://github.com/EthicSyber/sparkquill/blob/main/ROADMAP.md). Lessons are Markdown in `academy/`, checked by `sparkquill check` like decks and labs.

## `>_` Type the answer

Some things you should be able to type, not just recognise. A **typed-answer** question gives you a terminal prompt and checks what you enter:

<p align="center">
  <img src="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/terminal.svg" alt="sparkquill play: a Python question answered at a >>> prompt with print( s[::-1] ), and SparkQuill replies ACCESS GRANTED." width="85%">
</p>

| Match mode | Good for | Also correct |
|---|---|---|
| `command` | shell commands | `LS   -la` for `ls -la` |
| `abbrev` | Cisco IOS | `sh ip int br`, `copy run start` |
| `code` | Python, C#, JS, HTML, CSS | `print( 'hi' )` for `print('hi')` |
| `exact` | numbers, ids | ` 13100 ` |
| `regex` | several valid forms | `nmap -p- 10.11.1.5` or `nmap 10.11.1.5 -p-` |

A typed answer can also take several lines, such as a configuration block or a short function. It is checked line by line.

Write them in JSON, the web builder (with a box to test answers) or a spreadsheet. The format is in [docs/SCHEMA.md](https://github.com/EthicSyber/sparkquill/blob/main/docs/SCHEMA.md#typed-answers-type-command).

## `$_` Terminal Lab

Learn the command line and new languages by using them. A lab opens with a short briefing, then gives you a simulated shell or language console and a list of objectives. Type real commands or real code. Everything it prints comes from the lab file, so nothing runs on your machine. In Python, functions and loops can take several lines, as in the real REPL. Tab completes commands and paths, and `man grep`, `dir /?` or `Get-Help Select-String` explain a command. In the basics and triage labs there are real files to explore, so `ls`, `cd`, `cat` and `grep` work anywhere, not only where the objectives send you.

| Track | Labs |
|---|---|
| **Linux** (bash) | Bash basics · The full disk and the lost config · Pipes, grep and friends · Users, groups and permissions · Lock down a shared folder · What's eating app01 · Bash scripting drills · No space left on device · Nobody can reach web1 · The quiet break-in · The server somebody else set up · The site is down (systemctl, journalctl, df) · Cron jobs and systemd timers · Incident triage · Scripts that survive real files · Where did the mail go? (ip, dig) · The picture that is a script (forensics) · One setting on every switch (Ansible) |
| **macOS** (zsh) | Persistence hunt · launchd agents and daemons · Scripting the Mac (osascript, defaults, mdfind) |
| **Windows** | CMD basics · PowerShell basics · CMD triage · PowerShell triage · Task Scheduler from PowerShell · From one-liners to scripts · The share that disappeared (Test-NetConnection, DNS) · An invoice that isn't one (forensics) · Who holds the keys to the domain? (Active Directory) · The laptop on the wrong Wi-Fi |
| **Python** (`>>>`) | REPL first steps · Loops and functions, line by line · Log and data drills · The analyst's standard library (hashlib, base64, ipaddress, re, json) |
| **C#** (`>`) | Interactive first steps · LINQ drills · Build an app with the dotnet CLI |
| **Rust** (`>>`) | REPL: vectors, strings and iterators · Build a project with cargo |
| **JavaScript** (`>`) | Node.js console: first steps |
| **Go** (`gore>`) | First steps in gore |
| **Cisco IOS** (`R1#`), tagged CCNA | First steps on a router · VLANs and trunks · Spanning tree · Router-on-a-stick and DHCP · Single-area OSPF · Troubleshooting a down branch · SSH and access lists · NAT and PAT · IPv6 and OSPFv3 · Port security and DHCP snooping · Slow, dead and noisy ports · EtherChannel with LACP · Ports for a PC, a phone and an access point · CDP and LLDP · DHCP relay · Static routes with a backup · HSRP and VRRP · AAA with TACACS+ · Backup and update over SCP · Extended access lists · Logs, time and SNMP |
| **Cisco IOS**, tagged CCNP | Multi-area OSPF · eBGP to two providers · EtherChannel and HSRP · EIGRP with a backup path · Redistribution without loops · Steering BGP with path attributes |

Basics labs have no clock; the rest are timed (8 to 15 minutes). The Cisco labs have real IOS modes: `enable`, `conf t`, `interface g0/1`, `exit`, `end` and `do show ...` move you around as they would on a router, and every word can be shortened (`sh ip int br`). `show running-config` prints the configuration you typed, with `| section` and `| include`. SparkQuill is not affiliated with Cisco.

### ⏱️ Speed run

One task, one command, a few seconds. The [speed run](https://ethicsyber.github.io/sparkquill/speedrun.html) page has six ladders of 16 commands: Linux files and text, Linux services and network, CMD, PowerShell, Cisco IOS and Git. Each climbs from `pwd` level to the commands you look up. Right answers in a row multiply your points, up to four times, and a miss costs one of three lives and shows the answer. The ten best runs of each ladder stay on a leaderboard in your browser. A practice run has no clock.

### 🛠️ Lab builder

Write a lab of your own on the [lab builder](https://ethicsyber.github.io/sparkquill/lab-builder.html) page, or start from a published one: a scenario, objectives, files and outputs. It checks every accepted answer while you type, and the terminal next to the form plays the lab as it is right now. Save it in your browser, share it with a link, or export the file.

### 🗄️ SQL console

The Labs page also opens the **SQL console**: real SQLite running in your browser (compiled to WebAssembly), loaded with the shop database the SQL reference uses. Run any query, change the data and reset it, or work through 16 exercises from `SELECT` to window functions. Your answer is marked right when it returns the same rows as the model solution, so any correct query counts. Nothing is sent anywhere.

### 📊 Data dashboard

Open a data file, filter it, chart it and read its rows, right in the browser: **CSV** and other separated text, **JSON** and JSON Lines, **logs** (syslog, web server, application, key=value, IIS and Zeek), **Excel**, **SQLite**, **Parquet** and **XML**, also gzipped or zipped. The page works out the format from the file itself. Group by any column, measure totals, averages or medians, split by a second column, click a bar to filter by it, and save what is left as CSV. Files are read in the page and never sent anywhere.

Nine practice files come with 27 questions to answer from the data: find the address behind an SSH attack, the page that stopped a shop taking orders, the account a password spray opened, and more. Each question has a hint and a **Show me how** button.

### 🏆 XP, ranks and badges

Every lab, quiz and speed run earns XP: points per objective, a bonus for clearing the lab, and more for no hints, no wrong commands and beating half the clock. Climb seven ranks from Newbie to Root, keep a daily streak, and unlock badges like Polyglot (three shells or languages), Cross-platform (Linux, macOS and Windows) and Code runner (Python, C# and Rust).

On top of that, **every track, group of labs and exam has its own achievements**, 1820 in all, named for what you did in it: Beacon finder for following a phishing mail to its beacon, Shell spawned for writing a shell in C, Masquerade spotted for finding the svchost that isn't. They come in four tiers: foothold, escalation, root and zero-day. The Achievements page shows what each one takes, which are close, and the day you unlocked the rest. Work you did before counts.

The site keeps your profile in the browser, and **Back up** saves it with everything else the browser keeps (quiz history, memory cards, flags, paused runs, lab results, notes, your own decks and labs, your color theme) in one file that **Restore** merges back; in the terminal, `sparkquill profile` shows it and `sparkquill profile --export` and `--import` use the same backup file.

Type `hint` when stuck and `tasks` to see what is left. Play them on the site or in your terminal:

```bash
sparkquill labs                         # list the labs
sparkquill lab linux-incident-triage    # run one (add --no-timer to practise)
sparkquill lab python-repl-basics       # a language console
sparkquill achievements                 # what each track, lab and exam unlocks
sparkquill profile                      # your XP, rank, streak and badges
sparkquill profile --export backup.json # back up (the website can restore it)
```

Questions can also carry a **lesson** (a briefing shown before the question) and a **time limit**. Turn on "Timed challenge" and you have to answer before the clock runs out. Labs use their own format, described in [docs/SCHEMA.md](https://github.com/EthicSyber/sparkquill/blob/main/docs/SCHEMA.md#terminal-labs).

## 🗂 Decks

| Track | Decks |
|---|---|
| **Networking** | Subnetting and IP Addressing · Switching, VLANs and Spanning Tree · IP Routing and OSPF · Securing Switches and Routers · Cisco IOS Commands · Subnetting and Route Selection · Cables, Clients and Troubleshooting · Wireless Networking · DHCP, DNS and NAT · Access Lists and VPNs · Network Devices, Virtualization and Services · Network Management, Automation and AI (all tagged CCNA), The OSI Model |
| **Cybersecurity** | Security Foundations (Security+) · Security Operations and Incident Response (CySA+) · Penetration Testing Engagements (PenTest+) · Securing AI Systems (SecAI+) · Penetration Testing Basics (eJPT) · Ethical Hacking Techniques (CEH) · Hands-on Pentesting (OSCP+) · Advanced Pentesting (CPENT) |
| **Command line** | System recon: Linux · macOS · Windows, Shells and their use cases |
| **Code** | Python Fundamentals · C# Fundamentals · Rust Fundamentals · Java Fundamentals · C Fundamentals · C++ Fundamentals · SQL Fundamentals · NoSQL Fundamentals · KQL Fundamentals · Web Development Fundamentals · HTTP Status Codes |
| **Math** | Four Operations · Fractions · Decimals · Negative Numbers · Ratios and Percentages · Solving Equations · Lines and Systems of Equations · Inequalities and Absolute Value · Powers and Roots · Polynomials · Factoring · Quadratic Equations · Lines and Angles · Congruent Triangles · Quadrilaterals and Polygons · Similar Shapes · Right Triangles · Circles · Area and Volume · Coordinates and Moves · Functions · Complex Numbers · Zeros, Fractions and Roots · Exponentials and Logarithms · Sequences and Series · Angles and the Unit Circle · Waves · Identities · Trigonometric Equations · Triangles without a Right Angle · Vectors and Polar Form · Conic Sections · Curves and Space · Systems and Matrices · Limits and Rates of Change · Derivatives · Derivatives at Work · Integrals · Integrals at Work · Series · Differential Equations · Surfaces and Slopes · Peaks and Valleys · Double and Triple Integrals · Curves and Vector Fields · Flux and the Big Theorems · Rounding and Errors · Solving Step by Step · Curves Through Points · Slopes and Areas from Numbers · Simulating Motion · Symmetry and Groups · Inside a Group · Groups at Work · Rings and Polynomials · Fields and Codes · Limits of Sequences · Infinite Sums · Continuity · Slopes and Areas with Proof · Sequences of Functions · Describing Data · Chance · Distributions · Samples And Estimates · Tests · Connections · Vectors And Combinations · Matrices As Machines · Spaces And Bases · Lengths And Right Angles · Eigenvalues · Logic And Proofs · Sets, Functions And Relations · Counting · Graphs And Networks · Whole Numbers And Primes · Math Behind Encryption |
| **Other** | Computing trivia |

Decks, labs and Academy pages are named for their subject and tagged with the **area** they cover, the **system** they are aimed at and the **exam** they help with. The Quizzes and Labs pages filter by all three, and so does `sparkquill list --tag routing --tag ccna`.

The decks tagged with an exam are original questions mapped to each exam's public objectives. SparkQuill is not affiliated with or endorsed by CompTIA, OffSec, EC-Council or INE.

## 🔒 One format, enforced everywhere

Every deck is a `sparkquill.deck/1` JSON file in `decks/`, defined by [`schema/deck.schema.json`](https://github.com/EthicSyber/sparkquill/blob/main/schema/deck.schema.json). The Python validator, the web validator and the JSON Schema are kept identical by shared test fixtures. Anything else is refused, with the reason and the fix:

```
$ sparkquill validate old-quiz.json
✗ SQ_LEGACY_FORMAT: old-quiz.json is not a SparkQuill deck.
  > Deck files must start with "schema": "sparkquill.deck/1". See docs/SCHEMA.md.
```

The same applies to the web builder's **Import JSON**, the `decks/` folder (stray files stop the build), and CI.

## 🚀 Quick start

Just want to study in the terminal?

```bash
pip install sparkquill
sparkquill list                  # every built-in deck
sparkquill play oscp --limit 10  # typed questions show a shell prompt
```

Want to build a site of your own on it, without my decks, labs and lessons?

```bash
pip install sparkquill-core                # the code only; install this or sparkquill, not both
sparkquill init my-site --name "My site"   # with one small example of each to build on
cd my-site && sparkquill serve             # http://localhost:8080
```

`pip install sparkquill` has all the content, and `sparkquill init my-site` then starts a copy with everything in it (`--no-data` leaves it out).

Working on SparkQuill itself:

```bash
cd ~/Developer/sparkquill
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'

sparkquill serve                             # build the site, open http://localhost:8080
sparkquill play ccna-subnetting --limit 10   # or quiz yourself in the terminal
```

More in [docs/QUICKSTART.md](https://github.com/EthicSyber/sparkquill/blob/main/docs/QUICKSTART.md). Every command, the library API and the errors are in the [Python reference](https://github.com/EthicSyber/sparkquill/blob/main/docs/PYTHON.md).

## ✨ Features

**Python (`sparkquill`)**

- `validate`, `check` and `build`: strict checks on decks *and* the web app (Content Security Policy, links, banned JavaScript, matching versions) before anything is written
- `share` and `import-link`: a whole deck or lab in one link, made or opened from the terminal
- `import-csv` and `export-csv`: edit questions in a spreadsheet
- `play`: a terminal quiz in the same neon style, with exhibits, multi-select, ordering, matching, typed answers, lessons, timers and a results breakdown
- `lab` and `labs`: simulated bash, zsh, CMD and PowerShell sessions and Python, C# and Rust consoles, with objectives, hints and a clock
- `profile`: your XP, rank, streak and badges, and backups the website can restore
- `academy`: the Academy's tracks and lessons
- `new`, `info`, `schema` and `serve`
- A typed API (`Deck`, `Question`, `QuizSession`), atomic and canonical file writes, and the **SparkQuill exceptions toolkit** (`SparkQuillError` plus subclasses with stable `SQ_*` codes, shared with the web app)

**Website**

- One menu on every page: Home, Quizzes, Labs, Academy, Docs, Python API, GitHub and PyPI icons, the color theme button, and a link to the [author's profile](https://ethicsyber.github.io/cyber-profile/) (it folds into a Menu button on phones and tablets)
- The **Academy**: lesson tracks with callouts, reveal-on-click hints and solutions, highlighted code, runnable JavaScript and HTML, notes in Markdown, progress, and full-text search over every lesson and reference page
- A home page with your rank, XP, badges and the runs you can pick up again
- **Works offline**: install it like an app, or save the quizzes, labs and tools (about 2 MB) or everything with the Academy (about 14 MB) in your browser. The copy updates itself and only downloads what changed
- A deck library with search, tag filters, best and last scores, and resume
- Configurable runs: question count, difficulty, category, and shuffling
- **Mock exams** for the cert decks: questions shared out by exam domain, on the clock, marked at the end
- **Exam topics**: how much of every topic you have covered, understood and mastered, with levels, XP and badges, and practice for each topic. CCNA v2.0, where most topics have a lab and a mock exam draws on all its decks, and Security+, CySA+, PenTest+, SecAI+, CEH, eJPT, OSCP+ and CPENT (in the terminal: `sparkquill exams security-plus`)
- Network diagrams in questions, each described in words for screen readers and the terminal
- Multiple choice, true/false, select-all-that-apply, putting things in order, matching pairs, and **typed answers** at a terminal prompt
- Lessons before questions and **timed challenges** with a visible countdown
- **Exam mode**: one clock for the whole run at the pace of the CCNA exam, and nothing marked until the end (in the terminal: `sparkquill play DECK --exam`)
- **Endless practice**: subnetting, wildcard mask, binary and hex, routing, arithmetic, equation, quadratics and angle questions made on the spot, each with its working (in the terminal: `sparkquill generate subnetting`)
- **Study runs from every deck at once**: questions due today (spaced repetition with five memory boxes), your weak spots, and the questions you flagged
- A **statistics page** with score trends by deck and category, time per question and streaks, and CSV files of your runs, questions and answers
- A **Terminal Lab** with command history, Tab completion, manual pages, files to explore, hints, pause and resume, best times and a lab report
- **Speed runs**: timed command ladders with a combo multiplier, three lives and a leaderboard
- **Math tools**: type a line of math and get the exact answer, the steps and the graph, from fractions to calculus, matrices and statistics (in the terminal: `sparkquill math "2x + 3 = 11"`)
- **Math in questions**: formulas, answers marked by their value (`1/2`, `0.5` and `2/4` are the same), and graphs with sliders and points to drag
- A **SQL console** with real SQLite in the browser and exercises that check your query's rows
- A **data dashboard** that opens CSV, JSON, logs, Excel, SQLite, Parquet and XML files, with practice files and questions
- XP, ranks, badges and daily streaks
- Achievements for every track, lab and exam
- Exhibits that show router and switch output in a monospace block
- Instant feedback with explanations, a breakdown by category and difficulty, and "retry missed"
- A builder with live validation, undo and redo, drag to reorder, local saving, and JSON export and import (SparkQuill format only)
- **Share a deck or lab by link**: all of it is packed into the address, so it opens in the other person's browser with no account and no server. Bigger ones open from a public file or Gist on GitHub
- **Eight color themes**, from Neon Grid to Amber Terminal and High Contrast, and a list of every **keyboard shortcut** (press `?`)
- Soft cyber touches: drifting sparks on the home page, neon hover, and a spark burst for new badges and ranks
- Keyboard play (`1`–`8`, `F` to flag, `Enter`); respects reduced-motion and high-contrast settings
- A strict CSP, no `innerHTML` anywhere, and fault screens instead of blank pages

## 🧬 Layout

```
src/sparkquill/   Python package: errors, schema, matching, models, files, share, csvio, catalog, engine, labs, academy, mdhtml, highlight, build, tui, cli
web/              Website source: HTML pages, assets/css, assets/js/{core,ui,pages}
decks/            The published quizzes (*.json), strict
labs/             The terminal labs (*.json), strict
academy/          The Academy: docs/, reference shelves and tracks/<track>/ lessons as Markdown, strict
schema/           deck.schema.json and lab.schema.json, the canonical formats
tests/            pytest suites, tests/js (node:test), tests/fixtures (shared by both)
scripts/          make_fixtures.py and the other generators
docs/             BUILD-A-DECK, SHARING and MATH (guides), PYTHON (reference), CLI, SCHEMA, ERRORS, QUICKSTART, TESTING, RELEASING; pictures/ for the guides, assets/ for this README
examples/         quickstart.py
_site/            Build output (git-ignored); what GitHub Pages publishes
```

## 📡 Deploy

Push to `main` on GitHub and set **Settings → Pages → Source** to **GitHub Actions**. The CI workflow runs every test, builds with `sparkquill build`, opens the built pages in a browser, and only when all of that passes publishes the same `_site/` to `https://ethicsyber.github.io/sparkquill/`.

<img src="https://raw.githubusercontent.com/EthicSyber/sparkquill/main/docs/assets/divider.svg" alt="" width="100%">

## 📚 Docs

Everything is on the site's [**Docs** page](https://ethicsyber.github.io/sparkquill/docs.html), and the same files are here on GitHub.

| | On the site | On GitHub |
|---|---|---|
| **Build your first deck**: a quiz of your own in the browser, step by step, with pictures | [read](https://ethicsyber.github.io/sparkquill/docs/build-a-deck.html) | [BUILD-A-DECK.md](https://github.com/EthicSyber/sparkquill/blob/main/docs/BUILD-A-DECK.md) |
| **Share a deck or lab**: a link, a Gist or a file, and what to do when one doesn't open | [read](https://ethicsyber.github.io/sparkquill/docs/sharing.html) | [SHARING.md](https://github.com/EthicSyber/sparkquill/blob/main/docs/SHARING.md) |
| **Math in questions and lessons**: formulas, answers marked as math, and graphs people can move | [read](https://ethicsyber.github.io/sparkquill/docs/math.html) | [MATH.md](https://github.com/EthicSyber/sparkquill/blob/main/docs/MATH.md) |
| **Python API**: every command, function and error, with recipes | [read](https://ethicsyber.github.io/sparkquill/api.html) | [PYTHON.md](https://github.com/EthicSyber/sparkquill/blob/main/docs/PYTHON.md) |
| **Command line**: all commands on one page, and the spreadsheet columns | [read](https://ethicsyber.github.io/sparkquill/docs/cli.html) | [CLI.md](https://github.com/EthicSyber/sparkquill/blob/main/docs/CLI.md) |
| **Deck and lab format**: every field, with examples | [read](https://ethicsyber.github.io/sparkquill/docs/schema.html) | [SCHEMA.md](https://github.com/EthicSyber/sparkquill/blob/main/docs/SCHEMA.md) |
| **Error codes**: what each `SQ_` code means | [read](https://ethicsyber.github.io/sparkquill/docs/errors.html) | [ERRORS.md](https://github.com/EthicSyber/sparkquill/blob/main/docs/ERRORS.md) |

Working on SparkQuill itself: [Quickstart](https://github.com/EthicSyber/sparkquill/blob/main/docs/QUICKSTART.md) · [Testing](https://github.com/EthicSyber/sparkquill/blob/main/docs/TESTING.md) · [Releasing](https://github.com/EthicSyber/sparkquill/blob/main/docs/RELEASING.md) · [ROADMAP](https://github.com/EthicSyber/sparkquill/blob/main/ROADMAP.md) · [CHANGELOG](https://github.com/EthicSyber/sparkquill/blob/main/CHANGELOG.md) · [CLAUDE.md](https://github.com/EthicSyber/sparkquill/blob/main/CLAUDE.md)

## 🛡 Privacy

There is no backend, account, analytics or tracking. The website keeps scores, paused runs, custom decks, Academy progress and notes in your browser's local storage.

## ⚖️ Licence and credit

SparkQuill is created and maintained by **[EthicSyber](https://github.com/EthicSyber)** and released under the [MIT licence](https://github.com/EthicSyber/sparkquill/blob/main/LICENSE).

You're free to use, change and share it, including in commercial work. The one condition is that you keep the copyright notice, `Copyright (c) 2026 EthicSyber`, and the licence text with any copy or substantial part of the code. If SparkQuill helps you pass an exam, a mention or a link back is appreciated.

The SQL console and the data dashboard use [sql.js](https://github.com/sql-js/sql.js) (MIT licence, Copyright (c) 2017 sql.js authors), shipped unchanged with its licence in `web/assets/vendor/sql.js/`, and [SQLite](https://sqlite.org/), which is in the public domain.

<p align="center"><sub><code>SPARKQUILL v1.4.1</code> · built by <a href="https://github.com/EthicSyber">EthicSyber</a> · <code>ACCESS GRANTED</code></sub></p>
