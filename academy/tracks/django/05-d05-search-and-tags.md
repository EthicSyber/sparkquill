---
title: "D5: Search, tags and a fast list"
group: "Part 1: A command vault"
summary: "Tags that belong to many commands, a search box with filters, pages of results, and finding out why a page asks the database a hundred times."
status: outline
---
What this lesson will cover:

- `ManyToManyField` for tags, and typing them as a line of words
- a search form with GET: text, shell, tag, all combined
- pages of results that keep the search
- the N+1 problem, measured: `select_related`, `prefetch_related` and Django 6.1's fetch modes
- indexes: which ones help, and how to see it with `explain()`
