---
title: "Java from the ground up"
summary: "Learn Java from the first line, and learn to write it so that it can't be talked into doing harm. Every lesson builds a program, attacks it, and repairs it."
project: small programs that you attack and repair → real tools and services
school: Java
order: 45
decks: [java]
quiz: java-foundations-quiz
tags: [java, secure-coding]
---
## How this track works

You start with no knowledge of programming and learn Java by building. What's different here is that **secure and robust code isn't a chapter at the end**. Every module after the setup has a **Break it** section: you take a program that looks fine, make it do something it never should, and see why. Then you build it properly.

Every module has:

- **what you'll build** and **what you'll learn**
- the ideas, one at a time, with the real output of every example
- **Break it**: an attack or a failure, for real
- a numbered **secure habit**, one sentence you can use for the rest of your life
- practice with hidden solutions, a quick-reference table and a self-check

The examples run on Java 25, the current long-term support release, and on anything newer.

> [!TIP]
> Type the examples, and do the attacks yourself. You'll remember a shop that paid you three million much longer than a rule about number types.

## Why learn Java

Banks, shops, airlines, hospitals and phone networks run on Java, and so do many tools that security teams use every day. It's stable: programs from twenty years ago still run. And it's strict, which helps you while you learn, because the compiler finds many mistakes before anyone else does.

## The path

| Module | You build | Secure habit |
|---|---|---|
| JV0 | A workshop you can trust | Know where your tools come from |
| JV1 | `checkout`, a till | Check the range before you calculate |
| JV2 | `nameplate`, clean user names | Say what is allowed, not what is forbidden |
| JV3 | `doorlock`, a PIN and a door | When in doubt, the answer is no |
| JV4 | `emberpass`, a password generator | Secrets need `SecureRandom` |
| JV5 | `Purse`, a gift card | Make wrong states impossible |
| JV6 | `badgegate`, who may enter where | Let the compiler check for gaps |
| JV7 | `gatewatch`, a counter for failed logins | Put a limit on everything that grows |
| JV8 | `paydesk`, payments line by line | Never swallow an exception |
| JV9 | `notes`, files in a box | A name from outside is never a path |
| JV10 | A shop as a Maven project, with tests | Test what must never happen |
| JV11 | `ashlog`, a log analyzer | Limit the work a stranger can cause |
| JV12 | `passlink`, links that work once | A deadline is an `Instant` |
| JV13 | `bank`, accounts in a database | A value never becomes a command |
| JV14 | A guest book on the web | Escape where you show it |
| JV15 | `seats`, a ticket desk under a storm | Check and change in one step |
| JV16 | `signup`, a strict reader for JSON | Your own type, once, at the border |
| JV17 | `safebox`, passwords and encryption | Use what experts built |
| JV18 | A release that others can check | Know what's in your program |

The path has three parts. **Part 1** (JV0–JV6) takes you from the first line to complete programs. **Part 2** (JV7–JV12) builds tools that other people can use. **Part 3** (JV13–JV18) opens them to the internet: databases, the web, many visitors at once, data from strangers, secrets, and a proper release.

**After that**, [Java full scale](/tracks/java-full-scale) goes on with large programs that grow lesson by lesson, from solid to expert.

## Setup

[JV0](/tracks/java-foundations/jv00-setup) installs everything. Keep one folder for the track, with a folder for each module inside.

## Related

- The **Java Fundamentals** quiz, with code to read and lines to type
