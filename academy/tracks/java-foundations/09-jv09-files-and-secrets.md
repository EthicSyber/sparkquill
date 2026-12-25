---
title: "JV9: Files, paths and secrets"
group: "Part 2: Real tools"
summary: Read and write files safely, stop a file name from climbing out of its folder, and keep passwords out of your code.
decks: [java]
---
## What you'll build

`notes`, a small box of notes that never touches a file outside its folder:

```text
$ java Notes.java save shopping "bread, tea"
Saved.
```

```text
$ java Notes.java read shopping
bread, tea
```

```text
$ java Notes.java read ../../secret
a name has 1 to 40 characters: a to z, 0 to 9 and -
```

## What you'll learn

- `Path` and `Files`
- `try` with resources, which closes files for you
- Write a file so that it's never half written
- Secrets from the environment
- **Secure habit 10:** a name from outside is never a path

## Paths and files

A `Path` is the address of a file. Making one doesn't touch the disk:

```java
Path folder = Path.of("reports");
Path file = folder.resolve("2027").resolve("january.txt");
IO.println(file);
IO.println(file.getFileName());
IO.println(file.getParent());
```

```text
reports/2027/january.txt
january.txt
reports/2027
```

`resolve` puts the pieces together with the right separator for your system. `Files` does the work:

```java
void main() throws IOException {
    Path file = Files.createTempFile("demo", ".txt");
    Files.writeString(file, "one\ntwo\n");
    Files.writeString(file, "three\n", StandardOpenOption.APPEND);
    for (String line : Files.readAllLines(file)) {
        IO.println(line);
    }
    IO.println(Files.size(file) + " bytes");
    Files.delete(file);
}
```

```text
one
two
three
14 bytes
```

Files can always fail, so these methods throw the checked `IOException` from JV8. In a small program, `main` may simply pass it on.

`readString` and `readAllLines` load the **whole** file into memory. That's fine for your own small files. For a file from a stranger, remember habit 8: decide how much you'll read.

## Close what you open

For larger files you open a stream of data and read piece by piece. Each open file uses something the system has only so many of. A `try` with round brackets closes it, whatever happens:

```java
try (BufferedReader in = Files.newBufferedReader(file)) {
    String line;
    while ((line = in.readLine()) != null) {
        IO.println(line);
    }
}
```

This is called **try-with-resources**. Everything you open between the round brackets is closed at the end, also when an exception flies through. A program that forgets it works all morning, and stops at noon with "Too many open files".

## Break it: the name that climbs

A program shows notes from a folder. The name comes from a stranger:

```java
void main() throws IOException {
    Path folder = Path.of("notes");
    String name = IO.readln("Which note? ");
    IO.println(Files.readString(folder.resolve(name)));
}
```

```text
$ java Naive.java
Which note? today.txt
bread
```

```text
$ java Naive.java
Which note? ../secret.txt
db password: hunter2
```

`..` means "one folder up". With enough of them, a stranger reads any file that your program can read: settings, keys, the list of users. This is **path traversal**, and it's among the most common holes in web servers. There's a second way in:

```java
Path folder = Path.of("/srv/notes");
IO.println(folder.resolve("today.txt"));
IO.println(folder.resolve("/etc/passwd"));
IO.println(folder.resolve("../../etc/passwd").normalize());
```

```text
/srv/notes/today.txt
/etc/passwd
/etc/passwd
```

When you `resolve` an address that starts at the top, the folder is simply forgotten.

## Secure habit 10: a name from outside is never a path

> [!TIP]
> Let outsiders choose a **name**, with an allow list as in JV2. Your program makes the path from it, and then checks that the result is where it should be.

Two layers, because each can fail. Somebody may loosen the pattern next year to allow dots, and then the second check still holds.

## Build notes

```java
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;

/** Keeps notes as files in one folder, and never touches anything outside it. */
public class NoteBox {
    public static final int MAX_BYTES = 10_000;

    private final Path folder;

    public NoteBox(Path folder) throws IOException {
        Files.createDirectories(folder);
        this.folder = folder.toRealPath();
    }

    public void save(String name, String text) throws IOException {
        Path target = fileFor(name);
        byte[] bytes = text.getBytes(StandardCharsets.UTF_8);
        if (bytes.length > MAX_BYTES) {
            throw new IllegalArgumentException("a note has at most " + MAX_BYTES + " bytes");
        }
        Path draft = Files.createTempFile(folder, "draft-", ".tmp");
        try {
            Files.write(draft, bytes);
            Files.move(draft, target, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
        } finally {
            Files.deleteIfExists(draft);
        }
    }

    public String read(String name) throws IOException {
        Path file = fileFor(name);
        if (!Files.isRegularFile(file, LinkOption.NOFOLLOW_LINKS)) {
            throw new NoSuchFileException(name);
        }
        try (InputStream in = Files.newInputStream(file, LinkOption.NOFOLLOW_LINKS)) {
            byte[] bytes = in.readNBytes(MAX_BYTES + 1);
            if (bytes.length > MAX_BYTES) {
                throw new IOException("the note is too large");
            }
            return new String(bytes, StandardCharsets.UTF_8);
        }
    }

    private Path fileFor(String name) {
        if (!name.matches("[a-z0-9][a-z0-9-]{0,39}")) {
            throw new IllegalArgumentException("a name has 1 to 40 characters: a to z, 0 to 9 and -");
        }
        Path file = folder.resolve(name + ".txt").normalize();
        if (!file.getParent().equals(folder)) {
            throw new IllegalArgumentException("outside the folder");
        }
        return file;
    }
}
```

There's a reason behind each line:

- **`toRealPath()`** gives the true address of the folder, without `..` and without links. That's the one to compare with.
- **`fileFor`** has the two layers: the allow list, and then `normalize()` with a look at the parent folder. Compare paths with `equals` or `Path.startsWith`, never as text: `/srv/notes-old` starts with the *text* `/srv/notes` too.
- **`NOFOLLOW_LINKS`**: a **symbolic link** is a file that points to another one. Someone who can place a link in the folder could point it at any file, and the name would look innocent. So links aren't followed.
- **`readNBytes(MAX_BYTES + 1)`** reads at most one byte more than allowed. If that one byte comes, the file is too large. This is better than asking for the size first, because the file could grow between asking and reading.
- **`save` writes a draft and then moves it.** If the power fails while you write, only the draft is broken. `ATOMIC_MOVE` swaps the whole file in one step, so a reader sees the old note or the new one, never half of one.
- **`finally`** clears the draft away if something failed.
- **`createTempFile`** makes a file with a name nobody can guess, which only your user can read on Linux and macOS.

And the program around it:

```java
void main(String[] args) throws IOException {
    NoteBox box = new NoteBox(Path.of("notes"));
    try {
        if (args.length == 3 && args[0].equals("save")) {
            box.save(args[1], args[2]);
            IO.println("Saved.");
        } else if (args.length == 2 && args[0].equals("read")) {
            IO.println(box.read(args[1]));
        } else {
            IO.println("Usage: java Notes.java save NAME TEXT | read NAME");
        }
    } catch (IllegalArgumentException e) {
        IO.println(e.getMessage());
    } catch (NoSuchFileException e) {
        IO.println("There's no such note.");
    }
}
```

## Check it

```java
void check(boolean ok, String what) {
    IO.println((ok ? "ok    " : "WRONG ") + what);
}

boolean refused(NoteBox box, String name) throws IOException {
    try {
        box.read(name);
        return false;
    } catch (IllegalArgumentException | NoSuchFileException e) {
        return true;
    }
}

void main() throws IOException {
    Path place = Files.createTempDirectory("notecheck");
    Files.writeString(place.resolve("secret.txt"), "the key is 4711");
    NoteBox box = new NoteBox(place.resolve("notes"));

    box.save("shopping", "bread, tea");
    box.save("shopping", "bread, tea, milk");
    check(box.read("shopping").equals("bread, tea, milk"), "saves, replaces and reads");
    check(refused(box, "nothing-here"), "says no to a missing note");

    for (String bad : List.of("../secret", "/etc/passwd", "..", "", "a/b", "a\\b", "secret.txt\0")) {
        check(refused(box, bad), "refuses " + bad.replace("\0", "\\0"));
    }

    Files.createSymbolicLink(place.resolve("notes/link.txt"), place.resolve("secret.txt"));
    check(refused(box, "link"), "doesn't follow a link out of the folder");

    try (Stream<Path> left = Files.list(place.resolve("notes"))) {
        check(left.noneMatch(p -> p.toString().endsWith(".tmp")), "leaves no drafts behind");
    }
}
```

```text
$ java NoteCheck.java
ok    saves, replaces and reads
ok    says no to a missing note
ok    refuses ../secret
ok    refuses /etc/passwd
ok    refuses ..
ok    refuses 
ok    refuses a/b
ok    refuses a\b
ok    refuses secret.txt\0
ok    doesn't follow a link out of the folder
ok    leaves no drafts behind
```

> [!NOTE]
> On Windows, making the symbolic link needs developer mode or administrator rights. Leave those two lines out if they fail.

## Secrets don't live in code

A password in the source code is known to everybody who gets the code, and Git keeps it even after you've deleted the line. Whoever finds it in a public repository can use it within minutes, because programs search for such things all day.

Read secrets from outside. The simplest way is an **environment variable**:

```java
void main() {
    String token = System.getenv("NOTES_TOKEN");
    if (token == null || token.length() < 20) {
        System.err.println("Please set NOTES_TOKEN (at least 20 characters).");
        System.exit(1);
    }
    IO.println("Token found, " + token.length() + " characters.");
}
```

```text
$ java Token.java
Please set NOTES_TOKEN (at least 20 characters).
```

```text
$ NOTES_TOKEN=example-example-example java Token.java
Token found, 23 characters.
```

(In PowerShell: `$env:NOTES_TOKEN = "..."`, then `java Token.java`.)

Four rules that go with it:

1. **Stop at the start** if a secret is missing. Don't fall back to a built-in one: that's the password every attacker tries first.
2. **Never print it.** Its length is enough to see that it arrived.
3. If you keep secrets in a file, put its name in `.gitignore` **before** you create it, and allow only yourself to read it.
4. **Leaked means used up.** If a secret was in Git or in a log for a moment, replace it. Deleting it doesn't make it secret again.

To ask a person for a password, use `System.console().readPassword("Password: ")`. It doesn't show what is typed.

## Practice

**1.** Add `list` to `notes`: print the names of all notes, sorted, without `.txt`.

:::hint
`Files.list(folder)` gives a stream that has to be closed. `Files.newDirectoryStream(folder, "*.txt")` works in a `for`.
:::

:::solution
A method for `NoteBox`:

```java
public List<String> names() throws IOException {
    List<String> names = new ArrayList<>();
    try (DirectoryStream<Path> files = Files.newDirectoryStream(folder, "*.txt")) {
        for (Path file : files) {
            String name = file.getFileName().toString();
            names.add(name.substring(0, name.length() - 4));
        }
    }
    Collections.sort(names);
    return List.copyOf(names);
}
```

The folder is opened, so it goes into the round brackets like any file.
:::

**2.** A colleague suggests: "Just remove `../` from the name." Find a name that beats this.

:::solution
```java
String name = "....//secret.txt";
IO.println(name.replace("../", ""));
```

```text
../secret.txt
```

Taking out the middle puts a new `../` together. Don't repair bad input. Refuse it.
:::

**3.** Two people save the same note at the same moment. What can happen with `NoteBox`, and what can't?

:::answer
One of the two notes wins and the other is lost, without a message. What can't happen is a mixture of both, because each is moved into place in one step. To notice the lost one, you'd have to check whether the file changed since it was read. Databases help with that (JV13).
:::

## Quick reference

| Task | How |
|---|---|
| Put a path together | `folder.resolve("name.txt")` |
| Read, write a small file | `Files.readString(p)`, `Files.writeString(p, text)` |
| Close it for sure | `try (var in = Files.newInputStream(p)) { }` |
| Remove `..` | `p.normalize()` |
| True address | `p.toRealPath()` |
| Is it inside? | `p.startsWith(folder)`, with both normalized |
| Swap in one step | `Files.move(a, b, ATOMIC_MOVE)` |
| A secret | `System.getenv("NAME")`, stop if it's `null` |

## Self-check

**Q1.** Why isn't it enough to check that a name doesn't contain `..`?

:::answer
A name like `/etc/passwd` has no `..` and still leaves the folder. On Windows, `\` and drive letters come on top. And a link inside the folder can point outside. Allow good names, and check where the path ends up.
:::

**Q2.** Your program is killed while `save` is running. What is in the note?

:::answer
The old text, or the new one if the move had happened. There may be a leftover draft, but never a half-written note.
:::

**Q3.** You committed a password and removed it in the next commit. Is it safe now?

:::answer
No. It's still in the history, and in every copy. Replace the password.
:::

## Checkpoint

Files stay where they belong, and secrets stay out of the code. Next: [Maven and JUnit](/tracks/java-foundations/jv10-maven-and-tests), and tests that are green although the program is wrong.
