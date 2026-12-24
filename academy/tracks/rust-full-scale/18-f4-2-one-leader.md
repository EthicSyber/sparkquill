---
title: "F4.2: One leader at a time"
group: "Level 4: Expert (ashkeep)"
summary: "Let machines elect a leader by majority, with terms, votes that survive a crash, and patience that differs from machine to machine. Then forget a vote and catch two leaders in one term."
tags: [rust, distributed-systems]
---
## What you'll build

Machines that agree on who's in charge, although any of them can vanish at any moment. This test looks at every single step of 400 worlds:

```text
$ cargo test --release
test no_term_ever_has_two_leaders ... ok
test once_the_trouble_is_over_there_is_one_leader ... ok
```

This is the first part of **Raft**, a method from 2014 that was designed to be understood. `etcd`, the memory of every Kubernetes cluster, works this way, and so do Consul and CockroachDB.

## What you'll learn

- Why a **majority** is the key to nearly everything in this level
- Terms: a clock that counts elections instead of seconds
- What must be on the disk before you say a word
- Why everybody needs a different amount of patience

## The plan

In F4.1, each machine decided for itself who was in charge. During a split, two of them decided differently. So nobody may decide alone. A machine becomes the leader when **more than half of all machines** have voted for it.

Why more than half? Because two majorities of the same group always have at least one member in common. With five machines, a majority is three. You can't pick three and another three without picking someone twice. And that one votes only once.

```text
  the network splits:

   [ 0  1 ]  |  [ 2  3  4 ]
   2 of 5    |  3 of 5
   no leader |  can elect one
```

The smaller side can't do anything, and that's right. It can't know whether the others are dead or alive, so it has to stay quiet.

## Step 1: count elections

There's no common clock. Two computers never agree on the exact time. But they can agree on an order, with a number that only goes up. Raft calls it a **term**. Each attempt at an election begins a new one, and each message carries the term of its sender:

```rust
pub struct Message {
    /// The term of the sender. It's in every message, and it's what everything depends on.
    pub term: Term,
    pub body: Body,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Body {
    /// "Vote for me!"
    Vote,
    Voted {
        yes: bool,
    },
    /// "I'm the leader."
    Lead,
}
```

There are only two rules about it:

- You see a **higher** term: you're behind the times. Take over the number, and whatever you were, you're a follower now.
- You see a **lower** term: the sender is behind the times. Don't do what it says.

```rust
/// Somebody is ahead. Whatever this machine was, it's a follower now.
fn enter(&mut self, term: Term, now: Time, disk: &mut Vec<Change>) {
    self.term = term;
    self.vote = None;
    self.leader = None;
    self.save_term(disk);
    if self.role == Role::Leader {
        self.be_patient(now);
    }
    self.role = Role::Follower;
}
```

That's how an old leader is removed. It was cut off for a while, comes back and gives orders. The first answer from anybody carries a higher term, and it steps down by itself.

## Step 2: three roles

```rust
pub enum Role {
    Follower,
    /// With those who have voted for it.
    Candidate(BTreeSet<Id>),
    Leader,
}
```

A **follower** waits. If it hears nothing from a leader for too long, it becomes a **candidate** and asks for votes. With a majority, it's the **leader**, and tells everybody again and again that it's alive.

Look at what's *inside* the variants. Only a candidate has votes. In many languages there'd be a field `votes` that's always there and sometimes stale. Here, the votes disappear with the candidate, and nobody can count old ones by mistake.

```rust
fn stand_for_election(&mut self, now: Time, disk: &mut Vec<Change>, out: &mut Outbox<Message>) {
    self.term += 1;
    self.vote = Some(self.id);
    self.leader = None;
    self.save_term(disk);
    self.role = Role::Candidate(BTreeSet::from([self.id]));
    self.be_patient(now);
    self.send_all(&Body::Vote, out);
    self.count_votes(now, out);
}

fn count_votes(&mut self, now: Time, out: &mut Outbox<Message>) {
    if let Role::Candidate(votes) = &self.role
        && votes.len() >= self.majority()
    {
        self.role = Role::Leader;
        self.leader = Some(self.id);
        self.lead(now, out);
    }
}
```

The votes are a set and not a number. A vote can arrive twice, since messages get doubled, and it must count once.

## Step 3: one vote per term

```rust
Body::Vote => {
    let yes = !is_old && self.vote.is_none_or(|vote| vote == from);
    if yes {
        if self.vote.is_none() {
            self.vote = Some(from);
            self.save_term(disk);
        }
        self.be_patient(now);
    }
    self.send(from, Body::Voted { yes }, out);
}
```

First come, first served. If the same candidate asks again, because the answer got lost, it gets the same answer again.

And before that answer goes out, `save_term` has put the vote on the disk. Why that's necessary, you'll see in a moment.

```rust
/// Something that must be on the disk before anybody hears about it.
#[derive(Debug, Clone, PartialEq)]
pub enum Change {
    /// A new term, and who got this machine's vote in it.
    Term { term: Term, vote: Option<Id> },
}
```

The disk is a list of changes, just like the journal in F2.5. At the start, all of them are played again:

```rust
fn start(setup: Setup, disk: &mut Vec<Change>, now: Time) -> Self {
    let mut raft = Raft {
        id: setup.id,
        machines: setup.machines,
        random: Random::new(setup.seed),
        term: 0,
        vote: None,
        role: Role::Follower,
        leader: None,
        deadline: 0,
    };
    for change in disk {
        match change {
            Change::Term { term, vote } => (raft.term, raft.vote) = (*term, *vote),
        }
    }
    raft.be_patient(now);
    raft
}
```

## Step 4: different patience

All followers lose the leader at the same moment. If all had the same patience, all would become candidates at the same moment and vote for themselves. Nobody gets a majority, and all wait equally long for the next attempt. So each one picks its patience by chance, and picks again each time:

```rust
/// The leader says something at least this often.
const BEAT: Time = 50;
/// Whoever hears nothing for a time in this range wants to become the leader. Everybody picks
/// another time, so that they don't all start at once.
const PATIENCE: std::ops::Range<Time> = 300..600;
```

How much does that matter? Five machines, a perfect network, 1000 worlds, until the first leader:

| Patience | Half of the worlds | The slowest |
|---|---|---|
| 300 to 600 ms | 360 ms | 580 ms |
| 300 to 310 ms | 610 ms | 3,050 ms |
| always 300 ms | never | never |

The last line isn't a joke. In a simulation, they really go round in step for ever. In reality, small differences would save you some day, but you don't want to wait for that day.

The other limit is the network. The patience must be much longer than the time between two signs of life, or a single lost message starts an election. Here it's at least six times as long.

## Break it: forget a vote

Writing to the disk for each vote is slow. Is it really needed? Leave out one line, the `save_term` after `self.vote = Some(from)`:

```text
$ cargo test --release
world 15: term 6 has two leaders
```

It took a tenth of a second to find. This is what happens:

1. Machine 1 votes for machine 0 in term 6. Together, that's 2 of 3, and 0 is the leader.
2. Machine 1 crashes and starts again. It doesn't remember its vote.
3. Machine 2 hasn't heard of any of this and asks for votes in term 6 as well. Machine 1 says yes. That's 2 of 3 again.

A machine that votes, crashes, returns and votes again, all within one election: you'd never find this by trying it out. In the simulator, it's world 15, and it's *always* world 15.

> [!WARNING]
> The rule behind it applies to all distributed systems: **what you have promised must be on the disk before the promise leaves the machine.** A machine that forgets is worse than one that's dead. The others can do without a dead one.

> [!INTERVIEW]
> *"Can Raft have two leaders at the same time?"* Yes, and this question separates those who have read about it from those who have built it. A leader that's been cut off still thinks it's the leader, while the majority has elected a new one. What Raft guarantees is that there's at most one leader **per term**. The old one can't do any harm, because it can't get a majority for anything any more. But it can still answer *reads*, with old data, if you let it. That's a problem for F4.4.

## Practice

**1.** You have three machines, and somebody gives you a fourth. Is the store safer now?

:::answer
No. A majority of four is three, so you can lose one machine, just as before. But now there are four that can break, and each decision needs three instead of two. That's why such groups nearly always have an odd number: 3 survive the loss of one, and 5 survive the loss of two.
:::

**2.** What happens if the patience is shorter than the time between two signs of life? Write an example that runs five machines in a perfect world for 20 seconds and prints the highest term. Try 300 to 600, 60 to 120 and 20 to 40 ms.

:::solution
```rust
fn main() {
    let mut sim = Sim::<Raft>::new(1, 5, 0, Faults::NONE);
    sim.run_until(20_000);
    let term = sim.nodes().map(|(_, raft)| raft.term).max();
    println!("the highest term: {}", term.unwrap_or(0));
}
```

```text
300..600   the highest term: 1
60..120    the highest term: 1
20..40     the highest term: 560
```

With 20 to 40 ms, there's a revolution every 36 ms, and nobody gets any work done. With 60 to 120, it's fine in a perfect world, and the first slow message would bring down a healthy leader.
:::

**3.** A machine can send, but because of a broken cable it can't receive. What does it do to the others?

:::answer
It never hears the leader, so it starts one election after the other, each with a higher term. The others see the higher term and must follow, and their healthy leader steps down each time. One broken machine keeps everybody busy. Real systems add a round before it, called **PreVote**: "*would* you vote for me?" Whoever still hears a leader says no, and the term doesn't go up.
:::

## The project so far

`src/naive.rs` has done its work. You can delete it, with its test and its example.

:::solution src/raft.rs
```rust
//! How several machines agree on who's in charge.
//!
//! This follows the paper on Raft: "In Search of an Understandable Consensus Algorithm", by
//! Ongaro and Ousterhout.

use crate::node::{Id, Input, Node, Outbox, Reply, Setup, Time};
use crate::random::Random;
use std::collections::BTreeSet;

/// Counts the elections. Whoever has a lower number is behind the times.
pub type Term = u64;

/// The leader says something at least this often.
const BEAT: Time = 50;
/// Whoever hears nothing for a time in this range wants to become the leader. Everybody picks
/// another time, so that they don't all start at once.
const PATIENCE: std::ops::Range<Time> = 300..600;

#[derive(Debug, Clone, PartialEq)]
pub struct Message {
    /// The term of the sender. It's in every message, and it's what everything depends on.
    pub term: Term,
    pub body: Body,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Body {
    /// "Vote for me!"
    Vote,
    Voted {
        yes: bool,
    },
    /// "I'm the leader."
    Lead,
}

/// Something that must be on the disk before anybody hears about it.
#[derive(Debug, Clone, PartialEq)]
pub enum Change {
    /// A new term, and who got this machine's vote in it.
    Term { term: Term, vote: Option<Id> },
}

#[derive(Debug, PartialEq)]
pub enum Role {
    Follower,
    /// With those who have voted for it.
    Candidate(BTreeSet<Id>),
    Leader,
}

#[derive(Debug)]
pub struct Raft {
    id: Id,
    machines: usize,
    random: Random,
    pub term: Term,
    vote: Option<Id>,
    pub role: Role,
    /// The leader of this term, if it's known.
    pub leader: Option<Id>,
    deadline: Time,
}

impl Raft {
    fn majority(&self) -> usize {
        self.machines / 2 + 1
    }

    fn send(&self, to: Id, body: Body, out: &mut Outbox<Message>) {
        let term = self.term;
        out.messages.push((to, Message { term, body }));
    }

    fn send_all(&self, body: &Body, out: &mut Outbox<Message>) {
        for to in (0..self.machines).filter(|to| *to != self.id) {
            self.send(to, body.clone(), out);
        }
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
        if self.role == Role::Leader {
            self.be_patient(now);
        }
        self.role = Role::Follower;
    }

    fn stand_for_election(&mut self, now: Time, disk: &mut Vec<Change>, out: &mut Outbox<Message>) {
        self.term += 1;
        self.vote = Some(self.id);
        self.leader = None;
        self.save_term(disk);
        self.role = Role::Candidate(BTreeSet::from([self.id]));
        self.be_patient(now);
        self.send_all(&Body::Vote, out);
        self.count_votes(now, out);
    }

    fn count_votes(&mut self, now: Time, out: &mut Outbox<Message>) {
        if let Role::Candidate(votes) = &self.role
            && votes.len() >= self.majority()
        {
            self.role = Role::Leader;
            self.leader = Some(self.id);
            self.lead(now, out);
        }
    }

    /// Reminds everybody of who's in charge.
    fn lead(&mut self, now: Time, out: &mut Outbox<Message>) {
        self.deadline = now + BEAT;
        self.send_all(&Body::Lead, out);
    }

    fn receive(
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
            Body::Vote => {
                let yes = !is_old && self.vote.is_none_or(|vote| vote == from);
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
                    self.count_votes(now, out);
                }
            }
            Body::Lead => {
                self.role = Role::Follower;
                self.leader = Some(from);
                self.be_patient(now);
            }
        }
    }
}

impl Node for Raft {
    type Message = Message;
    type Disk = Vec<Change>;

    fn start(setup: Setup, disk: &mut Vec<Change>, now: Time) -> Self {
        let mut raft = Raft {
            id: setup.id,
            machines: setup.machines,
            random: Random::new(setup.seed),
            term: 0,
            vote: None,
            role: Role::Follower,
            leader: None,
            deadline: 0,
        };
        for change in disk {
            match change {
                Change::Term { term, vote } => (raft.term, raft.vote) = (*term, *vote),
            }
        }
        raft.be_patient(now);
        raft
    }

    fn deadline(&self) -> Time {
        self.deadline
    }

    fn handle(
        &mut self,
        now: Time,
        input: Input<Message>,
        disk: &mut Vec<Change>,
        out: &mut Outbox<Message>,
    ) {
        match input {
            Input::Alarm if now < self.deadline => {}
            Input::Alarm if self.role == Role::Leader => self.lead(now, out),
            Input::Alarm => self.stand_for_election(now, disk, out),
            Input::Message { from, message } => self.receive(now, from, message, disk, out),
            // There's a leader, but nothing to lead yet.
            Input::Request(request) => {
                let reply = Reply::NotMe(self.leader);
                out.replies.push((request.client, request.number, reply));
            }
        }
    }
}
```
:::

:::solution tests/election.rs
```rust
use ashkeep::raft::{Raft, Role, Term};
use ashkeep::sim::{Faults, Sim};
use std::collections::HashMap;

/// Runs a world and complains as soon as a term has two leaders.
fn run(seed: u64, machines: usize) -> Sim<Raft> {
    let mut sim = Sim::<Raft>::new(seed, machines, 0, Faults::of_world(seed));
    let mut leaders: HashMap<Term, usize> = HashMap::new();
    sim.run_and_look(30_000, |sim| {
        for (id, raft) in sim.nodes() {
            if raft.role == Role::Leader {
                let first = *leaders.entry(raft.term).or_insert(id);
                assert_eq!(
                    first, id,
                    "world {seed}: term {} has two leaders",
                    raft.term
                );
            }
        }
    });
    assert!(!leaders.is_empty(), "world {seed} never had a leader");
    sim
}

#[test]
fn no_term_ever_has_two_leaders() {
    for seed in 0..200 {
        run(seed, 3);
        run(seed, 5);
    }
}

#[test]
fn once_the_trouble_is_over_there_is_one_leader() {
    for seed in 0..200 {
        let mut sim = run(seed, 5);
        sim.heal();
        sim.run_until(sim.now + 5_000);
        let leaders: Vec<_> = sim.nodes().map(|(_, raft)| raft.leader).collect();
        assert_eq!(leaders.len(), 5);
        assert!(leaders[0].is_some(), "world {seed}");
        assert!(leaders.iter().all(|id| *id == leaders[0]), "world {seed}");
    }
}
```
:::

:::solution examples/first_leader.rs
```rust
//! How long it takes until five machines have found their first leader.

use ashkeep::raft::{Raft, Role};
use ashkeep::sim::{Faults, Sim};

fn main() {
    let mut times: Vec<u64> = (0..1000)
        .map(|seed| {
            let mut sim = Sim::<Raft>::new(seed, 5, 0, Faults::NONE);
            let has_leader =
                |sim: &Sim<Raft>| sim.nodes().any(|(_, raft)| raft.role == Role::Leader);
            while !has_leader(&sim) && sim.now < 60_000 {
                sim.run_until(sim.now + 10);
            }
            sim.now
        })
        .collect();
    times.sort_unstable();
    println!(
        "half of them: {} ms, the slowest: {} ms",
        times[500], times[999]
    );
}
```
:::

:::solution New in src/sim.rs
`run_until` is now a special case of `run_and_look`, which lets a test look at the world after each step:

```rust
/// Lets the world run until then.
pub fn run_until(&mut self, end: Time) {
    self.run_and_look(end, |_| {});
}

/// The same, with a look at the world after each step.
pub fn run_and_look(&mut self, end: Time, mut look: impl FnMut(&Self)) {
    while let Some(entry) = self.events.first_entry()
        && entry.key().0 <= end
    {
        let ((at, _), (place, event)) = entry.remove_entry();
        self.now = at;
        self.step(place, event);
        look(self);
    }
    self.now = end;
}

/// The machines that are on right now.
pub fn nodes(&self) -> impl Iterator<Item = (Id, &N)> {
    let nodes = self.machines.iter().enumerate();
    nodes.filter_map(|(id, machine)| Some((id, machine.node.as_ref()?)))
}
```
:::

:::solution src/lib.rs
```rust
//! A store on several machines that forgets nothing, even if some of them die.

pub mod check;
pub mod kv;
pub mod node;
pub mod raft;
pub mod random;
pub mod sim;
```
:::

## Self-check

> [!CHECK]
> - Why do two majorities always share a member?
> - What does a machine do when it sees a higher term?
> - Why are the votes a set, and why are they inside `Candidate`?
> - What has to be on the disk before a vote is sent?

## Checkpoint

There's at most one leader per term, and nobody can sneak in a second one. But it has nothing to lead yet. In [F4.3](/tracks/rust-full-scale/f4-3-one-log), it gets a log, and all machines will have the same one.
