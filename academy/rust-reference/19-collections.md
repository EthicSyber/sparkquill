---
title: Collections
group: Language
summary: Vec, VecDeque, HashMap and the entry API, BTreeMap, HashSet and BTreeSet, BinaryHeap, and which one to pick.
---
## Which collection?

| Need | Use |
|---|---|
| a list that grows | `Vec<T>` |
| a queue, add/remove at both ends | `VecDeque<T>` |
| look up by key, any order | `HashMap<K, V>` |
| look up by key, sorted by key | `BTreeMap<K, V>` |
| unique items | `HashSet<T>` / `BTreeSet<T>` (sorted) |
| always take the largest (or smallest) next | `BinaryHeap<T>` |
| fixed number of items | an array `[T; N]` |

All of them live in `std::collections` except `Vec`, which is in the prelude.

## Vec

```rust
let mut v: Vec<i32> = Vec::new();
v.push(3);
v.extend([1, 4, 1, 5]);
let mut w = vec![0; 3];              // [0, 0, 0]
w.insert(1, 9);                      // [0, 9, 0, 0]
let last = v.pop();                  // Some(5)
let third = v.get(2).copied();       // Some(4); v[2] would panic if out of range
v.sort();                            // [1, 1, 3, 4]
v.dedup();                           // [1, 3, 4]
v.retain(|&x| x != 3);               // [1, 4]
let has_four = v.contains(&4);
v.sort_by(|a, b| b.cmp(a));          // descending
let pos = v.binary_search_by(|x| 4.cmp(x)); // on sorted data
v.truncate(1);
println!("{v:?} {w:?} {last:?} {third:?} {has_four} {pos:?} len {}", v.len());
```

Sorting structs by a field:

```rust
#[derive(Debug)]
struct Player { name: String, score: u32 }

let mut players = vec![
    Player { name: "ada".into(), score: 90 },
    Player { name: "bob".into(), score: 75 },
    Player { name: "cy".into(), score: 90 },
];
players.sort_by(|a, b| b.score.cmp(&a.score).then_with(|| a.name.cmp(&b.name))); // score desc, then name
players.sort_by_key(|p| std::cmp::Reverse(p.score)); // stable: keeps the name order for ties
println!("{:?}", players.iter().map(|p| &p.name).collect::<Vec<_>>());
```

> [!NOTE]
> Floats don't implement `Ord` (because of `NaN`), so `v.sort()` won't compile on `Vec<f64>`. Use `v.sort_by(|a, b| a.total_cmp(b))`.

## HashMap and the entry API

```rust
use std::collections::HashMap;

let mut stock: HashMap<String, u32> = HashMap::new();
stock.insert("apples".to_string(), 3);
stock.insert("pears".to_string(), 0);

if let Some(n) = stock.get_mut("apples") { *n += 2; }
let pears = stock.get("pears").copied().unwrap_or(0);
stock.remove("pears");

// count words with entry: insert a default the first time, then update
let mut counts: HashMap<&str, usize> = HashMap::new();
for word in "the cat and the hat and the bat".split_whitespace() {
    *counts.entry(word).or_insert(0) += 1;
}

// group items under a key
let mut by_len: HashMap<usize, Vec<&str>> = HashMap::new();
for w in ["ox", "cat", "dog", "emu", "hi"] {
    by_len.entry(w.len()).or_default().push(w);
}

let mut sorted: Vec<_> = counts.iter().collect();
sorted.sort_by(|a, b| b.1.cmp(a.1).then(a.0.cmp(b.0)));
println!("{stock:?} {pears} {sorted:?} {:?}", by_len.get(&3));
```

A `HashMap` doesn't keep any order. When you print or compare output, either sort first or use a `BTreeMap`, which iterates in key order.

## Sets

```rust
use std::collections::{BTreeSet, HashSet};

let admins: HashSet<&str> = ["ada", "grace"].into_iter().collect();
let online: HashSet<&str> = ["grace", "linus"].into_iter().collect();
let both: BTreeSet<_> = admins.intersection(&online).collect();
let either: BTreeSet<_> = admins.union(&online).collect();
let only_admins: BTreeSet<_> = admins.difference(&online).collect();
let mut seen = HashSet::new();
let first_time = seen.insert("ada");  // true; false if it was already there
println!("{both:?} {either:?} {only_admins:?} {first_time}");
```

## VecDeque and BinaryHeap

```rust
use std::cmp::Reverse;
use std::collections::{BinaryHeap, VecDeque};

let mut queue = VecDeque::from(["job1", "job2"]);
queue.push_back("job3");
queue.push_front("urgent");
while let Some(job) = queue.pop_front() { print!("{job} "); }
println!();

let mut heap = BinaryHeap::new(); // a max-heap
heap.extend([5, 1, 8, 3]);
println!("{:?}", heap.pop()); // Some(8)
let mut min_heap = BinaryHeap::new();
for n in [5, 1, 8] { min_heap.push(Reverse(n)); } // Reverse turns it into a min-heap
println!("{:?}", min_heap.pop().map(|Reverse(n)| n)); // Some(1)
```

## Costs at a glance

| Operation | `Vec` | `VecDeque` | `HashMap` | `BTreeMap` |
|---|---|---|---|---|
| get by index / key | O(1) | O(1) | O(1) average | O(log n) |
| push at end | O(1) amortised | O(1) | | |
| push at front | O(n) | O(1) | | |
| insert / remove by key | | | O(1) average | O(log n) |
| iterate in order | yes | yes | no order | sorted by key |

Pre-size with `Vec::with_capacity(n)` or `HashMap::with_capacity(n)` when you know roughly how many items are coming.
