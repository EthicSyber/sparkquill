---
title: "J32: Firewall, a game in the browser"
group: "Part 5: Real-world JavaScript"
summary: "Build a complete little arcade game with canvas: a ball, a bar and three walls of bricks. It runs at the same speed on every screen, works with keys, mouse and finger, and a bot plays it for an hour in under a second to look for mistakes."
decks: [web-dev]
---
## What you'll build

**Firewall** is a classic: a ball, a bar, and a wall that has to come down. This is the finished game. Press **▶ Run**, click in the picture, and play a round before you read on.

```html run
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Firewall</title>
  <style>
body { margin: 0; padding: 12px; background: #05070f; color: #d7e3ff; font: 16px/1.4 system-ui, sans-serif; }
main { max-width: 400px; margin: 0 auto; }
canvas { display: block; width: 100%; aspect-ratio: 320 / 400; border: 1px solid #3df5ff; touch-action: none; }
.bar { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; white-space: pre-wrap; }
button { font: inherit; padding: 4px 12px; color: inherit; background: #14203a; border: 1px solid #3df5ff; border-radius: 4px; }
button:focus-visible { outline: 3px solid #ffb347; outline-offset: 2px; }
#status { min-height: 2.8em; margin: 8px 0 0; }
  </style>
</head>
<body>
  <main>
    <div class="bar"><span id="numbers"></span><button id="sound" type="button">Sound: off</button></div>
    <canvas role="img" aria-label="A ball, a bar at the bottom and a wall of bricks at the top"></canvas>
    <p id="status" role="status"></p>
  </main>
  <script type="module">
// game.js: the rules. No canvas, no keyboard, no clock, so Node can play it too.
const W = 320, H = 400;              // the world is always this big, whatever the screen
const STEP = 1 / 120;                // seconds. The world only ever moves by this much
const R = 5;                         // the ball's radius
const PADDLE_Y = H - 24, PADDLE_W = 60, PADDLE_H = 8, PADDLE_SPEED = 360;
const START_SPEED = 210, TOP_SPEED = 420;
const COLUMNS = 8, BRICK_W = 36, BRICK_H = 14, GAP = 3;

const LEVELS = [
  ["11111111", "11111111", "11111111"],
  ["1.1..1.1", "22222222", "1.1..1.1", "11111111"],
  ["22222222", "2......2", "2.1111.2", "2.1111.2", "2......2"],
];

const clamp = (n, low, high) => Math.min(Math.max(n, low), high);

function newGame() {
  const game = { phase: "ready", level: 0, lives: 3, score: 0, events: [], paddle: { x: W / 2, y: PADDLE_Y, w: PADDLE_W, h: PADDLE_H } };
  startLevel(game);
  return game;
}

function startLevel(game) {
  const left = (W - COLUMNS * (BRICK_W + GAP) + GAP) / 2;
  game.bricks = LEVELS[game.level % LEVELS.length].flatMap((row, r) => [...row].flatMap((hits, c) => hits === "." ? [] : [{
    x: left + c * (BRICK_W + GAP), y: 40 + r * (BRICK_H + GAP), w: BRICK_W, h: BRICK_H, hits: Number(hits),
  }]));
  game.speed = START_SPEED + 20 * game.level;
  putBallOnPaddle(game);
}

function putBallOnPaddle(game) {
  game.phase = "ready";
  game.ball = { x: game.paddle.x, y: PADDLE_Y - R - 1, vx: 0, vy: 0 };
}

function launch(game) {
  if (game.phase !== "ready") return;
  game.phase = "playing";
  aim(game, 0.3);
}

// Send the ball up. -1 is far to the left, 0 straight up, 1 far to the right.
function aim(game, where) {
  const angle = clamp(where, -1, 1) * Math.PI / 3;          // at most 60 degrees from straight up
  game.ball.vx = game.speed * Math.sin(angle);
  game.ball.vy = -game.speed * Math.cos(angle);
}

// Does the ball touch this box? If so, move it out and turn it round.
function bounce(ball, box) {
  const nearX = clamp(ball.x, box.x, box.x + box.w);        // the point of the box that's nearest to the ball
  const nearY = clamp(ball.y, box.y, box.y + box.h);
  const dx = ball.x - nearX, dy = ball.y - nearY;
  if (dx * dx + dy * dy >= R * R) return false;
  if (Math.abs(dx) > Math.abs(dy)) {                        // from the side
    ball.vx = Math.sign(dx) * Math.abs(ball.vx);
    ball.x = nearX + Math.sign(dx) * R;
  } else {                                                  // from above or below
    const side = Math.sign(dy) || -Math.sign(ball.vy);
    ball.vy = side * Math.abs(ball.vy);
    ball.y = nearY + side * R;
  }
  return true;
}

// Move the world by one STEP. `input` is { move: -1, 0 or 1 } or { target: x }.
function step(game, input) {
  const { paddle, ball } = game;
  const wish = input.target ?? paddle.x + input.move * W;
  paddle.x += clamp(wish - paddle.x, -PADDLE_SPEED * STEP, PADDLE_SPEED * STEP);
  paddle.x = clamp(paddle.x, paddle.w / 2, W - paddle.w / 2);
  if (game.phase === "ready") ball.x = paddle.x;
  if (game.phase !== "playing") return;

  ball.x += ball.vx * STEP;
  ball.y += ball.vy * STEP;

  if (ball.x < R) { ball.x = R; ball.vx = Math.abs(ball.vx); game.events.push("wall"); }
  if (ball.x > W - R) { ball.x = W - R; ball.vx = -Math.abs(ball.vx); game.events.push("wall"); }
  if (ball.y < R) { ball.y = R; ball.vy = Math.abs(ball.vy); game.events.push("wall"); }

  const box = { x: paddle.x - paddle.w / 2, y: paddle.y, w: paddle.w, h: paddle.h };
  if (ball.vy > 0 && bounce(ball, box)) {
    game.speed = Math.min(game.speed * 1.03, TOP_SPEED);
    ball.y = paddle.y - R;
    aim(game, (ball.x - paddle.x) / (paddle.w / 2));        // where it lands decides where it goes
    game.events.push("paddle");
  }

  const hit = game.bricks.find((brick) => bounce(ball, brick));
  if (hit) {
    hit.hits -= 1;
    game.score += 10;
    game.events.push(hit.hits ? "crack" : "brick");
    if (!hit.hits) game.bricks.splice(game.bricks.indexOf(hit), 1);
    if (!game.bricks.length) {
      game.level += 1;
      game.events.push("level");
      startLevel(game);
    }
  }

  if (game.ball.y > H + R) {
    game.lives -= 1;
    game.events.push("lost");
    if (game.lives) putBallOnPaddle(game);
    else game.phase = "over";
  }
}

// Turns real time into a whole number of steps and keeps the rest for the next frame.
function makeClock() {
  let rest = 0;
  return (seconds) => {
    rest += Math.min(seconds, 0.1);                         // after a long pause, don't try to catch up
    const steps = Math.floor(rest / STEP + 1e-9);
    rest -= steps * STEP;
    return steps;
  };
}

// main.js: the screen, the keys, the sound and the clock.

const canvas = document.querySelector("canvas");
const pen = canvas.getContext("2d");
const status = document.querySelector("#status");
const numbers = document.querySelector("#numbers");
const soundButton = document.querySelector("#sound");
const calm = matchMedia("(prefers-reduced-motion: reduce)");

let game = newGame();
let paused = false;
let best = readBest();
let sparks = [];

// --- keys, mouse and finger ---
const down = new Set();
let target;                                 // where the pointer is, if it was used last

addEventListener("keydown", (event) => {
  if (event.key === " " && event.target === soundButton) return;    // here, Space presses the button
  if (["ArrowLeft", "ArrowRight", " "].includes(event.key)) event.preventDefault();     // don't scroll the page
  if (event.repeat) return;
  down.add(event.key);
  if (event.key.startsWith("Arrow")) target = undefined;
  if (event.key === " ") go();
  if (event.key === "p") setPaused(!paused);
});
addEventListener("keyup", (event) => down.delete(event.key));

canvas.addEventListener("pointermove", (event) => {
  const box = canvas.getBoundingClientRect();
  target = (event.clientX - box.left) / box.width * W;      // from screen pixels to the world's units
});
canvas.addEventListener("pointerdown", go);

addEventListener("blur", () => { down.clear(); setPaused(true); });
document.addEventListener("visibilitychange", () => { if (document.hidden) setPaused(true); });

function go() {
  if (paused) return setPaused(false);
  if (game.phase === "over") game = newGame();
  else launch(game);
  tell();
}

function setPaused(yes) {
  paused = yes && game.phase === "playing";
  tell();
}

function readInput() {
  if (target !== undefined) return { target };
  return { move: down.has("ArrowRight") - down.has("ArrowLeft") };
}

// --- sound: a short tone for each event ---
const TONES = { wall: 220, paddle: 330, crack: 440, brick: 550, level: 880, lost: 110 };
let audio;
soundButton.addEventListener("click", () => {
  audio = audio ? void audio.close() : new AudioContext();
  soundButton.textContent = audio ? "Sound: on" : "Sound: off";
});

function beep(name) {
  if (!audio) return;
  const tone = audio.createOscillator(), volume = audio.createGain();
  tone.type = "square";
  tone.frequency.value = TONES[name];
  volume.gain.setValueAtTime(0.05, audio.currentTime);
  volume.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.12);
  tone.connect(volume).connect(audio.destination);
  tone.start();
  tone.stop(audio.currentTime + 0.12);
}

// --- what the game tells the page ---
function handle(name) {
  beep(name);
  if (name === "brick" && !calm.matches) {
    for (let i = 0; i < 8; i++) {
      const angle = Math.random() * 2 * Math.PI;
      sparks.push({ x: game.ball.x, y: game.ball.y, vx: 80 * Math.cos(angle), vy: 80 * Math.sin(angle), left: 0.4 });
    }
  }
  if (name === "lost" || name === "level") tell();
  if (game.score > best) saveBest(best = game.score);
}

function tell() {
  status.textContent = paused ? "Paused. Space or a click goes on."
    : game.phase === "ready" ? `Level ${game.level + 1}. Space or a click starts the ball.`
    : game.phase === "over" ? `Game over with ${game.score} points. Space or a click starts again.`
    : "Move with the arrow keys, the mouse or a finger. P is pause.";
}

function readBest() {
  try { return Number(localStorage.getItem("firewall-best")) || 0; } catch { return 0; }
}
function saveBest(score) {
  try { localStorage.setItem("firewall-best", score); } catch { /* blocked or full: play on without it */ }
}

// --- drawing ---
function fitScreen() {
  const scale = canvas.clientWidth / W * devicePixelRatio;
  canvas.width = Math.round(W * scale);
  canvas.height = Math.round(H * scale);
  pen.setTransform(scale, 0, 0, scale, 0, 0);               // from here on, draw in the world's units
}

function draw() {
  pen.fillStyle = "#0a0f1e";
  pen.fillRect(0, 0, W, H);
  for (const brick of game.bricks) {
    pen.fillStyle = brick.hits > 1 ? "#ff4fd8" : "#ffb347";
    pen.fillRect(brick.x, brick.y, brick.w, brick.h);
  }
  const { paddle, ball } = game;
  pen.fillStyle = "#3df5ff";
  pen.fillRect(paddle.x - paddle.w / 2, paddle.y, paddle.w, paddle.h);
  pen.fillStyle = "#ffffff";
  pen.beginPath();
  pen.arc(ball.x, ball.y, R, 0, 2 * Math.PI);
  pen.fill();
  for (const spark of sparks) {
    pen.globalAlpha = spark.left / 0.4;
    pen.fillStyle = "#ffb347";
    pen.fillRect(spark.x - 1, spark.y - 1, 2, 2);
  }
  pen.globalAlpha = 1;
  const text = `Score ${game.score}   Best ${best}   Lives ${game.lives}`;
  if (numbers.textContent !== text) numbers.textContent = text;
}

// --- the loop ---
const stepsFor = makeClock();
let before;

function frame(now) {
  const seconds = (now - (before ?? now)) / 1000;
  before = now;
  if (!paused) {
    for (let n = stepsFor(seconds); n > 0; n--) step(game, readInput());
    for (const spark of sparks) {
      spark.x += spark.vx * seconds;
      spark.y += spark.vy * seconds;
      spark.left -= seconds;
    }
    sparks = sparks.filter((spark) => spark.left > 0);
    for (const name of game.events.splice(0)) handle(name);
  }
  draw();
  requestAnimationFrame(frame);
}

new ResizeObserver(fitScreen).observe(canvas);
tell();
requestAnimationFrame(frame);
  </script>
</body>
</html>
```

It's a small game, but it has what bigger ones have: a loop, a world with rules, collisions, levels, sparks, sound, a pause and a best score. (In this preview, the browser doesn't let the page save anything, so the best score is gone after each run. In your own copy it stays.)

## What you'll learn

- Drawing with `<canvas>`, sharp on every screen
- A loop with `requestAnimationFrame`
- Why games run too fast on some screens, and how **fixed steps** solve it
- Collisions between a circle and a box
- Input from keys, mouse and finger
- Short sounds without any sound files
- Keeping the rules apart from the screen, so that a program can play your game

You need Node 24 or later for the tests. There's nothing to install.

## Step 1: a picture made of numbers

A canvas is an empty picture. You get a *context* from it, which works like a pen: choose a colour, then draw a shape. Positions start at the top left, and `y` grows **downwards**.

```html run
<canvas width="320" height="120"></canvas>
<script>
  const pen = document.querySelector("canvas").getContext("2d");

  pen.fillStyle = "#0a0f1e";
  pen.fillRect(0, 0, 320, 120);             // x, y, width, height

  pen.fillStyle = "#ffb347";
  pen.fillRect(40, 20, 36, 14);

  pen.fillStyle = "#ffffff";
  pen.beginPath();
  pen.arc(160, 70, 5, 0, 2 * Math.PI);      // middle x, middle y, radius, from, to
  pen.fill();
</script>
```

There are no elements in there. Once the brick is drawn, it's only coloured dots: you can't move it, click it or style it. To move something, you clear the picture and draw everything again in its new place. That sounds wasteful, and it's what every game does, many times a second.

## Step 2: a loop, and a mistake

`requestAnimationFrame(f)` asks the browser to call `f` once, just before it shows the next picture. If `f` asks again, you have a loop. This ball moves 4 units in each picture:

```html run
<canvas width="320" height="60"></canvas>
<p></p>
<script>
  const pen = document.querySelector("canvas").getContext("2d");
  let x = 0, frames = 0, start = performance.now();

  function frame(now) {
    x = (x + 4) % 320;
    pen.fillStyle = "#0a0f1e";
    pen.fillRect(0, 0, 320, 60);
    pen.fillStyle = "#ffffff";
    pen.beginPath();
    pen.arc(x, 30, 5, 0, 2 * Math.PI);
    pen.fill();

    frames += 1;
    if (now - start > 1000) {
      document.querySelector("p").textContent = `${frames} pictures in the last second`;
      frames = 0;
      start = now;
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
</script>
```

What does yours say? Many screens show 60 pictures a second. Others show 120 or 144, and a phone that saves its battery may show 30. The ball moves 4 units *per picture*, so on a 144 screen this game is more than twice as fast as on the one you wrote it on.

The usual repair is to multiply by the time that has passed: `x += speed * seconds`. Is that enough? Don't guess, measure. This program drops 100 balls on the bar in each of the ways, for four kinds of screen:

```js
// measure.js: the same ball, moved in three ways
import { STEP, makeClock } from "./game.js";

const FAST = 420;                           // units per second
const BAR = { top: 376, bottom: 384 };

function drop(framesPerSecond, move) {
  let seconds = 0, through = 0;
  for (let start = 100; start < 200; start++) {             // 100 balls, each from another height
    const ball = { y: start };
    let frames = 0, touched = false;
    while (ball.y < 420) {
      move(ball, 1 / framesPerSecond, () => { touched ||= ball.y + 5 > BAR.top && ball.y - 5 < BAR.bottom; });
      frames += 1;
    }
    seconds += frames / framesPerSecond / 100;
    through += !touched;
  }
  return `${seconds.toFixed(2)} s to fall, ${through} of 100 went through the bar`;
}

const stepsFor = makeClock();
const ways = {
  "7 units per frame": (ball, seconds, look) => { ball.y += 7; look(); },
  "speed * seconds": (ball, seconds, look) => { ball.y += FAST * seconds; look(); },
  "fixed steps": (ball, seconds, look) => {
    for (let n = stepsFor(seconds); n > 0; n--) { ball.y += FAST * STEP; look(); }
  },
};
for (const [name, move] of Object.entries(ways)) {
  console.log(name);
  for (const fps of [12, 30, 60, 144]) console.log(`  ${String(fps).padStart(3)} frames a second: ${drop(fps, move)}`);
}
```

```bash
node measure.js
```

```text
7 units per frame
   12 frames a second: 3.26 s to fall, 0 of 100 went through the bar
   30 frames a second: 1.30 s to fall, 0 of 100 went through the bar
   60 frames a second: 0.65 s to fall, 0 of 100 went through the bar
  144 frames a second: 0.27 s to fall, 0 of 100 went through the bar
speed * seconds
   12 frames a second: 0.68 s to fall, 54 of 100 went through the bar
   30 frames a second: 0.66 s to fall, 0 of 100 went through the bar
   60 frames a second: 0.65 s to fall, 0 of 100 went through the bar
  144 frames a second: 0.65 s to fall, 0 of 100 went through the bar
fixed steps
   12 frames a second: 0.68 s to fall, 0 of 100 went through the bar
   30 frames a second: 0.66 s to fall, 0 of 100 went through the bar
   60 frames a second: 0.65 s to fall, 0 of 100 went through the bar
  144 frames a second: 0.65 s to fall, 0 of 100 went through the bar
```

- **Per picture:** the time to fall goes from 3.26 seconds to 0.27. It's a different game on every screen.
- **Speed times seconds:** the time is right. But when the computer is busy and shows only 12 pictures a second, 54 of 100 balls go **through the bar**. At that speed, the ball moves 35 units from one picture to the next. The bar is 8 high and the ball 10, so it's above the bar in one picture and below it in the next, and it never touched it.
- **Fixed steps:** right both times.

## Step 3: fixed steps

The last way turns the question round. The world **always** moves by the same small step, 1/120 of a second. What changes is how many steps you do before you draw: two on a 60 screen, one or none on a 144 screen, ten when the computer was busy.

```js
// Turns real time into a whole number of steps and keeps the rest for the next frame.
export function makeClock() {
  let rest = 0;
  return (seconds) => {
    rest += Math.min(seconds, 0.1);                         // after a long pause, don't try to catch up
    const steps = Math.floor(rest / STEP + 1e-9);
    rest -= steps * STEP;
    return steps;
  };
}
```

`rest` is time that wasn't enough for a whole step. It isn't thrown away, it counts next time.

The `0.1` is there for long pauses. When you switch to another tab, the browser stops calling your loop. Come back after an hour, and without that limit the game would do 432,000 steps at once, to catch up.

There's a second gift in this: with the same steps and the same moves, you get **exactly** the same game again. That's what makes the tests possible.

> [!NOTE]
> On a 144 screen, some pictures show the same world as the one before. For a small game nobody sees it. Bigger games draw a mix of the last two steps.

## Step 4: a world without a screen

The rules go into `game.js`, and that file knows nothing about the canvas, the keys or the clock. The whole game is one object:

```js
export function newGame() {
  const game = { phase: "ready", level: 0, lives: 3, score: 0, events: [], paddle: { x: W / 2, y: PADDLE_Y, w: PADDLE_W, h: PADDLE_H } };
  startLevel(game);
  return game;
}

function startLevel(game) {
  const left = (W - COLUMNS * (BRICK_W + GAP) + GAP) / 2;
  game.bricks = LEVELS[game.level % LEVELS.length].flatMap((row, r) => [...row].flatMap((hits, c) => hits === "." ? [] : [{
    x: left + c * (BRICK_W + GAP), y: 40 + r * (BRICK_H + GAP), w: BRICK_W, h: BRICK_H, hits: Number(hits),
  }]));
  game.speed = START_SPEED + 20 * game.level;
  putBallOnPaddle(game);
}
```

The levels are drawn with letters. A dot is a gap, a number says how often you have to hit the brick:

```js
const LEVELS = [
  ["11111111", "11111111", "11111111"],
  ["1.1..1.1", "22222222", "1.1..1.1", "11111111"],
  ["22222222", "2......2", "2.1111.2", "2.1111.2", "2......2"],
];
```

`phase` says where we are: `ready` (the ball sits on the bar), `playing` or `over`. One word is better than three variables like `isPlaying` and `isOver`, because those can both be true.

`events` is how the rules talk to the outside. When a brick breaks, `game.js` only writes `"brick"` on that list. Whether it makes a sound or sparks is not its business.

## Step 5: does it touch?

The ball is a circle, a brick is a box. The trick is to find the point of the box that's **nearest** to the middle of the ball. If that point is closer than the radius, they touch.

```js
// Does the ball touch this box? If so, move it out and turn it round.
export function bounce(ball, box) {
  const nearX = clamp(ball.x, box.x, box.x + box.w);        // the point of the box that's nearest to the ball
  const nearY = clamp(ball.y, box.y, box.y + box.h);
  const dx = ball.x - nearX, dy = ball.y - nearY;
  if (dx * dx + dy * dy >= R * R) return false;
  if (Math.abs(dx) > Math.abs(dy)) {                        // from the side
    ball.vx = Math.sign(dx) * Math.abs(ball.vx);
    ball.x = nearX + Math.sign(dx) * R;
  } else {                                                  // from above or below
    const side = Math.sign(dy) || -Math.sign(ball.vy);
    ball.vy = side * Math.abs(ball.vy);
    ball.y = nearY + side * R;
  }
  return true;
}
```

`clamp` does the finding: if the ball is left of the box, the nearest `x` is the left edge. If it's right of it, the right edge. If it's above or below, it's the ball's own `x`.

Then the ball has to turn round. If the distance is mostly sideways, it came from the side.

> [!PITFALL]
> `vx = -vx` looks simpler than `Math.sign(dx) * Math.abs(vx)`. But if the ball still touches the box in the next step, it's turned round again, and again, and it sticks to the wall and shakes. "Go away from the box" is safe to say twice. "Turn round" isn't.

The bar is different. A real mirror would be boring, because you'd have no say in where the ball goes. So the place where the ball lands decides the direction:

```js
// Send the ball up. -1 is far to the left, 0 straight up, 1 far to the right.
function aim(game, where) {
  const angle = clamp(where, -1, 1) * Math.PI / 3;          // at most 60 degrees from straight up
  game.ball.vx = game.speed * Math.sin(angle);
  game.ball.vy = -game.speed * Math.cos(angle);
}
```

60 degrees is the limit. If the ball could fly flat, it would go from wall to wall for minutes.

Now the step itself. Everything in it moves by `STEP`:

```js
// Move the world by one STEP. `input` is { move: -1, 0 or 1 } or { target: x }.
export function step(game, input) {
  const { paddle, ball } = game;
  const wish = input.target ?? paddle.x + input.move * W;
  paddle.x += clamp(wish - paddle.x, -PADDLE_SPEED * STEP, PADDLE_SPEED * STEP);
  paddle.x = clamp(paddle.x, paddle.w / 2, W - paddle.w / 2);
  if (game.phase === "ready") ball.x = paddle.x;
  if (game.phase !== "playing") return;

  ball.x += ball.vx * STEP;
  ball.y += ball.vy * STEP;

  if (ball.x < R) { ball.x = R; ball.vx = Math.abs(ball.vx); game.events.push("wall"); }
  if (ball.x > W - R) { ball.x = W - R; ball.vx = -Math.abs(ball.vx); game.events.push("wall"); }
  if (ball.y < R) { ball.y = R; ball.vy = Math.abs(ball.vy); game.events.push("wall"); }

  const box = { x: paddle.x - paddle.w / 2, y: paddle.y, w: paddle.w, h: paddle.h };
  if (ball.vy > 0 && bounce(ball, box)) {
    game.speed = Math.min(game.speed * 1.03, TOP_SPEED);
    ball.y = paddle.y - R;
    aim(game, (ball.x - paddle.x) / (paddle.w / 2));        // where it lands decides where it goes
    game.events.push("paddle");
  }

  const hit = game.bricks.find((brick) => bounce(ball, brick));
  if (hit) {
    hit.hits -= 1;
    game.score += 10;
    game.events.push(hit.hits ? "crack" : "brick");
    if (!hit.hits) game.bricks.splice(game.bricks.indexOf(hit), 1);
    if (!game.bricks.length) {
      game.level += 1;
      game.events.push("level");
      startLevel(game);
    }
  }

  if (game.ball.y > H + R) {
    game.lives -= 1;
    game.events.push("lost");
    if (game.lives) putBallOnPaddle(game);
    else game.phase = "over";
  }
}
```

## Step 6: sharp on every screen

The world is always 320 by 400, but the canvas on the page may be 366 pixels wide, and a phone packs two or three real dots into each of those. If you ignore that, the picture is blurred.

```js
function fitScreen() {
  const scale = canvas.clientWidth / W * devicePixelRatio;
  canvas.width = Math.round(W * scale);
  canvas.height = Math.round(H * scale);
  pen.setTransform(scale, 0, 0, scale, 0, 0);               // from here on, draw in the world's units
}
```

The canvas gets as many dots as the screen really has. `setTransform` then tells the pen to do the sums, so the rest of the code never hears about it. A `ResizeObserver` calls this whenever the size changes:

```js
new ResizeObserver(fitScreen).observe(canvas);
```

The drawing just goes through the world and draws what's there:

```js
function draw() {
  pen.fillStyle = "#0a0f1e";
  pen.fillRect(0, 0, W, H);
  for (const brick of game.bricks) {
    pen.fillStyle = brick.hits > 1 ? "#ff4fd8" : "#ffb347";
    pen.fillRect(brick.x, brick.y, brick.w, brick.h);
  }
  const { paddle, ball } = game;
  pen.fillStyle = "#3df5ff";
  pen.fillRect(paddle.x - paddle.w / 2, paddle.y, paddle.w, paddle.h);
  pen.fillStyle = "#ffffff";
  pen.beginPath();
  pen.arc(ball.x, ball.y, R, 0, 2 * Math.PI);
  pen.fill();
  for (const spark of sparks) {
    pen.globalAlpha = spark.left / 0.4;
    pen.fillStyle = "#ffb347";
    pen.fillRect(spark.x - 1, spark.y - 1, 2, 2);
  }
  pen.globalAlpha = 1;
  const text = `Score ${game.score}   Best ${best}   Lives ${game.lives}`;
  if (numbers.textContent !== text) numbers.textContent = text;
}
```

And this is the loop that holds it all together:

```js
const stepsFor = makeClock();
let before;

function frame(now) {
  const seconds = (now - (before ?? now)) / 1000;
  before = now;
  if (!paused) {
    for (let n = stepsFor(seconds); n > 0; n--) step(game, readInput());
    for (const spark of sparks) {
      spark.x += spark.vx * seconds;
      spark.y += spark.vy * seconds;
      spark.left -= seconds;
    }
    sparks = sparks.filter((spark) => spark.left > 0);
    for (const name of game.events.splice(0)) handle(name);
  }
  draw();
  requestAnimationFrame(frame);
}
```

## Step 7: keys, mouse and finger

Don't move the bar in the `keydown` event. When you hold a key, that event comes once, then there's a gap, then it repeats at the speed from your system settings. Remember which keys are **down** instead, and look at that in each step:

```js
// --- keys, mouse and finger ---
const down = new Set();
let target;                                 // where the pointer is, if it was used last

addEventListener("keydown", (event) => {
  if (event.key === " " && event.target === soundButton) return;    // here, Space presses the button
  if (["ArrowLeft", "ArrowRight", " "].includes(event.key)) event.preventDefault();     // don't scroll the page
  if (event.repeat) return;
  down.add(event.key);
  if (event.key.startsWith("Arrow")) target = undefined;
  if (event.key === " ") go();
  if (event.key === "p") setPaused(!paused);
});
addEventListener("keyup", (event) => down.delete(event.key));

canvas.addEventListener("pointermove", (event) => {
  const box = canvas.getBoundingClientRect();
  target = (event.clientX - box.left) / box.width * W;      // from screen pixels to the world's units
});
canvas.addEventListener("pointerdown", go);
```

```js
function readInput() {
  if (target !== undefined) return { target };
  return { move: down.has("ArrowRight") - down.has("ArrowLeft") };
}
```

`true - false` is 1 and `false - true` is -1, so both arrows together make 0.

Three details save you from complaints:

- `preventDefault` for the arrows and Space, or the page scrolls while you play.
- Pointer events cover the mouse, a pen and a finger. On a phone they need `touch-action: none` in the CSS, or the browser takes the movement for scrolling.
- When you switch to another window with a key held down, its `keyup` never arrives, and the bar would keep moving on its own. So `blur` empties the set, and pauses.

```js
addEventListener("blur", () => { down.clear(); setPaused(true); });
document.addEventListener("visibilitychange", () => { if (document.hidden) setPaused(true); });
```

## Step 8: sound, and people

You don't need sound files. An *oscillator* makes a tone, a *gain* sets how loud it is:

```js
// --- sound: a short tone for each event ---
const TONES = { wall: 220, paddle: 330, crack: 440, brick: 550, level: 880, lost: 110 };
let audio;
soundButton.addEventListener("click", () => {
  audio = audio ? void audio.close() : new AudioContext();
  soundButton.textContent = audio ? "Sound: on" : "Sound: off";
});

function beep(name) {
  if (!audio) return;
  const tone = audio.createOscillator(), volume = audio.createGain();
  tone.type = "square";
  tone.frequency.value = TONES[name];
  volume.gain.setValueAtTime(0.05, audio.currentTime);
  volume.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.12);
  tone.connect(volume).connect(audio.destination);
  tone.start();
  tone.stop(audio.currentTime + 0.12);
}
```

Sound is **off** until somebody asks for it. That's polite, and browsers insist on it anyway: an `AudioContext` stays silent until the person has clicked or pressed something.

A few more things for the people who play:

- The sparks are left out for those who asked their system for less movement (`prefers-reduced-motion`).
- The score and the messages are normal text next to the canvas, not drawn in it. A screen reader can't read a drawing, and you can't select one either. The message has `role="status"`, so a change is read out.
- `localStorage` can be blocked or full, so reading and saving the best score are each in a `try`. You know this from [J31](/tracks/javascript/j31-keep).

> [!NOTE]
> These steps don't make the game playable for someone who can't see the ball. Some games can't be for everyone, but the page around them can.

## Step 9: a bot plays for an hour

The rules don't need a screen, so Node can play. This bot follows the ball, and hits it with a different part of the bar each time:

```js
// The same "random" numbers in every run
function dice(seed) {
  return () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
}

// Follows the ball and hits it with a different part of the bar each time
function bot(game, random) {
  let offset = 0;
  return () => {
    if (game.events.includes("paddle")) offset = (random() - 0.5) * 50;
    game.events.length = 0;
    return { target: game.ball.x + offset };
  };
}
```

The random numbers come from a small function of our own with a fixed start. If a test fails, it fails again tomorrow, in the same place.

```js
test("in an hour of play, the ball never leaves the screen or changes its speed on its own", () => {
  const random = dice(1);
  const game = newGame();
  const think = bot(game, random);
  for (let i = 0; i < 3600 / STEP; i++) {
    if (game.phase === "ready") launch(game);
    step(game, think());
    const { x, y, vx, vy } = game.ball;
    assert.ok(x >= R && x <= W - R && y >= R && y <= H + 2 * R, `at ${x}, ${y}`);
    if (game.phase === "playing") {
      assert.ok(Math.abs(Math.hypot(vx, vy) - game.speed) < 0.001);
      assert.ok(Math.abs(vy) > game.speed * 0.49, "too flat");
    }
  }
  console.log(`the bot: level ${game.level + 1}, ${game.score} points, ${game.lives} lives left`);
  assert.ok(game.level > 10);
});
```

After every one of the 432,000 steps, it checks what must always be true. The ball is on the screen. Its speed is what it should be. It doesn't fly too flat.

```bash
node --test
```

```text
the bot: level 61, 19400 points, 1 lives left
...
# pass 7
# fail 0
```

An hour of play takes less than half a second. You'd have needed the hour.

The test that matters most is the one for the mistake from step 2. It plays three seconds on a 30, a 60 and a 144 screen, and wants the same world, to the last digit:

```js
test("it runs at the same speed on every screen", () => {
  const after = (framesPerSecond) => {
    const game = newGame(), stepsFor = makeClock();
    launch(game);
    for (let i = 0; i < 3 * framesPerSecond; i++) {
      for (let n = stepsFor(1 / framesPerSecond); n > 0; n--) step(game, { target: game.ball.x });
    }
    return game;
  };
  assert.deepEqual(after(30), after(60));
  assert.deepEqual(after(144), after(60));
});
```

## Run your own copy

Put the files from the project solution in one folder. Modules don't load from a file that you double-click, so start a small server:

```bash
npx serve .
```

Open the address it shows. To put the game online, copy the folder to any web host, for example GitHub Pages.

## Practice

**1. The same moves, the same game.** Write a test that makes a list of 5,000 random moves, plays them twice and compares the two worlds. What could you build with such a list?

:::hint
`dice(7)` gives you the random numbers. `launch` does nothing when the ball is already flying, so you can call it in every step.
:::

:::answer
```js
test("the same moves give the same game", () => {
  const random = dice(7);
  const moves = Array.from({ length: 5000 }, () => ({ move: Math.floor(random() * 3) - 1 }));
  const play = () => {
    const game = newGame();
    for (const move of moves) {
      launch(game);
      step(game, move);
    }
    return game;
  };
  assert.deepEqual(play(), play());
});
```

A list of moves is a **replay**. It's tiny next to a video, and if someone sends you one with "the ball got stuck", you can watch it happen. It stops working if you use `Math.random()` or the clock anywhere in `game.js`.
:::

**2. Break it.** Change `STEP` to `1 / 10` and run the tests. Which one tells you what's wrong, and why does the game need small steps?

:::answer
The one with the hour of play fails: `at 151.30…, 425.48…`. The ball is further below the screen than it should ever get. In one step it now moves at least 21 units, and the bar and the ball together are only 18 high, so it can jump right through the bar. It's the mistake from step 2 again.

The other tests still pass. "The same speed on every screen" is even true: the game is now wrong in the same way everywhere. That's why you want both kinds of test.
:::

## Project solution

:::solution
**game.js**

```js
// game.js: the rules. No canvas, no keyboard, no clock, so Node can play it too.
export const W = 320, H = 400;              // the world is always this big, whatever the screen
export const STEP = 1 / 120;                // seconds. The world only ever moves by this much
export const R = 5;                         // the ball's radius
const PADDLE_Y = H - 24, PADDLE_W = 60, PADDLE_H = 8, PADDLE_SPEED = 360;
const START_SPEED = 210, TOP_SPEED = 420;
const COLUMNS = 8, BRICK_W = 36, BRICK_H = 14, GAP = 3;

const LEVELS = [
  ["11111111", "11111111", "11111111"],
  ["1.1..1.1", "22222222", "1.1..1.1", "11111111"],
  ["22222222", "2......2", "2.1111.2", "2.1111.2", "2......2"],
];

const clamp = (n, low, high) => Math.min(Math.max(n, low), high);

export function newGame() {
  const game = { phase: "ready", level: 0, lives: 3, score: 0, events: [], paddle: { x: W / 2, y: PADDLE_Y, w: PADDLE_W, h: PADDLE_H } };
  startLevel(game);
  return game;
}

function startLevel(game) {
  const left = (W - COLUMNS * (BRICK_W + GAP) + GAP) / 2;
  game.bricks = LEVELS[game.level % LEVELS.length].flatMap((row, r) => [...row].flatMap((hits, c) => hits === "." ? [] : [{
    x: left + c * (BRICK_W + GAP), y: 40 + r * (BRICK_H + GAP), w: BRICK_W, h: BRICK_H, hits: Number(hits),
  }]));
  game.speed = START_SPEED + 20 * game.level;
  putBallOnPaddle(game);
}

function putBallOnPaddle(game) {
  game.phase = "ready";
  game.ball = { x: game.paddle.x, y: PADDLE_Y - R - 1, vx: 0, vy: 0 };
}

export function launch(game) {
  if (game.phase !== "ready") return;
  game.phase = "playing";
  aim(game, 0.3);
}

// Send the ball up. -1 is far to the left, 0 straight up, 1 far to the right.
function aim(game, where) {
  const angle = clamp(where, -1, 1) * Math.PI / 3;          // at most 60 degrees from straight up
  game.ball.vx = game.speed * Math.sin(angle);
  game.ball.vy = -game.speed * Math.cos(angle);
}

// Does the ball touch this box? If so, move it out and turn it round.
export function bounce(ball, box) {
  const nearX = clamp(ball.x, box.x, box.x + box.w);        // the point of the box that's nearest to the ball
  const nearY = clamp(ball.y, box.y, box.y + box.h);
  const dx = ball.x - nearX, dy = ball.y - nearY;
  if (dx * dx + dy * dy >= R * R) return false;
  if (Math.abs(dx) > Math.abs(dy)) {                        // from the side
    ball.vx = Math.sign(dx) * Math.abs(ball.vx);
    ball.x = nearX + Math.sign(dx) * R;
  } else {                                                  // from above or below
    const side = Math.sign(dy) || -Math.sign(ball.vy);
    ball.vy = side * Math.abs(ball.vy);
    ball.y = nearY + side * R;
  }
  return true;
}

// Move the world by one STEP. `input` is { move: -1, 0 or 1 } or { target: x }.
export function step(game, input) {
  const { paddle, ball } = game;
  const wish = input.target ?? paddle.x + input.move * W;
  paddle.x += clamp(wish - paddle.x, -PADDLE_SPEED * STEP, PADDLE_SPEED * STEP);
  paddle.x = clamp(paddle.x, paddle.w / 2, W - paddle.w / 2);
  if (game.phase === "ready") ball.x = paddle.x;
  if (game.phase !== "playing") return;

  ball.x += ball.vx * STEP;
  ball.y += ball.vy * STEP;

  if (ball.x < R) { ball.x = R; ball.vx = Math.abs(ball.vx); game.events.push("wall"); }
  if (ball.x > W - R) { ball.x = W - R; ball.vx = -Math.abs(ball.vx); game.events.push("wall"); }
  if (ball.y < R) { ball.y = R; ball.vy = Math.abs(ball.vy); game.events.push("wall"); }

  const box = { x: paddle.x - paddle.w / 2, y: paddle.y, w: paddle.w, h: paddle.h };
  if (ball.vy > 0 && bounce(ball, box)) {
    game.speed = Math.min(game.speed * 1.03, TOP_SPEED);
    ball.y = paddle.y - R;
    aim(game, (ball.x - paddle.x) / (paddle.w / 2));        // where it lands decides where it goes
    game.events.push("paddle");
  }

  const hit = game.bricks.find((brick) => bounce(ball, brick));
  if (hit) {
    hit.hits -= 1;
    game.score += 10;
    game.events.push(hit.hits ? "crack" : "brick");
    if (!hit.hits) game.bricks.splice(game.bricks.indexOf(hit), 1);
    if (!game.bricks.length) {
      game.level += 1;
      game.events.push("level");
      startLevel(game);
    }
  }

  if (game.ball.y > H + R) {
    game.lives -= 1;
    game.events.push("lost");
    if (game.lives) putBallOnPaddle(game);
    else game.phase = "over";
  }
}

// Turns real time into a whole number of steps and keeps the rest for the next frame.
export function makeClock() {
  let rest = 0;
  return (seconds) => {
    rest += Math.min(seconds, 0.1);                         // after a long pause, don't try to catch up
    const steps = Math.floor(rest / STEP + 1e-9);
    rest -= steps * STEP;
    return steps;
  };
}
```

**main.js**

```js
// main.js: the screen, the keys, the sound and the clock.
import { H, R, W, launch, makeClock, newGame, step } from "./game.js";

const canvas = document.querySelector("canvas");
const pen = canvas.getContext("2d");
const status = document.querySelector("#status");
const numbers = document.querySelector("#numbers");
const soundButton = document.querySelector("#sound");
const calm = matchMedia("(prefers-reduced-motion: reduce)");

let game = newGame();
let paused = false;
let best = readBest();
let sparks = [];

// --- keys, mouse and finger ---
const down = new Set();
let target;                                 // where the pointer is, if it was used last

addEventListener("keydown", (event) => {
  if (event.key === " " && event.target === soundButton) return;    // here, Space presses the button
  if (["ArrowLeft", "ArrowRight", " "].includes(event.key)) event.preventDefault();     // don't scroll the page
  if (event.repeat) return;
  down.add(event.key);
  if (event.key.startsWith("Arrow")) target = undefined;
  if (event.key === " ") go();
  if (event.key === "p") setPaused(!paused);
});
addEventListener("keyup", (event) => down.delete(event.key));

canvas.addEventListener("pointermove", (event) => {
  const box = canvas.getBoundingClientRect();
  target = (event.clientX - box.left) / box.width * W;      // from screen pixels to the world's units
});
canvas.addEventListener("pointerdown", go);

addEventListener("blur", () => { down.clear(); setPaused(true); });
document.addEventListener("visibilitychange", () => { if (document.hidden) setPaused(true); });

function go() {
  if (paused) return setPaused(false);
  if (game.phase === "over") game = newGame();
  else launch(game);
  tell();
}

function setPaused(yes) {
  paused = yes && game.phase === "playing";
  tell();
}

function readInput() {
  if (target !== undefined) return { target };
  return { move: down.has("ArrowRight") - down.has("ArrowLeft") };
}

// --- sound: a short tone for each event ---
const TONES = { wall: 220, paddle: 330, crack: 440, brick: 550, level: 880, lost: 110 };
let audio;
soundButton.addEventListener("click", () => {
  audio = audio ? void audio.close() : new AudioContext();
  soundButton.textContent = audio ? "Sound: on" : "Sound: off";
});

function beep(name) {
  if (!audio) return;
  const tone = audio.createOscillator(), volume = audio.createGain();
  tone.type = "square";
  tone.frequency.value = TONES[name];
  volume.gain.setValueAtTime(0.05, audio.currentTime);
  volume.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.12);
  tone.connect(volume).connect(audio.destination);
  tone.start();
  tone.stop(audio.currentTime + 0.12);
}

// --- what the game tells the page ---
function handle(name) {
  beep(name);
  if (name === "brick" && !calm.matches) {
    for (let i = 0; i < 8; i++) {
      const angle = Math.random() * 2 * Math.PI;
      sparks.push({ x: game.ball.x, y: game.ball.y, vx: 80 * Math.cos(angle), vy: 80 * Math.sin(angle), left: 0.4 });
    }
  }
  if (name === "lost" || name === "level") tell();
  if (game.score > best) saveBest(best = game.score);
}

function tell() {
  status.textContent = paused ? "Paused. Space or a click goes on."
    : game.phase === "ready" ? `Level ${game.level + 1}. Space or a click starts the ball.`
    : game.phase === "over" ? `Game over with ${game.score} points. Space or a click starts again.`
    : "Move with the arrow keys, the mouse or a finger. P is pause.";
}

function readBest() {
  try { return Number(localStorage.getItem("firewall-best")) || 0; } catch { return 0; }
}
function saveBest(score) {
  try { localStorage.setItem("firewall-best", score); } catch { /* blocked or full: play on without it */ }
}

// --- drawing ---
function fitScreen() {
  const scale = canvas.clientWidth / W * devicePixelRatio;
  canvas.width = Math.round(W * scale);
  canvas.height = Math.round(H * scale);
  pen.setTransform(scale, 0, 0, scale, 0, 0);               // from here on, draw in the world's units
}

function draw() {
  pen.fillStyle = "#0a0f1e";
  pen.fillRect(0, 0, W, H);
  for (const brick of game.bricks) {
    pen.fillStyle = brick.hits > 1 ? "#ff4fd8" : "#ffb347";
    pen.fillRect(brick.x, brick.y, brick.w, brick.h);
  }
  const { paddle, ball } = game;
  pen.fillStyle = "#3df5ff";
  pen.fillRect(paddle.x - paddle.w / 2, paddle.y, paddle.w, paddle.h);
  pen.fillStyle = "#ffffff";
  pen.beginPath();
  pen.arc(ball.x, ball.y, R, 0, 2 * Math.PI);
  pen.fill();
  for (const spark of sparks) {
    pen.globalAlpha = spark.left / 0.4;
    pen.fillStyle = "#ffb347";
    pen.fillRect(spark.x - 1, spark.y - 1, 2, 2);
  }
  pen.globalAlpha = 1;
  const text = `Score ${game.score}   Best ${best}   Lives ${game.lives}`;
  if (numbers.textContent !== text) numbers.textContent = text;
}

// --- the loop ---
const stepsFor = makeClock();
let before;

function frame(now) {
  const seconds = (now - (before ?? now)) / 1000;
  before = now;
  if (!paused) {
    for (let n = stepsFor(seconds); n > 0; n--) step(game, readInput());
    for (const spark of sparks) {
      spark.x += spark.vx * seconds;
      spark.y += spark.vy * seconds;
      spark.left -= seconds;
    }
    sparks = sparks.filter((spark) => spark.left > 0);
    for (const name of game.events.splice(0)) handle(name);
  }
  draw();
  requestAnimationFrame(frame);
}

new ResizeObserver(fitScreen).observe(canvas);
tell();
requestAnimationFrame(frame);
```

**index.html**

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Firewall</title>
  <link rel="stylesheet" href="style.css">
  <script type="module" src="main.js"></script>
</head>
<body>
  <main>
    <div class="bar"><span id="numbers"></span><button id="sound" type="button">Sound: off</button></div>
    <canvas role="img" aria-label="A ball, a bar at the bottom and a wall of bricks at the top"></canvas>
    <p id="status" role="status"></p>
  </main>
</body>
</html>
```

**style.css**

```css
body { margin: 0; padding: 12px; background: #05070f; color: #d7e3ff; font: 16px/1.4 system-ui, sans-serif; }
main { max-width: 400px; margin: 0 auto; }
canvas { display: block; width: 100%; aspect-ratio: 320 / 400; border: 1px solid #3df5ff; touch-action: none; }
.bar { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; white-space: pre-wrap; }
button { font: inherit; padding: 4px 12px; color: inherit; background: #14203a; border: 1px solid #3df5ff; border-radius: 4px; }
button:focus-visible { outline: 3px solid #ffb347; outline-offset: 2px; }
#status { min-height: 2.8em; margin: 8px 0 0; }
```

**package.json**

```json
{ "name": "firewall", "private": true, "type": "module", "scripts": { "test": "node --test" } }
```

**game.test.js**

```js
import assert from "node:assert/strict";
import { test } from "node:test";
import { H, R, STEP, W, bounce, launch, makeClock, newGame, step } from "./game.js";

const still = { move: 0 };

// The same "random" numbers in every run
function dice(seed) {
  return () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
}

// Follows the ball and hits it with a different part of the bar each time
function bot(game, random) {
  let offset = 0;
  return () => {
    if (game.events.includes("paddle")) offset = (random() - 0.5) * 50;
    game.events.length = 0;
    return { target: game.ball.x + offset };
  };
}

test("the ball waits on the bar until it's launched", () => {
  const game = newGame();
  for (let i = 0; i < 60; i++) step(game, { move: -1 });
  assert.equal(game.ball.x, game.paddle.x);
  assert.ok(game.paddle.x < W / 2);
  launch(game);
  step(game, still);
  assert.ok(game.ball.vy < 0);
});

test("the bar stays on the screen", () => {
  const game = newGame();
  for (let i = 0; i < 1000; i++) step(game, { target: 99999 });
  assert.equal(game.paddle.x, W - game.paddle.w / 2);
});

test("a ball from below goes back down, one from the side goes back to the side", () => {
  const box = { x: 100, y: 100, w: 36, h: 14 };
  const below = { x: 118, y: 117, vx: 10, vy: -200 };
  assert.ok(bounce(below, box));
  assert.deepEqual(below, { x: 118, y: 114 + R, vx: 10, vy: 200 });
  const left = { x: 97, y: 107, vx: 200, vy: 10 };
  assert.ok(bounce(left, box));
  assert.deepEqual(left, { x: 100 - R, y: 107, vx: -200, vy: 10 });
  assert.equal(bounce({ x: 50, y: 50, vx: 1, vy: 1 }, box), false);
});

test("three misses and it's over", () => {
  const game = newGame();
  for (const lives of [2, 1, 0]) {
    launch(game);
    for (let i = 0; i < 5000 && game.lives > lives; i++) step(game, { target: game.ball.x < W / 2 ? W : 0 });
    assert.equal(game.lives, lives);
  }
  assert.equal(game.phase, "over");
});

test("it runs at the same speed on every screen", () => {
  const after = (framesPerSecond) => {
    const game = newGame(), stepsFor = makeClock();
    launch(game);
    for (let i = 0; i < 3 * framesPerSecond; i++) {
      for (let n = stepsFor(1 / framesPerSecond); n > 0; n--) step(game, { target: game.ball.x });
    }
    return game;
  };
  assert.deepEqual(after(30), after(60));
  assert.deepEqual(after(144), after(60));
});

test("a long pause doesn't make the world jump", () => {
  assert.equal(makeClock()(3600), Math.round(0.1 / STEP));
});

test("in an hour of play, the ball never leaves the screen or changes its speed on its own", () => {
  const random = dice(1);
  const game = newGame();
  const think = bot(game, random);
  for (let i = 0; i < 3600 / STEP; i++) {
    if (game.phase === "ready") launch(game);
    step(game, think());
    const { x, y, vx, vy } = game.ball;
    assert.ok(x >= R && x <= W - R && y >= R && y <= H + 2 * R, `at ${x}, ${y}`);
    if (game.phase === "playing") {
      assert.ok(Math.abs(Math.hypot(vx, vy) - game.speed) < 0.001);
      assert.ok(Math.abs(vy) > game.speed * 0.49, "too flat");
    }
  }
  console.log(`the bot: level ${game.level + 1}, ${game.score} points, ${game.lives} lives left`);
  assert.ok(game.level > 10);
});
```
:::

> [!CHALLENGE]
> Every eighth broken brick drops a green **bonus**. If you catch it with the bar, the bar is half as wide again for ten seconds. Write the tests first: one that catches a bonus and waits, and one in which the bot breaks eight bricks.

:::solution
In `game.js`, `newGame` starts with `broken: 0`, and `startLevel` sets `game.bonus = undefined` and `game.wide = 0`. At the start of `step`, after the bar has moved:

```js
game.wide = Math.max(0, game.wide - STEP);
paddle.w = game.wide ? 1.5 * PADDLE_W : PADDLE_W;
```

Before the bricks are checked, the bonus falls:

```js
if (game.bonus) {
  game.bonus.y += 90 * STEP;
  if (overlaps(game.bonus, box)) {
    game.wide = 10;                                       // seconds
    game.bonus = undefined;
    game.events.push("bonus");
  } else if (game.bonus.y > H) {
    game.bonus = undefined;
  }
}
```

When a brick breaks:

```js
if (!hit.hits) {
  game.bricks.splice(game.bricks.indexOf(hit), 1);
  game.broken += 1;
  if (game.broken % 8 === 0) game.bonus ??= { x: hit.x + 10, y: hit.y, w: 16, h: 8 };
}
```

Two boxes overlap if each one starts before the other one ends, in both directions:

```js
function overlaps(a, b) {
  return a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
}
```

`main.js` needs a tone for `bonus` and four lines in `draw`. The tests:

```js
test("catching a bonus makes the bar wider for ten seconds", () => {
  const game = newGame();
  launch(game);
  game.bonus = { x: game.paddle.x, y: game.paddle.y - 10, w: 16, h: 8 };
  for (let i = 0; i < 0.2 / STEP; i++) step(game, still);
  assert.equal(game.paddle.w, 90);
  assert.ok(game.events.includes("bonus"));
  game.phase = "ready";                     // the clock of the bonus runs on
  for (let i = 0; i < 10 / STEP; i++) step(game, still);
  assert.equal(game.paddle.w, 60);
});

test("every eighth broken brick drops a bonus", () => {
  const game = newGame();
  const think = bot(game, dice(3));
  while (game.broken < 8) {
    if (game.phase === "ready") launch(game);
    step(game, think());
  }
  assert.ok(game.bonus);
});
```

The ten seconds are counted in steps, not with `setTimeout`. A timer would run on while the game is paused, and the tests would have to wait for it.
:::

## Quick reference

| You want | Write |
|---|---|
| a pen for the canvas | `canvas.getContext("2d")` |
| a filled box | `pen.fillRect(x, y, w, h)` |
| a filled circle | `beginPath`, `arc`, `fill` |
| the next picture | `requestAnimationFrame(frame)` |
| the same speed everywhere | fixed steps, and as many as the time needs |
| a sharp picture | canvas size × `devicePixelRatio`, then `setTransform` |
| circle and box | the nearest point of the box, closer than the radius? |
| held keys | a `Set`: add on `keydown`, delete on `keyup` |
| mouse and finger | pointer events and `touch-action: none` |
| a tone | `createOscillator` through `createGain` |

## Self-check

**Q1.** A friend says your game is "much too fast". You both have the same version. What's the first thing you'd ask?

:::answer
How many pictures a second their screen shows. If something moves by a fixed amount per picture, it's twice as fast on a 120 screen.
:::

**Q2.** Why isn't `speed * seconds` enough?

:::answer
When there are few pictures a second, each move is long. The ball can jump over the bar without ever touching it.
:::

**Q3.** Why does `game.js` write `"brick"` on a list and not call `beep`?

:::answer
So that it needs no browser. Node can play it, and you can change or drop the sound without touching the rules.
:::

**Q4.** Why does the game empty its set of keys on `blur`?

:::answer
If you leave the window with a key held down, the `keyup` goes to the other window. The game would believe that the key is still down.
:::
