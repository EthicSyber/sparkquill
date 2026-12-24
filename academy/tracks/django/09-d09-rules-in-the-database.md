---
title: "D9: Rules the database keeps"
group: "Part 2: Emberdesk, built to last"
summary: "Tickets that can't be in an impossible state: constraints, a table of allowed steps, and two people who press the same button at the same moment."
status: outline
---
What this lesson will cover:

- check and unique constraints
- a state machine for tickets
- two workers take the same ticket: seeing the race, then ending it with `select_for_update`
- a history that is written in the same transaction as the change
