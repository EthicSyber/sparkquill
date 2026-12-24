---
title: "F4.3: One log for all"
group: "Level 4: Expert (ashkeep)"
summary: "Give all machines the same list of requests: entries with a term, a check that keeps logs from drifting apart, and the rule for when something is final. Then walk into the trap that random tests nearly never find."
tags: [rust, distributed-systems]
---
## What you'll build

A log that's the same on all machines, whatever happens to them. Here, a split network has just left two machines in charge, and both have written something different in place 25:

```text
$ cargo run --release --example logs
world 3: * leads, | final up to here
2657 ms
  0* 24: 1| 2
  1* 24: 1| 1
  2  24: 1|
2857 ms
  0* 25: 2|
  1  25: 2|
  2  25: 2|
```

The numbers after the colon are the terms of the entries from place 24 on. 200 ms after the network is whole again, only one version is left. The entry that disappeared had never been final, and nobody had been told that it was.

## What you'll learn

- Why everybody agrees on a **log** instead of on the data
- How a single comparison keeps whole logs equal
- When an entry is final, and why "a majority has it" isn't quite enough
- How to play a rare order of events by hand, when random tests don't find it

## The plan

Suppose that all machines start empty, and run **the same commands in the same order**. Then they all have the same data at the end. So nobody needs to compare data. It's enough to agree on the list. This idea is called a **replicated state machine**, and it works for a store, a bank and a game server alike.

```text
client -> leader: set tea hot
 leader  log: [..., set tea hot]
   |  "add this, please"
   +--> follower 1  "I have it"
   +--> follower 2  (silence)
 2 of 3 have it: final!
 leader runs it -> "done"
```

The client hears "done" when a majority has the entry **on the disk**. One slow or dead machine doesn't stop anybody. And if the leader dies in the next moment, the entry is still on at least one machine of each majority.

## Step 1: entries with an address

```rust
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
```

Each entry knows in which term it was written. Term and index together are its address, and this address is unique. In a term, there's only one leader, and a leader writes each place only once. So **if two machines have an entry with the same address, it's the same entry**.

There's one more thing in the derive: `PartialOrd`. Rust compares the fields from top to bottom, so first the term and then the index. That's exactly the order that decides whose log is more advanced. We'll need it in step 4.

## Step 2: add this, if it fits

The leader's message says what's new, and also **what must come right before it**:

```rust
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
    },
    /// Up to where the two logs are the same, or a guess if they weren't at that place.
    Appended(Result<Index, Index>),
}
```

A follower only accepts if it has the entry `previous` at that place. And that's enough to keep the *whole* log equal. Why? When it accepted `previous`, it had checked the one before it, and so on, back to the first. It's the same argument as a proof by induction, or a chain where each link holds the next.

```rust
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
```

If it doesn't fit, the follower sends back a guess of where it might. The leader tries again further back, until they find common ground, and from there on, the follower's log is replaced by the leader's.

> [!WARNING]
> Look at `known`. The obvious version cuts off everything after `previous` and adds the new entries. But messages overtake each other. An old message with entry 5 arrives after the one with 5, 6 and 7. Cutting off after 5 would throw away 6 and 7, and the leader may already have counted them as safe. So the log is only cut where it *really differs*. The version without `known` breaks its promise in 986 of 1000 worlds.

## Step 3: the leader keeps count

```rust
pub struct Progress {
    /// What to send next. It's a guess, and it can be too high.
    next: Index,
    /// Up to here, its log is surely the same as the leader's.
    matched: Index,
}
```

For each machine, there's one number that's a hope (`next`) and one that's certain (`matched`). The hope may be wrong. It only decides what's sent. Certain is what the machine has confirmed, and only that counts for the majority.

```rust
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
    };
    self.send(to, body, out);
}
```

`next` goes up right after sending, without waiting for the answer. So the next request is on its way before the first one is confirmed. If a message is lost, the one after it doesn't fit, the follower says so, and `next` goes back.

## Step 4: when is it final?

```rust
/// An entry is final once a majority has it, **and** it's from this leader's own term.
/// Everything before it is final then, too.
fn update_commit(&mut self) {
    let Role::Leader(progress) = &self.role else {
        return;
    };
    let mut matched: Vec<_> = self.others().map(|id| progress[id].matched).collect();
    matched.push(self.log.len());
    matched.sort_unstable_by(|a, b| b.cmp(a));
    let common = matched[self.majority() - 1];
    if common > self.commit && self.place(common).term == self.term {
        self.commit = common;
    }
}
```

Sort what each machine has, with the most first. With five machines, look at the third: at least three have that much. That's a majority, so it's final. Nearly. The second half of the condition is the trap in this lesson.

And one more rule in the election makes sure that what's final stays:

```rust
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
```

Nobody votes for a candidate whose log is behind their own. A final entry is on a majority of machines. To win, a candidate needs a majority as well. The two majorities share a member, and that one refuses. **So whoever wins has everything that's final.** This is the most beautiful argument in Raft, and all of it hangs on the word "majority".

## Step 5: run what's final

```rust
//! A machine with everything: the log that all agree on, and the data that follows from it.

use crate::kv::Kv;
use crate::node::{Input, Node, Outbox, Reply, Request, Setup, Time};
use crate::raft::{Change, Index, Message, Raft};

pub struct Store {
    pub raft: Raft,
    kv: Kv,
    /// Up to here, the log is in `kv`.
    applied: Index,
}

impl Store {
    fn ask(&mut self, now: Time, request: Request, disk: &mut Vec<Change>, out: &mut Out) {
        if !self.raft.is_leader() {
            let reply = Reply::NotMe(self.raft.leader);
            out.replies.push((request.client, request.number, reply));
            return;
        }
        self.raft.propose(Some(request), disk);
        self.raft.lead(now, out);
    }

    /// Runs what has become final. The leader sends the answers.
    fn apply(&mut self, out: &mut Out) {
        while self.applied < self.raft.commit {
            self.applied += 1;
            let Some(request) = &self.raft.entry(self.applied).request else {
                continue;
            };
            let answer = self.kv.run(&request.command);
            if self.raft.is_leader() {
                let reply = Reply::Done(answer);
                out.replies.push((request.client, request.number, reply));
            }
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
            kv: Kv::default(),
            applied: 0,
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
    }
}
```

The data isn't on the disk at all. After a restart, a machine has its log, but it doesn't know how much of it is final. The next leader tells it, and then it runs everything again from the first entry. That takes longer each day, and in F4.5 we'll do something about it.

## Step 6: rules instead of examples

A test usually says: do this, and expect that. For a world with random trouble, you can't write down what to expect. But you can say what must be true **at every moment, in every world**:

```rust
impl Rules {
    pub fn check(&mut self, sim: &Sim<Store>, world: &str) {
        for (id, store) in sim.nodes() {
            let raft = &store.raft;
            if raft.is_leader() {
                let first = *self.leaders.entry(raft.term).or_insert(id);
                assert_eq!(first, id, "{world}: term {} has two leaders", raft.term);
            }
            let compared = self.compared.entry(id).or_default();
            while *compared < raft.commit {
                *compared += 1;
                let entry = raft.entry(*compared);
                if *compared > self.log.len() {
                    self.log.push(entry.clone());
                }
                let first = &self.log[*compared - 1];
                assert_eq!(first, entry, "{world}: {id} has another entry {compared}");
            }
        }
    }
}
```

And after that, the world is repaired, and it must get going again. A store that does nothing never breaks a rule, but nobody needs it.

The example `worlds` runs as many worlds as you like, a different one on each processor:

```text
$ cargo run --release --example worlds 3 100000
0 of 100000 worlds break a promise (35.6 s)
```

That's more than 23 days of crashes and split networks, in half a minute.

## Break it: safe on a majority, and gone

So let's see whether these rules find anything. We take out one safeguard after the other, and run 1000 worlds with three machines:

| Without | Worlds that break a promise |
|---|---|
| looking for the first real difference (`known`) | 986 |
| the check of the candidate's log | 959 |
| a majority (one machine less is enough) | 748 |

The simulator is good at this. Now the last one. Take out `self.place(common).term == self.term`, so that an entry is final as soon as a majority has it. That sounds right, doesn't it?

```text
$ cargo run --release --example worlds 3 100000
1 of 100000 worlds break a promise (42.1 s)
world 75853: 0 has another entry 116
$ cargo run --release --example worlds 5 100000
1 of 100000 worlds break a promise (78.9 s)
world 51400: what's final must never change
```

**One in 100,000.** If you'd stopped after ten thousand, you'd have called it correct. The paper describes this case in its figure 8. Here it is with three machines:

1. Machine 0 leads in term 1 and writes an entry. It crashes before anybody else gets it.
2. Machine 1 leads in term 2, writes an entry of its own, and crashes as well.
3. Machine 0 is elected again, in term 3, and now sends its old entry to machine 2. **Two of three have it.** Without the check, it's final, and the client hears "done".
4. Machine 0 crashes. Machine 1 returns. Its last entry is from term 2, so its log is *more advanced* than that of machine 2, which ends with term 1. It wins, and overwrites the entry everywhere.

The way out: a leader never declares an **old** entry final. It waits until one of its *own* term is on a majority. Then nobody with an older log can win any more, and everything before it is final as well. So that this doesn't take until the next request, each leader begins with an empty entry of its own. That's the `None` in `Entry`.

When a bug is that rare, chance isn't enough. We know the order, so we play it by hand. That's easy, because a `Raft` is just a value:

```rust
#[test]
fn an_old_entry_is_not_final_just_because_a_majority_has_it() {
    let mut table = Table {
        rafts: (0..3).map(|id| Raft::start(setup(id), &[], 0)).collect(),
        disks: vec![Vec::new(); 3],
        now: 0,
    };
    // Machine 0 leads and takes a request, but it crashes before anybody hears of that.
    table.elect(0, &[0, 1, 2]);
    let request = Request {
        client: 0,
        number: 1,
        command: Command::Get { key: "tea".into() },
    };
    table.rafts[0].propose(Some(request), &mut table.disks[0]);
    // Machine 1 leads, writes its own first entry, and crashes as well.
    table.elect(1, &[1, 2]);
    // Machine 0 leads again, and 2 gets the two old entries. Now a majority has them.
    table.elect(0, &[0, 2]);
    table.lead(0, &[0, 2], 6);
    let final_on_0 = table.rafts[0].commit;
    // Machine 0 is gone. Machine 1 has the more advanced log, so it wins and overwrites them.
    table.elect(1, &[1, 2]);
    table.lead(1, &[1, 2], 12);
    let final_on_1 = table.rafts[1].commit;
    assert!(final_on_1 > 0);
    for index in 1..=final_on_0.min(final_on_1) {
        let (a, b) = (table.rafts[0].entry(index), table.rafts[1].entry(index));
        assert_eq!(a, b, "entry {index} was final on machine 0");
    }
}
```

```text
$ cargo test --release --test figure_8      (without the check)
test an_old_entry_is_not_final_just_because_a_majority_has_it ... FAILED
what's final must never change
```

> [!TIP]
> Random worlds and scenes played by hand belong together. The random ones find what you haven't thought of. The others make sure that a rare thing you *do* know about is tested on every run, and not on every 100,000th.

> [!INTERVIEW]
> *"When does a leader consider an entry committed in Raft?"* "When it's on a majority" is the answer that everybody gives, and it's incomplete. When it's on a majority *and* the leader has written it in its own current term. Entries from earlier terms become final only together with a newer one. If you can also tell the story of figure 8, the interview goes on to another subject.

## Practice

**1.** Take out the empty entry at the start of each leader. No world breaks a promise (0 of 1000). So why is it there?

:::answer
It isn't about safety, but about getting on. Suppose that a leader dies right after its entry has reached everybody. The new leader has it, but may not declare it final, because it's from an old term. If no new request comes, the client waits for ever for something that everybody has. The empty entry is the first one of the new term, and it takes all the others with it.
:::

**2.** Another promise of Raft: a leader never cuts anything off its *own* log. Add it to `Rules`.

:::solution
A new field in `Rules`:

```rust
/// How long each leader's log was at the last look.
lengths: HashMap<Term, usize>,
```

And in `check`:

```rust
if raft.is_leader() {
    let last = self.lengths.insert(raft.term, raft.log.len());
    let has_grown = last.is_none_or(|last| last <= raft.log.len());
    assert!(has_grown, "{world}: leader {id} has cut its own log");
}
```

The term is enough as a key, because there's only one leader in it. 5000 worlds keep this promise.
:::

**3.** During a split with five machines, the leader is on the smaller side, with one other machine. Clients keep sending it requests. What happens to them, now and later?

:::answer
The leader writes them into its log and sends them, but only two of five have them. So nothing is final, and no client hears "done". After half a second, the clients give up and try somebody else, and those on the larger side succeed. When the network is whole again, the old leader sees a higher term and follows. Its own entries are cut off and replaced. Nobody has lost anything that was confirmed.
:::

## The project so far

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
    },
    /// Up to where the two logs are the same, or a guess if they weren't at that place.
    Appended(Result<Index, Index>),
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
            };
            self.role = Role::Leader(vec![guess; self.setup.machines]);
            self.leader = Some(self.setup.id);
            // Entries of earlier leaders are only final once one of this leader's is.
            self.propose(None, disk);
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
        };
        self.send(to, body, out);
    }

    /// An entry is final once a majority has it, **and** it's from this leader's own term.
    /// Everything before it is final then, too.
    fn update_commit(&mut self) {
        let Role::Leader(progress) = &self.role else {
            return;
        };
        let mut matched: Vec<_> = self.others().map(|id| progress[id].matched).collect();
        matched.push(self.log.len());
        matched.sort_unstable_by(|a, b| b.cmp(a));
        let common = matched[self.majority() - 1];
        if common > self.commit && self.place(common).term == self.term {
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
            } => {
                self.role = Role::Follower;
                self.leader = Some(from);
                self.be_patient(now);
                let result = self.accept(previous, entries, commit, disk);
                self.send(from, Body::Appended(result), out);
            }
            Body::Appended(result) => {
                let Role::Leader(progress) = &mut self.role else {
                    return;
                };
                let progress = &mut progress[from];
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

:::solution src/rules.rs
```rust
//! What the machines promise, checked after every single step of a world.

use crate::raft::{Entry, Term};
use crate::sim::{Faults, Sim};
use crate::store::Store;
use std::collections::HashMap;

/// What must be true at any moment, for all machines together.
#[derive(Default)]
pub struct Rules {
    leaders: HashMap<Term, usize>,
    /// The log, as far as anybody has said that it's final.
    log: Vec<Entry>,
    /// Up to where each machine has been compared with it.
    compared: HashMap<usize, usize>,
}

impl Rules {
    pub fn check(&mut self, sim: &Sim<Store>, world: &str) {
        for (id, store) in sim.nodes() {
            let raft = &store.raft;
            if raft.is_leader() {
                let first = *self.leaders.entry(raft.term).or_insert(id);
                assert_eq!(first, id, "{world}: term {} has two leaders", raft.term);
            }
            let compared = self.compared.entry(id).or_default();
            while *compared < raft.commit {
                *compared += 1;
                let entry = raft.entry(*compared);
                if *compared > self.log.len() {
                    self.log.push(entry.clone());
                }
                let first = &self.log[*compared - 1];
                assert_eq!(first, entry, "{world}: {id} has another entry {compared}");
            }
        }
    }
}

/// Lives through one world. It panics when a rule is broken.
pub fn run(seed: u64, machines: usize) {
    let world = format!("world {seed} with {machines} machines");
    let mut sim = Sim::new(seed, machines, 1, Faults::of_world(seed));
    let mut rules = Rules::default();
    sim.run_and_look(20_000, |sim| rules.check(sim, &world));
    sim.heal();
    sim.run_until(sim.now + 3_000);
    let before = sim.history.len();
    sim.run_and_look(sim.now + 2_000, |sim| rules.check(sim, &world));
    assert!(sim.history.len() > before + 10, "{world}: it's stuck");
}
```
:::

:::solution tests/raft.rs
```rust
use ashkeep::rules::run;

#[test]
fn three_machines_agree() {
    (0..300).for_each(|seed| run(seed, 3));
}

#[test]
fn five_machines_agree() {
    (0..300).for_each(|seed| run(seed, 5));
}

#[test]
fn a_single_one_works_as_well() {
    (0..50).for_each(|seed| run(seed, 1));
}
```
:::

:::solution tests/figure_8.rs
```rust
//! The trap from figure 8 of the Raft paper, played by hand with three machines.

use ashkeep::kv::Command;
use ashkeep::node::{Outbox, Request, Setup};
use ashkeep::raft::{Change, Message, Raft};

struct Table {
    rafts: Vec<Raft>,
    disks: Vec<Vec<Change>>,
    now: u64,
}

impl Table {
    /// Delivers these messages, but only between the machines in `on`, and only `rounds` times.
    fn deliver(&mut self, from: usize, out: Outbox<Message>, on: &[usize], rounds: usize) {
        let mut open: Vec<_> = out.messages.into_iter().map(|m| (from, m)).collect();
        for _ in 0..rounds {
            for (from, (to, message)) in std::mem::take(&mut open) {
                if on.contains(&to) {
                    let mut out = Outbox::default();
                    let disk = &mut self.disks[to];
                    self.rafts[to].receive(self.now, from, message, disk, &mut out);
                    open.extend(out.messages.into_iter().map(|m| (to, m)));
                }
            }
        }
    }

    /// This one starts again with what's on its disk, and stands for election until it wins.
    fn elect(&mut self, id: usize, on: &[usize]) {
        self.rafts[id] = Raft::start(setup(id), &self.disks[id], self.now);
        while !self.rafts[id].is_leader() {
            self.now += 1_000;
            let mut out = Outbox::default();
            self.rafts[id].alarm(self.now, &mut self.disks[id], &mut out);
            self.deliver(id, out, on, 2); // the question and the answer
        }
    }

    fn lead(&mut self, id: usize, on: &[usize], rounds: usize) {
        let mut out = Outbox::default();
        self.rafts[id].lead(self.now, &mut out);
        self.deliver(id, out, on, rounds);
    }
}

fn setup(id: usize) -> Setup {
    Setup {
        id,
        machines: 3,
        seed: id as u64,
        at_once: 1,
    }
}

#[test]
fn an_old_entry_is_not_final_just_because_a_majority_has_it() {
    let mut table = Table {
        rafts: (0..3).map(|id| Raft::start(setup(id), &[], 0)).collect(),
        disks: vec![Vec::new(); 3],
        now: 0,
    };
    // Machine 0 leads and takes a request, but it crashes before anybody hears of that.
    table.elect(0, &[0, 1, 2]);
    let request = Request {
        client: 0,
        number: 1,
        command: Command::Get { key: "tea".into() },
    };
    table.rafts[0].propose(Some(request), &mut table.disks[0]);
    // Machine 1 leads, writes its own first entry, and crashes as well.
    table.elect(1, &[1, 2]);
    // Machine 0 leads again, and 2 gets the two old entries. Now a majority has them.
    table.elect(0, &[0, 2]);
    table.lead(0, &[0, 2], 6);
    let final_on_0 = table.rafts[0].commit;
    // Machine 0 is gone. Machine 1 has the more advanced log, so it wins and overwrites them.
    table.elect(1, &[1, 2]);
    table.lead(1, &[1, 2], 12);
    let final_on_1 = table.rafts[1].commit;
    assert!(final_on_1 > 0);
    for index in 1..=final_on_0.min(final_on_1) {
        let (a, b) = (table.rafts[0].entry(index), table.rafts[1].entry(index));
        assert_eq!(a, b, "entry {index} was final on machine 0");
    }
}
```
:::

:::solution examples/worlds.rs
```rust
//! Searches many worlds for a broken promise: worlds MACHINES COUNT

use ashkeep::rules::run;
use std::panic;
use std::sync::atomic::{AtomicU64, Ordering};
use std::thread;
use std::time::Instant;

fn main() {
    let numbers: Vec<u64> = std::env::args()
        .skip(1)
        .map(|text| text.parse().expect("a number"))
        .collect();
    let (machines, count) = (numbers[0] as usize, numbers[1]);
    let start = Instant::now();
    let next = AtomicU64::new(0);
    let cores = thread::available_parallelism().map_or(1, |n| n.get());
    panic::set_hook(Box::new(|_| {})); // the summary below is enough
    let mut broken: Vec<(u64, String)> = thread::scope(|scope| {
        let work = || {
            let mut found = Vec::new();
            loop {
                let seed = next.fetch_add(1, Ordering::Relaxed);
                if seed >= count {
                    return found;
                }
                if let Err(panic) = panic::catch_unwind(|| run(seed, machines)) {
                    let text = panic.downcast_ref::<String>().cloned();
                    let short = || panic.downcast_ref::<&str>().map(|text| text.to_string());
                    found.push((seed, text.or_else(short).unwrap_or_default()));
                }
            }
        };
        let threads: Vec<_> = (0..cores).map(|_| scope.spawn(work)).collect();
        threads
            .into_iter()
            .flat_map(|t| t.join().unwrap())
            .collect()
    });
    broken.sort();
    println!(
        "{} of {count} worlds break a promise ({:.1} s)",
        broken.len(),
        start.elapsed().as_secs_f64()
    );
    if let Some((seed, text)) = broken.first() {
        println!("world {seed}: {text}");
    }
}
```
:::

:::solution examples/logs.rs
```rust
//! Shows three logs at the moment when they differ, and again when everything works.

use ashkeep::sim::{Faults, Sim};
use ashkeep::store::Store;

/// The ends of the logs, beginning with the last entry that's final everywhere.
fn show(sim: &Sim<Store>) {
    println!("{} ms", sim.now);
    let rafts: Vec<_> = sim.nodes().map(|(id, store)| (id, &store.raft)).collect();
    let first = rafts.iter().map(|(_, raft)| raft.commit).min().unwrap_or(1);
    for (id, raft) in rafts {
        let sign = if raft.is_leader() { '*' } else { ' ' };
        let mut line = format!("  {id}{sign} {first}:");
        for (index, entry) in raft.log.iter().enumerate().skip(first - 1) {
            let sign = if index + 1 == raft.commit { "|" } else { "" };
            line += &format!(" {}{sign}", entry.term);
        }
        println!("{line}");
    }
}

/// Is there a place at which two machines have something else?
fn differ(sim: &Sim<Store>) -> bool {
    let logs: Vec<_> = sim.nodes().map(|(_, store)| &store.raft.log).collect();
    let pair = |a: &[_], b: &[_]| a.iter().zip(b).any(|(a, b)| a != b);
    logs.len() == 3 && (0..3).any(|i| pair(logs[i], logs[(i + 1) % 3]))
}

fn main() {
    for seed in 0.. {
        let mut sim: Sim<Store> = Sim::new(seed, 3, 1, Faults::of_world(seed));
        while sim.now < 3_000 && !differ(&sim) {
            sim.run_until(sim.now + 1);
        }
        if differ(&sim) {
            println!("world {seed}: * leads, | final up to here");
            show(&sim);
            sim.heal();
            sim.run_until(sim.now + 200);
            show(&sim);
            return;
        }
    }
}
```
:::

:::solution Changes in the other files
`src/lib.rs` gets `pub mod rules;` and `pub mod store;`. `tests/election.rs` and `examples/first_leader.rs` can go, because `Rules` checks the leaders as well.

`Setup` in `src/node.rs` and `Faults` in `src/sim.rs` both get a field `at_once`. In `Faults::NONE` it's 100, and in `of_world`:

```rust
at_once: random.within(1..10) as usize,
```

Small messages mean many moments in which something can go wrong. `switch_on` hands the value from one to the other.
:::

## Self-check

> [!CHECK]
> - Why is it enough to compare one entry to know that the whole log before it is equal?
> - What's the difference between `next` and `matched`?
> - Why does a new leader have everything that's final?
> - Why isn't "a majority has it" enough for an old entry?

## Checkpoint

All machines have the same log, and what's final stays final. Is the store correct now? The machines agree, but nobody has asked the *clients* yet. In [F4.4](/tracks/rust-full-scale/f4-4-find-the-lie), we do, and nearly every world contains a lie.
