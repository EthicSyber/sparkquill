---
title: serde
group: Crates
summary: Turn structs into JSON, TOML or CSV and back with derive, rename and default fields, handle enums and unknown data, and read config files.
---
```toml
[dependencies]
serde = { version = "1", features = ["derive"] }
serde_json = "1"
toml = "1"
```

## Derive once, use any format

```rust
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize, PartialEq)]
struct Task {
    id: u32,
    title: String,
    done: bool,
    tags: Vec<String>,
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let task = Task { id: 1, title: "Write docs".into(), done: false, tags: vec!["rust".into()] };
    let json = serde_json::to_string_pretty(&task)?;
    println!("{json}");
    let back: Task = serde_json::from_str(&json)?;
    assert_eq!(back, task);
    let list: Vec<Task> = serde_json::from_str(r#"[{"id":2,"title":"Ship","done":true,"tags":[]}]"#)?;
    println!("{:?}", list[0].title);
    Ok(())
}
```

## Field attributes

```rust
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]          // userName in JSON, user_name in Rust
struct Profile {
    user_name: String,
    #[serde(default)]                        // missing in the input → Default (0)
    login_count: u32,
    #[serde(rename = "e-mail")]
    email: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    bio: Option<String>,                     // Option fields may be missing or null
    #[serde(skip)]                           // never read or written
    cached: bool,
}

let p: Profile = serde_json::from_str(r#"{"userName":"ada","e-mail":"ada@example.com"}"#)?;
println!("{p:?}");
println!("{}", serde_json::to_string(&p)?); // {"userName":"ada","loginCount":0,"e-mail":"ada@example.com"}
```

| Attribute | Does |
|---|---|
| `#[serde(rename_all = "camelCase")]` | on the struct: rename every field (`snake_case`, `kebab-case`, `SCREAMING_SNAKE_CASE`…) |
| `#[serde(rename = "x")]` | one field's name in the data |
| `#[serde(default)]` / `default = "path"` | use a default when missing |
| `#[serde(skip_serializing_if = "…")]` | leave out when empty |
| `#[serde(alias = "old_name")]` | also accept another name when reading |
| `#[serde(deny_unknown_fields)]` | on the struct: reject typos in config files |
| `#[serde(flatten)]` | merge a nested struct's fields into this level |
| `#[serde(with = "module")]` | custom code for one field |

## Enums

```rust
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
#[serde(tag = "type", rename_all = "lowercase")] // internally tagged: {"type":"email",…}
enum Notify {
    Email { to: String },
    Webhook { url: String, retries: u8 },
    Off,
}

let rules: Vec<Notify> = serde_json::from_str(
    r#"[{"type":"email","to":"ops@example.com"},{"type":"webhook","url":"https://hooks.example.com/x","retries":3},{"type":"off"}]"#,
)?;
println!("{rules:?}");
```

## Untyped JSON

When the shape isn't known, use `serde_json::Value` and the `json!` macro:

```rust
use serde_json::{json, Value};

let v: Value = serde_json::from_str(r#"{"name":"crab","stats":{"legs":10}}"#)?;
let legs = v["stats"]["legs"].as_u64();                 // Some(10); missing keys give Value::Null
let body = json!({ "query": "rust", "page": 1, "tags": ["cli", "web"] });
println!("{legs:?} {body}");
```

## A TOML config file

```rust
use serde::Deserialize;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Config {
    name: String,
    #[serde(default = "default_port")]
    port: u16,
    watch: Vec<String>,
}

fn default_port() -> u16 { 8080 }

let text = r#"
name = "monitor"
watch = ["/var/log/auth.log", "/var/log/syslog"]
"#;
let cfg: Config = toml::from_str(text)?;
println!("{cfg:?}");
let typo = toml::from_str::<Config>("name = \"x\"\nwach = []\nwatch = []");
println!("{}", typo.unwrap_err().message()); // unknown field `wach`, expected one of …
```

The same structs work with **csv** (`csv::Reader::deserialize`), **serde_yaml**-style crates, MessagePack and more: that's the point of serde.
