---
title: "CX1: passcheck, a password checker"
group: "Part 1: First tools"
summary: Build a program that tells you what's wrong with a password, and learn variables, text, decisions, loops and functions, and how input breaks a program that trusts it.
labs: [bash-basics]
---
## What you'll build

`passcheck` reads a password and names its problems:

```text
$ echo 'Summer2026' | ./passcheck
Password to check (it shows while you type): - too short: 10 characters, use at least 15
WEAK
$ echo 'Football-Football-1' | ./passcheck
Password to check (it shows while you type): - contains "football", one of the first things an attacker tries
WEAK
$ echo 'correct horse battery staple' | ./passcheck
Password to check (it shows while you type): No problem found.
```

## What you'll learn

- Variables that can't change (`const`, `constexpr`) and why most shouldn't
- Text: `std::string`, its size, and its single characters
- Decisions with `if`, repetition with `for`, and your own functions
- Three classic input bugs, by causing them yourself
- What makes a password hold up, according to current guidance

## Step 1: the first try

Here is how most people would start. Type it in as `naive.cpp`, and see if you can spot what's wrong before you read on:

```cpp
// naive.cpp - looks right, and isn't
#include <iostream>
#include <print>
#include <string>

int main() {
    std::print("Password: ");
    std::string password;
    std::cin >> password;
    std::println("{} characters", password.size());
    for (std::size_t i = 0; i < password.size() - 1; i++) {
        if (password[i] == password[i + 1]) std::println("a character is repeated");
    }
}
```

New here:

- `std::cin >> password` reads from the keyboard into `password`.
- `password.size()` is the number of bytes in the text.
- `for (start; keep going while; after each round)` repeats the part in braces. `i` counts from 0, and `i++` adds one to it.
- `password[i]` is the character at place `i`, and the first one is at place 0.
- `==` asks whether two things are equal. A single `=` puts a value into a variable.
- `std::size_t` is the type for sizes and places. It can't be negative. Remember that.

Try it with a good, long password:

```text
$ echo 'correct horse battery staple' | ./naive
Password: 7 characters
a character is repeated
```

Seven characters? `>>` reads **one word** and stops at the first space. The program judges `correct` and never sees the rest. A login page with this bug would accept anyone who types the first word right.

Now press Enter without typing anything:

```text
$ echo '' | ./naive
...
/usr/include/c++/14/bits/basic_string.h:1269: constexpr std::__cxx11::basic_string<_CharT, _Traits, _Alloc>::reference std::__cxx11::basic_string<_CharT, _Traits, _Alloc>::operator[](size_type) [with _CharT = char; _Traits = std::char_traits<char>; _Alloc = std::allocator<char>; reference = char&; size_type = long unsigned int]: Assertion '__pos <= size()' failed.
...
```

The library check from [CX0](/tracks/cpp-foundations/cx00-setup) stopped it. Look at the loop: `i < password.size() - 1`. The size is 0, and 0 minus 1 should be -1. But `size_t` can't be negative, so it wraps around to the largest number there is: 18,446,744,073,709,551,615. The loop wants to run that many times, far past the end of the text.

> [!PITFALL]
> **Never subtract from a size before you know it's big enough.** Turn it around instead: `i + 1 < password.size()` says the same thing and is right for an empty text. This bug, an *integer underflow*, is behind many real security holes, because the huge number is often used as a length to copy.

## Step 2: read the whole line, and check that you got one

```cpp
// passcheck.cpp (excerpt)
    std::string password;
    if (!std::getline(std::cin, password)) {
        std::println(stderr, "\npasscheck: no password was given");
        return 2;
    }
    if (password.empty() || password.size() > max_bytes) {
        std::println(stderr, "passcheck: give between 1 and {} bytes", max_bytes);
        return 2;
    }
```

`std::getline` reads everything up to the end of the line, spaces included. Then two checks:

1. **Did we get a line at all?** If not, stop.
2. **Is its size in a range we can deal with?** `||` means "or". An upper limit matters too: a program that accepts any size lets a stranger decide how much work it does.

Two different numbers come back from this program: 1 for a weak password, and 2 for "I couldn't check". A script has to be able to tell these apart. If a check that never ran looks the same as a check that passed, the check is worthless.

> [!NOTE]
> The password is read from the input and not taken from the command line, for a reason. While a program runs, other users of the computer can often see its command line in the list of processes, and your shell writes it to its history file. The same goes for `echo '...' |` in the examples here: fine for made-up passwords, not for yours.

## Step 3: names for the rules

```cpp
// passcheck.cpp (excerpt)
constexpr std::size_t min_length = 15;
constexpr std::size_t max_bytes = 256;

// A few of the passwords attackers try first. A real list has millions.
constexpr std::array<std::string_view, 12> common = {
    "123456", "password", "qwerty", "letmein", "welcome", "admin",
    "iloveyou", "dragon", "football", "monkey", "sunshine", "princess",
};
```

`constexpr` makes a value that is fixed before the program even runs. Use it for limits and tables. `std::array<std::string_view, 12>` is a list of exactly 12 pieces of text. A `string_view` looks at text that lives somewhere else, without copying it. Here the text is part of the program, so it is always there. In [CX4](/tracks/cpp-foundations/cx04-probewatch) you'll meet the case where it isn't.

The 15 isn't made up. The US standards institute, NIST, [asks for at least 15 characters](https://pages.nist.gov/800-63-4/sp800-63b.html) when a password is the only thing that protects an account, and forbids sites to demand "one capital, one digit, one symbol". Such rules lead to `Summer2026!`. Length and not being on an attacker's list are what count.

## Step 4: a function for each question

A **function** is a named piece of the program that takes values and gives one back. Each question about the password gets its own:

```cpp
// passcheck.cpp (excerpt)
// How many characters a person would count. In UTF-8, é or 火 is one character made of several
// bytes, and every byte after the first one looks like 10xxxxxx.
std::size_t count_characters(const std::string& text) {
    std::size_t count = 0;
    for (char c : text) {
        if ((static_cast<unsigned char>(c) & 0b1100'0000) != 0b1000'0000) count++;
    }
    return count;
}
```

Read the first line as: `count_characters` takes a text, and gives back a size.

- `const std::string& text`: the `&` means "use the caller's text, don't copy it", and `const` means "and don't change it". This pair is how you hand text to a function in C++.
- `for (char c : text)` goes through the characters one by one. No numbers, so no underflow.
- `return count;` gives the answer back.

The odd line in the middle is about characters that need more than one byte, such as `é`. Every byte after the first one starts with the bits `10`. `&` between two numbers keeps only the bits that are set in both, so this counts just the first byte of each character. Without it, five times `é` would count as ten characters, and a password would look twice as long as it is.

## Step 5: small letters, safely

To find `football` inside `Football-1`, compare in small letters:

```cpp
// passcheck.cpp (excerpt)
// The same text in small letters.
std::string lower(const std::string& text) {
    std::string result;
    for (char c : text) {
        result += static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    }
    return result;
}
```

Why the two `static_cast`s? A `char` is one byte, and on most computers it can be **negative**:

```text
$ ./signed
97 or 97
-61 or 195
-87 or 169
```

`a` is 97 either way. The two bytes of `é` come out negative. `std::tolower` is an old function that looks the character up in a table, and a negative number means a place **before** the start of that table. Changing it to `unsigned char` first keeps it between 0 and 255. The second cast turns the result back into a `char`, and tells the reader and the compiler that it's on purpose.

> [!PITFALL]
> The same goes for `std::isdigit`, `std::isalpha`, `std::toupper` and the rest of that family. Leaving out the cast works with English text, so tests pass, and it breaks when the first person with an `é` in their name arrives.

## Step 6: look for patterns

`common_part` goes through the list and returns the first word it finds. `predictable_steps` compares every character with the one before it:

```cpp
// passcheck.cpp (excerpt)
// How many characters follow the one before them: the same again (aaa), one up (abc) or one down (321).
std::size_t predictable_steps(const std::string& password) {
    std::size_t steps = 0;
    for (std::size_t i = 1; i < password.size(); i++) {
        const int step = password[i] - password[i - 1];
        if (step >= -1 && step <= 1) steps++;
    }
    return steps;
}
```

The loop starts at **1** and looks back, so there's no subtraction from the size and nothing to underflow: for an empty text, `1 < 0` is false right away. `password[i] - password[i - 1]` works because characters are numbers, and `b` is one more than `a`.

`report` puts the questions together, prints each problem, and returns how many there were. `main` turns that into the answer.

## Step 7: test it like someone who wants it to fail

```bash
#!/bin/sh
# test.sh - runs passcheck on known passwords and compares the exit code
failed=0

expect() {                          # expect CODE PASSWORD
    printf '%s\n' "$2" | ./passcheck > /dev/null 2>&1
    code=$?
    if [ "$code" -ne "$1" ]; then
        echo "FAILED: '$2' gave $code, expected $1"
        failed=1
    fi
}

expect 0 'correct horse battery staple'
expect 0 'grüne Lampe unter Wasser'
expect 1 'short one'
expect 1 'ééééé-èèèèè'
expect 1 'my PassWord is very long'
expect 1 'aaaaaaaaaaaaaaaaaaaa'
expect 1 'abcdefghijklmnopqrst'
expect 1 'x'
expect 2 ''
expect 2 "$(printf '%0300d' 0)"

./passcheck < /dev/null > /dev/null 2>&1
[ $? -eq 2 ] || { echo "FAILED: no input at all"; failed=1; }

[ "$failed" -eq 0 ] && echo "all tests passed"
exit "$failed"
```

Each line is a promise: this password must give that answer. Notice what's in the list besides ordinary passwords: an empty one, one of 300 characters, letters outside English, and no input at all. **The odd cases are the test.** The ordinary ones you'd have noticed anyway.

```text
$ cxdev passcheck.cpp -o passcheck
$ sh test.sh
all tests passed
```

## What it can't tell you

`No problem found` is all the program says, and it avoids the word "strong". It knows twelve bad passwords; attackers have lists with hundreds of millions, collected from break-ins. Real sites compare against such a list.

It is also stricter than NIST in one way: it complains when a common word appears anywhere **inside** the password, while NIST asks sites to compare the whole password. For advice to yourself, strict is fine. A site that did this would turn down good passphrases.

And the best password is one you didn't think up. That's [CX3](/tracks/cpp-foundations/cx03-wordforge).

## Practice

**1.** What does this print for the text `hi`, and what is wrong with it?

```cpp
#include <print>
#include <string>

int main() {
    const std::string text = "hi";
    for (std::size_t i = text.size() - 1; i >= 0; i--) {
        std::println("{}", text[i]);
    }
}
```

:::answer
It prints `i`, then `h`, and then it doesn't stop. After place 0, `i--` wraps around to the largest number, and `i >= 0` is always true, because a `size_t` is never negative. With `cxdev` the compiler already warns that the comparison is always true, and the library check stops the program at the third round. To go backwards, write `for (std::size_t i = text.size(); i > 0; i--)` and use `text[i - 1]`.
:::

**2.** Add a rule: complain when a password has fewer than 5 **different** characters.

:::hint
Keep a text with the characters you've already seen. `seen.contains(c)` asks whether `c` is in it, and `seen += c` adds it.
:::

:::solution
```cpp
// passcheck.cpp (excerpt)
std::size_t different_characters(const std::string& password) {
    std::string seen;
    for (char c : password) {
        if (!seen.contains(c)) seen += c;
    }
    return seen.size();
}
```

In `report`:

```cpp
// passcheck.cpp (excerpt)
    if (different_characters(password) < 5) {
        std::println("- uses fewer than 5 different characters");
        problems++;
    }
```

And a line in `test.sh`: `expect 1 'abab abab abab abab'`.
:::

**3.** A colleague suggests printing the password in the "too short" message, "so people see what they typed". What do you say?

:::answer
No. Whatever a program prints ends up in places you don't control: a log file, a screen share, a terminal that keeps its history. Secrets go in and never come out. The message can name the length and the rule without the password itself.
:::

## Project solution

> [!PROJECT]
> Build `passcheck`:
> 1. it reads one line, and returns 2 when there is none, or when it's empty or longer than 256 bytes;
> 2. it reports a password with fewer than 15 characters, one that contains a common password in any mix of capitals, and one that is mostly runs such as `aaa` or `abc`;
> 3. it returns 1 and prints `WEAK` for any problem, and returns 0 otherwise;
> 4. it never prints the password;
> 5. `sh test.sh` prints `all tests passed`.

:::solution Project solution
`passcheck.cpp`:

```cpp
// passcheck.cpp - would this password hold up?
#include <array>
#include <cctype>
#include <cstddef>
#include <iostream>
#include <print>
#include <string>
#include <string_view>

constexpr std::size_t min_length = 15;
constexpr std::size_t max_bytes = 256;

// A few of the passwords attackers try first. A real list has millions.
constexpr std::array<std::string_view, 12> common = {
    "123456", "password", "qwerty", "letmein", "welcome", "admin",
    "iloveyou", "dragon", "football", "monkey", "sunshine", "princess",
};

// The same text in small letters.
std::string lower(const std::string& text) {
    std::string result;
    for (char c : text) {
        result += static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    }
    return result;
}

// How many characters a person would count. In UTF-8, é or 火 is one character made of several
// bytes, and every byte after the first one looks like 10xxxxxx.
std::size_t count_characters(const std::string& text) {
    std::size_t count = 0;
    for (char c : text) {
        if ((static_cast<unsigned char>(c) & 0b1100'0000) != 0b1000'0000) count++;
    }
    return count;
}

// The common password inside this one, or an empty text when there is none.
std::string_view common_part(const std::string& password) {
    const std::string small = lower(password);
    for (std::string_view word : common) {
        if (small.contains(word)) return word;
    }
    return "";
}

// How many characters follow the one before them: the same again (aaa), one up (abc) or one down (321).
std::size_t predictable_steps(const std::string& password) {
    std::size_t steps = 0;
    for (std::size_t i = 1; i < password.size(); i++) {
        const int step = password[i] - password[i - 1];
        if (step >= -1 && step <= 1) steps++;
    }
    return steps;
}

// Prints every problem and says how many there are.
int report(const std::string& password) {
    int problems = 0;
    const std::size_t characters = count_characters(password);
    if (characters < min_length) {
        std::println("- too short: {} characters, use at least {}", characters, min_length);
        problems++;
    }
    const std::string_view word = common_part(password);
    if (!word.empty()) {
        std::println("- contains \"{}\", one of the first things an attacker tries", word);
        problems++;
    }
    if (predictable_steps(password) * 2 > password.size()) {
        std::println("- mostly runs such as aaa, abc or 321");
        problems++;
    }
    return problems;
}

int main() {
    std::print("Password to check (it shows while you type): ");
    std::string password;
    if (!std::getline(std::cin, password)) {
        std::println(stderr, "\npasscheck: no password was given");
        return 2;
    }
    if (password.empty() || password.size() > max_bytes) {
        std::println(stderr, "passcheck: give between 1 and {} bytes", max_bytes);
        return 2;
    }
    if (report(password) > 0) {
        std::println("WEAK");
        return 1;
    }
    std::println("No problem found.");
    return 0;
}
```

`test.sh` is in step 7.
:::

> [!CHALLENGE]
> Read the common passwords from a file, one per line, so you can use a real list. Decide what the program does when the file is missing. Carrying on with an empty list would be the quiet way to break it: which number should it return?

## Quick reference

| Need | Write |
|---|---|
| Read a whole line, and know if it worked | `if (!std::getline(std::cin, line)) { ... }` |
| Is it empty? | `text.empty()` |
| Every character | `for (char c : text)` |
| Neighbours | start at 1 and use `text[i - 1]` and `text[i]` |
| Is this inside that? | `text.contains("word")` |
| A character for `std::tolower` and family | `static_cast<unsigned char>(c)` |
| A function that reads a text | `int count(const std::string& text)` |

## The habits so far

1. Check every read, and build with all three nets.
2. **Don't subtract from a size.** Start at 1, or add on the other side.
3. **Set limits on input**, at the bottom and at the top.
4. **"Couldn't check" is not "fine".** Give it its own number.
5. **Secrets go in and never come out.**

## Self-check

**Q1.** Why does `password.size() - 1` go wrong for an empty text?

:::answer
A size has a type that can't be negative. 0 minus 1 wraps around to the largest number that fits, so a loop that runs "up to" it goes far past the end of the text.
:::

**Q2.** Why was the naive version's `std::cin >> password` a security problem, and not only an inconvenience?

:::answer
It reads only up to the first space and quietly leaves the rest. The program then judges, or compares, something different from what the person typed, so a long passphrase would be only as strong as its first word.
:::

**Q3.** Why does `passcheck` return 2 and not 1 when there's no input?

:::answer
1 means "I checked it, and it's weak". 2 means "I couldn't check". A script that uses the program has to react differently, and must never take a check that didn't run for one that passed.
:::

## Checkpoint

You can read input without trusting it, take it apart in functions, and test the cases nobody thinks of. Next: [CX2](/tracks/cpp-foundations/cx02-splitbill), where the input is a number, which is harder than it sounds.
