---
title: Strings and text
group: Language
summary: String versus &str, building and slicing strings, UTF-8 and chars, splitting, searching, trimming, parsing, formatting, and OsString and Path for file names.
---
## String and &str

| | `String` | `&str` |
|---|---|---|
| owns its bytes | yes (heap) | no, it borrows |
| can grow | yes | no |
| literal `"hi"` is | | `&'static str` |
| take as a parameter | rarely | **usually** |
| return from a function | when you build new text | when you return part of an input |

Both are always valid **UTF-8**. A `&String` turns into `&str` automatically (deref coercion), so a function taking `&str` accepts both.

## Building

```rust
let mut s = String::new();
s.push_str("Hello");
s.push(',');
s += " world";
let name = "Ada";
let greeting = format!("{s}, from {name}!");
let parts = ["a", "b", "c"].join("-");      // "a-b-c"
let repeated = "ab".repeat(3);             // "ababab"
let mut with_cap = String::with_capacity(64);
with_cap.extend(['x', 'y']);
println!("{greeting} {parts} {repeated} {with_cap}");
```

## Inspecting and searching

```rust
let line = "  ERROR [disk] /dev/sda1 is 97% full  ";
let t = line.trim();
println!("{}", t.starts_with("ERROR"));
println!("{}", t.contains("disk"));
println!("{:?}", t.find('['));               // Some(6): a byte index
println!("{}", t.to_lowercase());
println!("{}", t.replace("ERROR", "WARN"));
println!("{:?}", t.strip_prefix("ERROR ")); // Some("[disk] …")
println!("{}", t.len());                     // bytes, not characters
println!("{}", "naïve".chars().count());     // 5 characters, 6 bytes
println!("{}", "abc".eq_ignore_ascii_case("ABC"));
```

## Splitting

```rust
let csv = "name,age,city";
let fields: Vec<&str> = csv.split(',').collect();
let (key, value) = "port=8080".split_once('=').unwrap();
let words: Vec<&str> = "  many   spaces here ".split_whitespace().collect();
let lines = "one\ntwo\r\nthree".lines().count();          // handles \r\n
let first_two: Vec<&str> = "a:b:c:d".splitn(3, ':').collect(); // ["a", "b", "c:d"]
let tokens: Vec<&str> = "x1,y2;z3".split([',', ';']).collect();
println!("{fields:?} {key} {value} {words:?} {lines} {first_two:?} {tokens:?}");
```

## UTF-8, chars and slicing

A `&str` is UTF-8 bytes, so a character can take 1 to 4 bytes. You **can't index** a string with `s[0]`, and slicing with byte ranges panics if a range cuts a character in half:

```rust
let word = "café";
println!("{}", word.len());               // 5 bytes
let first = word.chars().next();          // Some('c')
let last_char = word.chars().last();      // Some('é')
let prefix = &word[..3];                  // "caf": OK, byte 3 is a boundary
let safe = word.get(..4);                 // None: byte 4 is inside 'é' (no panic)
let reversed: String = word.chars().rev().collect();
for (i, c) in word.char_indices() { print!("{i}:{c} "); }
println!("\n{first:?} {last_char:?} {prefix} {safe:?} {reversed}");
let bytes = word.as_bytes();              // &[u8]
println!("{}", bytes[0]);                 // 99
```

> [!TIP]
> For user-visible "characters" (emoji with skin tones, letters with accents built from two code points) use the `unicode-segmentation` crate's graphemes. For ASCII-only data (logs, hex, protocol text), working with bytes is fastest.

## Parsing

```rust
let n: i32 = "-17".parse().unwrap();
let f = "2.5".parse::<f64>().unwrap();
let bad = "12a".parse::<u8>();            // Err(ParseIntError { kind: InvalidDigit })
let hex = u32::from_str_radix("ff", 16).unwrap();
let ok = "true".parse::<bool>().unwrap();
println!("{n} {f} {bad:?} {hex} {ok}");
```

To parse into your own type, implement `FromStr` (see [traits](/rust-reference/traits-and-generics)).

## Formatting

```rust
let item = "coffee";
let price = 3.5;
let qty = 12;
println!("{item:<10}|{price:>8.2}|{qty:^6}|");   // align and precision
println!("{:08.3} {:+} {:e}", price, qty, 1234.5);
println!("{:#x} {:#b} {:#o}", 255, 5, 8);        // 0xff 0b101 0o10
let width = 12;
println!("[{item:>width$}]");                   // width from a variable
println!("{:?} {:#?}", ("tuple", 1), vec![1, 2]);
```

## Raw strings and escapes

| Write | For |
|---|---|
| `"line\n\ttab \"quoted\" \\ \u{1F980}"` | escapes |
| `r"C:\Users\ada"` | raw: no escapes, handy for regexes and Windows paths |
| `r#"He said "hi""#` | raw with quotes inside |
| `b"bytes"` | a `&[u8; 5]` byte string |
| `c"text"` | a C string (`&CStr`) for FFI |

## File names: OsString and Path

File names on disk aren't always valid UTF-8, so `std::path::Path` and `std::ffi::OsStr` hold them. Convert at the edges:

```rust
use std::path::Path;

let p = Path::new("/var/log/syslog.1");
let name = p.file_name().and_then(|n| n.to_str()).unwrap_or("?");
let shown = p.display();                 // for printing, replacing bad bytes
let ext = p.extension().map(|e| e.to_string_lossy().into_owned());
println!("{name} {shown} {ext:?}");
```
