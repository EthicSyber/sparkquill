---
title: "F4.4: Find the lie"
group: "Level 4: Expert (ashkeep)"
summary: "All machines agree, and clients still get wrong answers. Write a checker that finds every impossible answer in a history of many clients, then fix commands that run twice and reads that are out of date."
tags: [rust, distributed-systems, testing]
---
## What you'll build

A judge that looks at what several clients have seen at the same time, and says whether it's possible. This is its verdict on a store that has the log from F4.3 and nothing else against requests that arrive twice:

```text
18853 of 20000 worlds break a promise (25.0 s)
world 0: 7 operations on coffee have an order.
Then it holds Some("16."), and none of these fits:
  3632..3652  c3 get coffee  got 11.
```

Between 3632 and 3652 ms, client 3 asked for `coffee` and got `11.`, although `16.` was already there. All three logs are exactly the same, and the store is still wrong. At the end of this lesson, it's 0 of 20,000.

## What you'll learn

- **Linearizability**: what "correct" means when several clients ask at once
- How to check a history by machine, by searching for an order that explains it
- Why every request that's sent twice needs a name
- Why a leader can't simply read from its own memory

## The plan

With one client, it was easy: you read what was written last. With several, "last" isn't clear. One writes `1` and another one writes `2`, both at the same time. Then a reader may see either. But not everything is allowed. If somebody has seen `2`, and *afterwards* somebody else sees `1`, that's a lie.

The exact promise is called **linearizable**, and it fits into one sentence: *it looks as if there were only one store, and each command happened at some moment between its call and its answer.*

```text
time ----------------------------->
c0  |---- set tea 2 ----|
c1    |- get: 1 -|
c2                |- get: 2 -|
      possible: c1, c0, c2

c1    |- get: 2 -|
c2                |- get: 1 -|
      impossible!
```

This is the strongest promise that a store can give, and the one you'd expect without thinking about it. Many systems promise less and say so in a footnote.

## Step 1: more clients, and a harder command

The world gets four clients instead of one, and the store gets a third command:

```rust
Command::Append { key, value } => {
    let all = self.values.entry(key.clone()).or_default();
    all.push_str(value);
    Some(all.clone())
}
```

If `set tea hot` runs twice, nobody notices. If `append tea hot` runs twice, it says `hothot`, and everybody can see it. A good test uses commands that **show** when something's wrong. And each value is different, so an answer always says where it comes from.

## Step 2: search for an order

The judge gets a history: who asked what, when they called, when they got which answer. It looks for an order in which a single store would have answered exactly like that.

```rust
/// Tries orders until one fits. The operations are sorted by the time of the call.
fn explain(operations: &[&Operation]) -> Result<(), Lie> {
    let mut to_try = vec![Attempt {
        first_open: 0,
        done: BTreeSet::new(),
        value: None,
    }];
    let mut seen = HashSet::new();
    let mut best = to_try[0].clone();
    while let Some(attempt) = to_try.pop() {
        let answered = |i: &usize| operations[*i].returned.is_some();
        if !open(operations, &attempt).any(|i| answered(&i)) {
            return Ok(()); // what's left never got an answer, so nobody can say it's wrong
        }
        if attempt.first_open + attempt.done.len() > best.first_open + best.done.len() {
            best = attempt.clone();
        }
        for index in open(operations, &attempt) {
            if let Some(next) = attempt.with(index, operations)
                && seen.insert(next.clone())
            {
                to_try.push(next);
            }
        }
    }
    let open = open(operations, &best).map(|i| operations[i].clone());
    Err(Lie {
        key: operations[0].command.key().to_owned(),
        explained: best.first_open + best.done.len(),
        value: best.value.clone(),
        open: open.collect(),
    })
}
```

It's like solving a maze. Which operation may come next? One that was called before all the others that are still open got their answer. If one of the others was already finished before this one was even called, it must come first:

```rust
/// What may come next: everything that was called before the first of the others got its answer.
fn open(operations: &[&Operation], attempt: &Attempt) -> impl Iterator<Item = usize> {
    let rest = || (attempt.first_open..operations.len()).filter(|i| !attempt.done.contains(i));
    let mut end = u64::MAX;
    for i in rest() {
        if operations[i].called > end {
            break;
        }
        if let Some((returned, _)) = operations[i].returned {
            end = end.min(returned);
        }
    }
    rest().take_while(move |i| operations[*i].called <= end)
}
```

Then it runs the command, on the *real* `Kv`, and compares the answer. If it fits, this is a new place in the maze:

```rust
/// Puts this operation next, if its answer fits.
fn with(&self, index: usize, operations: &[&Operation]) -> Option<Attempt> {
    let operation = operations[index];
    let mut kv = Kv::default();
    let key = operation.command.key();
    if let Some(value) = &self.value {
        kv.values.insert(key.to_owned(), value.clone());
    }
    let answer = kv.run(&operation.command);
    if let Some((_, seen)) = &operation.returned
        && *seen != answer
    {
        return None;
    }
    let mut next = self.clone();
    next.value = kv.values.remove(key);
    next.done.insert(index);
    while next.done.remove(&next.first_open) {
        next.first_open += 1;
    }
    Some(next)
}
```

In general, this search can take for ever, since the number of orders explodes. Three things keep it quick:

- **Each key by itself.** Commands on different keys can't influence each other, so two small searches replace one large one.
- **Nothing twice.** If the same operations are done and the key holds the same value, it doesn't matter in which order that happened. `seen` remembers it.
- **Few at once.** Only operations that overlap leave a choice, and with four clients that's at most four.

One case needs care: a write that never got an answer. Perhaps it happened, perhaps not, and perhaps it still will. So it stays open for ever and may be placed anywhere, and at the end it may also be missing.

> [!TIP]
> Who checks the checker? A judge that says "fine" to everything finds no bugs, and that looks just like success. That's why `tests/check.rs` contains small histories where the answer is known, impossible ones as well as possible ones. Whenever you write a tool that finds mistakes, first show it a mistake.

## Step 3: run once

What's the lie in world 0? A client sends a request, and the answer gets lost. After half a second, it asks again. That's right, it can't do anything else. But now the request is in the log **twice**, and it runs twice. The second time may come much later, when others have already written something new.

So the *machines* have to notice that it's the same request. Each client has an id and numbers its requests, and the store remembers the last one of each client, with its answer:

```rust
/// What follows from the log. Every machine that has run the same entries has the same.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct State {
    kv: Kv,
    /// The last request of each client, and what came out.
    sessions: BTreeMap<u64, (u64, Answer)>,
}

impl State {
    /// Runs a request, unless it has been run before. `None` if the client has long moved on.
    fn run(&mut self, request: &Request) -> Option<Answer> {
        let session = self.sessions.entry(request.client).or_default();
        if request.number > session.0 {
            *session = (request.number, self.kv.run(&request.command));
        }
        (request.number == session.0).then(|| session.1.clone())
    }
}
```

Here's the point that's easy to miss: `sessions` is **part of the state**, just like the data. Each machine builds it from the same log, so they all have the same. If only the leader remembered it, the next leader wouldn't know, and that's exactly when requests are repeated.

> [!NOTE]
> "Exactly once" doesn't exist on a network. What exists is "sent at least once" together with "run at most once". The result looks the same to the client.

## Step 4: read without lying

`Get` goes through the log so far, like everything else. That's correct, and it's a waste: each read is written to three disks. Most stores are read far more often than they're written.

The leader has all the data. Can't it just answer?

```text
5212 of 20000 worlds break a promise (26.1 s)
world 0: 50 operations on coffee have an order.
Then it holds Some("87.84.105."), and none of these fits:
  17025..18093  c1 get coffee  got 118.120.121.
  17060..17063  c3 get coffee  got 87.84.
```

It took 3 ms, and it was wrong. This leader had been cut off and didn't know it. On the other side, a new one had long been elected, and clients had written there. The old one cheerfully gives out what it has.

So before it answers, a leader asks around: **"Am I still the leader?"** If a majority says yes, then at the time of the question there was no newer one. No disk is needed for that:

```rust
/// For the leader: starts a round for a read. The read may be answered once this round is
/// `confirmed` and the log has been run up to this index.
pub fn read(&mut self, now: Time, out: &mut Outbox<Message>) -> (u64, Index) {
    self.lead(now, out);
    // `commit` isn't enough: a new leader doesn't know yet what else is final.
    (self.round, self.log.len())
}

/// Up to this round, a majority has said that this machine is still the leader.
pub fn confirmed(&self) -> Option<u64> {
    self.common(self.round, |progress| progress.heard)
}
```

Each `lead` is a round with a number, and the number comes back with each answer. One round is enough for all the reads that are waiting for it.

And how far must the leader itself have come? `commit` seems right, since that's what is final. But a *new* leader doesn't know yet what's final:

```text
2306 of 20000 worlds break a promise (26.8 s)
world 6: 71 operations on tea have an order.
Then it holds Some("117.119.125.136."), and none of these fits:
  10431..13066  c0 get tea  got 147.
  10823..12759  c2 get tea  got nothing
```

`got nothing` is the extreme case: just started, elected at once, and nothing run yet. So a read waits until the leader has run everything that's in its log at that moment. That's a little more than necessary, and always safe.

```rust
fn answer_reads(&mut self, out: &mut Out) {
    let Some(confirmed) = self.raft.confirmed() else {
        self.reads.clear(); // not the leader any more, and the clients will ask again
        return;
    };
    let is_ready = |read: &mut Read| read.round <= confirmed && read.index <= self.applied;
    while let Some(read) = self.reads.pop_front_if(is_ready) {
        let Request {
            client,
            number,
            command,
        } = read.request;
        let reply = Reply::Done(self.state.kv.run(&command));
        out.replies.push((client, number, reply));
    }
}
```

`pop_front_if` takes the first one out of the queue if it's ready. Later reads never have an earlier round, so it's enough to look at the front.

## Break it: once more, with everything

We take each safeguard out of the finished store. 20,000 worlds with three machines:

| Without | Worlds with a lie |
|---|---|
| the sessions | 18,853 |
| asking around *and* waiting | 5,212 |
| waiting for the whole log (`commit` only) | 2,306 |
| asking around only | 36 |
| nothing left out | 0 |

Look at the 36. An old leader that has run its whole log and still answers wrongly is rare. If you test 500 worlds, you'll probably miss it, and you'll miss it on your real machines too. We'll come back to this in F4.6.

> [!INTERVIEW]
> *"Your leader has all the data in memory. Can it answer reads directly?"* Not without more. It may have been replaced without having noticed. Three answers are common: send reads through the log, ask a majority whether you're still the leader, or have a time-limited **lease**. The lease is the fastest, and it relies on clocks that run at the same speed. Say what each one costs, and you've shown that you understand the problem.

## Practice

**1.** A client program crashes and starts again with the same id, and begins to count from 1. What happens?

:::answer
The store remembers a higher number for this id. All requests with lower ones count as long done, and they're ignored without an answer, until the count has passed the old number. So a program must pick a new id at each start, or keep the number on its disk. The real programs in F4.6 use random ids.
:::

**2.** Add a command `Del`. How many lines of the checker do you have to change?

:::solution
None. The checker runs commands on the real `Kv`, so it knows everything that `Kv` knows. In `src/kv.rs`, there's a new variant `Del { key: String }`, it's in `key()`, and:

```rust
Command::Del { key } => {
    self.values.remove(key);
    None
}
```

`random_command` in `src/sim.rs` picks from five and gets this line, and `Display` for `Operation` gets one like the others:

```rust
4 => Command::Del { key },
```

0 of 5000 worlds break a promise.
:::

**3.** Someone wants a command `Rename { from, to }`. What does it mean for the checker?

:::answer
It touches two keys, so "each key by itself" is wrong. The operations on both would have to go into one search. If any two keys can be renamed, all keys belong together, and the state is the whole store. The search gets much larger. That's a reason why many stores only promise something for single keys: it isn't only the checker that has it easier.
:::

## The project so far

:::solution src/check.rs
```rust
//! Looks at what clients have seen, and says whether a single store that runs one command after
//! another could have answered like that.

use crate::kv::{Answer, Kv};
use crate::sim::Operation;
use std::collections::{BTreeMap, BTreeSet, HashSet};
use std::fmt;

/// How far one attempt at an order has come.
#[derive(Clone, PartialEq, Eq, Hash)]
struct Attempt {
    /// All operations before this one have their place.
    first_open: usize,
    /// And these later ones.
    done: BTreeSet<usize>,
    /// What the key holds after them.
    value: Answer,
}

/// Why there's no order that explains everything.
#[derive(Debug)]
pub struct Lie {
    pub key: String,
    /// So many operations on this key fit, and no attempt came further.
    pub explained: usize,
    /// What the key held then.
    pub value: Answer,
    /// What could have come next, but doesn't fit.
    pub open: Vec<Operation>,
}

impl fmt::Display for Lie {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let Lie { key, explained, .. } = self;
        writeln!(f, "{explained} operations on {key} have an order.")?;
        writeln!(f, "Then it holds {:?}, and none of these fits:", self.value)?;
        for operation in &self.open {
            writeln!(f, "  {operation}")?;
        }
        Ok(())
    }
}

/// Commands on different keys don't touch each other, so each key gets an order of its own.
pub fn find_lie(history: &[Operation]) -> Option<Lie> {
    let mut keys: BTreeMap<&str, Vec<&Operation>> = BTreeMap::new();
    for operation in history {
        keys.entry(operation.command.key())
            .or_default()
            .push(operation);
    }
    keys.into_values().find_map(|mut operations| {
        operations.sort_by_key(|operation| operation.called);
        explain(&operations).err()
    })
}

/// Tries orders until one fits. The operations are sorted by the time of the call.
fn explain(operations: &[&Operation]) -> Result<(), Lie> {
    let mut to_try = vec![Attempt {
        first_open: 0,
        done: BTreeSet::new(),
        value: None,
    }];
    let mut seen = HashSet::new();
    let mut best = to_try[0].clone();
    while let Some(attempt) = to_try.pop() {
        let answered = |i: &usize| operations[*i].returned.is_some();
        if !open(operations, &attempt).any(|i| answered(&i)) {
            return Ok(()); // what's left never got an answer, so nobody can say it's wrong
        }
        if attempt.first_open + attempt.done.len() > best.first_open + best.done.len() {
            best = attempt.clone();
        }
        for index in open(operations, &attempt) {
            if let Some(next) = attempt.with(index, operations)
                && seen.insert(next.clone())
            {
                to_try.push(next);
            }
        }
    }
    let open = open(operations, &best).map(|i| operations[i].clone());
    Err(Lie {
        key: operations[0].command.key().to_owned(),
        explained: best.first_open + best.done.len(),
        value: best.value.clone(),
        open: open.collect(),
    })
}

/// What may come next: everything that was called before the first of the others got its answer.
fn open(operations: &[&Operation], attempt: &Attempt) -> impl Iterator<Item = usize> {
    let rest = || (attempt.first_open..operations.len()).filter(|i| !attempt.done.contains(i));
    let mut end = u64::MAX;
    for i in rest() {
        if operations[i].called > end {
            break;
        }
        if let Some((returned, _)) = operations[i].returned {
            end = end.min(returned);
        }
    }
    rest().take_while(move |i| operations[*i].called <= end)
}

impl Attempt {
    /// Puts this operation next, if its answer fits.
    fn with(&self, index: usize, operations: &[&Operation]) -> Option<Attempt> {
        let operation = operations[index];
        let mut kv = Kv::default();
        let key = operation.command.key();
        if let Some(value) = &self.value {
            kv.values.insert(key.to_owned(), value.clone());
        }
        let answer = kv.run(&operation.command);
        if let Some((_, seen)) = &operation.returned
            && *seen != answer
        {
            return None;
        }
        let mut next = self.clone();
        next.value = kv.values.remove(key);
        next.done.insert(index);
        while next.done.remove(&next.first_open) {
            next.first_open += 1;
        }
        Some(next)
    }
}
```
:::

:::solution src/store.rs
```rust
//! A machine with everything: the log that all agree on, and the data that follows from it.

use crate::kv::{Answer, Command, Kv};
use crate::node::{Input, Node, Outbox, Reply, Request, Setup, Time};
use crate::raft::{Change, Index, Message, Raft};
use std::collections::{BTreeMap, VecDeque};

/// What follows from the log. Every machine that has run the same entries has the same.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct State {
    kv: Kv,
    /// The last request of each client, and what came out.
    sessions: BTreeMap<u64, (u64, Answer)>,
}

impl State {
    /// Runs a request, unless it has been run before. `None` if the client has long moved on.
    fn run(&mut self, request: &Request) -> Option<Answer> {
        let session = self.sessions.entry(request.client).or_default();
        if request.number > session.0 {
            *session = (request.number, self.kv.run(&request.command));
        }
        (request.number == session.0).then(|| session.1.clone())
    }
}

/// A read that waits until its answer is sure to be fresh.
struct Read {
    request: Request,
    /// The leader must still have been the leader in this round,
    round: u64,
    /// and must have run the log up to here.
    index: Index,
}

pub struct Store {
    pub raft: Raft,
    pub state: State,
    /// Up to here, the log is in `state`.
    applied: Index,
    reads: VecDeque<Read>,
}

impl Store {
    fn ask(&mut self, now: Time, request: Request, disk: &mut Vec<Change>, out: &mut Out) {
        if !self.raft.is_leader() {
            let reply = Reply::NotMe(self.raft.leader);
            out.replies.push((request.client, request.number, reply));
        } else if let Command::Get { .. } = request.command {
            let (round, index) = self.raft.read(now, out);
            self.reads.push_back(Read {
                request,
                round,
                index,
            });
        } else {
            self.raft.propose(Some(request), disk);
            self.raft.lead(now, out);
        }
    }

    /// Runs what has become final. The leader sends the answers.
    fn apply(&mut self, out: &mut Out) {
        while self.applied < self.raft.commit {
            self.applied += 1;
            let Some(request) = &self.raft.entry(self.applied).request else {
                continue;
            };
            let answer = self.state.run(request);
            if let Some(answer) = answer
                && self.raft.is_leader()
            {
                let reply = Reply::Done(answer);
                out.replies.push((request.client, request.number, reply));
            }
        }
    }

    fn answer_reads(&mut self, out: &mut Out) {
        let Some(confirmed) = self.raft.confirmed() else {
            self.reads.clear(); // not the leader any more, and the clients will ask again
            return;
        };
        let is_ready = |read: &mut Read| read.round <= confirmed && read.index <= self.applied;
        while let Some(read) = self.reads.pop_front_if(is_ready) {
            let Request {
                client,
                number,
                command,
            } = read.request;
            let reply = Reply::Done(self.state.kv.run(&command));
            out.replies.push((client, number, reply));
        }
    }
}

type Out = Outbox<Message>;

impl Node for Store {
    type Message = Message;
    type Disk = Vec<Change>;

    fn start(setup: Setup, disk: &mut Vec<Change>, now: Time) -> Self {
        Store {
            raft: Raft::start(setup, disk, now),
            state: State::default(),
            applied: 0,
            reads: VecDeque::new(),
        }
    }

    fn deadline(&self) -> Time {
        self.raft.deadline
    }

    fn handle(&mut self, now: Time, input: Input<Message>, disk: &mut Vec<Change>, out: &mut Out) {
        match input {
            Input::Alarm => self.raft.alarm(now, disk, out),
            Input::Message { from, message } => self.raft.receive(now, from, message, disk, out),
            Input::Request(request) => self.ask(now, request, disk, out),
        }
        self.apply(out);
        self.answer_reads(out);
    }
}
```
:::

:::solution tests/check.rs
```rust
//! Who checks the checker? Histories for which the answer is known.

use ashkeep::check::find_lie;
use ashkeep::kv::Command;
use ashkeep::sim::Operation;

fn set(value: &str, called: u64, returned: u64) -> Operation {
    let (key, value) = ("tea".to_owned(), value.to_owned());
    Operation {
        client: 0,
        command: Command::Set {
            key,
            value: value.clone(),
        },
        called,
        returned: Some((returned, Some(value))),
    }
}

fn get(value: Option<&str>, called: u64, returned: u64) -> Operation {
    Operation {
        client: 1,
        command: Command::Get { key: "tea".into() },
        called,
        returned: Some((returned, value.map(str::to_owned))),
    }
}

fn is_fine(history: &[Operation]) -> bool {
    find_lie(history).is_none()
}

#[test]
fn a_read_during_a_write_may_see_either_value() {
    let write = set("2", 20, 30);
    for seen in ["1", "2"] {
        let read = get(Some(seen), 21, 29);
        assert!(is_fine(&[set("1", 0, 10), write.clone(), read]));
    }
    assert!(!is_fine(&[set("1", 0, 10), write, get(None, 21, 29)]));
}

#[test]
fn a_read_after_a_write_must_see_it() {
    assert!(!is_fine(&[
        set("1", 0, 10),
        set("2", 20, 30),
        get(Some("1"), 31, 40)
    ]));
}

#[test]
fn nobody_goes_back_in_time() {
    let write = set("2", 20, 90);
    let new_then_old = [get(Some("2"), 30, 40), get(Some("1"), 50, 60)];
    let old_then_new = [get(Some("1"), 30, 40), get(Some("2"), 50, 60)];
    let with = |reads: &[Operation]| [&[set("1", 0, 10), write.clone()], reads].concat();
    assert!(!is_fine(&with(&new_then_old)));
    assert!(is_fine(&with(&old_then_new)));
}

#[test]
fn a_write_without_an_answer_may_happen_at_any_time_or_never() {
    let mut lost = set("2", 20, 0);
    lost.returned = None;
    for reads in [
        [Some("1"), Some("1")],
        [Some("1"), Some("2")],
        [Some("2"), Some("2")],
    ] {
        let [a, b] = reads;
        let reads = [get(a, 100, 110), get(b, 200, 210)];
        assert!(is_fine(
            &[&[set("1", 0, 10), lost.clone()], &reads[..]].concat()
        ));
    }
}
```
:::

:::solution src/raft.rs
```rust
//! How several machines agree on who's in charge, and on one list of requests.
//!
//! This follows the paper on Raft: "In Search of an Understandable Consensus Algorithm", by
//! Ongaro and Ousterhout.

use crate::node::{Id, Outbox, Request, Setup, Time};
use crate::random::Random;
use std::collections::BTreeSet;

/// Counts the elections. Whoever has a lower number is behind the times.
pub type Term = u64;
/// A place in the log. The first entry is number 1.
pub type Index = usize;

/// The leader says something at least this often.
const BEAT: Time = 50;
/// Whoever hears nothing for a time in this range wants to become the leader. Everybody picks
/// another time, so that they don't all start at once.
const PATIENCE: std::ops::Range<Time> = 300..600;

#[derive(Debug, Clone, PartialEq)]
pub struct Entry {
    pub term: Term,
    /// `None` for the entry with which each leader begins.
    pub request: Option<Request>,
}

/// An entry's address. If two logs have the same one, everything before it is the same as well.
/// Sorted so that the more advanced log is the greater one.
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd)]
pub struct Place {
    pub term: Term,
    pub index: Index,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Message {
    /// The term of the sender. It's in every message, and it's what everything depends on.
    pub term: Term,
    pub body: Body,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Body {
    /// "Vote for me! My log goes up to here."
    Vote {
        last: Place,
    },
    Voted {
        yes: bool,
    },
    /// "I'm the leader, and this comes after that place in your log."
    Append {
        previous: Place,
        entries: Vec<Entry>,
        /// Up to here, everything is final.
        commit: Index,
        /// Comes back with the answer.
        round: u64,
    },
    Appended {
        /// Up to where the two logs are the same, or a guess if they weren't at that place.
        result: Result<Index, Index>,
        round: u64,
    },
}

/// Something that must be on the disk before anybody hears about it.
#[derive(Debug, Clone, PartialEq)]
pub enum Change {
    /// A new term, and who got this machine's vote in it.
    Term { term: Term, vote: Option<Id> },
    /// The log up to `after` stays, and this follows. What was there before is gone.
    Append { after: Index, entries: Vec<Entry> },
}

#[derive(Debug, PartialEq)]
pub enum Role {
    Follower,
    /// With those who have voted for it.
    Candidate(BTreeSet<Id>),
    /// With what it knows about each machine.
    Leader(Vec<Progress>),
}

#[derive(Debug, Clone, PartialEq)]
pub struct Progress {
    /// What to send next. It's a guess, and it can be too high.
    next: Index,
    /// Up to here, its log is surely the same as the leader's.
    matched: Index,
    /// The latest round that it has answered.
    heard: u64,
}

#[derive(Debug)]
pub struct Raft {
    setup: Setup,
    random: Random,
    pub term: Term,
    vote: Option<Id>,
    pub role: Role,
    /// The leader of this term, if it's known.
    pub leader: Option<Id>,
    pub deadline: Time,
    pub log: Vec<Entry>,
    /// Up to here, the log is final: it's on the disks of a majority.
    pub commit: Index,
    /// For the leader: how often it has asked everybody. Goes up with each `lead`.
    round: u64,
}

impl Raft {
    pub fn start(setup: Setup, disk: &[Change], now: Time) -> Self {
        let mut raft = Raft {
            random: Random::new(setup.seed),
            setup,
            term: 0,
            vote: None,
            role: Role::Follower,
            leader: None,
            deadline: 0,
            log: Vec::new(),
            commit: 0,
            round: 0,
        };
        for change in disk {
            match change {
                Change::Term { term, vote } => (raft.term, raft.vote) = (*term, *vote),
                Change::Append { after, entries } => {
                    raft.log.truncate(*after);
                    raft.log.extend_from_slice(entries);
                }
            }
        }
        raft.be_patient(now);
        raft
    }

    pub fn is_leader(&self) -> bool {
        matches!(self.role, Role::Leader(_))
    }

    pub fn entry(&self, index: Index) -> &Entry {
        &self.log[index - 1]
    }

    /// The address of this entry. There's an imaginary one before the first.
    fn place(&self, index: Index) -> Place {
        let term = if index == 0 {
            0
        } else {
            self.log[index - 1].term
        };
        Place { term, index }
    }

    fn last(&self) -> Place {
        self.place(self.log.len())
    }

    /// Changes the log, here and on the disk.
    fn append(&mut self, after: Index, entries: Vec<Entry>, disk: &mut Vec<Change>) {
        assert!(after >= self.commit, "what's final must never change");
        self.log.truncate(after);
        self.log.extend_from_slice(&entries);
        disk.push(Change::Append { after, entries });
    }

    fn majority(&self) -> usize {
        self.setup.machines / 2 + 1
    }

    fn send(&self, to: Id, body: Body, out: &mut Outbox<Message>) {
        let term = self.term;
        out.messages.push((to, Message { term, body }));
    }

    fn others(&self) -> impl Iterator<Item = Id> + use<> {
        let own = self.setup.id;
        (0..self.setup.machines).filter(move |id| *id != own)
    }

    fn save_term(&self, disk: &mut Vec<Change>) {
        disk.push(Change::Term {
            term: self.term,
            vote: self.vote,
        });
    }

    /// Waits for a leader, for a while.
    fn be_patient(&mut self, now: Time) {
        self.deadline = now + self.random.within(PATIENCE);
    }

    /// Somebody is ahead. Whatever this machine was, it's a follower now.
    fn enter(&mut self, term: Term, now: Time, disk: &mut Vec<Change>) {
        self.term = term;
        self.vote = None;
        self.leader = None;
        self.save_term(disk);
        if self.is_leader() {
            self.be_patient(now);
        }
        self.role = Role::Follower;
    }

    fn stand_for_election(&mut self, now: Time, disk: &mut Vec<Change>, out: &mut Outbox<Message>) {
        self.term += 1;
        self.vote = Some(self.setup.id);
        self.leader = None;
        self.save_term(disk);
        self.role = Role::Candidate(BTreeSet::from([self.setup.id]));
        self.be_patient(now);
        for to in self.others() {
            self.send(to, Body::Vote { last: self.last() }, out);
        }
        self.count_votes(now, disk, out);
    }

    fn count_votes(&mut self, now: Time, disk: &mut Vec<Change>, out: &mut Outbox<Message>) {
        if let Role::Candidate(votes) = &self.role
            && votes.len() >= self.majority()
        {
            let guess = Progress {
                next: self.last().index + 1,
                matched: 0,
                heard: 0,
            };
            self.role = Role::Leader(vec![guess; self.setup.machines]);
            self.leader = Some(self.setup.id);
            // Entries of earlier leaders are only final once one of this leader's is.
            self.propose(None, disk);
            self.round = 0;
            self.lead(now, out);
        }
    }

    /// For the leader: puts a request at the end of the log. `lead` sends it.
    pub fn propose(&mut self, request: Option<Request>, disk: &mut Vec<Change>) {
        let term = self.term;
        self.append(self.log.len(), vec![Entry { term, request }], disk);
        self.update_commit();
    }

    /// Sends everybody what's missing, or at least a sign of life.
    pub fn lead(&mut self, now: Time, out: &mut Outbox<Message>) {
        self.deadline = now + BEAT;
        self.round += 1;
        for to in self.others() {
            self.send_entries(to, out);
        }
    }

    fn send_entries(&mut self, to: Id, out: &mut Outbox<Message>) {
        let Role::Leader(progress) = &mut self.role else {
            return;
        };
        let first = progress[to].next;
        let end = self.log.len().min(first - 1 + self.setup.at_once);
        // Don't wait for the answer: if this gets lost, the next message won't fit, and we'll hear.
        progress[to].next = end + 1;
        let body = Body::Append {
            previous: self.place(first - 1),
            entries: self.log[first - 1..end].to_vec(),
            commit: self.commit,
            round: self.round,
        };
        self.send(to, body, out);
    }

    /// What a majority has reached, if this is what each of the others has reached.
    fn common<T: Ord + Copy>(&self, own: T, theirs: impl Fn(&Progress) -> T) -> Option<T> {
        let Role::Leader(progress) = &self.role else {
            return None;
        };
        let mut all: Vec<_> = self.others().map(|id| theirs(&progress[id])).collect();
        all.push(own);
        all.sort_unstable_by(|a, b| b.cmp(a));
        Some(all[self.majority() - 1])
    }

    /// For the leader: starts a round for a read. The read may be answered once this round is
    /// `confirmed` and the log has been run up to this index.
    pub fn read(&mut self, now: Time, out: &mut Outbox<Message>) -> (u64, Index) {
        self.lead(now, out);
        // `commit` isn't enough: a new leader doesn't know yet what else is final.
        (self.round, self.log.len())
    }

    /// Up to this round, a majority has said that this machine is still the leader.
    pub fn confirmed(&self) -> Option<u64> {
        self.common(self.round, |progress| progress.heard)
    }

    /// An entry is final once a majority has it, **and** it's from this leader's own term.
    /// Everything before it is final then, too.
    fn update_commit(&mut self) {
        if let Some(common) = self.common(self.log.len(), |progress| progress.matched)
            && common > self.commit
            && self.place(common).term == self.term
        {
            self.commit = common;
        }
    }

    pub fn alarm(&mut self, now: Time, disk: &mut Vec<Change>, out: &mut Outbox<Message>) {
        if now < self.deadline {
            return;
        }
        if self.is_leader() {
            self.lead(now, out);
        } else {
            self.stand_for_election(now, disk, out);
        }
    }

    pub fn receive(
        &mut self,
        now: Time,
        from: Id,
        message: Message,
        disk: &mut Vec<Change>,
        out: &mut Outbox<Message>,
    ) {
        if message.term > self.term {
            self.enter(message.term, now, disk);
        }
        let is_old = message.term < self.term;
        match message.body {
            Body::Vote { last } => {
                // Whoever lacks something that may be final must not become the leader.
                let is_complete = last >= self.last();
                let yes = !is_old && is_complete && self.vote.is_none_or(|vote| vote == from);
                if yes {
                    if self.vote.is_none() {
                        self.vote = Some(from);
                        self.save_term(disk);
                    }
                    self.be_patient(now);
                }
                self.send(from, Body::Voted { yes }, out);
            }
            _ if is_old => {}
            Body::Voted { yes } => {
                if let Role::Candidate(votes) = &mut self.role
                    && yes
                {
                    votes.insert(from);
                    self.count_votes(now, disk, out);
                }
            }
            Body::Append {
                previous,
                entries,
                commit,
                round,
            } => {
                self.role = Role::Follower;
                self.leader = Some(from);
                self.be_patient(now);
                let result = self.accept(previous, entries, commit, disk);
                self.send(from, Body::Appended { result, round }, out);
            }
            Body::Appended { result, round } => {
                let Role::Leader(progress) = &mut self.role else {
                    return;
                };
                let progress = &mut progress[from];
                progress.heard = progress.heard.max(round);
                match result {
                    Ok(index) => {
                        progress.matched = progress.matched.max(index);
                        progress.next = progress.next.max(index + 1);
                        self.update_commit();
                    }
                    Err(guess) => {
                        progress.next = progress.next.min(guess + 1).max(progress.matched + 1);
                    }
                }
                if let Role::Leader(progress) = &self.role
                    && progress[from].next <= self.log.len()
                {
                    self.send_entries(from, out);
                }
            }
        }
    }

    /// For a follower: takes over what the leader has.
    fn accept(
        &mut self,
        previous: Place,
        entries: Vec<Entry>,
        commit: Index,
        disk: &mut Vec<Change>,
    ) -> Result<Index, Index> {
        if previous.index > self.log.len() {
            return Err(self.log.len());
        }
        let own = self.place(previous.index);
        if own != previous {
            // Skip the whole term in which the logs differ, instead of going back one by one.
            let same_term = self.log[..own.index].iter().rev();
            let same_term = same_term.take_while(|entry| entry.term == own.term);
            return Err(own.index - same_term.count());
        }
        let end = previous.index + entries.len();
        // A late message may contain only what's already here. It must not cut anything off.
        let known = (previous.index + 1..)
            .zip(&entries)
            .take_while(|(index, entry)| {
                *index <= self.log.len() && self.entry(*index).term == entry.term
            })
            .count();
        if known < entries.len() {
            self.append(previous.index + known, entries[known..].to_vec(), disk);
        }
        self.commit = self.commit.max(commit.min(end));
        Ok(end)
    }
}
```
:::

:::solution src/kv.rs
```rust
//! What the store can do, without any thought of other machines.

use std::collections::BTreeMap;

#[derive(Debug, Clone, PartialEq)]
pub enum Command {
    Get {
        key: String,
    },
    Set {
        key: String,
        value: String,
    },
    /// Adds to the end of what's there.
    Append {
        key: String,
        value: String,
    },
}

impl Command {
    pub fn key(&self) -> &str {
        match self {
            Command::Get { key } | Command::Set { key, .. } | Command::Append { key, .. } => key,
        }
    }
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
            Command::Append { key, value } => {
                let all = self.values.entry(key.clone()).or_default();
                all.push_str(value);
                Some(all.clone())
            }
        }
    }
}
```
:::

:::solution Changes in the other files
In `src/rules.rs`, the world gets 4 clients instead of 1, and at the end of `run`:

```rust
if let Some(lie) = find_lie(&sim.history) {
    panic!("{world}: {lie}");
}
```

In `src/sim.rs`, there's a new `random_command`, and an `Operation` can be printed:

```rust
fn random_command(&mut self) -> Command {
    let key = ["tea", "coffee"][self.random.within(0..2) as usize].to_owned();
    // Each value is another one, so that an answer says whose it is.
    let value = format!("{}.", self.history.len());
    match self.random.within(0..4) {
        0 | 1 => Command::Get { key },
        2 => Command::Append { key, value },
        _ => Command::Set { key, value },
    }
}
```

```rust
impl fmt::Display for Operation {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let Operation { client, called, .. } = self;
        match &self.returned {
            Some((at, _)) => write!(f, "{called}..{at}")?,
            None => write!(f, "{called}..")?,
        }
        match &self.command {
            Command::Get { key } => write!(f, "  c{client} get {key}")?,
            Command::Set { key, value } => write!(f, "  c{client} set {key} {value}")?,
            Command::Append { key, value } => write!(f, "  c{client} append {key} {value}")?,
        }
        match &self.returned {
            Some((_, Some(answer))) => write!(f, "  got {answer}"),
            Some((_, None)) => write!(f, "  got nothing"),
            None => write!(f, "  no answer"),
        }
    }
}
```
:::

## Self-check

> [!CHECK]
> - When may two clients see two different values, and when not?
> - What does the checker do with a write that never got an answer?
> - Why must the sessions be part of the replicated state?
> - Which two things does a leader need before it may answer a read?

## Checkpoint

The store gives right answers to many clients at once, and a machine has checked it. But it all rests on a disk that never fails, and on a log that grows for ever. In [F4.5](/tracks/rust-full-scale/f4-5-a-disk-that-lies), both come to an end.
