---
title: "JV18: Ship it, and keep it safe"
group: "Part 3: Facing the internet"
summary: Know every library in your program, let machines check each change, and hand out a release that others can trust.
decks: [java]
---
## What you'll build

`greeter`, a tiny program with a real release around it: tests on every change, a list of its parts, a checksum, and a small Java of its own.

```text
$ java -jar target/greeter-1.1.0.jar Ada
Dear Ada, welcome!
```

## What you'll learn

- See what a library brings along
- Find out when an update is needed
- Let GitHub test every change
- Hand out a program that others can check
- Give it only the rights it needs
- **Secure habit 19:** know what's in your program, and keep it up to date

## Break it: the library that does more than you think

Version 1.0.0 filled in its template with a well-known library, commons-text:

```java
package greeter;

import org.apache.commons.text.StringSubstitutor;

/** Fills a template such as "Dear ${name}". */
public final class Greeter {
    private Greeter() {}

    public static String greet(String template, String name) {
        StringSubstitutor filler = StringSubstitutor.createInterpolator();
        return filler.replace(template.replace("${name}", name));
    }
}
```

```text
$ java -jar target/greeter-1.0.0.jar Ada
Dear Ada, welcome!
```

It works, and all is well, until somebody has an unusual name:

```text
$ java -jar target/greeter-1.0.0.jar '${file:UTF-8:secret.txt}'
Dear the plan for Monday, welcome!
```

The stranger has read a file on your computer. This library can do more than fill in names. It also understands `${file:...}`, `${env:...}` and others. Until version 1.9 it even understood `${script:...}`, which ran whatever the stranger wrote. That hole has a number, [CVE-2022-42889](https://nvd.nist.gov/vuln/detail/CVE-2022-42889), and became known as "Text4Shell". Its older relative in the logging library Log4j kept half the internet awake in December 2021.

There are **two** mistakes here:

1. **The library is old.** Since version 1.10.0, `script`, `dns` and `url` are off unless you ask for them.
2. **A value became a command** (habit 14). Even the newest version still reads files here, because that's what this method is for. An update alone doesn't help you.

The best repair is less code, and no library at all:

```java
package greeter;

/** Fills a template such as "Dear ${name}". */
public final class Greeter {
    private Greeter() {}

    public static String greet(String template, String name) {
        return template.replace("${name}", name);
    }
}
```

```text
$ java -jar target/greeter-1.1.0.jar '${file:UTF-8:secret.txt}'
Dear ${file:UTF-8:secret.txt}, welcome!
```

A strange name, and nothing more. Of course the attack becomes a test:

```java
package greeter;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class GreeterTest {
    @Test
    void greets() {
        assertEquals("Dear Ada, welcome!", Greeter.greet("Dear ${name}, welcome!", "Ada"));
    }

    @ParameterizedTest
    @ValueSource(strings = {"${env:HOME}", "${file:UTF-8:secret.txt}", "${name}", "$1"})
    void aNameIsOnlyEverAName(String name) {
        assertEquals("Dear " + name, Greeter.greet("Dear ${name}", name));
    }
}
```

## Secure habit 19: know what's in your program, and keep it up to date

> [!TIP]
> Every library runs with all the rights of your program. Take few, know them all, and hear about it when one of them gets a hole.

**Know them.** A library brings its own libraries along:

```text
$ mvn dependency:tree
[INFO] com.example:greeter:jar:1.0.0
[INFO] +- org.apache.commons:commons-text:jar:1.9:compile
[INFO] |  \- org.apache.commons:commons-lang3:jar:3.11:compile
```

You asked for one and got two. In a larger project, it's hundreds.

**Is there something newer?** (This one needs the internet.)

```text
$ mvn versions:display-dependency-updates
[INFO] The following dependencies in Dependencies have newer versions:
[INFO]   org.apache.commons:commons-text ........................ 1.9 -> 1.15.0
```

**Before you add one**, ask: Do I need it, or are these ten lines of my own? Is somebody still looking after it? Is the name spelled exactly right? Attackers publish libraries with names that are one letter off.

**Let somebody watch.** On GitHub, switch on **Dependabot alerts** in the settings of your project, under security. GitHub then compares your `pom.xml` with its list of known holes and tells you. This file, `.github/dependabot.yml`, also makes it propose updates:

```yaml
version: 2
updates:
  - package-ecosystem: maven
    directory: "/"
    schedule:
      interval: weekly
    cooldown:
      default-days: 7
  - package-ecosystem: github-actions
    directory: "/"
    schedule:
      interval: weekly
```

The `cooldown` waits a week before it proposes a brand-new version. Hijacked releases are often found within days, and then you never had them. Updates that close a known hole don't wait.

## Let a machine test every change

This file, `.github/workflows/ci.yml`, makes GitHub build and test your project whenever something changes:

```yaml
name: CI
on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: "25"
          cache: maven
      - run: mvn -B verify
```

`mvn verify` compiles with all warnings, runs all tests and builds the jar. If one step fails, the change gets a red cross. `permissions: contents: read` lets this job read your code, and not change it. The build runs other people's code too, all those plugins, so it gets as few rights as possible.

## A release others can check

**The same code gives the same file.** Normally a jar contains the time of its build, so it's different each time. This line in the `<properties>` of the `pom.xml` fixes the time:

```xml
<project.build.outputTimestamp>2026-12-25T00:00:00Z</project.build.outputTimestamp>
```

```text
$ mvn -q clean package && sha256sum target/greeter-1.1.0.jar
d155252d1af2b27caf5f1bc4d0314c67992b85fd737cce7418ffba6cb63d4019  target/greeter-1.1.0.jar
```

```text
$ mvn -q clean package && sha256sum target/greeter-1.1.0.jar
d155252d1af2b27caf5f1bc4d0314c67992b85fd737cce7418ffba6cb63d4019  target/greeter-1.1.0.jar
```

Built twice, and the same to the last bit. Now anybody can build your code and see that the file you hand out really comes from it. Publish this **checksum** next to the file. (On macOS the command is `shasum -a 256`, and in PowerShell `Get-FileHash`.) Your own number will be a different one if your files or versions differ.

**The list of parts.** An **SBOM** (software bill of materials) names every library in your program. When the next big hole makes the news, you search a file instead of guessing. Here it is for the sign-up program from JV16:

```text
$ mvn org.cyclonedx:cyclonedx-maven-plugin:2.9.3:makeBom
[INFO] BUILD SUCCESS
```

```text
$ grep '"purl"' target/bom.json
      "purl" : "pkg:maven/com.example/signup@1.0.0?type=jar"
      "purl" : "pkg:maven/tools.jackson.core/jackson-databind@3.3.1?type=jar",
      "purl" : "pkg:maven/com.fasterxml.jackson.core/jackson-annotations@2.23?type=jar",
      "purl" : "pkg:maven/tools.jackson.core/jackson-core@3.3.1?type=jar",
```

The first line is the program itself, and the others are its libraries.

## Bring your own small Java

Not everybody has Java 25. **jlink** builds a Java that has only the parts your program needs. `jdeps` tells you which:

```text
$ jdeps --print-module-deps target/greeter-1.1.0.jar
java.base
```

```bash
jlink --add-modules java.base --strip-debug --no-header-files --no-man-pages --output runtime
```

```text
$ runtime/bin/java -jar target/greeter-1.1.0.jar Ada
Dear Ada, welcome!
```

```text
$ du -sh runtime
55M	runtime
```

A fraction of the size of the full kit, and what isn't in there can't be attacked. A program that opens HTTPS connections also needs the module `jdk.crypto.ec` on some Java versions, so test the real thing. Build one for each system, because a runtime for Linux doesn't run on Windows. And from now on, **you** are responsible for its updates: Java itself gets security fixes four times a year, and each time you build again.

## Run it with few rights

If somebody finds a hole after all, the damage depends on what the program is allowed to do:

- **Its own user**, never `root` or an administrator.
- **It can read its own files**, and write only where it has to.
- **It listens only where it must**: on `localhost` if a web server stands in front.
- **Its keys come from outside** (JV17), and give access only to what it needs.
- **A limit on memory**, such as `java -Xmx256m -jar ...`, so that it can't take down its neighbours.

## Your checklist

These are all the habits of this course. Go through them before each release:

| | Habit | From |
|---|---|---|
| 1 | Get your tools from the source you trust | JV0 |
| 2 | Check the range before you calculate | JV1 |
| 3 | List what is allowed, refuse the rest | JV2 |
| 4 | When in doubt, the answer is no | JV3 |
| 5 | Secrets come from `SecureRandom` | JV4 |
| 6 | A wrong object can't exist | JV5 |
| 7 | Let the compiler find the forgotten case | JV6 |
| 8 | Limit what can grow | JV7 |
| 9 | Never swallow an exception | JV8 |
| 10 | A name is never a path | JV9 |
| 11 | Test what must never happen | JV10 |
| 12 | Limit the work a stranger can cause | JV11 |
| 13 | A deadline is an `Instant` | JV12 |
| 14 | A value never becomes a command | JV13 |
| 15 | Escape where you show it | JV14 |
| 16 | Check and change in one step | JV15 |
| 17 | Your own type, once, at the border | JV16 |
| 18 | Use what experts built, as it's meant to be used | JV17 |
| 19 | Know what's in your program, keep it up to date | JV18 |

## Practice

**1.** Put `bank` or `safebox` on GitHub with the two files from this lesson. Break a test on purpose, and look at what a pull request shows then.

:::hint
Before the first `git add`, write a `.gitignore` with `target/`, `*.db` and every file that holds a secret.
:::

**2.** Dependabot reports a hole in a library that you don't use directly. Another library brings it along, and that one has no update yet. What can you do?

:::answer
Look at whether your program can reach the hole at all. Then set the version of the inner library yourself in `<dependencyManagement>` and run all the tests. If that doesn't work, replace the outer library. And write down what you decided, so that you look at it again.
:::

**3.** Add a `SECURITY.md` to your project. What belongs in it?

:::solution
```markdown
# Security

Found a hole? Please don't open a public issue.
Use "Report a vulnerability" on the Security tab of this project.
You'll get an answer within a week.

Fixes go into the newest version.
```

Switch on "Private vulnerability reporting" in the settings, so that the button exists. People who find something want to help. Make it easy for them.
:::

## Quick reference

| Task | How |
|---|---|
| All libraries | `mvn dependency:tree` |
| Newer versions | `mvn versions:display-dependency-updates` |
| Build and test everything | `mvn verify` |
| Checksum | `sha256sum file`, `shasum -a 256 file`, `Get-FileHash file` |
| List of parts | the CycloneDX plugin, `makeBom` |
| Needed modules | `jdeps --print-module-deps app.jar` |
| Small Java | `jlink --add-modules ... --output runtime` |

## Self-check

**Q1.** Your program never changes. Why does it still need updates?

:::answer
The attackers change. New holes are found in libraries and in Java itself, in code that you shipped long ago.
:::

**Q2.** Why wasn't it enough to update commons-text?

:::answer
The update switched off the most dangerous parts, but the program still treated a stranger's name as a command. Files could still be read. The mistake was in how the library was used.
:::

**Q3.** A file has the right checksum, and the checksum stands on the same page as the file. What does it prove, and what doesn't it prove?

:::answer
It proves that the download isn't damaged. It doesn't prove where the file comes from: whoever can swap the file on this page can swap the number too. For that, you need a signature or a checksum from another place, or you build the file yourself and compare.
:::

## Checkpoint

You started with one line of text on the screen. Now you can write a program that keeps its data, answers strangers, survives a crowd, protects its secrets and can be shipped and kept safe. That's the whole way from the first line to a release.

What now? [Java full scale](/tracks/java-full-scale) goes on with large programs, and starts with a scanner that looks for holes like the one in this lesson. Or pick one of your programs and give it to somebody who tries to break it. You'll learn more in that hour than in any lesson. And when you'd like to see how the same attacks look in another language, there's [secure C++](/tracks/cpp-foundations).
