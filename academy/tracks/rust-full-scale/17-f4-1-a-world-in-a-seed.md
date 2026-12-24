---
title: "F4.1: A world in a seed"
group: "Level 4: Expert (ashkeep)"
summary: "Build a world for machines that fits into one thread: lost messages, crashes and split networks, all from one number. Then watch the obvious replicated store lose data that it had confirmed."
tags: [rust, distributed-systems, testing]
---
## What you'll build

A store that keeps copies on three machines, and a world that shows what's wrong with it. The world is a program without threads, without a network and without a clock. It lives through 20 seconds of crashes and lost messages in a few milliseconds:

```text
$ cargo run --release --example search
780 of 1000 worlds show a lie
the soonest is in world 161, after 735 ms:
     0 ms  0 starts
     0 ms  1 starts
     0 ms  2 starts
   103 ms  c0 -> 0  Set { key: "coffee", value: "0" }
   104 ms  c0 gets Some("0")
   107 ms  0 -> 2  Copy(Set { key: "coffee", value: "0" })
   143 ms  c0 -> 0  Get { key: "tea" }
   152 ms  c0 gets None
   300 ms  0 crashes
   694 ms  c0 -> 2  Get { key: "coffee" }
   734 ms  c0 -> 1  Get { key: "coffee" }
   735 ms  c0 gets None
```

(The messages that only say "I'm alive" are left out.) A client writes `coffee` and gets a confirmation. Then it reads `coffee`, and there's nothing. World 161 tells this story **every time you run it**, down to the millisecond.

## What you'll learn

- What replication is for, and what it has to promise
- How to write a program for a network so that it runs without one
- **Deterministic simulation**: one seed, one world, and every bug can be repeated
- Why "one is in charge and sends copies" isn't enough

## The plan

In level 2, `emberwire` survived `kill -9`. But if its machine burns down, everything is gone, and while it restarts, nobody is served. The way out is **several machines with the same data**. If one dies, the others go on.

That sounds simple, and it's one of the hardest things in programming. The machines only know about each other from messages, and a message can be late, lost or doubled. A machine that doesn't answer may be dead, or slow, or healthy behind a broken cable. **From outside, these all look the same.**

Such mistakes show up once a month, at night, in an order that nobody can repeat. So we don't begin with the store. We begin with the *world* it lives in, and make sure that it's repeatable.

```text
        one seed
           |
  +--------v---------+
  | Sim              |
  |  time, network,  |
  |  crashes, clients|
  +--^------------+--+
     | out        | in
  +--+------------v--+
  | Node (yours)     |
  |  no clock, no IO |
  +------------------+
```

This is how FoundationDB was built, and other databases have done the same since. The store in this level is called **ashkeep**: what's left when everything around it burns.

## Step 1: random numbers that repeat

```rust
//! Random numbers that are the same in every run, as long as the seed is the same.

use std::ops::Range;

/// SplitMix64: small, fast and good enough for everything except secrets.
#[derive(Debug, Clone)]
pub struct Random(u64);

impl Random {
    pub fn new(seed: u64) -> Self {
        Random(seed)
    }

    pub fn number(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    pub fn within(&mut self, range: Range<u64>) -> u64 {
        range.start + self.number() % (range.end - range.start)
    }

    /// `true` in so many of 100 cases.
    pub fn percent(&mut self, percent: u64) -> bool {
        self.within(0..100) < percent
    }
}
```

Everything that's left to chance in our world comes from here. Two generators with the same seed give the same numbers for ever, on every computer. That's exactly what you don't want for a password, and exactly what you want for a test.

## Step 2: a machine without a network

What's a server, if you take away the network, the clock and the disk? Things come in, and things go out:

```rust
//! One machine, seen from outside: things come in, things go out. It never waits, never looks at
//! a clock and never opens a connection. Whoever runs it does that.

use crate::kv::{Answer, Command};
use std::fmt::Debug;

/// Machines are numbered from 0.
pub type Id = usize;
/// Milliseconds since some moment.
pub type Time = u64;

/// A client numbers its requests, and sends one again with the same number if it hears nothing.
#[derive(Debug, Clone, PartialEq)]
pub struct Request {
    pub client: u64,
    pub number: u64,
    pub command: Command,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Reply {
    Done(Answer),
    /// Ask this one instead, if it's known.
    NotMe(Option<Id>),
}

#[derive(Debug, Clone)]
pub enum Input<M> {
    /// It's time for what `deadline` announced.
    Alarm,
    Message {
        from: Id,
        message: M,
    },
    Request(Request),
}

/// What a machine wants to have sent.
#[derive(Debug)]
pub struct Outbox<M> {
    pub messages: Vec<(Id, M)>,
    /// To a client, about its request with this number.
    pub replies: Vec<(u64, u64, Reply)>,
}

impl<M> Default for Outbox<M> {
    fn default() -> Self {
        Outbox {
            messages: Vec::new(),
            replies: Vec::new(),
        }
    }
}

/// What a machine knows when it's switched on.
#[derive(Debug, Clone)]
pub struct Setup {
    pub id: Id,
    pub machines: usize,
    /// For everything that it leaves to chance.
    pub seed: u64,
}

pub trait Node: Sized {
    type Message: Clone + Debug;
    /// What's still there after a crash. Everything else in the node is gone.
    type Disk: Default;

    fn start(setup: Setup, disk: &mut Self::Disk, now: Time) -> Self;

    /// When it wants to be woken, at the latest.
    fn deadline(&self) -> Time;

    fn handle(
        &mut self,
        now: Time,
        input: Input<Self::Message>,
        disk: &mut Self::Disk,
        out: &mut Outbox<Self::Message>,
    );
}
```

You know this idea from F2.1, where the parser got bytes and didn't care where they came from. It's called **sans IO**, and here it goes further:

- The node never asks what time it is. It's told, with each call.
- It never sleeps. It says when it wants to be woken (`deadline`).
- It never sends. It puts messages into an `Outbox`.
- What must survive a crash is in `Disk`. Everything else is in the node, and that's thrown away.

So the node is a plain value with plain methods. Whether there's a real network around it or an invented one, it can't tell. In F4.6, the same code runs on real machines.

What the store itself can do is short. All the difficulty is elsewhere:

```rust
//! What the store can do, without any thought of other machines.

use std::collections::BTreeMap;

#[derive(Debug, Clone, PartialEq)]
pub enum Command {
    Get { key: String },
    Set { key: String, value: String },
}

/// What the key holds after the command.
pub type Answer = Option<String>;

#[derive(Debug, Clone, Default, PartialEq)]
pub struct Kv {
    pub values: BTreeMap<String, String>,
}

impl Kv {
    pub fn run(&mut self, command: &Command) -> Answer {
        match command {
            Command::Get { key } => self.values.get(key).cloned(),
            Command::Set { key, value } => {
                self.values.insert(key.clone(), value.clone());
                Some(value.clone())
            }
        }
    }
}
```

## Step 3: the world

The heart of the world is a list of everything that's going to happen, sorted by time:

```rust
enum Event<M> {
    Alarm {
        number: u64,
    },
    Message {
        from: Id,
        message: M,
    },
    Request(Request),
    Reply {
        client: u64,
        number: u64,
        reply: Reply,
    },
    /// The client sends its request again, unless something has happened since this attempt.
    AskAgain {
        client: u64,
        attempt: u64,
        whom: Id,
    },
    NextRequest {
        client: u64,
    },
    Trouble,
    Restart,
}
```

```rust
/// Sorted by time, and what was planned first goes first. The number is the machine's.
type Plan<M> = BTreeMap<(Time, u64), (Id, Event<M>)>;
```

And the clock? There's none. The loop takes the earliest event and says "now it's that late":

```rust
/// Lets the world run until then.
pub fn run_until(&mut self, end: Time) {
    while let Some(entry) = self.events.first_entry()
        && entry.key().0 <= end
    {
        let ((at, _), (place, event)) = entry.remove_entry();
        self.now = at;
        self.step(place, event);
    }
    self.now = end;
}
```

If nothing happens for ten minutes, they pass in no time. That's why a world with 20 seconds is done in milliseconds.

Sending a message means planning an event. This is the place where the world is cruel:

```rust
/// Lets a node work on something, and sends what it wants to send.
fn give(&mut self, id: Id, input: Input<N::Message>) {
    let machine = &mut self.machines[id];
    let Some(node) = &mut machine.node else {
        return; // it's off, so nobody is listening
    };
    let mut out = Outbox::default();
    node.handle(self.now, input, &mut machine.disk, &mut out);
    self.set_alarm(id);
    for (to, message) in out.messages {
        let copies = 1 + u64::from(self.random.percent(self.faults.doubled));
        for _ in 0..copies {
            if !self.random.percent(self.faults.lost) {
                let delay = self.delay();
                let message = message.clone();
                self.plan(delay, to, Event::Message { from: id, message });
            }
        }
    }
    for (client, number, reply) in out.replies {
        if !self.random.percent(self.faults.lost) {
            let event = Event::Reply {
                client,
                number,
                reply,
            };
            let delay = self.delay();
            self.plan(delay, id, event);
        }
    }
}
```

```rust
/// Mostly short and sometimes long, so that messages overtake each other.
fn delay(&mut self) -> Time {
    if self.faults.trouble_every > 0 && self.random.percent(5) {
        self.random.within(10..200)
    } else {
        self.random.within(1..10)
    }
}
```

Some messages are lost, some arrive twice, and because each has its own delay, they overtake each other. Real networks do all of this. TCP hides much of it, but not when a connection breaks and is opened again.

And now and then, something bigger goes wrong:

```rust
fn trouble(&mut self) {
    if self.faults.trouble_every == 0 {
        return;
    }
    let next = self.random.within(1..2 * self.faults.trouble_every);
    self.plan(next, 0, Event::Trouble);
    let id = self.any_machine();
    match self.random.within(0..3) {
        0 => {
            self.say(|| format!("{id} crashes"));
            self.machines[id].node = None;
            let off = self.random.within(0..self.faults.off_for);
            self.plan(off, id, Event::Restart);
        }
        1 => {
            for id in 0..self.side.len() {
                self.side[id] = self.random.within(0..2) as u8;
            }
            self.say(|| format!("the network splits into {:?}", self.side));
        }
        _ => {
            self.say(|| "the network is whole again".into());
            self.side.fill(0);
        }
    }
}
```

A crash throws the node away and keeps the disk. In a **split**, all machines are alive, but the groups can't hear each other. That's the case that people forget, and it's the most dangerous one.

How bad it gets is another number that follows from the seed. Some worlds are nearly quiet, and in others something breaks twenty times a second. Bugs hide in both.

```rust
/// Each world is bad in its own way.
pub fn of_world(seed: u64) -> Self {
    // Another row of numbers than the one for the world itself.
    let mut random = Random::new(!seed);
    Faults {
        lost: random.within(0..20),
        doubled: random.within(0..20),
        trouble_every: random.within(50..1000),
        off_for: random.within(10..2000),
    }
}
```

> [!WARNING]
> One thing destroys all of this: anything random that doesn't come from the seed. That's `Instant::now()`, a thread, and also going through a `HashMap`, because it has another order in each run. That's why `Sim` uses a `BTreeMap`, and why two events at the same time are sorted by the number in which they were planned.

## Step 4: the obvious store

One machine is in charge. It answers the clients and sends copies to the others. If it's silent for 200 ms, the next one takes over.

```rust
impl Naive {
    /// The first one that's alive is in charge.
    fn in_charge(&self, now: Time) -> Id {
        let alive = |id: &Id| *id == self.id || self.heard[*id] + PATIENCE > now;
        (0..self.heard.len()).find(alive).unwrap_or(self.id)
    }

    fn to_all(&self, message: &Message, out: &mut Outbox<Message>) {
        let others = (0..self.heard.len()).filter(|id| *id != self.id);
        out.messages.extend(others.map(|id| (id, message.clone())));
    }
}
```

```rust
Input::Request(request) => {
    let reply = match self.in_charge(now) {
        id if id == self.id => {
            let answer = self.kv.run(&request.command);
            if let Command::Set { .. } = request.command {
                self.to_all(&Message::Copy(request.command), out);
            }
            Reply::Done(answer)
        }
        other => Reply::NotMe(Some(other)),
    };
    out.replies.push((request.client, request.number, reply));
}
```

If you had to build a replicated store by tomorrow, this is what you'd write. Many people have.

## Step 5: a judge

A client asks one thing after another and notes what it's told. If there's only one client, it's easy to say what's right: a `Get` returns what the last `Set` wrote.

```rust
//! Looks at what clients have seen, and says whether a store that forgets nothing could have
//! answered like that.

use crate::kv::Command;
use crate::sim::Operation;
use std::collections::HashMap;

/// For a history of one client, which asks one thing after another. Returns the first answer that
/// can't be right.
pub fn first_lie(history: &[Operation]) -> Option<&Operation> {
    let mut values = HashMap::new();
    history.iter().find(|operation| {
        let Some((_, answer)) = &operation.returned else {
            return false;
        };
        match &operation.command {
            Command::Get { key } => values.get(key).cloned() != *answer,
            Command::Set { key, value } => {
                values.insert(key.clone(), value.clone());
                false
            }
        }
    })
}
```

This judge doesn't know anything about machines or copies. It only sees what a customer would see. That's important: it can't be fooled by an explanation.

## Break it: write, crash, forget

```text
$ cargo test --release
test in_a_perfect_world_even_the_naive_way_works ... ok
test in_the_real_one_it_forgets ... ok
test the_same_seed_is_the_same_world ... ok
```

In a world without faults, the store is perfect. That's the world on your laptop, where you'd have tried it out. With faults, 780 of 1000 worlds show a lie. Look again at the story at the top:

1. Machine 0 stores the value and says "done" to the client.
2. It sends two copies. The one for 2 arrives. The one for 1 gets lost, or is still on its way.
3. Machine 0 crashes. Machine 1 is next in charge, and it has never heard of the value.

The mistake isn't the lost message. Messages get lost. The mistake is that machine 0 **said "done" before it was true**. That's the same mistake as in F2.5, where a server answered before `fsync`. "Done" must mean: it's safe, whatever happens next.

But waiting for all copies isn't the answer either. Then a single dead machine stops everybody, and you'd be worse off than with one machine.

And there's a second hole. When the network splits, *both sides* think that the other one is dead. Then two machines are in charge, both take writes, and nobody notices. This is called **split brain**.

Which faults do the damage? Practice 3 measures it.

> [!INTERVIEW]
> *"How do you test a distributed system?"* Unit tests and three servers in containers are a start, but they only see the orders that happen by themselves. The strong answer has two parts. Separate the logic from network, clock and disk, so that a simulator can run it with thousands of seeds. And check the result from outside, by the history that the clients saw, rather than by looking at the internals.

## Practice

**1.** Someone wants to make the simulation faster and runs each machine in its own thread. What's lost?

:::answer
Everything. The order in which threads run is decided by the operating system, and it isn't in the seed. World 161 would be another one each time. If you want to use all processors, run *different worlds* in parallel, each in one thread. That's what we do from F4.3 on.
:::

**2.** Add another kind of trouble: a single machine is cut off, and the others can still hear each other.

:::solution
In `trouble`, choose from four instead of three, and add this:

```rust
2 => {
    self.say(|| format!("{id} is cut off"));
    self.side.fill(0);
    self.side[id] = 1;
}
```

With this, 860 of 1000 worlds show a lie, instead of 780. A random split into two groups leaves all machines on the same side in one of four cases, and then nothing happens. This one always hurts.
:::

**3.** Run 1000 worlds in which messages get lost and doubled but nothing crashes or splits, and 1000 with crashes and splits only. Guess first: which is worse?

:::solution
```rust
fn lies(faults: impl Fn(Faults) -> Faults) -> usize {
    let is_bad = |seed: &u64| {
        let faults = faults(Faults::of_world(*seed));
        let mut sim = Sim::<Naive>::new(*seed, 3, 1, faults);
        sim.run_until(20_000);
        first_lie(&sim.history).is_some()
    };
    (0..1000).filter(is_bad).count()
}
```

```text
everything:              780
only lost and doubled:   0
only crashes and splits: 550
```

Lost messages alone do nothing, because nobody ever looks at the copies. They're wrong all the time, and nobody notices **until the day they're needed**. That's true for many backups as well.
:::

## The project so far

:::solution Cargo.toml
```toml
[package]
name = "ashkeep"
version = "0.1.0"
edition = "2024"

[lints.rust]
unsafe_code = "forbid"
```
:::

:::solution src/lib.rs
```rust
//! A store on several machines that forgets nothing, even if some of them die.

pub mod check;
pub mod kv;
pub mod naive;
pub mod node;
pub mod random;
pub mod sim;
```
:::

:::solution src/sim.rs
```rust
//! A world for machines, in one thread and without a clock. Messages get lost, machines crash and
//! the network falls apart, and all of it follows from one number. The same seed is the same world.

use crate::kv::{Answer, Command};
use crate::node::{Id, Input, Node, Outbox, Reply, Request, Setup, Time};
use crate::random::Random;
use std::collections::BTreeMap;

/// How bad the world is.
#[derive(Debug, Clone)]
pub struct Faults {
    /// So many of 100 messages get lost.
    pub lost: u64,
    /// So many of 100 arrive twice.
    pub doubled: u64,
    /// Something breaks about this often. 0 for never.
    pub trouble_every: Time,
    /// A machine that crashes stays off for up to this long.
    pub off_for: Time,
}

impl Faults {
    pub const NONE: Faults = Faults {
        lost: 0,
        doubled: 0,
        trouble_every: 0,
        off_for: 1,
    };

    /// Each world is bad in its own way.
    pub fn of_world(seed: u64) -> Self {
        // Another row of numbers than the one for the world itself.
        let mut random = Random::new(!seed);
        Faults {
            lost: random.within(0..20),
            doubled: random.within(0..20),
            trouble_every: random.within(50..1000),
            off_for: random.within(10..2000),
        }
    }
}

struct Machine<N: Node> {
    /// `None` while it's switched off.
    node: Option<N>,
    disk: N::Disk,
    /// Only the alarm that was set last counts. This is its number.
    alarm: u64,
    alarm_at: Time,
}

enum Event<M> {
    Alarm {
        number: u64,
    },
    Message {
        from: Id,
        message: M,
    },
    Request(Request),
    Reply {
        client: u64,
        number: u64,
        reply: Reply,
    },
    /// The client sends its request again, unless something has happened since this attempt.
    AskAgain {
        client: u64,
        attempt: u64,
        whom: Id,
    },
    NextRequest {
        client: u64,
    },
    Trouble,
    Restart,
}

/// A request from the client's point of view.
#[derive(Debug, Clone, PartialEq)]
pub struct Operation {
    pub client: u64,
    pub command: Command,
    pub called: Time,
    /// `None` if no answer ever came. Then nobody knows whether it happened.
    pub returned: Option<(Time, Answer)>,
}

struct Client {
    asks: Id,
    /// Counts what it has sent, repetitions included.
    attempt: u64,
    number: u64,
    /// The place in the history of the one it's waiting for.
    open: Option<usize>,
}

/// Sorted by time, and what was planned first goes first. The number is the machine's.
type Plan<M> = BTreeMap<(Time, u64), (Id, Event<M>)>;

pub struct Sim<N: Node> {
    pub now: Time,
    machines: Vec<Machine<N>>,
    clients: Vec<Client>,
    events: Plan<N::Message>,
    planned: u64,
    random: Random,
    faults: Faults,
    /// Machines with the same number can hear each other.
    side: Vec<u8>,
    pub history: Vec<Operation>,
    /// Prints everything that happens.
    pub trace: bool,
}

impl<N: Node> Sim<N> {
    pub fn new(seed: u64, machines: usize, clients: usize, faults: Faults) -> Self {
        let mut sim = Sim {
            now: 0,
            machines: Vec::new(),
            clients: Vec::new(),
            events: BTreeMap::new(),
            planned: 0,
            random: Random::new(seed),
            faults,
            side: vec![0; machines],
            history: Vec::new(),
            trace: false,
        };
        for id in 0..machines {
            sim.machines.push(Machine {
                node: None,
                disk: N::Disk::default(),
                alarm: 0,
                alarm_at: 0,
            });
            sim.plan(0, id, Event::Restart);
        }
        for client in 0..clients {
            sim.clients.push(Client {
                asks: 0,
                attempt: 0,
                number: 0,
                open: None,
            });
            sim.plan(
                100,
                client,
                Event::NextRequest {
                    client: client as u64,
                },
            );
        }
        if sim.faults.trouble_every > 0 {
            sim.plan(300, 0, Event::Trouble);
        }
        sim
    }

    fn plan(&mut self, after: Time, place: Id, event: Event<N::Message>) {
        self.planned += 1;
        let key = (self.now + after, self.planned);
        self.events.insert(key, (place, event));
        assert!(self.events.len() < 10_000, "the messages never stop");
    }

    fn say(&self, text: impl FnOnce() -> String) {
        if self.trace {
            println!("{:>6} ms  {}", self.now, text());
        }
    }

    /// Lets the world run until then.
    pub fn run_until(&mut self, end: Time) {
        while let Some(entry) = self.events.first_entry()
            && entry.key().0 <= end
        {
            let ((at, _), (place, event)) = entry.remove_entry();
            self.now = at;
            self.step(place, event);
        }
        self.now = end;
    }

    /// From now on, everything works, and all machines are on.
    pub fn heal(&mut self) {
        self.say(|| "everything is repaired".into());
        self.faults = Faults::NONE;
        self.side.fill(0);
        for id in 0..self.machines.len() {
            if self.machines[id].node.is_none() {
                self.plan(0, id, Event::Restart);
            }
        }
    }

    fn step(&mut self, place: Id, event: Event<N::Message>) {
        match event {
            Event::Alarm { number } => {
                if self.machines[place].alarm == number {
                    self.give(place, Input::Alarm);
                }
            }
            Event::Message { from, message } => {
                if self.side[from] == self.side[place] {
                    self.say(|| format!("{from} -> {place}  {message:?}"));
                    self.give(place, Input::Message { from, message });
                }
            }
            Event::Request(request) => {
                self.say(|| format!("c{} -> {place}  {:?}", request.client, request.command));
                self.give(place, Input::Request(request));
            }
            Event::Reply {
                client,
                number,
                reply,
            } => self.answered(client, number, reply),
            Event::AskAgain {
                client,
                attempt,
                whom,
            } => {
                if self.clients[client as usize].attempt == attempt {
                    self.clients[client as usize].asks = whom;
                    self.ask(client);
                }
            }
            Event::NextRequest { client } => {
                let command = self.random_command();
                let state = &mut self.clients[client as usize];
                state.number += 1;
                state.open = Some(self.history.len());
                self.history.push(Operation {
                    client,
                    command,
                    called: self.now,
                    returned: None,
                });
                self.ask(client);
            }
            Event::Trouble => self.trouble(),
            Event::Restart => self.switch_on(place),
        }
    }

    /// Lets a node work on something, and sends what it wants to send.
    fn give(&mut self, id: Id, input: Input<N::Message>) {
        let machine = &mut self.machines[id];
        let Some(node) = &mut machine.node else {
            return; // it's off, so nobody is listening
        };
        let mut out = Outbox::default();
        node.handle(self.now, input, &mut machine.disk, &mut out);
        self.set_alarm(id);
        for (to, message) in out.messages {
            let copies = 1 + u64::from(self.random.percent(self.faults.doubled));
            for _ in 0..copies {
                if !self.random.percent(self.faults.lost) {
                    let delay = self.delay();
                    let message = message.clone();
                    self.plan(delay, to, Event::Message { from: id, message });
                }
            }
        }
        for (client, number, reply) in out.replies {
            if !self.random.percent(self.faults.lost) {
                let event = Event::Reply {
                    client,
                    number,
                    reply,
                };
                let delay = self.delay();
                self.plan(delay, id, event);
            }
        }
    }

    /// Mostly short and sometimes long, so that messages overtake each other.
    fn delay(&mut self) -> Time {
        if self.faults.trouble_every > 0 && self.random.percent(5) {
            self.random.within(10..200)
        } else {
            self.random.within(1..10)
        }
    }

    fn switch_on(&mut self, id: Id) {
        if self.machines[id].node.is_some() {
            return;
        }
        self.say(|| format!("{id} starts"));
        let setup = Setup {
            id,
            machines: self.machines.len(),
            seed: self.random.number(),
        };
        let machine = &mut self.machines[id];
        let node = N::start(setup, &mut machine.disk, self.now);
        machine.node = Some(node);
        machine.alarm_at = 0;
        self.set_alarm(id);
    }

    fn set_alarm(&mut self, id: Id) {
        let machine = &mut self.machines[id];
        let Some(node) = &machine.node else { return };
        let at = node.deadline().max(self.now + 1);
        if at != machine.alarm_at {
            machine.alarm_at = at;
            machine.alarm += 1;
            let number = machine.alarm;
            self.plan(at - self.now, id, Event::Alarm { number });
        }
    }

    fn trouble(&mut self) {
        if self.faults.trouble_every == 0 {
            return;
        }
        let next = self.random.within(1..2 * self.faults.trouble_every);
        self.plan(next, 0, Event::Trouble);
        let id = self.any_machine();
        match self.random.within(0..3) {
            0 => {
                self.say(|| format!("{id} crashes"));
                self.machines[id].node = None;
                let off = self.random.within(0..self.faults.off_for);
                self.plan(off, id, Event::Restart);
            }
            1 => {
                for id in 0..self.side.len() {
                    self.side[id] = self.random.within(0..2) as u8;
                }
                self.say(|| format!("the network splits into {:?}", self.side));
            }
            _ => {
                self.say(|| "the network is whole again".into());
                self.side.fill(0);
            }
        }
    }

    fn random_command(&mut self) -> Command {
        let key = ["tea", "coffee"][self.random.within(0..2) as usize].to_owned();
        match self.random.percent(50) {
            true => Command::Get { key },
            false => Command::Set {
                key,
                value: self.history.len().to_string(),
            },
        }
    }

    /// Sends the open request, for the first time or again.
    fn ask(&mut self, client: u64) {
        let whom = self.any_machine();
        let state = &mut self.clients[client as usize];
        let Some(open) = state.open else { return };
        state.attempt += 1;
        let (to, attempt, number) = (state.asks, state.attempt, state.number);
        let request = Request {
            client,
            number,
            command: self.history[open].command.clone(),
        };
        // After half a second without an answer, it tries somebody else.
        let again = Event::AskAgain {
            client,
            attempt,
            whom,
        };
        self.plan(500, 0, again);
        if !self.random.percent(self.faults.lost) {
            let delay = self.delay();
            self.plan(delay, to, Event::Request(request));
        }
    }

    fn answered(&mut self, client: u64, number: u64, reply: Reply) {
        let state = &mut self.clients[client as usize];
        if state.number != number {
            return; // about an earlier request
        }
        let Some(open) = state.open else { return };
        match reply {
            Reply::Done(answer) => {
                state.open = None;
                state.attempt += 1;
                self.say(|| format!("c{client} gets {answer:?}"));
                self.history[open].returned = Some((self.now, answer));
                let pause = self.random.within(1..50);
                self.plan(pause, 0, Event::NextRequest { client });
            }
            Reply::NotMe(other) => {
                let attempt = state.attempt;
                let whom = other.unwrap_or_else(|| self.any_machine());
                let pause = self.random.within(5..30);
                let again = Event::AskAgain {
                    client,
                    attempt,
                    whom,
                };
                self.plan(pause, 0, again);
            }
        }
    }

    fn any_machine(&mut self) -> Id {
        self.random.within(0..self.machines.len() as u64) as Id
    }
}
```
:::

:::solution src/naive.rs
```rust
//! The obvious way: one machine is in charge and sends copies to the others. It loses data.

use crate::kv::{Command, Kv};
use crate::node::{Id, Input, Node, Outbox, Reply, Setup, Time};

const BEAT: Time = 50;
/// Whoever hasn't been heard for so long counts as dead.
const PATIENCE: Time = 200;

#[derive(Debug, Clone)]
pub enum Message {
    Alive,
    Copy(Command),
}

pub struct Naive {
    id: Id,
    kv: Kv,
    heard: Vec<Time>,
    next_beat: Time,
}

impl Naive {
    /// The first one that's alive is in charge.
    fn in_charge(&self, now: Time) -> Id {
        let alive = |id: &Id| *id == self.id || self.heard[*id] + PATIENCE > now;
        (0..self.heard.len()).find(alive).unwrap_or(self.id)
    }

    fn to_all(&self, message: &Message, out: &mut Outbox<Message>) {
        let others = (0..self.heard.len()).filter(|id| *id != self.id);
        out.messages.extend(others.map(|id| (id, message.clone())));
    }
}

impl Node for Naive {
    type Message = Message;
    type Disk = Kv;

    fn start(setup: Setup, disk: &mut Kv, now: Time) -> Self {
        Naive {
            id: setup.id,
            kv: disk.clone(),
            heard: vec![now; setup.machines],
            next_beat: now,
        }
    }

    fn deadline(&self) -> Time {
        self.next_beat
    }

    fn handle(
        &mut self,
        now: Time,
        input: Input<Message>,
        disk: &mut Kv,
        out: &mut Outbox<Message>,
    ) {
        match input {
            Input::Alarm => {
                self.next_beat = now + BEAT;
                self.to_all(&Message::Alive, out);
            }
            Input::Message { from, message } => {
                self.heard[from] = now;
                if let Message::Copy(command) = message {
                    self.kv.run(&command);
                }
            }
            Input::Request(request) => {
                let reply = match self.in_charge(now) {
                    id if id == self.id => {
                        let answer = self.kv.run(&request.command);
                        if let Command::Set { .. } = request.command {
                            self.to_all(&Message::Copy(request.command), out);
                        }
                        Reply::Done(answer)
                    }
                    other => Reply::NotMe(Some(other)),
                };
                out.replies.push((request.client, request.number, reply));
            }
        }
        disk.clone_from(&self.kv);
    }
}
```
:::

:::solution tests/naive.rs
```rust
use ashkeep::check::first_lie;
use ashkeep::naive::Naive;
use ashkeep::sim::{Faults, Sim};

fn run(seed: u64, faults: Faults) -> Sim<Naive> {
    let mut sim = Sim::new(seed, 3, 1, faults);
    sim.run_until(20_000);
    sim
}

fn bad(seed: u64) -> Sim<Naive> {
    run(seed, Faults::of_world(seed))
}

#[test]
fn in_a_perfect_world_even_the_naive_way_works() {
    for seed in 0..100 {
        let sim = run(seed, Faults::NONE);
        assert!(sim.history.len() > 100);
        assert!(first_lie(&sim.history).is_none(), "seed {seed}");
    }
}

#[test]
fn in_the_real_one_it_forgets() {
    let lies = (0..100).filter(|seed| first_lie(&bad(*seed).history).is_some());
    assert!(lies.count() > 50);
}

#[test]
fn the_same_seed_is_the_same_world() {
    let (first, second) = (bad(7), bad(7));
    assert_eq!(first.history, second.history);
    assert_ne!(first.history, bad(8).history);
}
```
:::

:::solution examples/search.rs
```rust
//! Looks for the world in which the naive store forgets something soonest, and tells its story.

use ashkeep::check::first_lie;
use ashkeep::naive::Naive;
use ashkeep::sim::{Faults, Sim};

fn main() {
    let world = |seed| Sim::<Naive>::new(seed, 3, 1, Faults::of_world(seed));
    let mut found: Vec<_> = (0..1000)
        .filter_map(|seed| {
            let mut sim = world(seed);
            sim.run_until(20_000);
            let (at, _) = first_lie(&sim.history)?.returned.as_ref()?;
            Some((*at, seed))
        })
        .collect();
    found.sort_unstable();
    println!("{} of 1000 worlds show a lie", found.len());
    if let Some((at, seed)) = found.first() {
        println!("the soonest is in world {seed}, after {at} ms:");
        let mut sim = world(*seed);
        sim.trace = true;
        sim.run_until(*at);
    }
}
```
:::

## Self-check

> [!CHECK]
> - Which four things does a `Node` never do itself?
> - Why can 20 seconds pass in a few milliseconds?
> - What was wrong with the answer "done"?
> - What is split brain, and why can't a machine notice it by itself?

## Checkpoint

You have a world that finds mistakes in seconds, and a store that's full of them. The first one to fix is the question of who's in charge. In [F4.2](/tracks/rust-full-scale/f4-2-one-leader), the machines hold an election.
