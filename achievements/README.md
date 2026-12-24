# achievements/

What finishing tracks, labs, quizzes and exams unlocks. One file per subject, named `<set>.json`: a track's file has the id of the track, so each track brings its own. The website's [Achievements](https://ethicsyber.github.io/sparkquill/achievements.html) page is made from these files, and a track's page shows the ones of that track.

```json
{
  "schema": "sparkquill.achievements/1",
  "id": "kql-hunting",
  "title": "KQL threat hunting",
  "mark": "KQL",
  "group": "academy",
  "order": 70,
  "achievements": [
    {
      "id": "spray-spotter",
      "name": "Spray spotter",
      "tier": "foothold",
      "about": "You told a slow password spray from a fast brute force in the sign-in logs.",
      "needs": { "lessons": ["kql-hunting/k00-setup", "kql-hunting/k01-password-spray-and-brute-force"] }
    }
  ]
}
```

| Field | Rules |
|---|---|
| `id` | Lower case, up to 40 characters, 64 together with the set, and **permanent**: profiles save `<set>/<id>`. Never remove an achievement |
| `mark` | 1 to 4 characters for the emblem |
| `group`, `order` | `site`, `academy`, `labs` or `exams`, and the place in it. A track uses its own `order` |
| `name` | Up to 40 characters, unique on the whole site. A term an operator, attacker or defender would use for what was done. No certification or company names |
| `about` | Up to 160 characters: "You ..." and what the reader did. Not how to earn it: the page makes that from `needs` |
| `tier` | See below |
| `needs` | Everything in it must hold |

| Tier | For | XP |
|---|---|---|
| `foothold` | One project, one lab or a few lessons | 15 |
| `escalation` | A hard project, or a whole arc | 40 |
| `root` | The whole track with its quiz, every lab of a group, or a whole exam | 100 |
| `zero-day` | Rare: crosses several subjects | 200 |

| In `needs` | Met when |
|---|---|
| `"lessons": ["<track>/<slug>"]` | Every one is marked done. Reference pages count too |
| `"track": "<track>"` | Every written lesson of the track is done |
| `"labs": ["<lab>"]` | Every one is cleared |
| `"quizzes": {"<deck>": 80}` | One run of 20 or more questions (or the whole deck, when it is shorter) scored that percent |
| `"topics": {"ccna/1.1": 2}` | Each exam topic is at that level: 1 covered, 2 understood, 3 mastered |
| `"exam": {"id": "ccna", "level": 2, "domain": "1"}` | Every topic of the domain is at that level; without `domain`, every topic the exam asks about |
| `"sql": ["<exercise>"]`, `"data": ["<practice file>"]` | The exercises, or every question about the files, are solved |
| `"speedruns": ["<ladder>"]` | A run on the leaderboard has every command of the ladder |
| `"totals": {"labs": 25}` | That many `labs`, `lessons`, `quizzes`, or days of the best `streak` |
| `"actions": ["<action>"]` | It happened once. Actions are listed in `ACTIONS` in `src/sparkquill/achievements.py` |

`sparkquill check` makes sure that everything named exists. The tests also make sure that every finished track has a `root` that needs all of it (one that is still growing is listed in `GROWING` in `tests/test_achievements.py` and gets it with its last lesson), that every lesson counts for a smaller one too, and that every lab and exam has a place.

An achievement stays unlocked when its track or exam grows. It is saved in the profile with the day, so Back up includes it.
