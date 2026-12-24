# exams/

Which questions and labs cover which topic of an exam. One file per exam, named `<exam tag>.json` with a tag from `src/sparkquill/tags.py`. The website's [Exam topics](https://ethicsyber.github.io/sparkquill/progress.html) page is made from these files, and so are the topic achievements.

Decks and labs are named for their subject and can serve several exams, so they don't know about exam topics. Only these files do.

```json
{
  "schema": "sparkquill.exam/1",
  "id": "ccna",
  "version": "200-301 v2.0",
  "source": "https://...",
  "checked": "2026-12-24",
  "mock": { "questions": 100, "minutes": 120, "note": "Cisco doesn't publish the number of questions." },
  "domains": [
    {
      "id": "1",
      "title": "Network Infrastructure and Connectivity",
      "weight": 25,
      "topics": [
        { "id": "1.7", "title": "DHCP servers, clients and relays", "questions": { "ip-services": ["q1", "q2"] }, "labs": ["cisco-dhcp-relay"], "guides": ["networking-reference/dhcp"] }
      ]
    }
  ]
}
```

| Field | Rules |
|---|---|
| `version`, `source`, `checked` | The exam version, the `https` address of its topic list, and the day you compared them |
| `mock` | Optional: turns on a mock exam over every deck. Needs weights. `note` says what the exam's owner doesn't publish |
| `weight` | Percent of the exam. All of them add up to 100 (99 or 101 is fine when the owner rounds). A domain without one, next to domains that have one, is background: worth knowing, but not in this version. When the exam publishes no weights, leave them all out |
| `topics[].id` | Lower case, unique in the file and **permanent**: saved achievements use `<exam>/<topic>` |
| `topics[].title` | In your own words. Don't copy the owner's text |
| `questions` | Question ids by deck. A question belongs to one topic of an exam |
| `labs` | Optional. A lab can be in several topics |
| `guides` | Optional. Reference pages of the Academy that teach the topic, as `<shelf>/<page>`. The page must name one of the topic's decks in its `decks:` |

`sparkquill check` makes sure that every name exists, and that every question and lab tagged with the exam has a topic. So after adding a question to a deck tagged `ccna`, add its id here too.

## The three levels

| Level | What it takes | XP |
|---|---|---|
| Covered | Every question of the topic answered, and every lab cleared | 25 |
| Understood | Covered, and the last answer right on 80% of the questions | 50 |
| Mastered | Covered, and 80% of the questions right again on later days (memory box 3 or higher) | 100 |

New questions lower the bars of a topic, but a level you reached stays.

```bash
sparkquill exams ccna               # the topics, with their questions and labs
sparkquill play topic:ccna/1.7      # the questions of one topic
sparkquill play exam:ccna --mock    # a mock exam over all of them
```
