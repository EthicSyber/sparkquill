---
title: "F4.4: The blind courier"
group: "Level 4: Expert (hearthpad)"
summary: Write a server that understands nothing and still can't be abused, and a client that saves first, sends later and doesn't mind when every third request fails.
decks: [web-dev]
tags: [javascript, web]
---
## What you'll build

A server, and people who write to each other over it:

```text
$ node src/main.ts serve &
listening on http://127.0.0.1:8787

$ node src/main.ts new
http://127.0.0.1:8787/#cQuxrldpVyWpO3Mm42tDTKj19MUubLNpvIzGFr4xU1I

$ node src/main.ts watch "$LINK" &
$ node src/main.ts say "$LINK" "The key is under the mat." --name Ada
--- Ada
The key is under the mat.

$ node src/main.ts say "$LINK" "Which mat?" --name Ben
--- Ada, Ben
The key is under the mat.
Which mat?
```

And that's what's in the database of the server:

```text
1 hw1UqXFfi7ADFSg2d5GHFA LjLCDy9E-jrZ... 0 uDiauBsPfT6C20geXIsakKRS... 1403
2 hw1UqXFfi7ADFSg2d5GHFA uM0Tf028dj29... 0 3BYFiAE0Eq9p_2wDPcdHSIYy... 1403
```

## What you'll learn

- A **stream** over plain HTTP, one line for each message
- What a server can check that isn't allowed to know anything
- A client that's **offline first**: the connection is a nice extra
- To test with a network that fails on purpose

## Step 1: as little as possible

What does the server have to be able to do? Take envelopes, keep them in a list, and give them to everybody who's in the room. It doesn't need to know what a text is. So there are only two requests:

- `POST /rooms/:id` takes a list of envelopes.
- `GET /rooms/:id?after=12` returns all envelopes from place 13 on, **and then stays open**. New ones come as soon as they're there.

Every entry is a line of JSON. This format is called NDJSON, and you could read along with `curl`. An **empty line** means "that was everything up to now".

> [!NOTE]
> Why no WebSocket? It'd work as well, but Node has no server for it, so we'd need a library. And with a normal request, everything works that you know: headers, status codes, proxies, `curl`. We only need the "stay on the line" in one direction.

```ts
/** One line for each envelope, first the old ones and then the new ones, for as long as the reader stays. */
const listen = (response: ServerResponse, room: string, after: number): void => {
  const others = readers.get(room) ?? new Set();
  if (others.size >= maxReaders) throw new Refusal(503, "too many readers");
  readers.set(room, others);
  response.writeHead(200, { "content-type": "application/x-ndjson", "cache-control": "no-store" });
  let place = after;
  let isFull = false;
  let hasAll = false;
  const wake = (): void => {
    while (!isFull) {
      const rows = statements.after.all(room, place) as unknown as (Envelope & { place: number })[];
      if (rows.length === 0) {
        if (!hasAll) response.write("\n"); // an empty line: that was everything up to now
        hasAll = true;
        return;
      }
      for (const { by, seq, before, body, signature, ...row } of rows) {
        const entry: Entry = { place: row.place, envelope: { by, seq, before, body, signature } };
        isFull = !response.write(`${JSON.stringify(entry)}\n`);
        ({ place } = row);
      }
    }
  };
  // A slow reader gets the next lines when they've taken the last ones. Until then, they stay in the database.
  response.on("drain", () => {
    isFull = false;
    wake();
  });
  // An empty line now and then, so that both sides notice when the other one is gone.
  const beat = setInterval(() => {
    if (!isFull) isFull = !response.write("\n");
  }, 15_000);
  others.add(wake);
  response.on("close", () => {
    clearInterval(beat);
    others.delete(wake);
    if (others.size === 0) readers.delete(room);
  });
  wake();
};
```

Look at how it deals with **slow readers**. If somebody is on a bad mobile network, `write` returns `false`: the buffer is full. We don't collect anything for them then. The envelopes are in the database, and that's a good place for them. When there's space again, `wake` goes on where it stopped. In F2.6, that was called backpressure.

## Step 2: suspicious without knowing anything

The server can't look into the envelopes. But strangers can reach it, so what can it check?

1. **Do you know the secret?** Then you also know the token. The first one to come decides which token belongs to the room, and after that only this one is accepted. The database has just the hash of it.
2. **Is that an envelope at all?** Right length, right letters, nothing else.
3. **Is it signed by its author?** For this, you only need the public key, and that's on it.
4. **Is there space?** Each request, each room and the number of readers have a limit.

The third one looks unnecessary, since the readers check the signature anyway. But go through the list from the last lesson once more: "What could somebody do who has the link?" Eve sends rubbish with Ada's name and Ada's next number. The server keeps it, since the place is free. Then the genuine envelope arrives, and the place is taken. All readers notice that the wrong one is wrong, but **nobody ever gets the right one**.

```ts
const post = async (request: IncomingMessage, response: ServerResponse, room: string): Promise<void> => {
  const list: unknown = parse(await readBody(request, maxBody));
  if (!Array.isArray(list) || list.length > 1000) throw new Refusal(400, "expected a list of envelopes");
  const envelopes: Envelope[] = [];
  for (const item of list) {
    const envelope = readEnvelope(item);
    // Without this check, somebody could take the numbers of others, and theirs would never get in.
    if (!envelope || !(await isSigned(room, envelope))) throw new Refusal(400, "that's not an envelope");
    envelopes.push(envelope);
  }
  database.exec("BEGIN IMMEDIATE");
  try {
    let size = Number(statements.room.get(room)?.size);
    for (const { by, seq, before, body, signature } of envelopes) {
      const { changes } = statements.add.run(room, by, seq, before, body, signature);
      if (changes > 0) size += body.length;
    }
    if (size > maxRoom) throw new Refusal(413, "this document is full");
    statements.grow.run(size - Number(statements.room.get(room)?.size), room);
    database.exec("COMMIT");
  } catch (error) {
    database.exec("ROLLBACK");
    throw error;
  }
  response.writeHead(204).end();
  for (const wake of readers.get(room) ?? []) wake();
};
```

`ON CONFLICT DO NOTHING` is just as important. If the answer gets lost, the client sends the same thing again. For the server, that has to be normal and no mistake. A 204 means "I have it", no matter since when.

## Step 3: first save, then send

Now the other side. In most programs, "save" means: send it to the server, wait, show a wheel turning. Here, it's the other way round:

```ts
/** Call it a moment after the last key was pressed. When it's done, nothing can get lost any more. */
async save(): Promise<void> {
  const envelope = await this.pad.seal();
  if (!envelope) return;
  await this.#options.store.add([envelope], true);
  this.#unsent.push(envelope);
  this.#tell();
  this.#wakeSender();
}
```

As soon as it's in the `Store`, the person's work is safe, and that's all they have to wait for. Sending is the job of a loop that runs beside it, and takes as long as it needs.

There are two such loops, one that sends and one that listens. Both know no difference between "there's no connection", "the server is being restarted" and "I'm on a train". Something has failed, so try it again after a pause:

```ts
/** Does something again and again, with longer and longer pauses if it fails. */
async #repeat(work: () => Promise<void>): Promise<void> {
  let failures = 0;
  while (!this.#isClosed()) {
    try {
      await work();
      failures = 0;
    } catch {
      if (this.#isClosed()) return;
      const longest = Math.min((this.#options.pause ?? 500) * 2 ** failures++, 30_000);
      await this.#sleep(longest * (0.5 + Math.random() / 2));
    }
  }
}
```

The pause doubles each time, and a random part of it is left out. If the server was away for a minute, a thousand clients would otherwise all come back in the same second.

> [!PITFALL]
> A connection can be dead without anybody telling you. The laptop was asleep, the router has forgotten us, and the request simply stays open forever, without an error. So the server sends an empty line every 15 seconds, and if the client hears nothing for 40 seconds, it hangs up and calls again.

And the order in `#take` isn't a coincidence either:

```ts
this.#problems.push(...(await this.pad.take(envelopes)));
await this.#options.store.add(envelopes, false);
await this.#options.store.reach(place); // only now, or we'd skip what we haven't saved
this.#place = place;
```

First the envelopes are saved, then the place. If the program dies in between, some of them come twice, and nobody minds. The other way round, there'd be a gap that nobody ever fills. If you have to choose between "perhaps twice" and "perhaps never", build it so that **twice doesn't hurt**.

## Break it: the server that keeps failing

A test on your own computer has the best network in the world. So we replace `fetch` with one that has bad days:

```ts
test("three people write over a line that fails all the time", async (t) => {
  const { server } = await start(t);
  const random = randomFrom(11);
  let failures = 0;
  /** Fails before the server has got it, or afterwards. The client can't tell these two apart. */
  const flaky: typeof fetch = async (...request) => {
    const luck = random(10);
    if (luck < 3) {
      failures++;
      throw new TypeError("no connection");
    }
    const response = await fetch(...request);
    if (luck < 6 && request[1]?.method === "POST") {
      failures++;
      throw new TypeError("connection lost");
    }
    return response;
  };
  const clients = await people(t, { server, secret: newSecret(), fetch: flaky, pause: 2 }, 3);
  let letters = 0;
  for (let i = 0; i < 60; i++) {
    const client = clients[random(3)] as Client;
    client.pad.insert(random(client.pad.toString().length + 1), "abc".charAt(i % 3));
    letters++;
    await client.save();
    if (random(4) === 0) await new Promise((done) => setTimeout(done, 5));
  }
  await until(
    () => clients.every(({ pad, status }) => status.unsent === 0 && pad.toString().length === letters),
    "all letters",
  );
  assert.equal(new Set(clients.map(({ pad }) => pad.toString())).size, 1);
  assert.deepEqual(
    clients.flatMap(({ status }) => status.problems),
    [],
  );
  assert.ok(failures > 10, `${failures} failures`);
});
```

There are two kinds of failures here, and the second one is the interesting one: the request arrived, **but the answer got lost**. For the client, both look exactly the same. If it assumes "it hasn't arrived", it sends it twice. If it assumes "it has arrived", it loses it. Only when the server takes the same thing twice without any harm, the question doesn't matter any more.

Sixty letters, three people. 30 of 100 requests never arrive, and for another 30 of 100 `POST`s, the answer gets lost. In the end, everybody has 60 letters.

There's one more thing that a real connection does. Two envelopes of Ada's can arrive in the wrong order, for example when one is loaded from the disk and the other one comes from the server. In F4.3, `Reader` would've said "envelope 3 is missing before 4", and thrown the 4 away, although nobody had done anything bad. Now, `Pad` keeps those that are too early for a while. And only when the missing one doesn't come does `behind` complain.

## Practice

**1.** `MemoryStore` forgets everything when the program ends. Write `openFile(path)`, a `Store` for the command line that keeps everything in one file. It has to survive a crash in the middle of writing.

:::hint
Only ever append, one line for each thing that happens. When loading, play the lines again, and skip those that can't be read. What has to stand in front of a new line if the last one was only half written?
:::

:::solution
```ts
import { open, readFile } from "node:fs/promises";

type Line = { add: Envelope[]; isOwn: boolean } | { sent: Envelope[] } | { place: number };
const keyOf = ({ by, seq }: Envelope): string => `${by} ${seq}`;

/** Each line says what happened. Nothing is ever changed, so there's never half of an old state. */
export async function openFile(path: string): Promise<Store & { close(): Promise<void> }> {
  const file = await open(path, "a+");
  const write = async (line: Line): Promise<void> => {
    await file.appendFile(`\n${JSON.stringify(line)}`);
    await file.datasync();
  };
  return {
    add: (envelopes, isOwn) => write({ add: [...envelopes], isOwn }),
    sent: (envelopes) => write({ sent: [...envelopes] }),
    reach: (place) => write({ place }),
    close: () => file.close(),
    load: async () => {
      const all = new Map<string, Envelope>();
      const unsent = new Map<string, Envelope>();
      let place = 0;
      for (const text of (await readFile(path, "utf8")).split("\n")) {
        let line: Line;
        try {
          line = JSON.parse(text) as Line;
        } catch {
          continue; // an empty line, or half a line from a crash
        }
        if ("add" in line) {
          for (const envelope of line.add) {
            all.set(keyOf(envelope), envelope);
            if (line.isOwn) unsent.set(keyOf(envelope), envelope);
          }
        } else if ("sent" in line) for (const envelope of line.sent) unsent.delete(keyOf(envelope));
        else place = Math.max(place, line.place);
      }
      return { envelopes: [...all.values()], unsent: [...unsent.values()], place };
    },
  };
}
```

The line break is in **front** of each line. So a half line from a crash is closed by the next one, and only this one is lost. It was never confirmed, since `add` was still waiting for `datasync`.
:::

**2.** The disk of the server breaks, and you restore the backup from last night. What happens to today's changes?

:::answer
This is a real gap in hearthpad. Clients have noted "I've read up to place 500, and all of mine are sent". The server from last night only goes up to 400. It gives out 401 again, for something new, and the clients ask for everything after 500.

The way out: the server gets a random number of its own when a database is created **or restored**, and sends it at the start of each stream. If it isn't the one that a client knows, the client starts at 0 again, and sends everything that it has. All of it is still there in each client, and taking it twice doesn't hurt. Until somebody builds this, it belongs on the list of things that aren't promised.
:::

**3.** Why does `POST` check all envelopes first, and only then begin the transaction?

:::answer
Checking signatures is asynchronous. While we wait for it, other requests go on. SQLite has only one connection here, so a second `BEGIN` in between would fail, or the changes of two requests would end up in one transaction. From `BEGIN` to `COMMIT`, there's no `await`, and so nobody can come in between.
:::

## The files

`src/main.ts` has become a command line now.

:::solution src/core/envelope.ts
```ts
/** What a stranger has sent: is it an envelope at all? */
import type { Envelope } from "./vault.ts";

/** A public key has 32 bytes, that's 43 letters. Hashes are just as long, and signatures have 86. */
const KEY = /^[\w-]{43}$/;
const SIGNATURE = /^[\w-]{86}$/;
const BODY = /^[\w-]+$/;

export function readEnvelope(value: unknown): Envelope | null {
  if (typeof value !== "object" || value === null) return null;
  const { by, seq, before, body, signature } = value as Record<string, unknown>;
  if (typeof by !== "string" || !KEY.test(by)) return null;
  if (typeof seq !== "number" || !Number.isSafeInteger(seq) || seq < 0) return null;
  if (typeof before !== "string" || (seq === 0 ? before !== "" : !KEY.test(before))) return null;
  if (typeof body !== "string" || !BODY.test(body)) return null;
  if (typeof signature !== "string" || !SIGNATURE.test(signature)) return null;
  return { by, seq, before, body, signature };
}
```
:::

:::solution src/core/pad.ts
```ts
/** One open document: text, keys and envelopes together. It knows nothing about networks and disks. */
import { Replica } from "./replica.ts";
import { sizeOf, type Change } from "./text.ts";
import { Author, openRoom, Reader, type Envelope, type Room } from "./vault.ts";

export class Pad {
  readonly room: Room;
  readonly author: Author;
  readonly name: string;
  readonly #replica: Replica;
  readonly #reader: Reader;
  #unsealed: Change[] = [];
  /** What each author says that they are called. Anybody can say anything here. */
  readonly names = new Map<string, string>();
  /** For each author, how many numbers somebody has mentioned, how many have arrived here, and what we've told. */
  readonly #mentioned = new Map<string, number>();
  readonly #arrived = new Map<string, number>();
  readonly #told = new Map<string, number>();
  /** Envelopes that came before the ones in front of them, as "author number". */
  readonly #early = new Map<string, Envelope>();

  private constructor(room: Room, author: Author, name: string) {
    this.room = room;
    this.author = author;
    this.name = name;
    this.#replica = new Replica(author.by);
    this.#reader = new Reader(room);
  }

  static async open(secret: string, name: string): Promise<Pad> {
    const room = await openRoom(secret);
    return new Pad(room, await Author.create(room), name);
  }

  toString(): string {
    return this.#replica.text.toString();
  }

  insert(at: number, text: string): void {
    this.#unsealed.push(...this.#replica.insert(at, text));
  }

  delete(at: number, length: number): void {
    this.#unsealed.push(...this.#replica.delete(at, length));
  }

  /** Puts everything that was written since the last time into one envelope. */
  async seal(): Promise<Envelope | null> {
    if (this.#unsealed.length === 0) return null;
    const changes = this.#unsealed;
    this.#unsealed = [];
    const news = Object.entries(this.#replica.known).filter(([by, n]) => n > (this.#told.get(by) ?? 0));
    for (const [by, n] of news) this.#told.set(by, n);
    const known = Object.fromEntries(news);
    const envelope = await this.author.seal({ changes, known, name: this.name });
    await this.#reader.open(envelope); // so that we notice if somebody shows us another version of it
    return envelope;
  }

  /** Takes in what the server has sent. Returns what was wrong with it. */
  async take(envelopes: readonly Envelope[]): Promise<string[]> {
    const problems: string[] = [];
    const list = [...envelopes];
    for (const envelope of list) {
      const { by, seq } = envelope;
      if (seq > this.#reader.next(by)) {
        this.#early.set(`${by} ${seq}`, envelope);
        continue;
      }
      try {
        const content = await this.#reader.open(envelope);
        if (content === null) continue;
        this.#replica.receive(content.changes);
        this.names.set(by, content.name);
        for (const change of content.changes) raise(this.#arrived, by, change.id.n + sizeOf(change));
        for (const [other, n] of Object.entries(content.known)) raise(this.#mentioned, other, n);
        const next = this.#early.get(`${by} ${seq + 1}`);
        if (next) list.push(next);
        this.#early.delete(`${by} ${seq + 1}`);
      } catch (error) {
        problems.push(error instanceof Error ? error.message : String(error));
      }
    }
    return problems;
  }

  /** Authors from whom others have seen more than we have. For a moment that's normal, but not for long. */
  get behind(): string[] {
    const isMissing = ([by, n]: [string, number]): boolean =>
      by !== this.author.by && n > (this.#arrived.get(by) ?? 0);
    const early = [...this.#early.values()].map(({ by }) => by);
    return [...new Set([...[...this.#mentioned].filter(isMissing).map(([by]) => by), ...early])];
  }
}

function raise(numbers: Map<string, number>, by: string, n: number): void {
  if (n > (numbers.get(by) ?? 0)) numbers.set(by, n);
}
```
:::

:::solution src/core/vault.ts
```ts
/** Locks changes so that the server can carry them, but can't read, change, swap or invent any. */
import type { Known } from "./replica.ts";
import type { Change } from "./text.ts";
import { checkContent } from "./check.ts";

/** What's inside of an envelope. */
export interface Content {
  readonly changes: readonly Change[];
  /** What the author has learned since their last envelope. So the others know what they should have, too. */
  readonly known: Known;
  /** How the author would like to be called. */
  readonly name: string;
}

/** What the server gets to see. */
export interface Envelope {
  /** The author's public key. It's new each time that somebody opens the document. */
  readonly by: string;
  /** 0, 1, 2... for each author, without a gap. */
  readonly seq: number;
  /** The hash of the author's envelope before this one. */
  readonly before: string;
  readonly body: string;
  readonly signature: string;
}

/** Everything that comes from the secret in the link. */
export interface Room {
  /** The server knows the document under this name. */
  readonly id: string;
  /** Shows the server that we know the secret, without telling it. */
  readonly token: string;
  readonly keyFor: (author: string) => Promise<CryptoKey>;
}

export const newSecret = (): string => toText(crypto.getRandomValues(new Uint8Array(32)));

export async function openRoom(secret: string): Promise<Room> {
  const bytes = toBytes(secret);
  if (bytes.length !== 32) throw new Error("this link isn't complete");
  const root = await crypto.subtle.importKey("raw", bytes, "HKDF", false, ["deriveBits", "deriveKey"]);
  /** Different keys for different purposes. None of them tells anything about the others, or the secret. */
  const from = (purpose: string) =>
    ({
      name: "HKDF",
      hash: "SHA-256",
      salt: new Uint8Array(),
      info: utf8(`hearthpad 1 ${purpose}`),
    }) as const;
  const text = async (purpose: string): Promise<string> =>
    toText(new Uint8Array(await crypto.subtle.deriveBits(from(purpose), root, 128)));
  const keys = new Map<string, Promise<CryptoKey>>();
  return {
    id: await text("room"),
    token: await text("token"),
    keyFor: (author) => {
      let key = keys.get(author);
      if (!key) {
        const algorithm = { name: "AES-GCM", length: 256 };
        key = crypto.subtle.deriveKey(from(`key ${author}`), root, algorithm, false, ["encrypt", "decrypt"]);
        keys.set(author, key);
      }
      return key;
    },
  };
}

/** Sizes tell a lot. With this, one letter looks the same as a whole sentence. */
const BLOCK = 1024;

/** The writing side: one author, from opening the document to closing it. */
export class Author {
  readonly by: string;
  readonly #room: Room;
  readonly #privateKey: CryptoKey;
  #seq = 0;
  #before = "";
  /** One envelope after the other, since each one has the hash of the one before. */
  #last: Promise<unknown> = Promise.resolve();

  private constructor(room: Room, by: string, privateKey: CryptoKey) {
    this.#room = room;
    this.by = by;
    this.#privateKey = privateKey;
  }

  static async create(room: Room): Promise<Author> {
    const pair = await crypto.subtle.generateKey("Ed25519", false, ["sign", "verify"]);
    const by = toText(new Uint8Array(await crypto.subtle.exportKey("raw", pair.publicKey)));
    return new Author(room, by, pair.privateKey);
  }

  seal(content: Content): Promise<Envelope> {
    const envelope = this.#last.then(() => this.#seal(content));
    this.#last = envelope.catch(() => undefined);
    return envelope;
  }

  async #seal(content: Content): Promise<Envelope> {
    const { by } = this;
    const [seq, before] = [this.#seq, this.#before];
    const json = utf8(JSON.stringify(content));
    const padded = new Uint8Array(Math.ceil((json.length + 1) / BLOCK) * BLOCK).fill(32); // spaces
    padded.set(json);
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const additionalData = utf8(label(this.#room.id, { by, seq, before }));
    const settings = { name: "AES-GCM", iv, additionalData };
    const locked = await crypto.subtle.encrypt(settings, await this.#room.keyFor(by), padded);
    const body = toText(new Uint8Array([...iv, ...new Uint8Array(locked)]));
    const signed = utf8(`${label(this.#room.id, { by, seq, before })} ${body}`);
    const signature = toText(new Uint8Array(await crypto.subtle.sign("Ed25519", this.#privateKey, signed)));
    const envelope = { by, seq, before, body, signature };
    this.#seq++;
    this.#before = await hashOf(envelope);
    return envelope;
  }
}

/** Something in an envelope isn't as its author made it. */
export class TamperError extends Error {
  override name = "TamperError";
}

/** The reading side: checks everything, and remembers how far each author has got. */
export class Reader {
  readonly #room: Room;
  readonly #hashes = new Map<string, string[]>();

  constructor(room: Room) {
    this.#room = room;
  }

  /** The number of the next envelope that we need from an author. */
  next(by: string): number {
    return this.#hashes.get(by)?.length ?? 0;
  }

  /** null if we've had this envelope already. */
  async open(envelope: Envelope): Promise<Content | null> {
    const { by, seq, before, body } = envelope;
    const hashes = this.#hashes.get(by) ?? [];
    const hash = await hashOf(envelope);
    if (seq < hashes.length) {
      if (hashes[seq] === hash) return null;
      throw new TamperError(`there are two different envelopes ${seq} of one author`);
    }
    if (seq > hashes.length) throw new TamperError(`envelope ${hashes.length} is missing before ${seq}`);
    if (before !== (hashes.at(-1) ?? "")) throw new TamperError(`envelope ${seq} belongs to another row`);

    if (!(await isSigned(this.#room.id, envelope))) {
      throw new TamperError(`envelope ${seq} isn't signed by its author`);
    }
    let opened: ArrayBuffer;
    try {
      const bytes = toBytes(body);
      const additionalData = utf8(label(this.#room.id, envelope));
      const settings = { name: "AES-GCM", iv: bytes.subarray(0, 12), additionalData };
      opened = await crypto.subtle.decrypt(settings, await this.#room.keyFor(by), bytes.subarray(12));
    } catch {
      throw new TamperError(`envelope ${seq} can't be opened with this link`);
    }
    // Whoever has the link can write, and may write nonsense. So the content is checked like any other input.
    const content = checkContent(JSON.parse(new TextDecoder().decode(opened)), by);
    hashes.push(hash);
    this.#hashes.set(by, hashes);
    return content;
  }
}

/** Everything that the server could swap is part of what's locked and signed. */
const label = (room: string, { by, seq, before }: Pick<Envelope, "by" | "seq" | "before">): string =>
  `${room} ${by} ${seq} ${before}`;

/**
 * Has this really been written by its author? That takes no secret, so the server can check it too.
 * A broken key or a broken signature is the same as a wrong one.
 */
export async function isSigned(room: string, envelope: Envelope): Promise<boolean> {
  const { by, body, signature } = envelope;
  const text = `${label(room, envelope)} ${body}`;
  try {
    const publicKey = await crypto.subtle.importKey("raw", toBytes(by), "Ed25519", true, ["verify"]);
    return await crypto.subtle.verify("Ed25519", publicKey, toBytes(signature), utf8(text));
  } catch {
    return false;
  }
}

async function hashOf({ by, seq, before, body, signature }: Envelope): Promise<string> {
  const text = utf8([by, seq, before, body, signature].join(" "));
  return toText(new Uint8Array(await crypto.subtle.digest("SHA-256", text)));
}

const utf8 = (text: string): Uint8Array<ArrayBuffer> => new TextEncoder().encode(text);

/** Bytes as text that can stand in a link: base64 without + / and =. */
function toText(bytes: Uint8Array): string {
  let text = "";
  for (const byte of bytes) text += String.fromCharCode(byte);
  return btoa(text).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
}

function toBytes(text: string): Uint8Array<ArrayBuffer> {
  const binary = atob(text.replaceAll("-", "+").replaceAll("_", "/"));
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return bytes;
}
```
:::

:::solution src/client.ts
```ts
/** Keeps a pad connected: saves first, sends later, and never gives up. Runs in Node and in the browser. */
import { readEnvelope } from "./core/envelope.ts";
import { Pad } from "./core/pad.ts";
import type { Envelope } from "./core/vault.ts";

/** Where envelopes stay while there's no connection. They're locked there, too. */
export interface Store {
  load(): Promise<{ readonly envelopes: Envelope[]; readonly unsent: Envelope[]; readonly place: number }>;
  /** Our own ones are unsent at first. */
  add(envelopes: readonly Envelope[], isOwn: boolean): Promise<void>;
  sent(envelopes: readonly Envelope[]): Promise<void>;
  /** How far we've read in the list of the server. */
  reach(place: number): Promise<void>;
}

export interface ClientOptions {
  readonly server: string;
  readonly secret: string;
  readonly name: string;
  readonly store: Store;
  readonly onChange?: () => void;
  readonly onStatus?: (status: Status) => void;
  readonly fetch?: typeof fetch;
  /** The first pause after a failure, in milliseconds. It doubles each time, up to 30 seconds. */
  readonly pause?: number;
}

export interface Status {
  readonly isOnline: boolean;
  /** Our envelopes that the server doesn't have yet. */
  readonly unsent: number;
  /** What went wrong with the envelopes of others. */
  readonly problems: readonly string[];
}

export class Client {
  readonly pad: Pad;
  readonly #options: ClientOptions;
  readonly #fetch: typeof fetch;
  readonly #stop = new AbortController();
  #unsent: Envelope[];
  #place: number;
  #isOnline = false;
  readonly #problems: string[] = [];
  #wakeSender: () => void = () => undefined;
  readonly #loops: Promise<unknown>;

  private constructor(pad: Pad, options: ClientOptions, unsent: Envelope[], place: number) {
    this.pad = pad;
    this.#options = options;
    this.#fetch = options.fetch ?? ((...request) => fetch(...request));
    this.#unsent = unsent;
    this.#place = place;
    this.#loops = Promise.all([this.#repeat(() => this.#listen()), this.#repeat(() => this.#send())]);
  }

  static async open(options: ClientOptions): Promise<Client> {
    const pad = await Pad.open(options.secret, options.name);
    const { envelopes, unsent, place } = await options.store.load();
    const problems = await pad.take(envelopes);
    const client = new Client(pad, options, unsent, place);
    client.#problems.push(...problems);
    return client;
  }

  /** Call it a moment after the last key was pressed. When it's done, nothing can get lost any more. */
  async save(): Promise<void> {
    const envelope = await this.pad.seal();
    if (!envelope) return;
    await this.#options.store.add([envelope], true);
    this.#unsent.push(envelope);
    this.#tell();
    this.#wakeSender();
  }

  get status(): Status {
    return { isOnline: this.#isOnline, unsent: this.#unsent.length, problems: this.#problems };
  }

  async close(): Promise<void> {
    await this.save();
    this.#stop.abort();
    this.#wakeSender();
    await this.#loops;
  }

  /** Does something again and again, with longer and longer pauses if it fails. */
  async #repeat(work: () => Promise<void>): Promise<void> {
    let failures = 0;
    while (!this.#isClosed()) {
      try {
        await work();
        failures = 0;
      } catch {
        if (this.#isClosed()) return;
        const longest = Math.min((this.#options.pause ?? 500) * 2 ** failures++, 30_000);
        await this.#sleep(longest * (0.5 + Math.random() / 2));
      }
    }
  }

  #isClosed(): boolean {
    return this.#stop.signal.aborted;
  }

  async #send(): Promise<void> {
    if (this.#unsent.length === 0) {
      await new Promise<void>((wake) => (this.#wakeSender = wake));
      return;
    }
    // A few at a time, so that a long time offline doesn't become one giant request.
    const batch = this.#unsent.slice(0, 100);
    const response = await this.#request("", {
      method: "POST",
      body: JSON.stringify(batch),
      signal: AbortSignal.any([this.#stop.signal, AbortSignal.timeout(20_000)]),
    });
    await response.arrayBuffer();
    await this.#options.store.sent(batch);
    this.#unsent = this.#unsent.slice(batch.length);
    this.#tell();
  }

  async #listen(): Promise<void> {
    // The server sends at least an empty line every 15 seconds. If it's quiet for longer, the line is dead.
    const quiet = new AbortController();
    let timer = setTimeout(() => {
      quiet.abort();
    }, 40_000);
    try {
      const signal = AbortSignal.any([this.#stop.signal, quiet.signal]);
      const response = await this.#request(`?after=${this.#place}`, { signal });
      const reader = response.body?.pipeThrough(new TextDecoderStream()).getReader();
      let rest = "";
      for (;;) {
        const { value, done } = (await reader?.read()) ?? { done: true };
        if (done) throw new Error("the connection has ended");
        timer = this.#restart(timer, quiet);
        const lines = (rest + value).split("\n");
        rest = lines.pop() ?? "";
        await this.#take(lines.filter((line) => line !== ""));
        if (lines.includes("")) this.#setOnline(true); // now we know all that the server knows
      }
    } finally {
      clearTimeout(timer);
      this.#setOnline(false);
    }
  }

  #restart(timer: NodeJS.Timeout, quiet: AbortController): NodeJS.Timeout {
    clearTimeout(timer);
    return setTimeout(() => {
      quiet.abort();
    }, 40_000);
  }

  async #take(lines: readonly string[]): Promise<void> {
    if (lines.length === 0) return;
    const envelopes: Envelope[] = [];
    let place = this.#place;
    for (const line of lines) {
      const entry = JSON.parse(line) as { place?: unknown; envelope?: unknown };
      const envelope = readEnvelope(entry.envelope);
      if (envelope) envelopes.push(envelope);
      if (typeof entry.place === "number") place = Math.max(place, entry.place);
    }
    this.#problems.push(...(await this.pad.take(envelopes)));
    await this.#options.store.add(envelopes, false);
    await this.#options.store.reach(place); // only now, or we'd skip what we haven't saved
    this.#place = place;
    this.#options.onChange?.();
    this.#tell();
  }

  async #request(query: string, init: RequestInit): Promise<Response> {
    const { id, token } = this.pad.room;
    const headers = { authorization: `Bearer ${token}` };
    const response = await this.#fetch(`${this.#options.server}/rooms/${id}${query}`, { ...init, headers });
    if (!response.ok) throw new Error(`the server says ${response.status}`);
    return response;
  }

  #setOnline(isOnline: boolean): void {
    if (this.#isOnline === isOnline) return;
    this.#isOnline = isOnline;
    this.#tell();
  }

  #tell(): void {
    this.#options.onStatus?.(this.status);
  }

  #sleep(milliseconds: number): Promise<void> {
    return new Promise((done) => {
      const { signal } = this.#stop;
      const end = (): void => {
        clearTimeout(timer);
        signal.removeEventListener("abort", end);
        done();
      };
      const timer = setTimeout(end, milliseconds);
      signal.addEventListener("abort", end);
    });
  }
}

/** For tests and short visits. A store that lasts comes with the browser. */
export class MemoryStore implements Store {
  readonly #envelopes = new Map<string, Envelope>();
  readonly #unsent = new Set<string>();
  #place = 0;

  load(): ReturnType<Store["load"]> {
    const unsent = [...this.#unsent].map((key) => this.#envelopes.get(key)).filter((e) => e !== undefined);
    return Promise.resolve({ envelopes: [...this.#envelopes.values()], unsent, place: this.#place });
  }
  add(envelopes: readonly Envelope[], isOwn: boolean): Promise<void> {
    for (const envelope of envelopes) {
      this.#envelopes.set(keyOf(envelope), envelope);
      if (isOwn) this.#unsent.add(keyOf(envelope));
    }
    return Promise.resolve();
  }
  sent(envelopes: readonly Envelope[]): Promise<void> {
    for (const envelope of envelopes) this.#unsent.delete(keyOf(envelope));
    return Promise.resolve();
  }
  reach(place: number): Promise<void> {
    this.#place = Math.max(place, this.#place);
    return Promise.resolve();
  }
}

const keyOf = ({ by, seq }: Envelope): string => `${by} ${seq}`;
```
:::

:::solution src/main.ts
```ts
/** The command line. */
import { parseArgs } from "node:util";
import { Client, MemoryStore } from "./client.ts";
import { newSecret } from "./core/vault.ts";
import { createRelay } from "./relay.ts";

const HELP = `hearthpad serve              start the server
hearthpad new                a link for a new document
hearthpad say LINK TEXT      write a line at the end of it
hearthpad watch LINK         show it, and every change

  --port N      (8787)
  --data FILE   (pads.db)
  --name NAME   how others see you`;

const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: { port: { type: "string" }, data: { type: "string" }, name: { type: "string" } },
});
const [command, link = "", ...words] = positionals;
const port = Number(values.port ?? 8787);
const name = values.name ?? "somebody";

if (command === "serve") {
  const relay = createRelay({ data: values.data ?? "pads.db" });
  relay.listen(port, "127.0.0.1", () => {
    console.log(`listening on http://127.0.0.1:${port}`);
  });
  for (const signal of ["SIGINT", "SIGTERM"]) {
    process.once(signal, () => {
      relay.close();
      relay.closeAllConnections(); // everybody who's listening comes back by themselves
    });
  }
} else if (command === "new") console.log(`http://127.0.0.1:${port}/#${newSecret()}`);
else if (command === "say") await say(words.join(" "));
else if (command === "watch") await watch();
else {
  console.log(HELP);
  process.exitCode = 2;
}

function open(more: { onChange?: () => void; onStatus?: () => void }): Promise<Client> {
  const { origin, hash } = new URL(link);
  const secret = hash.slice(1); // a browser never sends this part to the server, and neither do we
  return Client.open({ server: origin, secret, name, store: new MemoryStore(), ...more });
}

async function say(line: string): Promise<void> {
  let check = (): void => undefined;
  const client = await open({
    onStatus: () => {
      check();
    },
  });
  const until = (isDone: () => boolean): Promise<void> =>
    new Promise((done) => {
      check = () => {
        if (isDone()) done();
      };
      check();
    });
  await until(() => client.status.isOnline);
  client.pad.insert(client.pad.toString().length, `${line}\n`);
  await client.save();
  await until(() => client.status.unsent === 0);
  await client.close();
}

async function watch(): Promise<void> {
  const client: Client = await open({
    onChange: () => {
      console.log(`--- ${[...client.pad.names.values()].join(", ")}\n${client.pad.toString()}`);
    },
  });
}
```
:::

:::solution src/relay.ts
```ts
/** The server. It keeps envelopes in the order in which they arrive, and hands them on. That's all it can do. */
import { createHash, timingSafeEqual } from "node:crypto";
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { DatabaseSync } from "node:sqlite";
import { readEnvelope } from "./core/envelope.ts";
import { isSigned, type Envelope } from "./core/vault.ts";

export interface RelayOptions {
  /** The file for the database. */
  readonly data: string;
  readonly maxBody?: number;
  /** How many characters of envelopes a room may have. */
  readonly maxRoom?: number;
  readonly maxReaders?: number;
}

/** An envelope with its place in the list of the server. */
export interface Entry {
  readonly place: number;
  readonly envelope: Envelope;
}

class Refusal extends Error {
  readonly status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function createRelay(options: RelayOptions): Server {
  const { maxBody = 1_000_000, maxRoom = 50_000_000, maxReaders = 100 } = options;
  const database = new DatabaseSync(options.data);
  database.exec(`
    PRAGMA journal_mode = WAL;
    PRAGMA synchronous = FULL;
    CREATE TABLE IF NOT EXISTS rooms (id TEXT PRIMARY KEY, token BLOB NOT NULL, size INTEGER NOT NULL DEFAULT 0) STRICT;
    CREATE TABLE IF NOT EXISTS envelopes (
      place INTEGER PRIMARY KEY AUTOINCREMENT,
      room TEXT NOT NULL, by TEXT NOT NULL, seq INTEGER NOT NULL,
      before TEXT NOT NULL, body TEXT NOT NULL, signature TEXT NOT NULL,
      UNIQUE (room, by, seq)
    ) STRICT;
    CREATE INDEX IF NOT EXISTS by_room ON envelopes (room, place);
  `);
  const statements = {
    room: database.prepare("SELECT token, size FROM rooms WHERE id = ?"),
    addRoom: database.prepare("INSERT INTO rooms (id, token) VALUES (?, ?)"),
    grow: database.prepare("UPDATE rooms SET size = size + ? WHERE id = ?"),
    add: database.prepare(
      "INSERT INTO envelopes (room, by, seq, before, body, signature) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
    ),
    after: database.prepare("SELECT * FROM envelopes WHERE room = ? AND place > ? ORDER BY place LIMIT 200"),
  };
  /** Everybody who's listening, for each room. */
  const readers = new Map<string, Set<() => void>>();

  /** Whoever comes first with a token decides which one belongs to the room. */
  const enter = (request: IncomingMessage, room: string): void => {
    const [, token] = /^Bearer ([\w-]{22})$/.exec(request.headers.authorization ?? "") ?? [];
    if (!token) throw new Refusal(401, "no token");
    const hash = createHash("sha256").update(token).digest();
    const known = statements.room.get(room);
    if (!known) statements.addRoom.run(room, hash);
    else if (!timingSafeEqual(known.token as Uint8Array, hash)) throw new Refusal(403, "wrong token");
  };

  const post = async (request: IncomingMessage, response: ServerResponse, room: string): Promise<void> => {
    const list: unknown = parse(await readBody(request, maxBody));
    if (!Array.isArray(list) || list.length > 1000) throw new Refusal(400, "expected a list of envelopes");
    const envelopes: Envelope[] = [];
    for (const item of list) {
      const envelope = readEnvelope(item);
      // Without this check, somebody could take the numbers of others, and theirs would never get in.
      if (!envelope || !(await isSigned(room, envelope))) throw new Refusal(400, "that's not an envelope");
      envelopes.push(envelope);
    }
    database.exec("BEGIN IMMEDIATE");
    try {
      let size = Number(statements.room.get(room)?.size);
      for (const { by, seq, before, body, signature } of envelopes) {
        const { changes } = statements.add.run(room, by, seq, before, body, signature);
        if (changes > 0) size += body.length;
      }
      if (size > maxRoom) throw new Refusal(413, "this document is full");
      statements.grow.run(size - Number(statements.room.get(room)?.size), room);
      database.exec("COMMIT");
    } catch (error) {
      database.exec("ROLLBACK");
      throw error;
    }
    response.writeHead(204).end();
    for (const wake of readers.get(room) ?? []) wake();
  };

  /** One line for each envelope, first the old ones and then the new ones, for as long as the reader stays. */
  const listen = (response: ServerResponse, room: string, after: number): void => {
    const others = readers.get(room) ?? new Set();
    if (others.size >= maxReaders) throw new Refusal(503, "too many readers");
    readers.set(room, others);
    response.writeHead(200, { "content-type": "application/x-ndjson", "cache-control": "no-store" });
    let place = after;
    let isFull = false;
    let hasAll = false;
    const wake = (): void => {
      while (!isFull) {
        const rows = statements.after.all(room, place) as unknown as (Envelope & { place: number })[];
        if (rows.length === 0) {
          if (!hasAll) response.write("\n"); // an empty line: that was everything up to now
          hasAll = true;
          return;
        }
        for (const { by, seq, before, body, signature, ...row } of rows) {
          const entry: Entry = { place: row.place, envelope: { by, seq, before, body, signature } };
          isFull = !response.write(`${JSON.stringify(entry)}\n`);
          ({ place } = row);
        }
      }
    };
    // A slow reader gets the next lines when they've taken the last ones. Until then, they stay in the database.
    response.on("drain", () => {
      isFull = false;
      wake();
    });
    // An empty line now and then, so that both sides notice when the other one is gone.
    const beat = setInterval(() => {
      if (!isFull) isFull = !response.write("\n");
    }, 15_000);
    others.add(wake);
    response.on("close", () => {
      clearInterval(beat);
      others.delete(wake);
      if (others.size === 0) readers.delete(room);
    });
    wake();
  };

  const handle = async (request: IncomingMessage, response: ServerResponse): Promise<void> => {
    const url = new URL(request.url ?? "/", "http://relay");
    const [, room] = /^\/rooms\/([\w-]{22})$/.exec(url.pathname) ?? [];
    if (!room) throw new Refusal(404, "there's nothing here");
    enter(request, room);
    if (request.method === "POST") await post(request, response, room);
    else if (request.method === "GET") {
      const after = Number(url.searchParams.get("after") ?? 0);
      if (!Number.isSafeInteger(after) || after < 0) throw new Refusal(400, "after isn't a number");
      listen(response, room, after);
    } else throw new Refusal(405, "only GET and POST");
  };

  const server = createServer({ requestTimeout: 20_000, headersTimeout: 5000 }, (request, response) => {
    handle(request, response).catch((error: unknown) => {
      const isKnown = error instanceof Refusal;
      if (!isKnown) console.error(error);
      if (response.headersSent) response.destroy();
      else {
        response.writeHead(isKnown ? error.status : 500, {
          "content-type": "text/plain",
          connection: "close",
        });
        response.end(isKnown ? error.message : "something went wrong");
      }
    });
  });
  server.on("close", () => {
    database.close();
  });
  return server;
}

async function readBody(request: IncomingMessage, max: number): Promise<string> {
  const parts: Buffer[] = [];
  let size = 0;
  for await (const part of request as AsyncIterable<Buffer>) {
    size += part.length;
    if (size > max) throw new Refusal(413, "too large");
    parts.push(part);
  }
  return Buffer.concat(parts).toString("utf8");
}

function parse(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    throw new Refusal(400, "expected JSON");
  }
}
```
:::

:::solution test/relay.test.ts
```ts
import assert from "node:assert/strict";
import { mkdtemp, rm } from "node:fs/promises";
import type { Server } from "node:http";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test, type TestContext } from "node:test";
import { Client, MemoryStore, type ClientOptions } from "../src/client.ts";
import { randomFrom } from "../src/core/random.ts";
import { Author, newSecret, openRoom, type Envelope } from "../src/core/vault.ts";
import { createRelay, type RelayOptions } from "../src/relay.ts";

async function start(t: TestContext, options: Partial<RelayOptions> = {}, port = 0) {
  let { data } = options;
  if (data === undefined) {
    const folder = await mkdtemp(join(tmpdir(), "hearthpad-"));
    t.after(() => rm(folder, { recursive: true }));
    data = join(folder, "pads.db");
  }
  const relay = createRelay({ ...options, data });
  await new Promise<void>((done) => relay.listen(port, "127.0.0.1", done));
  t.after(() => stop(relay));
  const { port: found } = relay.address() as AddressInfo;
  return { relay, data, port: found, server: `http://127.0.0.1:${found}` };
}

async function stop(relay: Server): Promise<void> {
  if (!relay.listening) return;
  await new Promise((done) => {
    relay.close(done);
    relay.closeAllConnections();
  });
}

async function until(isTrue: () => boolean, what: string): Promise<void> {
  for (let i = 0; !isTrue(); i++) {
    assert.ok(i < 1000, `waited for too long: ${what}`);
    await new Promise((done) => setTimeout(done, 10));
  }
}

const people = async (t: TestContext, options: Omit<ClientOptions, "store" | "name">, count = 2) => {
  const clients: Client[] = [];
  for (let i = 0; i < count; i++) {
    const client = await Client.open({
      pause: 10,
      ...options,
      name: `person ${i}`,
      store: new MemoryStore(),
    });
    t.after(() => client.close());
    clients.push(client);
  }
  return clients;
};

test("what one writes, the other sees", async (t) => {
  const { server } = await start(t);
  const [ada, ben] = (await people(t, { server, secret: newSecret() })) as [Client, Client];
  ada.pad.insert(0, "hello");
  await ada.save();
  await until(() => ben.pad.toString() === "hello", "hello");
  assert.deepEqual(ada.status, { isOnline: ada.status.isOnline, unsent: 0, problems: [] });
});

test("the server can go away and come back", async (t) => {
  const first = await start(t);
  const [ada, ben] = (await people(t, { server: first.server, secret: newSecret() })) as [Client, Client];
  await until(() => ada.status.isOnline && ben.status.isOnline, "online");
  await stop(first.relay);
  await until(() => !ada.status.isOnline && !ben.status.isOnline, "offline");
  ada.pad.insert(0, "from ada. ");
  ben.pad.insert(0, "from ben. ");
  await Promise.all([ada.save(), ben.save()]);
  assert.equal(ada.status.unsent, 1);
  await start(t, { data: first.data }, first.port);
  await until(() => ada.status.unsent + ben.status.unsent === 0, "sent");
  await until(() => ada.pad.toString() === ben.pad.toString(), "the same text");
  assert.match(ada.pad.toString(), /from ada\. .*from ben|from ben\. .*from ada/);
});

test("closing and opening again loses nothing, also what was never sent", async (t) => {
  const secret = newSecret();
  const store = new MemoryStore();
  const options = { secret, store, name: "Ada", pause: 10 };
  const offline = await Client.open({ ...options, server: "http://127.0.0.1:1" });
  offline.pad.insert(0, "written in a tunnel");
  await offline.close();
  const { server } = await start(t);
  const again = await Client.open({ ...options, server });
  t.after(() => again.close());
  assert.equal(again.pad.toString(), "written in a tunnel");
  await until(() => again.status.unsent === 0, "sent");
  const [ben] = (await people(t, { server, secret }, 1)) as [Client];
  await until(() => ben.pad.toString() === "written in a tunnel", "ben");
});

test("three people write over a line that fails all the time", async (t) => {
  const { server } = await start(t);
  const random = randomFrom(11);
  let failures = 0;
  /** Fails before the server has got it, or afterwards. The client can't tell these two apart. */
  const flaky: typeof fetch = async (...request) => {
    const luck = random(10);
    if (luck < 3) {
      failures++;
      throw new TypeError("no connection");
    }
    const response = await fetch(...request);
    if (luck < 6 && request[1]?.method === "POST") {
      failures++;
      throw new TypeError("connection lost");
    }
    return response;
  };
  const clients = await people(t, { server, secret: newSecret(), fetch: flaky, pause: 2 }, 3);
  let letters = 0;
  for (let i = 0; i < 60; i++) {
    const client = clients[random(3)] as Client;
    client.pad.insert(random(client.pad.toString().length + 1), "abc".charAt(i % 3));
    letters++;
    await client.save();
    if (random(4) === 0) await new Promise((done) => setTimeout(done, 5));
  }
  await until(
    () => clients.every(({ pad, status }) => status.unsent === 0 && pad.toString().length === letters),
    "all letters",
  );
  assert.equal(new Set(clients.map(({ pad }) => pad.toString())).size, 1);
  assert.deepEqual(
    clients.flatMap(({ status }) => status.problems),
    [],
  );
  assert.ok(failures > 10, `${failures} failures`);
});

test("the server refuses what doesn't belong to it", async (t) => {
  const { server } = await start(t, { maxBody: 5000, maxRoom: 3000 });
  const secret = newSecret();
  const room = await openRoom(secret);
  const author = await Author.create(room);
  const envelope = await author.seal({ changes: [], known: {}, name: "" });
  const post = async (list: unknown, token = room.token, id = room.id): Promise<number> => {
    const headers = { authorization: `Bearer ${token}` };
    const response = await fetch(`${server}/rooms/${id}`, {
      method: "POST",
      headers,
      body: JSON.stringify(list),
    });
    await response.text();
    return response.status;
  };
  const other = await openRoom(newSecret());
  assert.equal(await post([envelope]), 204);
  assert.equal(await post([envelope]), 204); // again is fine
  assert.equal(await post([envelope], other.token), 403);
  assert.equal(await post([envelope], ""), 401);
  assert.equal(await post([envelope], other.token, other.id), 400); // signed for another room
  assert.equal(await post([{ ...envelope, seq: 1, before: envelope.by }]), 400);
  assert.equal(await post("x".repeat(6000)), 413);
  const more: Envelope[] = [];
  for (let i = 0; i < 2; i++) more.push(await author.seal({ changes: [], known: {}, name: "" }));
  assert.equal(await post(more), 413); // the room is full
  assert.equal(await post(more.slice(0, 1)), 204);
  assert.equal((await fetch(`${server}/anything`)).status, 404);
});
```
:::

## Self-check

> [!CHECK]
> - What does the server know about a document?
> - Why does it check signatures, although every reader does that too?
> - What does "offline first" change about the word "save"?
> - The answer to a `POST` gets lost. What do both sides do?

## Checkpoint

You have a server that can't understand anything, and a client that always finds its way back. In [F4.5](/tracks/javascript-full-scale/f4-5-into-the-browser), it gets a face, and you'll see a hole in the whole plan that no cipher can close.
