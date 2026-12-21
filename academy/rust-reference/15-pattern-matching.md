---
title: Pattern matching
group: Language
summary: match, if let, let-else, while let, guards, ranges, bindings with @, destructuring structs, enums, tuples and slices.
---
## match

`match` compares a value against patterns from top to bottom and runs the first arm that fits. It must be **exhaustive**: every possible value must be covered, which is why adding an enum variant makes the compiler point at every `match` you need to update.

```rust
fn http_class(code: u16) -> &'static str {
    match code {
        100..=199 => "informational",
        200 | 204 => "success",
        201..=299 => "other success",
        300..=399 => "redirect",
        400 | 401 | 403 | 404 => "common client error",
        400..=499 => "client error",
        500..=599 => "server error",
        _ => "unknown", // _ matches anything
    }
}
println!("{} {}", http_class(404), http_class(503));
```

## Patterns you can use

| Pattern | Matches |
|---|---|
| `42`, `'a'`, `"text"`, `true` | a literal |
| `x` | anything, and binds it to `x` |
| `_` | anything, and ignores it |
| `1..=9`, `'a'..='z'` | an inclusive range |
| `A \| B` | either |
| `(a, _, c)` | a tuple, by position |
| `Point { x, y: 0 }` | a struct with `y == 0`, binding `x` |
| `Point { x, .. }` | a struct, ignoring other fields |
| `Some(n)`, `Err(e)` | an enum variant, binding its data |
| `[first, .., last]` | a slice with at least two items |
| `[x]`, `[]` | a slice with exactly one / zero items |
| `n @ 1..=9` | a range, and binds the value to `n` |
| `&x` | a reference, binding the value behind it |
| `ref x` / `ref mut x` | binds by reference instead of moving (rarely needed now) |

## Guards

Add `if` after a pattern for an extra condition:

```rust
fn classify(point: (i32, i32)) -> String {
    match point {
        (0, 0) => "origin".into(),
        (x, 0) | (0, x) => format!("on an axis at {x}"),
        (x, y) if x == y => "on the diagonal".into(),
        (x, y) if x < 0 || y < 0 => "outside the first quadrant".into(),
        _ => "somewhere else".into(),
    }
}
println!("{} | {} | {}", classify((0, 5)), classify((3, 3)), classify((-1, 2)));
```

Since Rust 1.95, a guard can also be an `if let`:

```rust
fn port(arg: Option<&str>) -> u16 {
    match arg {
        Some(s) if let Ok(n) = s.parse::<u16>() => n,
        Some(_) => 0,
        None => 8080,
    }
}
println!("{} {} {}", port(Some("3000")), port(Some("x")), port(None));
```

## Destructuring

```rust
struct Point { x: i32, y: i32 }
enum Event { Click { at: Point, button: u8 }, Key(char), Resize(u32, u32) }

fn handle(e: &Event) {
    match e {
        Event::Click { at: Point { x, y }, button: 1 } => println!("left click at {x},{y}"),
        Event::Click { button, .. } => println!("button {button}"),
        Event::Key(c @ ('a'..='z' | 'A'..='Z')) => println!("letter {c}"),
        Event::Key(c) => println!("other key {c:?}"),
        Event::Resize(w, h) => println!("{w}x{h}"),
    }
}

fn main() {
    handle(&Event::Click { at: Point { x: 3, y: 4 }, button: 1 });
    handle(&Event::Key('q'));
    let Point { x, y } = Point { x: 1, y: 2 }; // destructuring let
    let (a, b) = (x + 1, y + 1);
    println!("{a} {b}");
}
```

Slices:

```rust
fn summary(words: &[&str]) -> String {
    match words {
        [] => "nothing".into(),
        [one] => format!("just {one}"),
        [first, second] => format!("{first} and {second}"),
        [first, .., last] => format!("{first} … {last} ({} words)", words.len()),
    }
}
println!("{}", summary(&["red", "green", "blue", "gold"]));
```

## Shorter forms

```rust
let config: Option<u32> = Some(4);

if let Some(threads) = config {             // one pattern; else is optional
    println!("using {threads} threads");
} else {
    println!("default threads");
}

let Some(threads) = config else {            // let-else: bind, or leave
    panic!("threads not set");
};

let mut stack = vec![1, 2, 3];
while let Some(top) = stack.pop() {          // loop while the pattern matches
    print!("{top} ");
}

let is_small = matches!(threads, 1..=4);     // a bool from a pattern
println!("{is_small}");
```

> [!TIP]
> Avoid `_ =>` on your own enums when you can. Listing every variant means the compiler tells you about each `match` to update when you add a new variant.
