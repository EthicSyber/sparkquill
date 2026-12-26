/**
 * Record the GIFs and screenshots of the README (docs/assets/demo-*.gif, screenshot-*.png) from the built site:
 *   sparkquill build && node scripts/make_demos.mjs            # all of them
 *   node scripts/make_demos.mjs quiz lab                       # only these
 * Needs npm ci, a browser (like the browser tests; BROWSER_PATH works here too) and ffmpeg.
 * Every frame is a real screenshot of the site. Only the mouse pointer is drawn on top.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, mkdtempSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';

const SITE = 'https://ethicsyber.github.io/sparkquill/'; // what the pictures show; answered from _site/, never from the network
const root = fileURLToPath(new URL('..', import.meta.url));
const out = join(root, 'docs', 'assets');
const size = { width: 1120, height: 700 };

/** A page that is filmed: every method acts like a visitor and adds the frames it takes. */
class Film {
  constructor(page) {
    this.page = page;
    this.dir = mkdtempSync(join(tmpdir(), 'sparkquill-demo-'));
    this.frames = [];
    this.at = { x: 700, y: 420 };
  }

  async frame(ms) {
    await this.page.evaluate(({ x, y }) => {
      let el = document.getElementById('demo-pointer');
      if (!el) {
        el = document.createElement('div');
        el.id = 'demo-pointer';
        el.popover = 'manual'; // the top layer, so it is above dialogs too
        el.style.cssText = 'position:fixed;inset:auto;margin:0;padding:0;border:0;background:none;overflow:visible;pointer-events:none;width:24px;height:24px';
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('viewBox', '0 0 24 24');
        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', 'M2 1l0 18 5-4.500 3.500 7.500 3.500-1.600-3.500-7.400 7-.5z');
        path.setAttribute('fill', '#fff');
        path.setAttribute('stroke', '#000');
        path.setAttribute('stroke-width', '1.500');
        svg.append(path);
        el.append(svg);
        document.body.append(el);
      }
      if (el.matches(':popover-open')) el.hidePopover();
      el.showPopover();
      el.style.left = `${x}px`;
      el.style.top = `${y}px`;
    }, this.at);
    const path = join(this.dir, `${String(this.frames.length).padStart(4, '0')}.png`);
    await this.page.screenshot({ path, animations: 'disabled' });
    this.frames.push({ path, ms });
  }

  async open(path, ms = 1200) {
    await this.page.goto(new URL(path, SITE).href);
    await this.ready();
    await this.frame(ms);
  }

  async ready() {
    await this.page.locator('html.is-ready').waitFor();
    await this.page.evaluate(() => document.fonts.ready);
    await this.page.waitForTimeout(250);
  }

  async point(target) {
    const box = await target.boundingBox();
    const to = { x: box.x + Math.min(box.width / 2, 160), y: box.y + box.height / 2 };
    const from = this.at;
    for (const t of [0.35, 0.75, 1]) {
      this.at = { x: Math.round(from.x + (to.x - from.x) * t), y: Math.round(from.y + (to.y - from.y) * t) };
      await this.frame(60);
    }
  }

  /** Move to a control, press it and look at what happened. */
  async click(target, ms = 900, { leaves = false } = {}) {
    await this.scrollTo(target);
    await this.point(target);
    await this.frame(200);
    if (leaves) {
      const before = this.page.url();
      await target.click();
      await this.page.waitForURL((url) => url.href !== before);
      await this.ready();
    } else {
      await target.click();
      await this.page.waitForTimeout(350);
    }
    await this.frame(ms);
  }

  async type(target, text, { step = 2, ms = 60, after = 400 } = {}) {
    await target.focus();
    for (let i = step; i < text.length + step; i += step) {
      await target.fill(text.slice(0, i));
      await this.frame(ms);
    }
    await this.frame(after);
  }

  async press(target, key, ms = 900) {
    await target.press(key);
    await this.page.waitForTimeout(350);
    await this.frame(ms);
  }

  async choose(target, value, ms = 900) {
    await this.scrollTo(target);
    await this.point(target);
    await target.selectOption(value);
    await this.page.waitForTimeout(350);
    await this.frame(ms);
  }

  /** Scroll like a wheel until the target is `top` pixels below the edge. Without `top`, only when it is out of view. */
  async scrollTo(target, top) {
    const box = await target.boundingBox();
    if (top === undefined && box.y > 80 && box.y + box.height < size.height - 20) return;
    const from = await this.page.evaluate(() => window.scrollY);
    const by = box.y - (top ?? 300);
    if (Math.abs(by) < 40) return;
    for (const t of [0.15, 0.5, 0.85, 1]) {
      await this.page.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), from + by * t);
      await this.frame(60);
    }
  }

  /** A screenshot without the pointer, for the pictures that stand still. */
  async still(name) {
    await this.page.evaluate(() => document.getElementById('demo-pointer')?.remove());
    await this.page.screenshot({ path: join(out, `screenshot-${name}.png`), animations: 'disabled' });
  }

  save(name) {
    const list = join(this.dir, 'frames.txt');
    const lines = this.frames.map(({ path, ms }) => `file '${path}'\nduration ${ms / 1000}`);
    writeFileSync(list, `${lines.join('\n')}\nfile '${this.frames.at(-1).path}'\n`);
    const file = join(out, `demo-${name}.gif`);
    const filter = 'split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle';
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-fps_mode', 'vfr', '-vf', filter, '-loop', '0', file]);
    const seconds = this.frames.reduce((sum, f) => sum + f.ms, 0) / 1000;
    console.log(`demo-${name}.gif  ${this.frames.length} frames  ${seconds.toFixed(1)} s  ${(statSync(file).size / 1e6).toFixed(2)} MB`);
    rmSync(this.dir, { recursive: true });
  }
}

const button = (page, name) => page.getByRole('button', { name, exact: true });

/** The deck the builder and sharing GIFs show. */
const DECK = {
  schema: 'sparkquill.deck/1',
  id: 'home-network',
  title: 'My home network',
  description: 'The basics I want to know by heart.',
  tags: ['networking', 'dns'],
  questions: [
    {
      id: 'q1',
      type: 'multiple-choice',
      prompt: 'What does DNS turn a name into?',
      choices: [
        { id: 'A', text: 'An IP address' },
        { id: 'B', text: 'A MAC address' },
        { id: 'C', text: 'A port' },
        { id: 'D', text: 'A route' },
      ],
      answer: 'A',
    },
    {
      id: 'q2',
      type: 'true-false',
      prompt: 'HTTPS uses port 443.',
      choices: [
        { id: 'A', text: 'True' },
        { id: 'B', text: 'False' },
      ],
      answer: 'A',
    },
    { id: 'q3', type: 'command', prompt: 'Type the Linux command that shows your IP addresses.', shell: '$', accept: ['ip a', 'ip addr', 'ip address'] },
  ],
};

const demos = {
  async quiz(film) {
    const { page } = film;
    await film.open('quizzes.html', 1000);
    const search = page.getByLabel('Search decks');
    await film.scrollTo(search, 120);
    await film.type(search, 'recon: linux', { after: 900 });
    await film.click(page.locator('#deck-grid').getByRole('link', { name: 'Start' }).first(), 1200, { leaves: true });
    await page.getByLabel('Shuffle questions').uncheck();
    await film.click(button(page, 'Start run'), 2200);
    const clock = page.getByRole('button', { name: /^Start the clock/ });
    const answer = page.locator('.term-answer__input, main input[type="text"], main textarea').first();
    await film.click(clock, 1400);
    await film.type(answer, 'uptime', { step: 1, ms: 90 });
    await film.press(answer, 'Enter', 2600);
    await film.click(button(page, 'Next question'), 1500);
    await film.click(clock, 1000);
    await film.type(answer, 'w', { step: 1, ms: 90 });
    await film.press(answer, 'Enter', 3000);
    await film.still('typed');
    await page.goto(new URL('quizzes.html', SITE).href);
    await film.ready();
    const decks = page.locator('#deck-grid');
    await decks.evaluate((el) => window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 260, behavior: 'instant' }));
    await film.still('library');
  },

  async lab(film) {
    const { page } = film;
    await film.open('terminal.html?lab=linux-incident-triage', 1800);
    await film.click(page.locator('#open-terminal'), 900);
    const input = page.locator('#term-input');
    film.at = { x: 560, y: 640 }; // out of the way of the text
    for (const [command, wait] of [
      ['uptime', 1400],
      ['w', 1800],
      ['ps aux --sort=-%cpu | head', 2000],
      ['ss -tulpn', 1800],
      ['lsof -i :4444', 1400],
      ['crontab -l -u www-data', 1600],
      ['grep "Failed password" /var/log/auth.log', 3200],
    ]) {
      await film.type(input, command, { after: 250 });
      await film.press(input, 'Enter', wait);
    }
  },

  async academy(film) {
    const { page } = film;
    await film.open('academy.html', 1200);
    const search = page.getByPlaceholder(/search every page/);
    await film.type(search, 'console.log', { after: 1200 });
    await film.click(page.locator('#search-results a').first(), 1500, { leaves: true });
    const code = page.locator('h2', { hasText: 'The console' });
    await film.scrollTo(code, 90);
    await film.frame(900);
    await film.click(page.getByRole('button', { name: /Run/ }).nth(2), 2500);
    const done = page.getByRole('button', { name: /mark as done/i });
    await film.click(done, 2500);
  },

  async data(film) {
    const { page } = film;
    await film.open('data.html', 1200);
    await film.click(page.getByRole('link', { name: /Night shift on web01/ }), 1500);
    const group = page.getByRole('combobox', { name: 'Group by' });
    await film.scrollTo(group, 120);
    await film.frame(1400);
    await film.choose(group, { label: 'ip' }, 2000);
    const column = page.getByRole('combobox', { name: 'Column to filter' });
    await film.scrollTo(column, 140);
    await film.choose(column, { label: 'message' }, 500);
    await film.type(page.getByRole('combobox', { name: 'Value' }), 'Failed password', { after: 500 });
    await film.click(button(page, 'Add filter'), 2600);
    const find = page.getByRole('textbox', { name: 'Your answer' }).first();
    await film.scrollTo(find, 260);
    await film.type(find, '203.0.113.45', { after: 400 });
    await film.click(button(page, 'Check').first(), 3000);
  },

  async builder(film) {
    const { page } = film;
    await film.open('builder.html', 900);
    await film.type(page.getByRole('textbox', { name: 'Title' }), DECK.title, { after: 600 });
    const [first] = DECK.questions;
    const prompt = page.getByRole('textbox', { name: /^Question/ });
    await film.scrollTo(prompt, 200);
    await film.type(prompt, first.prompt, { step: 3 });
    for (const { id, text } of first.choices) await film.type(page.getByLabel(`Choice ${id} text`), text, { step: 4, after: 100 });
    await film.click(page.getByLabel('Mark choice A as correct'), 900);
    await film.click(button(page, 'Save & play'), 1200, { leaves: true });
    await film.click(button(page, 'Start run'), 1200);
    await film.click(page.getByText('An IP address', { exact: true }), 700);
    await film.click(button(page, 'Lock in'), 700);
    await film.scrollTo(page.locator('.verdict'), 480);
    await film.frame(2500);
  },

  async share(film) {
    const { page } = film;
    await page.goto(new URL('builder.html', SITE).href);
    await film.ready();
    await page.setInputFiles('#import-file', { name: `${DECK.id}.json`, mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(DECK)) });
    await page.getByText(`Imported "${DECK.title}"`).waitFor();
    await button(page, 'Save').click();
    await page.getByText(`Saved "${DECK.title}"`).waitFor();
    await page.goto(new URL('quizzes.html', SITE).href);
    await film.ready();
    const card = page.locator('#custom-grid .deck-card').first();
    await card.evaluate((el) => window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 220, behavior: 'instant' }));
    await film.frame(1200);
    await film.click(card.getByRole('button', { name: 'Share' }), 1600);
    await film.click(button(page, 'Copy link'), 1800);
    const link = await page.evaluate(() => navigator.clipboard.readText());
    // The other person has their own browser, without the deck.
    await page.evaluate(() => localStorage.clear());
    await film.open(link, 1800);
    await film.click(page.getByText('See the questions'), 1500);
    await film.click(button(page, 'Save & start'), 2000, { leaves: true });
  },
};

const wanted = process.argv.slice(2);
const browser = await chromium.launch(process.env.BROWSER_PATH ? { executablePath: process.env.BROWSER_PATH } : {});
try {
  for (const [name, play] of Object.entries(demos)) {
    if (wanted.length && !wanted.includes(name)) continue;
    const context = await browser.newContext({ viewport: size, reducedMotion: 'reduce', permissions: ['clipboard-read', 'clipboard-write'] });
    await context.route('**/*', (route) => {
      const url = route.request().url();
      if (!url.startsWith(SITE)) return route.abort();
      const file = join(root, '_site', decodeURIComponent(new URL(url).pathname).slice('/sparkquill/'.length) || 'index.html');
      return existsSync(file) ? route.fulfill({ path: file }) : route.fulfill({ status: 404 });
    });
    const page = await context.newPage();
    page.setDefaultTimeout(5000);
    page.on('pageerror', (err) => console.error(`${name}: ${err.message}`));
    const film = new Film(page);
    await play(film);
    film.save(name);
    await context.close();
  }
} finally {
  await browser.close();
}
