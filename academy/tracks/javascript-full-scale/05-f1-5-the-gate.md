---
title: "F1.5: The gate"
group: "Level 1: Solid (tinderlock)"
summary: Put everything in front of the door - check only what a change brings in, never trust the change's own rules, write reports that strangers can't abuse, guard the shape of the program and publish it.
decks: [web-dev]
labs: [javascript-repl-basics]
tags: [javascript, web, ci, hardening]
---
## What you'll build

```text
$ tinderlock gate main
trimmer 1.4.0 -> 1.4.1
  can now    runs at installation: postinstall: node setup.js
  can now    starts other programs (setup.js:1)
  can now    looks for keys and passwords (setup.js:3)
  high       doesn't prove which source code it was built from, and 1.4.0 did
  medium     runs a script on your computer when it's installed
somebody should look at this
$ echo $?
1
```

It compares your lockfile with the one in `main`, looks at what's new, and says yes or no. In CI it runs on every pull request, **before** `npm ci` does.

## What you'll learn

- Checking a change instead of the whole project
- What a pull request may decide, and what it may not
- Text from strangers in Markdown, HTML and log files
- **Approved output**: testing a whole report
- Making the architecture a rule that a machine checks
- Building and publishing a package without a password

## Step 1: only what's new

`check` found six open problems in the shop. If CI showed all of them on every pull request, everybody would learn to ignore it. A person who updates one package should hear about that package.

```ts
/** Packages that weren't here before in exactly this form. The same version from another place is new, too. */
export function newcomers(base: Lockfile, now: Lockfile): Newcomer[] {
  const key = (p: Package) => JSON.stringify([p.name, p.version, p.resolved, p.integrity]);
  const known = new Set(strangers(base).map(key));
  const seen = new Set<string>();
  return strangers(now).flatMap((p) => {
    if (known.has(key(p)) || seen.has(key(p))) return [];
    seen.add(key(p));
    return [{ package: p, before: versionBefore(base, p) }];
  });
}
```

The key has four parts. The same name and version with another address or checksum is **new** as well. Otherwise the trick from F1.2, a changed `resolved` line, would walk right past.

`gate.ts` then joins what you've built: `gather` asks the registry, `openTarball` and `compare` look inside, `audit` applies the rules.

```ts
export async function gate(
  change: Change,
  registry: Registry,
  now: string,
  signal: AbortSignal,
): Promise<Report> {
  const arriving = newcomers(change.base, change.now);
  const facts = await gather(
    arriving.map((a) => a.package),
    registry,
    8,
    signal,
  );
  const arrivals = await mapLimit(arriving, 4, async (arrival) => {
    const { name, version, integrity } = arrival.package;
    const look = async (): Promise<string[]> => {
      const after = await openTarball(await registry.tarball(name, version, signal), integrity ?? "");
      return newsOf(compare(await contentsBefore(name, arrival.before), after));
    };
    return { ...arrival, news: await orReason(look()) };
  });
  return makeReport(arrivals, audit(change.now, change.policy, now, facts), change.policyChanged);

  /** What the base had. For a name that's new, that's nothing, and everything it can do is news. */
  async function contentsBefore(name: string, version: string | null): Promise<Contents> {
    const old = strangers(change.base).find((p) => p.name === name && p.version === version);
    if (!old) return new Map();
    return openTarball(await registry.tarball(old.name, old.version, signal), old.integrity ?? "");
  }
}
```

## Break it: the change that allows itself

CI checks out the pull request, and so the program finds the `tinderlock.json` of **the pull request**. The person who wants to bring in the bad package can also bring this:

```json
{
  "registry": "http://localhost:4873/",
  "scripts": ["trimmer"],
  "severity": { "lost-origin": "off", "too-new": "off" }
}
```

```text
$ tinderlock check --online
1 packages: 0 open, 0 accepted, 0 unknown
$ echo $?
0
```

All green. Every rule worked exactly as written, and the attacker wrote them.

So the gate takes the policy from the commit it compares with. That one has been through a review:

```ts
/** In CI, on a change that a stranger may have written. So the rules come from the base, and nothing else. */
async function runGate(ref: string, stop: AbortSignal): Promise<number> {
  const commit = await commitOf(ref);
  const [oldLock, oldPolicy] = [await fileAt(commit, LOCK), await fileAt(commit, POLICY)];
  const policy = oldPolicy === null ? DEFAULT_POLICY : parsePolicy(oldPolicy);
  const change = {
    base: parseLockfile(oldLock ?? EMPTY_LOCK),
    now: parseLockfile(await readFile(LOCK, "utf8")),
    policy,
    policyChanged: (await readFile(POLICY, "utf8").catch(() => null)) !== oldPolicy,
  };
  const report = await gate(change, registryOf(policy), new Date().toISOString(), stop);
  console.log(toText(report));
  if (process.env.GITHUB_ACTIONS === "true")
    toAnnotations(report).forEach((line) => {
      console.log(line);
    });
  if (process.env.GITHUB_STEP_SUMMARY) await appendFile(process.env.GITHUB_STEP_SUMMARY, toMarkdown(report));
  return verdict(report);
}
```

```text
$ tinderlock gate main
...
tinderlock.json changes too, and the old rules were used
somebody should look at this
```

A change to the rules is never forbidden. It's just never silent.

Ask this question about every check you build: **can the thing I'm checking change the check?** It has more places than you'd think. The workflow file is one of them, and the version of the checker is another. That's why the workflow below runs a published version of tinderlock, and not the one in the pull request.

## Step 2: Git

```ts
/** The commit that a name such as "origin/main" stands for. */
export async function commitOf(ref: string): Promise<string> {
  return (await git("rev-parse", "--verify", "--end-of-options", `${ref}^{commit}`)).trim();
}

/** null when the commit has no such file. The path starts at the current folder. */
export async function fileAt(commit: string, path: string): Promise<string | null> {
  const listed = await git("ls-tree", "--name-only", commit, "--", path);
  return listed === "" ? null : git("show", `${commit}:./${path}`);
}

async function git(...args: string[]): Promise<string> {
  try {
    const { stdout } = await promisify(execFile)("git", args, { maxBuffer: 256 * 1024 * 1024 });
    return stdout;
  } catch (error) {
    throw new GitError(`git ${args[0]}: ${String((error as { stderr?: unknown }).stderr).trim()}`, {
      cause: error,
    });
  }
}
```

- `execFile` starts Git directly, with a list of arguments. There's no shell in between, so a branch called `main; rm -rf ~` is only a strange name.
- `--end-of-options` tells Git that what follows is a name, even if it starts with `-`. Branch names come from other people too.
- The name becomes a commit id once, at the start. If somebody pushes to `main` while we work, both files still come from the same commit.

## Step 3: text from strangers, again

The report has names, script lines and messages that the authors of packages wrote. In F1.2 the danger was your terminal. Now there are two more places.

**The log of GitHub Actions** takes orders. A line that starts with `::error` makes a mark on the pull request, and there are others, such as `::stop-commands::`, which switches them off. If a message has a new line in it, whatever follows stands at the start of a line. So `plain` takes out new lines and all other control characters.

**The summary** is Markdown, and Markdown can hold HTML, links and pictures. A message with a `|` could add a column that says "checked by the security team".

```ts
/** Text from strangers inside a table: no new lines or cells, and no Markdown, HTML or links that would work. */
function cell(text: string): string {
  return text
    .replaceAll(/\s+/g, " ")
    .replaceAll(/[\\`*_{}[\]<>()#!|~@&:]|(?<=www)\./gi, (c) => `&#${c.charCodeAt(0)};`);
}
```

Every character that means something in Markdown is written as a number, such as `&#124;` for `|`. The reader sees the same text, and nothing in it works any more. Links don't either. That's a small loss for honest messages.

The general rule: **escape for the place where the text goes, at the moment it goes there.** The same message needs different treatment in a terminal, a log and a table. If you cleaned it once at the start, you'd have to know all places in advance.

## Step 4: approved output

How do you test a report? Asserts for three lines miss the other thirty. Instead, make one with everything in it, look at it **once** with your own eyes, and keep it:

```ts
test("the report is the one we approved", async () => {
  const text = `${toText(report())}\n\n${toMarkdown(report({ policyChanged: true }))}\n${toAnnotations(report()).join("\n")}\n`;
  const file = join(import.meta.dirname, "approved-report.txt");
  if (process.env.ACCEPT) await writeFile(file, text);
  assert.equal(text, await readFile(file, "utf8"));
});
```

```bash
ACCEPT=1 npm test                 # write it
git diff test/approved-report.txt # and now read what changed!
```

From now on, every change to the output shows up in a diff. The message in this test is the nastiest one we could think of:

```ts
const NASTY =
  "gone\n::stop-commands::x\n| <img src=x> | [click](https://evil.example) \u001b[2J@everyone www.evil.example";
```

And so that nobody accepts a hole by accident, a second test says what must never be in there.

> [!PITFALL]
> This kind of test is only as good as your reading. If you run `ACCEPT=1` whenever something is red, you have a test that can't fail.

## Step 5: guard the shape

In F1.1 you decided that nothing in `core/` touches the outside world. Imagine it's half a year later, late in the evening, and a rule needs a list of bad names. The quickest way is to read a file right there. It works, all tests pass, and the next person sees it and does the same.

A rule that's only in a document gets broken. ESLint can hold it for you:

```js
  files: ["src/core/**"],
  rules: {
    "no-restricted-imports": [
      "error",
      {
        patterns: [
          { group: ["node:*", "!node:crypto", "!node:util", "!node:zlib"], message: decides },
          { group: ["../*"], message: decides },
        ],
      },
    ],
    "no-restricted-globals": [
      "error",
      ...["fetch", "process", "console", "setTimeout", "performance"].map((name) => ({
        name,
        message: decides,
      })),
    ],
    "no-restricted-properties": [
      "error",
      { object: "Date", property: "now", message: decides },
      { object: "Math", property: "random", message: decides },
    ],
  },
},
```

Try it. Put this into a file in `core/`:

```ts
import { readFileSync } from "node:fs";
export const names = readFileSync("bad-names.txt", "utf8");
export const today = Date.now();
```

```text
  1:1   error  'node:fs' import is restricted from being used by a pattern. The core gets values
               and returns values. Do this at the edge, and hand the result in    no-restricted-imports
  3:22  error  'Date.now' is restricted from being used. The core gets values
               and returns values. Do this at the edge, and hand the result in    no-restricted-properties
```

`node:crypto`, `node:util` and `node:zlib` are allowed. They only calculate.

And because `core` is a folder, there's no list of modules that somebody has to keep up to date.

## Step 6: publish it

Until now, `npm link` was enough. If you pack it as it is and install it somewhere else, this happens:

```text
Error [ERR_UNSUPPORTED_NODE_MODULES_TYPE_STRIPPING]: Stripping types is currently unsupported
for files under node_modules
```

Node runs your own TypeScript, and refuses that of packages. So a package has to bring JavaScript. `tsc` can write it, and it also changes `./graph.ts` in the imports to `./graph.js`:

```json
{
  "extends": "./tsconfig.json",
  "compilerOptions": {
    "noEmit": false,
    "outDir": "dist",
    "rootDir": "src",
    "rewriteRelativeImportExtensions": true
  },
  "include": ["src"]
}
```

In `package.json`, `bin` now points to `dist/cli.js`, `files` says that only `dist` goes into the package, and `prepack` runs the build so that nobody can forget it. Look at the result before you publish it:

```bash
npm pack --dry-run
```

The first workflow is for every pull request:

```yaml
name: CI
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  packages:
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0 # the gate needs the commit we compare with
      - uses: actions/setup-node@v7
        with:
          node-version: 26
      # the program comes from the registry, so a pull request can't change it
      - run: npx --yes tinderlock@1.0.0 gate "origin/$GITHUB_BASE_REF"
  test:
    needs: packages
    if: ${{ !failure() && !cancelled() }}
    runs-on: ubuntu-latest
    strategy:
      matrix:
        node: [24, 26]
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with:
          node-version: ${{ matrix.node }}
      - run: npm ci --ignore-scripts
      - run: npm run check
```

The order is the whole point: `packages` runs first, and it installs nothing from the pull request. `test` waits for it. And `npm ci --ignore-scripts` doesn't run any scripts of packages, whatever the lockfile says. (npm 12 only runs those that you've allowed. Node 26 still comes with npm 11, which just warns you.)

The second workflow publishes:

```yaml
name: Release
on:
  push:
    tags: ["v*"]
permissions:
  contents: read
  id-token: write # npm sees that it's really this workflow, so there's no password to steal
jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with:
          node-version: 26
          registry-url: https://registry.npmjs.org
      - run: npm ci --ignore-scripts
      - run: npm run check
      - run: npm publish --access public
```

There's **no password** in it. On npmjs.com, you name your repository and this workflow as a **trusted publisher** of the package. GitHub proves who's asking, and npm lets it in for a few minutes. What doesn't exist can't be stolen. npm also adds the proof of origin that your rule `lost-origin` looks for.

> [!NOTE]
> The names on npm are shared by everybody, so publish yours with your own scope, such as `@your-name/tinderlock`, and change it in the workflow too. And the first version has to be published by hand, since a package needs to exist before you can give it a trusted publisher.

## What you have now

About 1,700 lines in 24 modules, and 108 tests that run in three seconds. Look at what each change would cost:

| You want | You touch |
|---|---|
| a new rule | one entry in `rules.ts`, one example |
| another registry | one class with three methods |
| a report for a chat | one function in `report.ts` |
| to read `pnpm-lock.yaml` too | one more parser that returns a `Lockfile` |

That's what structure is for. It doesn't make the program shorter. It makes the next change small.

## Practice

**1.** When one download can't be checked, `gate` returns 2, even if there are also findings. Why not 1?

:::answer
1 says "I looked at everything, and this is what I found". That isn't true. With 2, the person knows that the picture has a hole. The findings are printed in either case. CI stops for both.
:::

**2.** Another program wants to read the report. Write `toJson(report)`. What should be in it besides the obvious?

:::hint
Think of the day when you change the format, and of somebody who only wants to know "yes or no".
:::

:::solution
```ts
export function toJson(report: Report): string {
  const { arrivals, findings, unknown, policyChanged } = report;
  const data = {
    format: "tinderlock.report/1",
    verdict: verdict(report),
    policyChanged,
    arrivals: arrivals.map(({ package: { name, version }, before, news }) => ({ name, before, version, news })),
    findings: findings.map(({ rule, severity, package: { name, version }, problem, fix }) => ({
      rule,
      severity,
      name,
      version,
      problem,
      fix,
    })),
    unknown,
  };
  return `${JSON.stringify(data, null, 2)}\n`;
}
```

`format` has a version in it, so a reader can refuse what it doesn't know. `verdict` is included so that nobody has to rebuild the logic. The fields are chosen one by one: `JSON.stringify(report)` would be shorter, but then every change inside the program would change the format too. And nothing is escaped, since JSON does that itself. Whoever puts it into a page has to escape it for that page.
:::

**3.** Take tinderlock further, on your own. Choose one, and decide on the shape before you write any code:

- a nightly run of `check --online` that opens an issue when a new hole is found in an old package. Why doesn't the gate find those?
- a second parser, for the lockfile of pnpm or Yarn. What in `graph.ts` still holds?
- `compare` also reads the files that scripts mention, from the last question in F1.4

## The files

:::solution package.json
```json
{
  "name": "tinderlock",
  "version": "1.0.0",
  "description": "Checks what npm is about to put into your project, against your own rules",
  "license": "MIT",
  "type": "module",
  "engines": {
    "node": ">=24.2"
  },
  "bin": {
    "tinderlock": "dist/cli.js"
  },
  "files": [
    "dist"
  ],
  "scripts": {
    "build": "tsc -p tsconfig.build.json",
    "prepack": "npm run build",
    "test": "node --test \"test/*.test.ts\"",
    "check": "prettier --check . && eslint . && tsc && npm test"
  },
  "devDependencies": {
    "@types/node": "^24.19.5",
    "@types/semver": "^7.8.0",
    "eslint": "^10.17.0",
    "prettier": "^3.10.3",
    "typescript": "^6.0.3",
    "typescript-eslint": "^8.77.0"
  },
  "dependencies": {
    "semver": "^7.8.6"
  }
}
```
:::

:::solution eslint.config.js
```js
import { defineConfig } from "eslint/config";
import tseslint from "typescript-eslint";

const decides = "The core gets values and returns values. Do this at the edge, and hand the result in.";

export default defineConfig(
  {
    files: ["**/*.ts"],
    extends: [tseslint.configs.strictTypeChecked],
    languageOptions: { parserOptions: { projectService: true } },
    rules: {
      // node:test returns a promise from test(), and the runner waits for it by itself
      "@typescript-eslint/no-floating-promises": [
        "error",
        { allowForKnownSafeCalls: [{ from: "package", package: "node:test", name: ["test"] }] },
      ],
      "@typescript-eslint/restrict-template-expressions": ["error", { allowNumber: true }],
    },
  },
  {
    files: ["src/core/**"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            { group: ["node:*", "!node:crypto", "!node:util", "!node:zlib"], message: decides },
            { group: ["../*"], message: decides },
          ],
        },
      ],
      "no-restricted-globals": [
        "error",
        ...["fetch", "process", "console", "setTimeout", "performance"].map((name) => ({
          name,
          message: decides,
        })),
      ],
      "no-restricted-properties": [
        "error",
        { object: "Date", property: "now", message: decides },
        { object: "Math", property: "random", message: decides },
      ],
    },
  },
);
```
:::

:::solution src/core/changes.ts
```ts
/** What a change to the lockfile brings into the project. */
import semver from "semver";
import { strangers } from "./audit.ts";
import type { Lockfile, Package } from "./lockfile.ts";

export interface Newcomer {
  readonly package: Package;
  readonly before: string | null; // the version that it takes over from; null: the name is new
}

/** Packages that weren't here before in exactly this form. The same version from another place is new, too. */
export function newcomers(base: Lockfile, now: Lockfile): Newcomer[] {
  const key = (p: Package) => JSON.stringify([p.name, p.version, p.resolved, p.integrity]);
  const known = new Set(strangers(base).map(key));
  const seen = new Set<string>();
  return strangers(now).flatMap((p) => {
    if (known.has(key(p)) || seen.has(key(p))) return [];
    seen.add(key(p));
    return [{ package: p, before: versionBefore(base, p) }];
  });
}

/** The nearest version below ours, or else the highest one that was there. */
function versionBefore(base: Lockfile, p: Package): string | null {
  const versions = strangers(base).flatMap((b) => (b.name === p.name ? [b.version] : []));
  const sorted = versions.sort(semver.compare);
  return sorted.findLast((v) => semver.lte(v, p.version)) ?? sorted.at(-1) ?? null;
}
```
:::

:::solution src/core/report.ts
```ts
/** The result of the gate, as data and as text for the places where people will read it. */
import type { Audit, Finding } from "./audit.ts";
import type { Newcomer } from "./changes.ts";

export interface News extends Newcomer {
  readonly news: readonly string[] | string; // what it can do now; a text says why we couldn't look
}

export interface Report {
  readonly arrivals: readonly News[];
  readonly findings: readonly Finding[]; // open ones, and only about the arrivals
  readonly unknown: readonly string[];
  readonly policyChanged: boolean;
}

export function makeReport(arrivals: readonly News[], audit: Audit, policyChanged: boolean): Report {
  const paths = new Set(arrivals.map((a) => a.package.path));
  return {
    arrivals,
    findings: audit.findings.filter((f) => !f.accepted && paths.has(f.package.path)),
    unknown: [
      ...audit.unknown,
      ...arrivals.flatMap((a) => (typeof a.news === "string" ? [`${a.package.name}: ${a.news}`] : [])),
    ],
    policyChanged,
  };
}

/** 0: let it in. 1: somebody has to look at it. 2: we don't know everything, so somebody has to as well. */
export function verdict(report: Report): 0 | 1 | 2 {
  if (report.unknown.length > 0) return 2;
  return report.findings.length > 0 || report.policyChanged || report.arrivals.some((a) => a.news.length > 0)
    ? 1
    : 0;
}

export function toText(report: Report): string {
  const lines = report.arrivals.flatMap(({ package: p, before, news }) => [
    `${p.name} ${before ?? "(new)"} -> ${p.version}`,
    ...(typeof news === "string" ? [] : news.map((n) => `  can now    ${plain(n)}`)),
    ...report.findings
      .filter((f) => f.package === p)
      .map((f) => `  ${f.severity.padEnd(10)} ${plain(f.problem)}`),
  ]);
  if (report.policyChanged) lines.push("tinderlock.json changes too, and the old rules were used");
  lines.push(...report.unknown.map((u) => `not checked: ${plain(u)}`), SAYS[verdict(report)]);
  return lines.join("\n");
}

const SAYS = {
  0: "nothing to look at",
  1: "somebody should look at this",
  2: "we don't know enough to say yes",
};

export function toMarkdown(report: Report): string {
  const lines = ["## tinderlock", "", `New or changed packages: ${report.arrivals.length}`];
  if (report.policyChanged) {
    lines.push(
      "",
      "**This change also touches `tinderlock.json`.** The old rules were used. Read the new ones closely.",
    );
  }
  if (report.arrivals.length > 0) {
    lines.push("", "| Package | Before | Now | What it can do now |", "|---|---|---|---|");
    for (const { package: p, before, news } of report.arrivals) {
      const what = typeof news === "string" ? `couldn't look: ${news}` : news.join("; ") || "nothing new";
      lines.push(`| ${[p.name, before ?? "(new)", p.version, what].map(cell).join(" | ")} |`);
    }
  }
  if (report.findings.length > 0) {
    lines.push("", "| | Package | Problem | What to do |", "|---|---|---|---|");
    for (const f of report.findings) {
      const name = `${f.package.name} ${f.package.version}`;
      lines.push(`| ${[f.severity, name, f.problem, f.fix].map(cell).join(" | ")} |`);
    }
  }
  for (const u of report.unknown) lines.push("", `Not checked: ${cell(u)}`);
  return `${lines.join("\n")}\n`;
}

/** Text from strangers in a terminal or a log: codes and new lines would let it change what you see. */
export const plain = (text: string) => text.replaceAll(/\p{Cc}+/gu, " ");

/** Text from strangers inside a table: no new lines or cells, and no Markdown, HTML or links that would work. */
function cell(text: string): string {
  return text
    .replaceAll(/\s+/g, " ")
    .replaceAll(/[\\`*_{}[\]<>()#!|~@&:]|(?<=www)\./gi, (c) => `&#${c.charCodeAt(0)};`);
}

/** Lines that GitHub Actions turns into marks on the pull request. In them, % starts a code such as %0A. */
export function toAnnotations(report: Report): string[] {
  return report.findings.map((f) => {
    const text = plain(`${f.package.name} ${f.package.version} ${f.problem}`).replaceAll("%", "%25");
    return `::${f.severity === "high" ? "error" : "warning"} file=package-lock.json::${text}`;
  });
}
```
:::

:::solution src/git.ts
```ts
/** Files as they were in another commit. */
import { execFile } from "node:child_process";
import { promisify } from "node:util";

export class GitError extends Error {
  override name = "GitError";
}

/** The commit that a name such as "origin/main" stands for. */
export async function commitOf(ref: string): Promise<string> {
  return (await git("rev-parse", "--verify", "--end-of-options", `${ref}^{commit}`)).trim();
}

/** null when the commit has no such file. The path starts at the current folder. */
export async function fileAt(commit: string, path: string): Promise<string | null> {
  const listed = await git("ls-tree", "--name-only", commit, "--", path);
  return listed === "" ? null : git("show", `${commit}:./${path}`);
}

async function git(...args: string[]): Promise<string> {
  try {
    const { stdout } = await promisify(execFile)("git", args, { maxBuffer: 256 * 1024 * 1024 });
    return stdout;
  } catch (error) {
    throw new GitError(`git ${args[0]}: ${String((error as { stderr?: unknown }).stderr).trim()}`, {
      cause: error,
    });
  }
}
```
:::

:::solution src/gate.ts
```ts
/** Look at what a change brings in: every rule, and what each new version can do that the old one couldn't. */
import { audit, strangers } from "./core/audit.ts";
import { newcomers } from "./core/changes.ts";
import { compare, newsOf } from "./core/compare.ts";
import type { Lockfile } from "./core/lockfile.ts";
import type { Policy } from "./core/policy.ts";
import { makeReport, type Report } from "./core/report.ts";
import { type Contents, openTarball } from "./core/tarball.ts";
import { gather, orReason } from "./gather.ts";
import { mapLimit } from "./limit.ts";
import type { Registry } from "./registry.ts";

export interface Change {
  readonly base: Lockfile;
  readonly now: Lockfile;
  readonly policy: Policy; // the one from the base, never the one from the change
  readonly policyChanged: boolean;
}

export async function gate(
  change: Change,
  registry: Registry,
  now: string,
  signal: AbortSignal,
): Promise<Report> {
  const arriving = newcomers(change.base, change.now);
  const facts = await gather(
    arriving.map((a) => a.package),
    registry,
    8,
    signal,
  );
  const arrivals = await mapLimit(arriving, 4, async (arrival) => {
    const { name, version, integrity } = arrival.package;
    const look = async (): Promise<string[]> => {
      const after = await openTarball(await registry.tarball(name, version, signal), integrity ?? "");
      return newsOf(compare(await contentsBefore(name, arrival.before), after));
    };
    return { ...arrival, news: await orReason(look()) };
  });
  return makeReport(arrivals, audit(change.now, change.policy, now, facts), change.policyChanged);

  /** What the base had. For a name that's new, that's nothing, and everything it can do is news. */
  async function contentsBefore(name: string, version: string | null): Promise<Contents> {
    const old = strangers(change.base).find((p) => p.name === name && p.version === version);
    if (!old) return new Map();
    return openTarball(await registry.tarball(old.name, old.version, signal), old.integrity ?? "");
  }
}
```
:::

:::solution src/gather.ts
```ts
/** Ask the registry about every package. One question without an answer never stops the others. */
import type { Facts } from "./core/audit.ts";
import { HttpError } from "./http.ts";
import { mapLimit } from "./limit.ts";
import type { Package } from "./core/lockfile.ts";
import type { Registry } from "./registry.ts";
import { ShapeError } from "./core/shape.ts";
import { TarError } from "./core/tar.ts";

export async function gather(
  packages: readonly Package[],
  registry: Registry,
  limit: number,
  signal: AbortSignal,
): Promise<Facts> {
  const versions = new Map<string, string[]>();
  for (const [name, same] of Map.groupBy(packages, (p) => p.name)) {
    versions.set(name, [...new Set(same.map((p) => p.version))]);
  }
  const [advisories, published] = await Promise.all([
    orReason(registry.advisories(versions, signal)),
    mapLimit(
      versions.keys(),
      limit,
      async (name) => [name, await orReason(registry.published(name, signal))] as const,
    ),
  ]);
  return { advisories, published: new Map(published) };
}

/** The answer, or a text that says why there's none. Everything we didn't expect is still thrown. */
export async function orReason<T>(answer: Promise<T>): Promise<T | string> {
  try {
    return await answer;
  } catch (error) {
    if (error instanceof HttpError || error instanceof ShapeError || error instanceof TarError)
      return error.message;
    throw error;
  }
}
```
:::

:::solution src/cli.ts
```ts
#!/usr/bin/env node
/** The command line: the only module that reads arguments and files, and prints. */
import { appendFile, readFile } from "node:fs/promises";
import { homedir } from "node:os";
import { join } from "node:path";
import { parseArgs } from "node:util";
import { audit, type Finding, strangers } from "./core/audit.ts";
import { Cache } from "./cache.ts";
import { gate } from "./gate.ts";
import { commitOf, fileAt, GitError } from "./git.ts";
import { plain, toAnnotations, toMarkdown, toText, verdict } from "./core/report.ts";
import { compare, newsOf } from "./core/compare.ts";
import { gather } from "./gather.ts";
import { chain, duplicates, reach } from "./core/graph.ts";
import { type Lockfile, LockfileError, parseLockfile } from "./core/lockfile.ts";
import { DEFAULT_POLICY, parsePolicy, type Policy } from "./core/policy.ts";
import { NpmRegistry } from "./registry.ts";
import { ShapeError } from "./core/shape.ts";
import { type Contents, openTarball } from "./core/tarball.ts";
import { TarError } from "./core/tar.ts";
import { HttpError } from "./http.ts";

const HELP = `tinderlock list [--lock FILE]          what's in the lockfile
tinderlock why PACKAGE [--lock FILE]   what leads to a package
tinderlock check [--lock FILE]         what's wrong with them, by the rules in tinderlock.json
tinderlock compare PACKAGE OLD NEW     what a new version can do that the old one couldn't
tinderlock gate BASE                   what changed since a commit, such as origin/main

  --policy FILE   other rules than those in tinderlock.json
  --online        also ask the registry: known holes, age, origin
  --all           also show what you've accepted`;

const CACHE = process.env.TINDERLOCK_CACHE ?? join(homedir(), ".cache", "tinderlock");

const LOCK = "package-lock.json";
const POLICY = "tinderlock.json";
const EMPTY_LOCK = '{"lockfileVersion": 3, "packages": {"": {}}}';

class UsageError extends Error {}

export async function main(args: string[], stop: AbortSignal): Promise<number> {
  try {
    return await run(args, stop);
  } catch (error) {
    if (stop.aborted) return 130; // what a shell expects after Ctrl+C
    if (!isExpected(error)) throw error; // a bug of ours: show all of it
    console.error(`tinderlock: ${error.message}`);
    return 2;
  }
}

async function run(args: string[], stop: AbortSignal): Promise<number> {
  const { values, positionals } = readArguments(args);
  const [command, ...names] = positionals;
  if (values.help) {
    console.log(HELP);
    return 0;
  }
  const readLock = async () => parseLockfile(await readFile(values.lock, "utf8"));
  if (command === "list" && names.length === 0) return list(await readLock());
  if (command === "why" && names[0] !== undefined && names.length === 1)
    return why(await readLock(), names[0]);
  if (command === "check" && names.length === 0) {
    return check(await readLock(), await readPolicy(values.policy), values, stop);
  }
  if (command === "gate" && names[0] !== undefined && names.length === 1) return runGate(names[0], stop);
  const [name, before, after] = names;
  if (command === "compare" && name && before && after && names.length === 3) {
    return showComparison(name, [before, after], await readPolicy(values.policy), stop);
  }
  throw new UsageError(`I don't understand that.\n${HELP}`);
}

function readArguments(args: string[]) {
  try {
    return parseArgs({
      args,
      allowPositionals: true,
      options: {
        lock: { type: "string", default: LOCK },
        policy: { type: "string" },
        online: { type: "boolean", default: false },
        all: { type: "boolean", default: false },
        help: { type: "boolean", short: "h" },
      },
    });
  } catch (error) {
    throw new UsageError(error instanceof Error ? error.message : String(error));
  }
}

/** Without --policy, a missing tinderlock.json is fine. A file that you name has to be there. */
async function readPolicy(file: string | undefined): Promise<Policy> {
  const path = file ?? POLICY;
  try {
    return parsePolicy(await readFile(path, "utf8"));
  } catch (error) {
    if (file === undefined && isSystemError(error) && error.code === "ENOENT") return DEFAULT_POLICY;
    if (error instanceof ShapeError) throw new UsageError(`${path}: ${error.message}`);
    throw error;
  }
}

function list(lock: Lockfile): number {
  const packages = [...lock.packages.values()].filter((p) => p.link === null);
  const steps = [...reach(lock).values()];
  const asked = steps.filter((s) => s.from === null).length;
  const development = packages.filter((p) => p.development).length;
  console.log(`${lock.project.name}: ${packages.length} packages, and you asked for ${asked} of them`);
  console.log(`  ${packages.length - development} for production, ${development} only for development`);
  console.log(`  ${packages.filter((p) => p.installScript).length} run a script when they're installed`);
  const deepest = steps.map(chain).reduce((a, b) => (b.length > a.length ? b : a), []);
  console.log(`  the longest way: ${deepest.map((s) => s.package.name).join(" > ")}`);
  for (const [name, versions] of duplicates(lock)) {
    console.log(`  ${name} is here as ${[...versions].join(" and ")}`);
  }
  return 0;
}

function why(lock: Lockfile, name: string): number {
  const found = [...reach(lock).values()].filter((s) => s.package.name === name);
  if (found.length === 0) {
    console.log(`${name} isn't in this project`);
    return 1;
  }
  for (const step of found) {
    console.log(`${name} ${step.package.version}`);
    for (const { needs, package: p } of chain(step)) {
      console.log(`  ${needs.kind.padEnd(11)} ${needs.name} ${needs.range}  ->  ${p.version}`);
    }
  }
  return 0;
}

interface CheckOptions {
  readonly online: boolean;
  readonly all: boolean;
}

async function check(
  lock: Lockfile,
  policy: Policy,
  options: CheckOptions,
  stop: AbortSignal,
): Promise<number> {
  const facts = options.online ? await gather(strangers(lock), registryOf(policy), 8, stop) : null;
  const { findings, unused, unknown } = audit(lock, policy, new Date().toISOString(), facts);
  const steps = reach(lock);
  const show = (f: Finding) => {
    const step = steps.get(f.package.path);
    const way = step ? chain(step).map((s) => s.package.name) : ["(nothing needs it)"];
    console.log(`${f.severity.padEnd(8)}${f.package.name} ${f.package.version} ${plain(f.problem)}`);
    if (way.length > 1) console.log(`        way:  ${way.join(" > ")}`);
    if (f.accepted) console.log(`        accepted until ${f.accepted.until}: ${f.accepted.reason}`);
    else console.log(`        fix:  ${plain(f.fix)}  [${f.rule}]`);
  };
  const open = findings.filter((f) => !f.accepted);
  (options.all ? findings : open).forEach(show);
  for (const w of unused)
    console.log(`note    the exception for ${w.package} (${w.rule}) isn't used any more`);
  for (const u of unknown) console.log(`unknown ${plain(u)}`);
  const counts = [
    `${open.length} open`,
    `${findings.length - open.length} accepted`,
    `${unknown.length} unknown`,
  ];
  console.log(`${lock.packages.size} packages: ${counts.join(", ")}`);
  return unknown.length > 0 ? 2 : open.length > 0 ? 1 : 0;
}

async function showComparison(
  name: string,
  versions: [string, string],
  policy: Policy,
  stop: AbortSignal,
): Promise<number> {
  const registry = registryOf(policy);
  const published = await registry.published(name, stop);
  const open = async (version: string): Promise<Contents> => {
    const release = published.find((r) => r.version === version);
    if (!release) throw new UsageError(`the registry has no ${name} ${version}`);
    return openTarball(await registry.tarball(name, version, stop), release.integrity ?? "");
  };
  const [before, after] = await Promise.all([open(versions[0]), open(versions[1])]);
  const found = compare(before, after);

  console.log(`${name} ${versions.join(" -> ")}`);
  for (const kind of ["added", "removed", "changed"] as const) {
    const paths = found[kind];
    if (paths.length === 0) continue;
    const more = paths.length > 5 ? `, and ${paths.length - 5} more` : "";
    console.log(`  ${kind.padEnd(8)} ${paths.length}: ${plain(paths.slice(0, 5).join(", "))}${more}`);
  }
  const news = newsOf(found);
  for (const n of news) console.log(`  NEW      ${plain(n)}`);
  if (news.length === 0) console.log("  nothing that it couldn't do before");
  return news.length > 0 ? 1 : 0;
}

/** In CI, on a change that a stranger may have written. So the rules come from the base, and nothing else. */
async function runGate(ref: string, stop: AbortSignal): Promise<number> {
  const commit = await commitOf(ref);
  const [oldLock, oldPolicy] = [await fileAt(commit, LOCK), await fileAt(commit, POLICY)];
  const policy = oldPolicy === null ? DEFAULT_POLICY : parsePolicy(oldPolicy);
  const change = {
    base: parseLockfile(oldLock ?? EMPTY_LOCK),
    now: parseLockfile(await readFile(LOCK, "utf8")),
    policy,
    policyChanged: (await readFile(POLICY, "utf8").catch(() => null)) !== oldPolicy,
  };
  const report = await gate(change, registryOf(policy), new Date().toISOString(), stop);
  console.log(toText(report));
  if (process.env.GITHUB_ACTIONS === "true")
    toAnnotations(report).forEach((line) => {
      console.log(line);
    });
  if (process.env.GITHUB_STEP_SUMMARY) await appendFile(process.env.GITHUB_STEP_SUMMARY, toMarkdown(report));
  return verdict(report);
}

const registryOf = (policy: Policy) => new NpmRegistry(policy.registry, new Cache(CACHE));

function isExpected(error: unknown): error is Error {
  const ours = [UsageError, LockfileError, HttpError, TarError, ShapeError, GitError];
  return ours.some((kind) => error instanceof kind) || isSystemError(error);
}

function isSystemError(error: unknown): error is NodeJS.ErrnoException {
  return error instanceof Error && "syscall" in error;
}

if (import.meta.main) {
  const stop = new AbortController();
  process.once("SIGINT", () => {
    stop.abort();
  });
  process.exitCode = await main(process.argv.slice(2), stop.signal);
}
```
:::

:::solution test/helpers.ts
```ts
/** What several tests need: small lockfiles, and the program run as a person would. */
import { execFile } from "node:child_process";
import { join } from "node:path";
import { type Lockfile, parseLockfile } from "../src/core/lockfile.ts";

export type Entry = Record<string, unknown>;

export function lockText(project: Entry, packages: Record<string, Entry>): string {
  const all: Record<string, Entry> = { "": { name: "app", version: "1.0.0", ...project } };
  for (const [path, entry] of Object.entries(packages)) all[path] = { version: "1.0.0", ...entry };
  return JSON.stringify({ lockfileVersion: 3, packages: all });
}

export function lockOf(project: Entry, packages: Record<string, Entry>): Lockfile {
  return parseLockfile(lockText(project, packages));
}

const ROOT = join(import.meta.dirname, "..");

interface Run {
  readonly cwd?: string;
  readonly env?: Record<string, string>;
}

/** Runs the program in a process of its own. */
export function run(
  args: string[],
  { cwd = ROOT, env = {} }: Run = {},
): Promise<{ code: number; out: string; err: string }> {
  return new Promise((done) => {
    const options = { cwd, env: { ...process.env, GITHUB_ACTIONS: "", GITHUB_STEP_SUMMARY: "", ...env } };
    const child = execFile(process.execPath, [join(ROOT, "src/cli.ts"), ...args], options, (_, out, err) => {
      done({ code: child.exitCode ?? -1, out, err });
    });
  });
}

export const tinderlock = (...args: string[]) => run(args);
```
:::

:::solution test/report.test.ts
```ts
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { test } from "node:test";
import { audit } from "../src/core/audit.ts";
import { newcomers } from "../src/core/changes.ts";
import { DEFAULT_POLICY } from "../src/core/policy.ts";
import { makeReport, type Report, toAnnotations, toMarkdown, toText, verdict } from "../src/core/report.ts";
import { lockOf } from "./helpers.ts";

const at = (name: string, version: string) => ({
  version,
  resolved: `https://registry.npmjs.org/${name}/-/${name}-${version}.tgz`,
  integrity: `sha512-${name}-${version}`,
});

const base = lockOf({}, { "node_modules/a": at("a", "1.0.0"), "node_modules/b": at("b", "1.0.0") });

test("what arrives: new names, new versions, and old versions from new places", () => {
  const now = lockOf(
    {},
    {
      "node_modules/a": { ...at("a", "1.0.0"), integrity: "sha512-other" },
      "node_modules/b": at("b", "1.0.0"),
      "node_modules/c": at("c", "3.0.0"),
      "node_modules/c/node_modules/b": at("b", "2.0.0"),
      "node_modules/d/node_modules/b": at("b", "2.0.0"), // the same once more
    },
  );
  assert.deepEqual(
    newcomers(base, now).map((n) => `${n.package.name} ${n.before} -> ${n.package.version}`),
    ["a 1.0.0 -> 1.0.0", "c null -> 3.0.0", "b 1.0.0 -> 2.0.0"],
  );
  assert.deepEqual(
    newcomers(now, base).map((n) => n.package.name),
    ["a"],
  );
});

/** A package whose authors wrote something nasty in every field that they control. */
const NASTY =
  "gone\n::stop-commands::x\n| <img src=x> | [click](https://evil.example) \u001b[2J@everyone www.evil.example";
const now = lockOf(
  {},
  { ...{ "node_modules/a": at("a", "1.0.0") }, "node_modules/b": { ...at("b", "2.0.0"), deprecated: NASTY } },
);

function report(changes: Partial<Report> = {}): Report {
  const arrivals = newcomers(base, now).map((n) => ({ ...n, news: ["starts other programs (index.js:3)"] }));
  return { ...makeReport(arrivals, audit(now, DEFAULT_POLICY, "2026-12-24", null), false), ...changes };
}

test("the report is the one we approved", async () => {
  const text = `${toText(report())}\n\n${toMarkdown(report({ policyChanged: true }))}\n${toAnnotations(report()).join("\n")}\n`;
  const file = join(import.meta.dirname, "approved-report.txt");
  if (process.env.ACCEPT) await writeFile(file, text);
  assert.equal(text, await readFile(file, "utf8"));
});

test("text from strangers stays text", () => {
  const lines = [...toText(report()).split("\n"), ...toAnnotations(report())];
  assert.ok(!lines.some((line) => line.startsWith("::stop") || /\p{Cc}/u.test(line)));
  assert.doesNotMatch(toMarkdown(report()), /<img|\]\(|https:|www\.|@/);
});

test("the verdict: not knowing is worse than knowing something bad", () => {
  assert.equal(verdict(report({ arrivals: [], findings: [] })), 0);
  assert.equal(verdict(report({ arrivals: [], findings: [], policyChanged: true })), 1);
  assert.equal(verdict(report()), 1);
  assert.equal(verdict(report({ unknown: ["b: no answer"] })), 2);
});
```
:::

:::solution test/gate.test.ts
```ts
/** The whole program, in a Git repository, against a registry of our own. */
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test, type TestContext } from "node:test";
import { fakeRegistry } from "./fake-registry.ts";
import { lockText, run } from "./helpers.ts";
import { packed } from "./make-tar.ts";

const OLD = packed({ "index.js": "module.exports = (s) => s.trim();" });
const NEW = packed({
  "package.json": '{"scripts": {"postinstall": "node setup.js"}}',
  "index.js": "module.exports = (s) => s.trim();",
  "setup.js": 'const { exec } = require("child_process");\nexec(`echo ${process.env.HOME}`);',
});

async function project(t: TestContext) {
  const { address } = await fakeRegistry(t, (request, response) => {
    const answers: Record<string, string | Buffer> = {
      "/trimmer": JSON.stringify({
        versions: {
          "1.4.0": { dist: { integrity: OLD.integrity, attestations: {} } },
          "1.4.1": { dist: { integrity: NEW.integrity } },
        },
        time: { "1.4.0": "2026-01-01T00:00:00.000Z", "1.4.1": "2026-06-01T00:00:00.000Z" },
      }),
      "/trimmer/-/trimmer-1.4.0.tgz": OLD.bytes,
      "/trimmer/-/trimmer-1.4.1.tgz": NEW.bytes,
      "/-/npm/v1/security/advisories/bulk": "{}",
    };
    const answer = answers[request.url ?? ""];
    response.writeHead(answer === undefined ? 404 : 200).end(answer);
  });
  const registry = address.replace("127.0.0.1", "localhost");
  const cwd = await mkdtemp(join(tmpdir(), "tinderlock-"));
  t.after(() => rm(cwd, { recursive: true }));
  const lock = (version: string, integrity: string) =>
    writeFile(
      join(cwd, "package-lock.json"),
      lockText(
        { dependencies: { trimmer: "^1.4.0" } },
        {
          "node_modules/trimmer": {
            version,
            integrity,
            resolved: `${registry}trimmer/-/trimmer-${version}.tgz`,
          },
        },
      ),
    );
  const policy = (more: object) =>
    writeFile(join(cwd, "tinderlock.json"), JSON.stringify({ registry, ...more }));
  await lock("1.4.0", OLD.integrity);
  await policy({});
  const git = (...args: string[]) =>
    execFileSync("git", ["-c", "user.name=t", "-c", "user.email=t@example.com", ...args], { cwd });
  git("init", "-q");
  git("add", ".");
  git("commit", "-qm", "base");
  const env = {
    TINDERLOCK_CACHE: join(cwd, "cache"),
    GITHUB_ACTIONS: "true",
    GITHUB_STEP_SUMMARY: join(cwd, "summary.md"),
  };
  return { cwd, lock, policy, gate: (ref = "HEAD") => run(["gate", "--", ref], { cwd, env }) };
}

test("nothing new, nothing to say", async (t) => {
  const { gate } = await project(t);
  const { code, out, err } = await gate();
  assert.deepEqual([code, out, err], [0, "nothing to look at\n", ""]);
});

test("a stolen package: a new version with a script, a program and no origin", async (t) => {
  const { cwd, lock, gate } = await project(t);
  await lock("1.4.1", NEW.integrity);
  const { code, out } = await gate();
  assert.equal(code, 1);
  assert.match(
    out,
    /^trimmer 1\.4\.0 -> 1\.4\.1\n {2}can now {4}runs at installation: postinstall: node setup\.js\n/,
  );
  assert.match(out, /can now {4}starts other programs \(setup\.js:1\)/);
  assert.match(out, /high {7}doesn't prove which source code it was built from, and 1\.4\.0 did/);
  assert.match(out, /^::error file=package-lock\.json::trimmer 1\.4\.1 doesn't prove/m);
  assert.match(await readFile(join(cwd, "summary.md"), "utf8"), /\| trimmer \| 1\.4\.0 \| 1\.4\.1 \|/);
});

test("a change can't allow itself", async (t) => {
  const { lock, policy, gate } = await project(t);
  await lock("1.4.1", NEW.integrity);
  await policy({
    severity: { "lost-origin": "off" },
    waivers: [{ rule: "lost-origin", package: "trimmer", until: "2099-01-01", reason: "trust me" }],
  });
  const { code, out } = await gate();
  assert.equal(code, 1);
  assert.match(out, /doesn't prove which source code/);
  assert.match(out, /tinderlock\.json changes too, and the old rules were used/);
});

test("a download that isn't what the lockfile says is never opened", async (t) => {
  const { lock, gate } = await project(t);
  await lock("1.4.1", OLD.integrity);
  const { code, out } = await gate();
  assert.equal(code, 2);
  assert.match(out, /high {7}has another checksum in the lockfile than in the registry/);
  assert.match(out, /not checked: trimmer: the download doesn't fit its checksum/);
});

test("a commit that isn't there, or that is an option in disguise", async (t) => {
  const { gate } = await project(t);
  for (const ref of ["no-such-branch", "--output=x"]) assert.equal((await gate(ref)).code, 2);
});
```
:::

:::solution test/approved-report.txt
```text
b 1.0.0 -> 2.0.0
  can now    starts other programs (index.js:3)
  low        was given up by its authors: gone ::stop-commands::x | <img src=x> | [click](https://evil.example)  [2J@everyone www.evil.example
somebody should look at this

## tinderlock

New or changed packages: 1

**This change also touches `tinderlock.json`.** The old rules were used. Read the new ones closely.

| Package | Before | Now | What it can do now |
|---|---|---|---|
| b | 1.0.0 | 2.0.0 | starts other programs &#40;index.js&#58;3&#41; |

| | Package | Problem | What to do |
|---|---|---|---|
| low | b 2.0.0 | was given up by its authors&#58; gone &#58;&#58;stop-commands&#58;&#58;x &#124; &#60;img src=x&#62; &#124; &#91;click&#93;&#40;https&#58;//evil.example&#41; &#91;2J&#64;everyone www&#46;evil.example | look for a newer version or a successor |

::warning file=package-lock.json::b 2.0.0 was given up by its authors: gone ::stop-commands::x | <img src=x> | [click](https://evil.example)  [2J@everyone www.evil.example
```
:::

:::solution README.md
````markdown
# tinderlock

Checks what npm is about to put into your project, against your own rules.

```bash
tinderlock list                    # what's in package-lock.json
tinderlock why qs                  # what leads to a package
tinderlock check --online          # what's wrong with them
tinderlock compare qs 6.17.1 6.17.2   # what a new version can do that the old one couldn't
tinderlock gate origin/main        # all of that, for what a change brings in
```

Exit codes: 0 nothing to look at, 1 somebody should look, 2 something couldn't be checked.

Your rules are in `tinderlock.json`. Development: `npm ci --ignore-scripts && npm run check`.
````
:::

`.prettierignore` and `.gitignore` also have the line `dist`.

## Self-check

> [!CHECK]
> - Why does the gate use the policy from the base, and what else in a pull request could change the check?
> - Why is the same text escaped differently in a log and in a table?
> - What has to be true before you can test with approved output?
> - What's safer about publishing without a password?

## Checkpoint

Level 1 is done. You've given a program of 1,700 lines a shape, tested it, and made it guard itself. More important: you know where each new thing would go.

Level 2 is a program that never ends. It takes in messages from others day and night and hands them on, while clients are slow, servers are down and memory is limited. It's coming in one of the next releases.
