---
title: "J27: npm, Vite and tooling"
group: "Part 5: Real-world JavaScript"
summary: Node and npm, package.json, dependencies, scripts, Vite dev server and builds, ESLint and Prettier.
decks: [web-dev]
labs: [bash-basics]
---
## What you'll learn

- What npm, packages and `package.json` are, and which files to commit
- Version numbers, `^`, and the lock file
- Choosing a package without regretting it
- Vite: a dev server that updates as you type, and a build for real visitors
- ESLint to catch mistakes, and Prettier to end arguments about formatting
- Settings that differ between development and production, and why they're never secret

Part 5 is about working the way professional projects do. So far your pages have been files you open. That's a fine way to build small things, and nothing here makes it wrong. But once a project has many modules, or uses other people's code, a few tools save a lot of time.

## npm and `package.json`

Node.js came with **npm**, which does two jobs: it downloads **packages** (code other people have published), and it runs your project's own commands. A project is a folder with a `package.json`:

```json
{
  "name": "garden-jobs",
  "version": "0.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build"
  },
  "devDependencies": {
    "vite": "^8.4.5"
  }
}
```

- `"private": true` stops you publishing it to the world by accident.
- `"type": "module"` makes Node treat `.js` files as ES modules (J21).
- `scripts` are commands with short names. `npm run dev` runs `vite`.
- `dependencies` are packages your finished app uses. `devDependencies` are tools you use while building it.

| Command | Does |
|---|---|
| `npm install` | downloads everything `package.json` lists |
| `npm install date-fns` | adds a package your app uses |
| `npm install -D eslint` | adds a tool, under `devDependencies` |
| `npm uninstall date-fns` | removes one |
| `npm run build` | runs a script |
| `npx eslint .` | runs a package's command directly |
| `npm outdated` | lists packages with newer versions |
| `npm ci` | a clean install of exactly what the lock file says, for servers |

Packages land in `node_modules`, which gets big and can always be downloaded again. **Never commit it**: put `node_modules` in `.gitignore`. **Always commit** `package.json` and `package-lock.json`.

### Version numbers

Most packages use **semantic versioning**: `8.4.5` is major, minor, patch.

| Change | Example | Should mean |
|---|---|---|
| patch | 8.4.5 to 8.4.6 | bugs fixed |
| minor | 8.4.5 to 8.5.0 | something added; your code still works |
| major | 8.4.5 to 9.0.0 | something you use may have changed: read the notes |

`"^8.4.5"` means "8.4.5 or newer, but below 9". So two people installing on different days could get different versions. **`package-lock.json`** prevents that: it records the exact version and a checksum of every package, including the packages your packages need. Installing Vite alone added 15.

### Before you add a package

Every package runs on your computer and may end up in your visitors' browsers. Attackers do publish look-alike names, and take over real ones. Before you install:

- Do you need it? `Intl`, `structuredClone`, `Object.groupBy` and friends replaced many small packages.
- Copy the name from the project's own site. `lodahs` is not `lodash`.
- Look at its page on npmjs.com: recent releases, plenty of users, a link to real source code, few dependencies of its own.
- Run `npm audit` now and then. It lists known security problems in what you have.

## Vite

Browsers can run your modules as they are, so why use anything else? Because of what's still missing: packages by name (`import { format } from "date-fns"` doesn't work in a browser), files squeezed small for visitors, and a page that updates when you save. **Vite** (French for "quick", said "veet") does all three. Start a project with:

```bash
cd ~/CodingLab/javascript/j27
npm create vite@latest garden-jobs -- --template vanilla
cd garden-jobs
npm install
npm run dev
```

```text
  VITE v8.4.5  ready in 135 ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
```

```text
garden-jobs/
├── index.html          the entry page: Vite starts reading here
├── package.json
├── public/             copied as it is, for files such as favicon.svg
└── src/
    ├── main.js         your modules
    └── style.css       imported from main.js
```

### While you work: `npm run dev`

The dev server sends your modules to the browser almost unchanged, and watches the files:

- Save a **CSS** file and the new styles appear without a reload. This is **hot module replacement** (HMR). In the project, text half-typed into the form was still there afterwards.
- Save a **JS** file and the page reloads. Frameworks such as React and Vue plug into HMR to update JavaScript without a reload too.
- `import "./style.css"` in a JS file works. It isn't JavaScript: Vite sees the import and adds the styles to the page.

### For visitors: `npm run build`

```text
dist/index.html                 1.36 kB │ gzip: 0.58 kB
dist/assets/index-Dlzq5jz_.css  1.05 kB │ gzip: 0.50 kB
dist/assets/export-DZqO6i_I.js  0.22 kB │ gzip: 0.19 kB
dist/assets/index-Bn7HG3QG.js   6.71 kB │ gzip: 2.68 kB

✓ built in 73ms
```

The `dist` folder is the finished site, and any web server can host it. Compared with your source:

- **Bundling**: four modules became one file, so fewer requests. The dev page made 8 requests; the built page made 3.
- **Minifying**: spaces, comments and long names are gone.
- **Splitting**: `export.js` stayed separate, because J21 loads it with `import()`. It's still fetched only on the first click of Download.
- **Hashes** such as `Bn7HG3QG` come from the content. Change the file and the name changes, so browsers can keep files for a year and never show an old one.
- **Tree-shaking**: exports that nothing imports are left out. A test page using one function from date-fns built to 10 kB. Importing everything with `import * as` and logging it built to 73 kB.

`npm run preview` serves `dist` locally, so you can check the real thing before you publish. The dev server is for you only. Never put it on the internet.

> [!PITFALL]
> If your site won't live at the top of its address, such as `https://you.github.io/garden-jobs/`, build with `npx vite build --base=/garden-jobs/`. Otherwise the page looks for `/assets/...` at the top level, and you get a blank page and 404s in the Network panel.

## ESLint

**ESLint** reads your code without running it and points out likely mistakes. Install it, and write `eslint.config.js`:

```bash
npm install -D eslint @eslint/js globals
```

```js
import { defineConfig, globalIgnores } from "eslint/config";
import js from "@eslint/js";
import globals from "globals";

export default defineConfig([
  globalIgnores(["dist"]),
  {
    files: ["**/*.js"],
    extends: [js.configs.recommended],
    languageOptions: { globals: globals.browser },
    rules: {
      eqeqeq: "error",
      "no-var": "error",
      "prefer-const": "error",
    },
  },
]);
```

`globals.browser` tells it that names like `document` exist. Here's a file with a problem on almost every line:

```js
import { addTodo, removeTodo } from "./logic.js";

let title = "Garden jobs";
if (title == "Garden jobs") {
  console.log(titel);
}
export const add = (todos, text) => {
  addTodo(todos, text);
  return;
  todos.push(text);
};
```

```text
$ npx eslint src/demo.js
   1:19  error  'removeTodo' is defined but never used            no-unused-vars
   3:5   error  'title' is never reassigned. Use 'const' instead  prefer-const
   4:11  error  Expected '===' and instead saw '=='               eqeqeq
   5:15  error  'titel' is not defined                            no-undef
  10:3   error  Unreachable code                                  no-unreachable

✖ 5 problems (5 errors, 0 warnings)
  1 error and 0 warnings potentially fixable with the `--fix` option.
```

`titel` would have crashed only when that line ran, perhaps in front of a visitor. Each problem names its rule, so you can look up why it exists. Add the **ESLint** extension in VS Code to see them underlined as you type.

## Prettier

**Prettier** rewrites your code in one consistent layout: indents, quotes, line breaks. It has few options on purpose, so nobody spends time discussing them:

```bash
npm install -D prettier
npx prettier --write .
```

In VS Code, install the Prettier extension and turn on **Format On Save**. Then you never format by hand again. The two tools don't overlap: ESLint is about mistakes, Prettier is about looks.

When you add Prettier to an existing project, commit that change by itself. It touches almost every file, and you don't want a real change hidden among them.

## Settings, and why they aren't secret

An app often needs a setting that differs between your computer and the real site, such as an API's address. Vite reads `.env` files:

```text
.env                    VITE_TITLE=Garden jobs
.env.development        VITE_TITLE=Garden jobs (dev)     only for npm run dev
.env.local              your computer only, never committed
```

Use one in JavaScript as `import.meta.env.VITE_TITLE`, or in `index.html` as `%VITE_TITLE%`. The value is always text. Restart the dev server after you change one.

> [!PITFALL]
> The build **copies these values into the JavaScript** that every visitor downloads. The `VITE_` prefix is there to make you stop and think: only names starting with it are included. Never give a password or secret key that prefix. As J24 said, a page can't keep a secret.

## Practice

**1. Which file?** Say whether each belongs in Git: a) `package-lock.json`, b) `node_modules`, c) `dist`, d) `.env.local`, e) `eslint.config.js`.

:::answer
a) Yes, so everyone gets the same versions. b) No, it's downloaded. c) No, it's built from the source. d) No, it's for your computer only. e) Yes, so everyone has the same rules.
:::

**2. Read the range.** `package.json` says `"^4.1.0"`. Which of these could `npm install` choose if there were no lock file: 4.0.9, 4.1.0, 4.9.2, 5.0.0?

:::answer
4.1.0 or 4.9.2. It would take the newest that fits, so 4.9.2.
:::

**3. One command.** Write a script named `check` that fails if anything isn't formatted, if ESLint finds a problem, or if a test fails.

:::solution
```json
"check": "prettier --check . && eslint . && node --test"
```

`&&` runs the next command only if the one before succeeded. Run `npm run check` before every commit.
:::

## Project: Move the todo app to Vite

> [!PROJECT]
> Take J21's todo app in modules and give it a real project around it:
> 1. A Vite project in `~/CodingLab/javascript/j27/garden-jobs/`, with your modules in `src/`.
> 2. The styles in `src/style.css`, imported from `main.js`.
> 3. A page title that says "(dev)" during development, using `.env` files.
> 4. ESLint and Prettier, with `npm run lint`, `npm run format` and `npm run check`.
> 5. A build, tried with `npm run preview`. Everything must work as before, including the download that loads on demand.
> 6. Everything in Git, except what shouldn't be.

:::hint
Delete the template's `src` files, then copy yours in. In `index.html`, the script's address becomes `/src/main.js`. Move the contents of `<style>` to `style.css`, without the tags. Run `npm run dev` before you add ESLint and Prettier, so you only have one new thing to fix at a time.
:::

:::solution Project solution
```bash
cd ~/CodingLab/javascript/j27
npm create vite@latest garden-jobs -- --template vanilla
cd garden-jobs
npm install
rm -r src/* public/*
cp ../../j21/*.js src/
npm install -D eslint @eslint/js globals prettier
```

`src/main.js` gets one more import, and is otherwise J21's:

```js
import { render } from "./view.js";
import "./style.css";
```

`index.html` is J21's page without its `<style>`, with these two lines changed:

```html
<title>%VITE_TITLE%</title>
<script type="module" src="/src/main.js"></script>
```

`eslint.config.js` is the one above. `.prettierrc` allows slightly longer lines than the usual 80:

```json
{ "printWidth": 100 }
```

`.env` and `.env.development`:

```text
VITE_TITLE=Garden jobs
```

```text
VITE_TITLE=Garden jobs (dev)
```

`package.json`:

```json
{
  "name": "garden-jobs",
  "version": "0.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview",
    "lint": "eslint .",
    "format": "prettier --write .",
    "check": "prettier --check . && eslint . && node --test"
  },
  "devDependencies": {
    "@eslint/js": "^10.0.1",
    "eslint": "^10.17.0",
    "globals": "^17.15.1",
    "prettier": "^3.10.3",
    "vite": "^8.4.5"
  }
}
```

Then format, check, build, and commit:

```bash
npm run format
npm run check
npm run build
npm run preview
git add . && git commit -m "J27: move the todo app to Vite"
```

The template's `.gitignore` already leaves out `node_modules`, `dist` and `*.local`.

Checked in Chrome, on both the dev server and the built site:

| Check | Dev server | Built site |
|---|---|---|
| Title | Garden jobs (dev) | Garden jobs |
| Requests to open the page | 8 | 3 |
| J18's keyboard run: tick, edit, Escape, delete | the same results | the same results |
| First click on Download | fetched `export.js` | fetched `export-DZqO6i_I.js` |
| Reload | jobs kept | jobs kept |

ESLint found nothing in J21's code. Prettier changed the layout of seven files, and all four tests still passed. axe found no problems.
:::

> [!CHALLENGE]
> Publish it. Put the project on GitHub, set `base` for GitHub Pages, and write a GitHub Actions workflow that runs `npm ci`, `npm run check` and `npm run build` on every push, and publishes `dist` only if they all pass. Vite's documentation has a page on deploying a static site, with a workflow to start from.

## Quick reference

| You want | Run |
|---|---|
| A new project | `npm create vite@latest name -- --template vanilla` |
| Install what a project needs | `npm install` |
| Add a package / a tool | `npm install name` / `npm install -D name` |
| Work on it | `npm run dev` |
| Make the real site / try it | `npm run build` / `npm run preview` |
| Find mistakes / fix the easy ones | `npx eslint .` / `npx eslint . --fix` |
| Format everything / only check | `npx prettier --write .` / `npx prettier --check .` |
| Look for known security problems | `npm audit` |
| A setting in code | `import.meta.env.VITE_NAME` |
| Am I in development? | `import.meta.env.DEV` |

## Self-check

**1.** What's `package-lock.json` for?

:::answer
It records the exact version of every package, so everyone who installs the project gets the same ones. `package.json` only gives ranges.
:::

**2.** What's the difference between `npm run dev` and `npm run build`?

:::answer
`dev` runs a server for you, which updates the page as you save. `build` makes the `dist` folder: small, bundled files for real visitors.
:::

**3.** Why do built files have names like `index-Bn7HG3QG.js`?

:::answer
The letters come from the content, so a changed file gets a new name. Browsers can store files for a long time without ever showing an old version.
:::

**4.** What does ESLint do that Prettier doesn't?

:::answer
It looks for likely mistakes, such as unused or misspelt names. Prettier only changes the layout.
:::

**5.** Why must an API secret never go in a `VITE_` variable?

:::answer
Its value is copied into the JavaScript that every visitor downloads, so anyone can read it.
:::
