---
title: "F4.3: Say it again"
group: "Level 4: Expert (pyrewire)"
summary: Bring every byte through a network that loses one packet in ten - when to repeat something, how to learn the right waiting time, and why "nothing" is also news.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, algorithms]
---
## What you'll build

```text
$ pyrewire sim -l 10 -d 10 -x 5 -j 50 -n 1000000
finished after 40.74 s
  3601 packets: 388 lost, 384 doubled, 183 damaged, 0 found no room
  1184 segments were sent again
  1000100 bytes arrived, and all of them were right: 25 KB/s
```

Ten percent lost, ten percent doubled, five percent damaged, and the packets overtake each other all the time. Still, a million bytes arrive, each one exactly once and in its place.

## What you'll learn

- Why repeating alone isn't enough
- Measuring how long an answer takes, and being ready for surprises
- Keeping pieces that arrive too early
- The case in which both sides are polite, and wait forever

## Break it: until there's an OK

```c
// naive.c - send it, wait for "OK", and if none comes, send it again
#include <stdio.h>
#include <stdlib.h>

static int lost(void) { return rand() % 10 == 0; }

int main(void) {
    int arrived = 0;
    for (int message = 0; message < 1000; message++) {
        for (;;) {
            if (lost()) continue;               /* nothing arrived: again */
            arrived++;
            if (!lost()) break;                 /* the OK is back: next one */
        }
    }
    printf("1000 messages sent, %d arrived\n", arrived);
}
```

```text
$ ./naive
1000 messages sent, 1131 arrived
```

It looks right: send it, wait for the OK, otherwise once more. But if only the **OK** gets lost, then the message has arrived already, and comes a second time. If it says "transfer 100", that's a real problem.

The sender can't know which of the two was lost. Nobody can. So the receiver has to notice that it has had something before, and for that, every byte needs a number. That's what `seq` is for. "At least once" and numbers together make "exactly once".

> [!TIP]
> This goes for every program with a network. If your app sends an order and gets no answer, it needs a number for the order before it may try again.

## Step 1: how long do we wait?

Too short, and you send everything twice, although nothing was lost. Too long, and you're sitting there for nothing. The right time is different for each connection: 1 ms in your own network, 300 ms to the other side of the world, or 2 s by satellite in the rain.

So we measure. How long does it take from a segment to its answer? And we don't only remember the average, but also how much it **varies**:

```c
/* From RFC 6298: the average, and four times the usual deviation from it. */
static void measured(struct conn *c, int64_t rtt) {
    if (c->rtt < 0) {
        c->rtt = rtt;
        c->spread = rtt / 2;
    } else {
        int64_t off = rtt > c->rtt ? rtt - c->rtt : c->rtt - rtt;
        c->spread += (off - c->spread) / 4;
        c->rtt += (rtt - c->rtt) / 8;
    }
    c->timeout = (uint64_t)(c->rtt + 4 * c->spread);
    if (c->timeout < SHORTEST_WAIT) c->timeout = SHORTEST_WAIT;
    if (c->timeout > LONGEST_WAIT) c->timeout = LONGEST_WAIT;
}
```

The waiting time is the average plus four times the usual deviation. If all answers come after 300 ms, we don't need to wait much longer than that. If it's 100 ms one time and 500 ms the next, we should be patient.

What if you just took a fixed time? We tried it with 200 ms, on a way of 300 ms in each direction, without a single loss:

| | Packets | Sent again |
|---|---|---|
| fixed at 200 ms | 1,591 | 619 |
| measured | 415 | 0 |

The program did three to four times the work, and wasn't faster for it.

## Step 2: which one was that?

There's a trap in measuring. We send something, get no answer, send it again, and then an answer comes. Was it for the first one, or for the second one? If you guess wrong, you learn a wrong time.

The solution comes from Phil Karn, and it's as simple as can be: what was sent twice isn't measured. `timing = false`, done.

But then another thing is important. If the way has suddenly become longer, **every** segment is sent twice, and we'd never measure again. So the waiting time is doubled with each failure, and stays that way until there's a clean measurement.

```c
/* ---- the clock ---- */

void conn_timer(struct conn *c, uint64_t now) {
    if (c->timer == 0 || now < c->timer) return;
    if (c->state == TIME_WAIT) {
        die(c, GOOD);
        return;
    }
    if (++c->tries > (c->state == SYN_SENT || c->state == SYN_RECEIVED ? MOST_SYN_TRIES : MOST_TRIES)) {
        die(c, NO_ANSWER);
        return;
    }
    c->nxt = c->una;                                    /* everything since the last answer again, bit by bit */
    c->force = true;
    c->timing = false;                                  /* we couldn't tell which of the two was answered */
    c->timeout = c->timeout * 2 < LONGEST_WAIT ? c->timeout * 2 : LONGEST_WAIT;
    c->timer = now + c->timeout;
}
```

When the time is over, `nxt` goes back to `una`. From there on, everything counts as not sent yet. That's simple, and sometimes more than necessary. If the missing piece arrives, the answer covers all the rest, and `nxt` jumps forward again.

After twelve attempts in a row without any answer, it's over: "no answer any more".

## Step 3: too early

When a piece is missing, the ones behind it often arrive. Throwing them away would be allowed, but they'd all have to come again. So we put them in the right place in the buffer, and remember where there are gaps:

```c
/* Remembers that from..to is there, although something before it is missing. If there are too many gaps, the piece
   that's furthest away has to go: it'll come again. false if that's the new one. */
static bool add_early(struct conn *c, uint32_t from, uint32_t to) {
    int i = 0, end;
    while (i < c->nearly && seq_before(c->early[i].to, from)) i++;
    for (end = i; end < c->nearly && seq_upto(c->early[end].from, to); end++) {
        if (seq_before(c->early[end].from, from)) from = c->early[end].from;
        to = seq_later(to, c->early[end].to);
    }
    if (end == i && c->nearly == GAPS) {
        if (i == GAPS) return false;
        c->nearly--;
    }
    memmove(&c->early[i + 1], &c->early[end], (size_t)(c->nearly - end) * sizeof c->early[0]);
    c->early[i] = (struct range){ from, to };
    c->nearly += 1 - (end - i);
    return true;
}
```

New pieces may touch old ones, overlap them, or connect two of them. The first loop goes to the place where it belongs. The second one joins everything it touches. Remember the comment about the piece that's furthest away. The first version of this function didn't have it, and in F4.5 you'll see what happened.

A FIN can come too early as well. It only counts when everything before it is there.

## Step 4: when nobody dares to speak

`a` has no more room, and says "window 0". `b` stops. Later `a` reads its data, and says "I have room again". This one segment gets lost.

Now `b` waits for room, and `a` waits for data. Nobody has done anything wrong, and nothing will ever happen again. There's nothing to repeat either, because everything that was sent was confirmed.

That's why a timer also runs when we have something to say and mustn't. When it's over, we send **one byte** in spite of the window. That's what `force` is for. If there's room, the byte is taken. If not, the answer comes, "still 0", and we keep asking. As long as there are answers, we never give up.

```text
$ pyrewire sim -r 700 -l 5
finished after 2.48 s
  244 packets: 13 lost, 0 doubled, 0 damaged, 0 found no room
  45 segments were sent again
  100100 bytes arrived, and all of them were right: 40 KB/s
```

Here, `a` only reads 700 bytes every 10 ms, and answers get lost.

> [!PITFALL]
> "Nothing's happening" is a state you have to plan for. Whenever a program waits, ask yourself: what if the message I'm waiting for never comes?

## Practice

**1.** The state `syn received` gives up after 6 attempts, and an open connection after 12. Why not the same number?

:::answer
Somebody who says hello and is never heard of again was probably never there. Such half-open connections take up places. An existing connection is worth more, and a train tunnel can be long.
:::

**2.** `b` has sent segments 1 to 5, and number 1 was lost. `a` has 2 to 5 in its buffer. What does `a` answer to each of them, and what does `b` learn from it?

:::hint
`ack` says up to where **everything** is there.
:::

:::answer
Four times the same: "I'm waiting for number 1". `b` can see that something is arriving, but not what. In the next lesson, exactly this becomes a signal. Modern systems also send a list of the pieces that they have, called SACK.
:::

**3.** Somebody proposes to shorten the smallest waiting time from 200 ms to 5 ms, because that would be faster in their own network. What speaks against it?

:::answer
The other side doesn't always answer at once. Many systems wait up to 40 ms or longer, to save packets. With 5 ms, you'd repeat a lot for nothing. Linux also uses 200 ms.
:::

## The files

:::solution core/tcp.h and core/tcp.c
```c
// tcp.h - one end of one connection
#ifndef TCP_H
#define TCP_H
#include "ring.h"
#include "seq.h"
#include "wire.h"

/* All times are microseconds. Where they begin doesn't matter, but 0 means "never". */
enum { SECOND = 1000000 };

enum state { CLOSED, SYN_SENT, SYN_RECEIVED, ESTABLISHED, FIN_WAIT_1, FIN_WAIT_2, CLOSING, TIME_WAIT, CLOSE_WAIT, LAST_ACK };
enum ending { STILL_OPEN, GOOD, REFUSED, RESET, NO_ANSWER };

enum { GAPS = 8 };

struct range {
    uint32_t from, to;
};

struct conn {
    enum state state;
    enum ending ending;
    uint32_t local, remote;
    uint16_t local_port, remote_port;
    uint32_t mss;                       /* the largest piece of data that the other side takes */

    /* Sending. una <= nxt <= max. What's before una has arrived. */
    uint32_t una, nxt, max;             /* oldest one without an answer, next one to send, end of all that was ever sent */
    uint32_t window;                    /* how much the other side has room for, from una on */
    uint32_t window_seq, window_ack;    /* the segment that said so */
    struct ring out;                    /* begins at una */
    bool finish, finished;              /* a FIN has to follow the data; it has arrived */
    bool abort;

    /* Receiving */
    uint32_t want;                      /* the next byte we're waiting for */
    uint32_t edge;                      /* the other side may send up to here */
    struct ring in;                     /* ends at want */
    struct range early[GAPS];           /* what has arrived too soon, sorted */
    int nearly;
    bool has_fin;
    uint32_t fin;
    bool end;                           /* there's no more after `want` */
    bool answer;                        /* the other side has to hear from us */

    uint64_t timer;
    uint64_t timeout;                   /* how long we wait for an answer now */
    int tries;
    bool force;                         /* send something, even if there's no room */
    bool timing;                        /* is the clock running for the bytes up to timed_seq? */
    uint32_t timed_seq;
    uint64_t timed_at;
    int64_t rtt, spread;                /* there and back, and how much it varies; -1: not known yet */
    unsigned again;                     /* how often something was sent a second time */

};

struct conn_setup {
    uint32_t local, remote;
    uint16_t local_port, remote_port;
    uint32_t first;                     /* the first sequence number; nobody should be able to guess it */
    uint32_t room;                      /* for each direction, at most 65535 */
    uint16_t mss;
};

/* Both return NULL if there's no memory. The second one is the answer to a SYN. */
struct conn *conn_connect(const struct conn_setup *s);
struct conn *conn_answer(const struct conn_setup *s, const struct segment *syn);
void conn_free(struct conn *c);

/* For the program. Both say how many bytes they took or gave. */
uint32_t conn_write(struct conn *c, const uint8_t *data, uint32_t n);
uint32_t conn_read(struct conn *c, uint8_t *out, uint32_t n);
bool conn_at_end(const struct conn *c);         /* the other side has said everything, and it's been read */
void conn_close(struct conn *c);                /* no more from us */
void conn_abort(struct conn *c);                /* no more at all */

/* For the network. conn_input returns false if the sender should get a RST. conn_output has to be called until it
   returns false; it needs room for PACKET - HEADERS bytes. conn_timer has to be called when c->timer is over. */
bool conn_input(struct conn *c, const struct segment *s, uint64_t now);
bool conn_output(struct conn *c, uint64_t now, struct segment *s, uint8_t *room);
void conn_timer(struct conn *c, uint64_t now);

const char *state_name(enum state s);
const char *ending_text(enum ending e);

#endif
```

```c
// tcp.c - one end of one connection
#include "tcp.h"
#include <stdlib.h>
#include <string.h>

enum { WAIT = 60 * SECOND };                /* how long the network may still hold old packets */
enum {
    SHORTEST_WAIT = SECOND / 5, LONGEST_WAIT = 60 * SECOND, FIRST_WAIT = SECOND,
    MOST_TRIES = 12, MOST_SYN_TRIES = 6,
};

const char *state_name(enum state s) {
    static const char *names[] = { "closed", "syn sent", "syn received", "established", "fin wait 1", "fin wait 2", "closing",
                                   "time wait", "close wait", "last ack" };
    return names[s];
}

const char *ending_text(enum ending e) {
    static const char *texts[] = { "still open", "closed properly", "refused", "reset", "no answer any more" };
    return texts[e];
}

static struct conn *conn_new(const struct conn_setup *s) {
    struct conn *c = calloc(1, sizeof *c);
    if (!c) return NULL;
    c->local = s->local, c->local_port = s->local_port;
    c->remote = s->remote, c->remote_port = s->remote_port;
    c->mss = s->mss;
    c->una = c->nxt = c->max = s->first;
    c->in = (struct ring){ .data = malloc(s->room), .room = s->room };
    c->out = (struct ring){ .data = malloc(s->room), .room = s->room };
    c->timeout = FIRST_WAIT;
    c->rtt = -1;
    if (c->in.data && c->out.data) return c;
    conn_free(c);
    return NULL;
}

void conn_free(struct conn *c) {
    if (!c) return;
    free(c->in.data);
    free(c->out.data);
    free(c);
}

/* What a SYN tells us about the other side */
static void meet(struct conn *c, const struct segment *s) {
    uint32_t most = s->mss > 0 ? s->mss : 536;          /* the standard's value for those who say nothing */
    if (most < 64) most = 64;                           /* nobody honest wants that, and it would cost us a lot */
    if (most < c->mss) c->mss = most;
    c->want = c->edge = s->seq + 1;
    c->window = s->window;
    c->window_seq = s->seq;
    c->window_ack = c->una;
}

struct conn *conn_connect(const struct conn_setup *s) {
    struct conn *c = conn_new(s);
    if (c) c->state = SYN_SENT;
    return c;
}

struct conn *conn_answer(const struct conn_setup *s, const struct segment *syn) {
    struct conn *c = conn_new(s);
    if (!c) return NULL;
    c->state = SYN_RECEIVED;
    meet(c, syn);
    return c;
}

static void die(struct conn *c, enum ending e) {
    c->state = CLOSED;
    c->ending = e;
    c->timer = 0;
}

static bool can_send(const struct conn *c) {
    return c->state == ESTABLISHED || c->state == CLOSE_WAIT || c->state == FIN_WAIT_1 || c->state == CLOSING || c->state == LAST_ACK;
}

static bool can_receive(const struct conn *c) { return c->state == ESTABLISHED || c->state == FIN_WAIT_1 || c->state == FIN_WAIT_2; }

/* The buffer may grow without telling the other side, until it's worth a packet of its own. Otherwise a slow
   reader would get its data in tiny pieces. */
static bool worth_telling(const struct conn *c) {
    uint32_t more = c->want + (c->in.room - c->in.size) - c->edge, half = c->in.room / 2;
    return !c->end && more >= (half < MOST_MSS ? half : MOST_MSS);
}

/* ---- for the program ---- */

uint32_t conn_write(struct conn *c, const uint8_t *data, uint32_t n) {
    if (c->finish || c->state == CLOSED) return 0;
    if (n > c->out.room - c->out.size) n = c->out.room - c->out.size;
    ring_put(&c->out, c->out.size, data, n);
    c->out.size += n;
    return n;
}

uint32_t conn_read(struct conn *c, uint8_t *out, uint32_t n) {
    if (n > c->in.size) n = c->in.size;
    ring_get(&c->in, 0, out, n);
    ring_drop(&c->in, n);
    if (n > 0 && can_receive(c) && worth_telling(c)) c->answer = true;
    return n;
}

bool conn_at_end(const struct conn *c) { return c->in.size == 0 && (c->end || c->state == CLOSED); }

static void leave(struct conn *c) {
    if (c->state == ESTABLISHED) c->state = FIN_WAIT_1;
    else if (c->state == CLOSE_WAIT) c->state = LAST_ACK;
}

void conn_close(struct conn *c) {
    if (!c->finish) leave(c);
    c->finish = true;
}

void conn_abort(struct conn *c) {
    if (c->state != CLOSED && c->state != TIME_WAIT) c->abort = true;
}

/* ---- segments that come in ---- */

/* From RFC 6298: the average, and four times the usual deviation from it. */
static void measured(struct conn *c, int64_t rtt) {
    if (c->rtt < 0) {
        c->rtt = rtt;
        c->spread = rtt / 2;
    } else {
        int64_t off = rtt > c->rtt ? rtt - c->rtt : c->rtt - rtt;
        c->spread += (off - c->spread) / 4;
        c->rtt += (rtt - c->rtt) / 8;
    }
    c->timeout = (uint64_t)(c->rtt + 4 * c->spread);
    if (c->timeout < SHORTEST_WAIT) c->timeout = SHORTEST_WAIT;
    if (c->timeout > LONGEST_WAIT) c->timeout = LONGEST_WAIT;
}

/* What the other side has got. */
static void take_ack(struct conn *c, const struct segment *s, uint64_t now) {
    c->tries = 0;
    if (seq_before(c->una, s->ack)) {
        uint32_t n = s->ack - c->una, bytes = n < c->out.size ? n : c->out.size;
        ring_drop(&c->out, bytes);
        c->una = s->ack;
        c->nxt = seq_later(c->nxt, c->una);
        if (n > bytes) c->finished = true;
        if (c->timing && seq_upto(c->timed_seq, s->ack)) {
            measured(c, (int64_t)(now - c->timed_at));
            c->timing = false;
        }
        c->timer = c->una == c->max ? 0 : now + c->timeout;
    }
    /* Segments overtake each other. Only a newer one may change the window. */
    if (seq_before(c->window_seq, s->seq) || (c->window_seq == s->seq && seq_upto(c->window_ack, s->ack))) {
        c->window = s->window;
        c->window_seq = s->seq;
        c->window_ack = s->ack;
    }
    if (!c->finished) return;
    if (c->state == FIN_WAIT_1) c->state = FIN_WAIT_2;
    else if (c->state == LAST_ACK) die(c, GOOD);
    else if (c->state == CLOSING) {
        c->state = TIME_WAIT;
        c->timer = now + WAIT;
    }
}

/* Remembers that from..to is there, although something before it is missing. If there are too many gaps, the piece
   that's furthest away has to go: it'll come again. false if that's the new one. */
static bool add_early(struct conn *c, uint32_t from, uint32_t to) {
    int i = 0, end;
    while (i < c->nearly && seq_before(c->early[i].to, from)) i++;
    for (end = i; end < c->nearly && seq_upto(c->early[end].from, to); end++) {
        if (seq_before(c->early[end].from, from)) from = c->early[end].from;
        to = seq_later(to, c->early[end].to);
    }
    if (end == i && c->nearly == GAPS) {
        if (i == GAPS) return false;
        c->nearly--;
    }
    memmove(&c->early[i + 1], &c->early[end], (size_t)(c->nearly - end) * sizeof c->early[0]);
    c->early[i] = (struct range){ from, to };
    c->nearly += 1 - (end - i);
    return true;
}

/* A byte that asks for room is taken as soon as there is some, even if we haven't told the other side yet. Then
   `want` overtakes the old promise. */
static void want_from(struct conn *c, uint32_t seq) {
    c->want = seq;
    c->edge = seq_later(c->edge, seq);
}

/* Everything before `want` is there, so the other side's FIN is what comes next. */
static void take_end(struct conn *c, uint64_t now) {
    want_from(c, c->want + 1);
    c->end = true;
    if (c->state == ESTABLISHED) c->state = CLOSE_WAIT;
    else if (c->state == FIN_WAIT_1) c->state = CLOSING;
    else if (c->state == FIN_WAIT_2) {
        c->state = TIME_WAIT;
        c->timer = now + WAIT;
    }
}

static void take_data(struct conn *c, const struct segment *s, uint64_t now) {
    uint32_t from = s->seq, to = s->seq + (uint32_t)s->size, last = c->want + (c->in.room - c->in.size);
    const uint8_t *data = s->data;
    bool fin = (s->flags & FIN) != 0;
    if (segment_length(s) == 0) return;
    c->answer = true;
    if (seq_before(from, c->want)) {                    /* cut off what we have, and what we have no room for */
        uint32_t old = c->want - from;
        if (old > s->size) old = (uint32_t)s->size;
        data += old;
        from += old;
    }
    if (seq_before(last, to)) {
        if (!seq_before(from, last)) return;
        to = last;
        fin = false;
    }
    if (fin) {
        c->has_fin = true;
        c->fin = to;
    }
    if (from != to && add_early(c, from, to)) ring_put(&c->in, c->in.size + (from - c->want), data, to - from);
    if (c->nearly > 0 && c->early[0].from == c->want) {
        c->in.size += c->early[0].to - c->want;
        want_from(c, c->early[0].to);
        memmove(&c->early[0], &c->early[1], (size_t)--c->nearly * sizeof c->early[0]);
    }
    if (c->has_fin && c->fin == c->want) take_end(c, now);
}

/* While we wait for the answer to our SYN */
static bool first_answer(struct conn *c, const struct segment *s, uint64_t now) {
    bool ack = (s->flags & ACK) != 0, good = ack && s->ack == c->una + 1 && c->max == c->una + 1;
    if (ack && !good) return (s->flags & RST) != 0;     /* that's for an older connection */
    if (s->flags & RST) {
        if (good) die(c, REFUSED);
        return true;
    }
    if (!(s->flags & SYN)) return true;
    meet(c, s);
    c->state = SYN_RECEIVED;                            /* both began at the same time: say SYN again, with an ACK */
    if (!good) {
        c->nxt = c->una;
        return true;
    }
    c->una = c->nxt = c->max = s->ack;
    c->window_ack = s->ack;
    if (c->timing) measured(c, (int64_t)(now - c->timed_at));
    c->timing = false;
    c->tries = 0;
    c->timer = 0;
    c->state = ESTABLISHED;
    c->answer = true;
    if (c->finish) leave(c);
    return true;
}

/* Can this segment belong to what we expect? The window counts as at least 1, or two sides without room could
   never hear each other again. */
static bool fits(const struct conn *c, const struct segment *s) {
    uint32_t room = c->edge - c->want, end = s->seq + segment_length(s);
    return seq_upto(c->want, end) && seq_upto(s->seq, c->want + (room > 0 ? room : 1)) && (end != c->want || s->seq == end);
}

bool conn_input(struct conn *c, const struct segment *s, uint64_t now) {
    if (c->state == CLOSED) return (s->flags & RST) != 0;
    if (c->state == SYN_SENT) return first_answer(c, s, now);
    if (!fits(c, s)) {
        if (!(s->flags & RST)) c->answer = true;        /* perhaps our answer was lost */
        if (c->state == TIME_WAIT && (s->flags & FIN)) c->timer = now + WAIT;
        return true;
    }
    if (s->flags & RST) {
        if (c->state != TIME_WAIT) die(c, c->state == SYN_RECEIVED ? REFUSED : RESET);
        return true;
    }
    if (s->flags & SYN) {
        return true;
    }
    if (!(s->flags & ACK)) return true;
    if (c->state == SYN_RECEIVED) {
        if (s->ack != c->una + 1 || c->max == c->una) return false;
        c->una = c->nxt = c->max = s->ack;
        c->window = s->window;
        c->window_seq = s->seq;
        c->window_ack = s->ack;
        if (c->timing) measured(c, (int64_t)(now - c->timed_at));
        c->timing = false;
        c->tries = 0;
        c->timer = 0;
        c->state = ESTABLISHED;
        if (c->finish) leave(c);
    }
    if (seq_before(c->max, s->ack)) {                   /* an answer to something that we never said */
        c->answer = true;
        return true;
    }
    if (seq_upto(c->una, s->ack)) take_ack(c, s, now);
    if (can_receive(c)) take_data(c, s, now);
    return true;
}

/* ---- the clock ---- */

void conn_timer(struct conn *c, uint64_t now) {
    if (c->timer == 0 || now < c->timer) return;
    if (c->state == TIME_WAIT) {
        die(c, GOOD);
        return;
    }
    if (++c->tries > (c->state == SYN_SENT || c->state == SYN_RECEIVED ? MOST_SYN_TRIES : MOST_TRIES)) {
        die(c, NO_ANSWER);
        return;
    }
    c->nxt = c->una;                                    /* everything since the last answer again, bit by bit */
    c->force = true;
    c->timing = false;                                  /* we couldn't tell which of the two was answered */
    c->timeout = c->timeout * 2 < LONGEST_WAIT ? c->timeout * 2 : LONGEST_WAIT;
    c->timer = now + c->timeout;
}

/* ---- segments that go out ---- */

static void prepare(struct conn *c, struct segment *s, uint32_t seq, unsigned flags) {
    if (worth_telling(c)) c->edge = c->want + (c->in.room - c->in.size);
    *s = (struct segment){
        .from = c->local, .to = c->remote, .from_port = c->local_port, .to_port = c->remote_port,
        .seq = seq, .ack = flags & ACK ? c->want : 0, .flags = flags,
        .window = (uint16_t)(c->edge - c->want),
    };
    if (flags & ACK) c->answer = false;
}

/* Sends n bytes from `seq` on, and the FIN if it follows. */
static void send_piece(struct conn *c, struct segment *s, uint8_t *room, uint32_t seq, uint32_t n, uint64_t now) {
    uint32_t at = seq - c->una;
    bool last = at + n == c->out.size;
    prepare(c, s, seq, ACK | (last && n > 0 ? PSH : 0u) | (last && c->finish ? FIN : 0u));
    ring_get(&c->out, at, room, n);
    s->data = room;
    s->size = n;
    uint32_t end = seq + segment_length(s);
    if (seq_before(seq, c->max)) c->again++;
    else if (!c->timing) {
        c->timing = true;
        c->timed_seq = end;
        c->timed_at = now;
    }
    if (c->timer == 0) c->timer = now + c->timeout;
    c->force = false;
    c->nxt = seq_later(c->nxt, end);
    c->max = seq_later(c->max, end);
}

static bool send_syn(struct conn *c, uint64_t now, struct segment *s) {
    if (c->nxt != c->una) return false;
    prepare(c, s, c->una, c->state == SYN_SENT ? SYN : SYN | ACK);
    s->mss = MOST_MSS;
    if (c->max == c->una) {
        c->timing = true;
        c->timed_at = now;
    } else {
        c->again++;
    }
    if (c->timer == 0) c->timer = now + c->timeout;
    c->nxt = c->max = c->una + 1;
    return true;
}

/* How many new bytes may go out now? */
static uint32_t allowed(const struct conn *c, uint32_t waiting) {
    uint32_t most = c->window, on_the_way = c->nxt - c->una;
    uint32_t n = most > on_the_way ? most - on_the_way : 0;
    if (n > waiting) n = waiting;
    if (n > c->mss) n = c->mss;
    if (c->force && n == 0 && waiting > 0) n = 1;       /* asks whether there's still no room */
    /* A small piece only goes out when nothing else is on the way. Otherwise it waits, and grows. */
    if (n < c->mss && on_the_way > 0 && !(n == waiting && c->finish)) n = 0;
    return n;
}

bool conn_output(struct conn *c, uint64_t now, struct segment *s, uint8_t *room) {
    if (c->state == CLOSED) return false;
    if (c->abort) {
        prepare(c, s, c->max, c->state == SYN_SENT ? RST : RST | ACK);
        die(c, RESET);
        return true;
    }
    if (c->state == SYN_SENT) return send_syn(c, now, s);
    if (c->state == SYN_RECEIVED && send_syn(c, now, s)) return true;
    if (can_send(c) && !c->finished) {
        uint32_t sent = c->nxt - c->una, waiting = sent < c->out.size ? c->out.size - sent : 0, n = allowed(c, waiting);
        if (n > 0 || (c->finish && waiting == 0 && sent == c->out.size)) {
            send_piece(c, s, room, c->nxt, n, now);
            return true;
        }
        if (waiting > 0 && c->max == c->una && c->timer == 0) c->timer = now + c->timeout;      /* no room there: ask later */
    }
    if (!c->answer) return false;
    prepare(c, s, c->max, ACK);
    return true;
}
```
:::

:::solution app/main.c
```c
// main.c - the command line of pyrewire
#define _POSIX_C_SOURCE 200809L
#include "net.h"
#include "world.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int usage(void) {
    fprintf(stderr, "usage: pyrewire sim [options]       two computers and a bad network\n"
                    "  -s SEED     other accidents\n"
                    "  -n BYTES    how much b sends to a      -u BYTES  and a to b\n"
                    "  -c COUNT    connections at the same time\n"
                    "  -l, -d, -x PERCENT   packets that are lost, doubled, damaged\n"
                    "  -D MS       the way takes so long      -j MS     and some take up to so much longer\n"
                    "  -b KB       the narrow part takes so much each second, and in front of it\n"
                    "  -q KB       so much may wait\n"
                    "  -r BYTES    a only reads so much every 10 ms\n"
                    "  -t          shows every packet         -w FILE   writes a file for Wireshark\n"
                    );
    return 2;
}

static int permille(const char *percent) { return (int)(atof(percent) * 10 + 0.5); }

static bool open_capture(struct net *n, const char *name) {
    if (!name) return true;
    n->capture = fopen(name, "wb");
    if (n->capture) capture_begin(n->capture);
    else fprintf(stderr, "pyrewire: %s: %s\n", name, strerror(errno));
    return n->capture != NULL;
}

static int simulate(const struct plan *p, bool trace, const char *file) {
    static struct world w;
    world_open(&w, p);
    if (trace) w.net.trace = stdout;
    if (!open_capture(&w.net, file)) return 1;
    enum result r = world_run(&w);
    if (w.net.capture && fclose(w.net.capture) != 0) return 1;

    double seconds = (double)(w.now - SECOND) / 1e6;
    printf("%s after %.2f s%s%s\n", result_text(r), seconds, w.problem ? ": " : "", w.problem ? w.problem : "");
    printf("  %u packets: %u lost, %u doubled, %u damaged, %u found no room\n", w.net.sent, w.net.lost, w.net.doubled, w.net.damaged, w.net.crowded);
    unsigned again = 0;
    uint64_t bytes = 0, first = UINT64_MAX, last = 0;
    for (int i = 0; i < p->talks; i++) {
        const struct talk *t = &w.talks[i];
        bytes += t->read[0] + t->read[1];
        for (int side = 0; side < 2; side++) again += t->ends[side] ? t->ends[side]->again : 0;
        if (t->finished > 0 && t->finished < first) first = t->finished;
        if (t->finished > last) last = t->finished;
    }
    printf("  %u segments were sent again\n", again);
    printf("  %llu bytes arrived, and all of them were right", (unsigned long long)bytes);
    if (last > 0) printf(": %.0f KB/s", (double)bytes / 1e3 / ((double)(last - SECOND) / 1e6));
    printf("\n");
    if (last > 0 && p->talks > 1) printf("  the first of %d connections was done after %.2f s, the last one after %.2f s\n", p->talks, (double)(first - SECOND) / 1e6, (double)(last - SECOND) / 1e6);
    world_close(&w);
    return r == FINISHED ? 0 : 1;
}
int main(int argc, char **argv) {
    struct plan p = { .road = { .delay = 20000, .queue = 64000 }, .seed = 1, .talks = 1, .up = 100, .down = 100000, .room = 65535, .patience = 3600 * (uint64_t)SECOND };
    const char *file = NULL, *command = argc > 1 ? argv[1] : "";
    bool trace = false;
    optind = 2;
    for (int o; argc > 1 && (o = getopt(argc, argv, "s:n:u:c:l:d:x:D:j:b:q:r:tw:N:")) != -1;) {
        unsigned long number = optarg ? strtoul(optarg, NULL, 10) : 0;
        switch (o) {
        case 's': p.seed = number; break;
        case 'n': p.down = (uint32_t)number; break;
        case 'u': p.up = (uint32_t)number; break;
        case 'c': p.talks = number >= 1 && number <= TALKS ? (int)number : 1; break;
        case 'l': p.road.lose = permille(optarg); break;
        case 'd': p.road.twice = permille(optarg); break;
        case 'x': p.road.damage = permille(optarg); break;
        case 'D': p.road.delay = number * 1000; break;
        case 'j': p.road.jitter = number * 1000; break;
        case 'b': p.road.rate = number * 1000; break;
        case 'q': p.road.queue = (uint32_t)number * 1000; break;
        case 'r': p.sips = (uint32_t)number; break;
        case 't': trace = true; break;
        case 'w': file = optarg; break;
        default: return usage();
        }
    }
    if (strcmp(command, "sim") == 0 && optind == argc) return simulate(&p, trace, file);
    return usage();
}
```
:::

:::solution tests/test_tcp.c
```c
// One end of a connection. The test plays the other end, segment by segment.
#include "check.h"
#include "tcp.h"

static struct conn *c;
static uint64_t now;
static uint8_t room[PACKET];
static struct segment out;

enum { OURS = 1000, THEIRS = 5000 };

static void hear(uint32_t seq, uint32_t ack, unsigned flags, const char *text) {
    struct segment s = { .seq = THEIRS + seq, .ack = flags & ACK ? OURS + ack : 0, .flags = flags, .window = 1000, .mss = flags & SYN ? 100 : 0, .data = (const uint8_t *)text, .size = strlen(text) };
    conn_input(c, &s, now);
}

/* The next thing it says must be this. */
static void says_(int line, uint32_t seq, uint32_t ack, unsigned flags, size_t size) {
    bool any = conn_output(c, now, &out, room);
    bool good = any && out.seq == OURS + seq && (!(flags & ACK) || out.ack == THEIRS + ack) && (out.flags & ~(unsigned)PSH) == flags && out.size == size;
    CHECK(good);
    if (!good && any) printf("  line %d: seq %d ack %d flags %u size %zu\n", line, (int)(out.seq - OURS), (int)(out.ack - THEIRS), out.flags, out.size);
    if (!any) printf("  line %d: it says nothing\n", line);
}
#define SAYS(seq, ack, flags, size) says_(__LINE__, seq, ack, flags, size)
#define SILENT() CHECK(!conn_output(c, now, &out, room))
#define IS(name) CHECK_TEXT(state_name(c->state), name)

static struct conn_setup setup(void) { return (struct conn_setup){ .local = 1, .remote = 2, .local_port = 3, .remote_port = 4, .first = OURS, .room = 1000, .mss = 1460 }; }

/* We call. */
static void open_it(void) {
    struct conn_setup s = setup();
    now = 1000 * (uint64_t)SECOND;
    conn_free(c);
    c = conn_connect(&s);
    SAYS(0, 0, SYN, 0);
    SILENT();
    now += 50000;
    hear(0, 1, SYN | ACK, "");
    IS("established");
    SAYS(1, 1, ACK, 0);
    SILENT();
}

static void write_(size_t n) {
    static const uint8_t data[2000];
    CHECK_INT(conn_write(c, data, (uint32_t)n), n);
}

static void test_open(void) {
    open_it();
    CHECK_INT(c->mss, 100);
    struct conn_setup s = setup();                      /* now they call */
    struct segment syn = { .seq = THEIRS, .flags = SYN, .window = 1000 };
    conn_free(c);
    c = conn_answer(&s, &syn);
    CHECK_INT(c->mss, 536);
    SAYS(0, 1, SYN | ACK, 0);
    hear(1, 0, ACK, "");
    IS("syn received");                                 /* that didn't answer our SYN */
    hear(1, 1, ACK, "hi");
    IS("established");
    SAYS(1, 3, ACK, 0);
    uint8_t got[10];
    CHECK_INT(conn_read(c, got, 10), 2);

    conn_free(c);
    c = conn_connect(&s);
    SAYS(0, 0, SYN, 0);
    hear(0, 1, RST | ACK, "");
    CHECK_INT(c->ending, REFUSED);

    conn_free(c);                                       /* both call at the same time */
    c = conn_connect(&s);
    SAYS(0, 0, SYN, 0);
    hear(0, 0, SYN, "");
    IS("syn received");
    SAYS(0, 1, SYN | ACK, 0);
    hear(0, 1, SYN | ACK, "");
    hear(1, 1, ACK, "");
    IS("established");
}

static void test_close(void) {
    open_it();                                          /* we hang up first */
    conn_close(c);
    SAYS(1, 1, FIN | ACK, 0);
    IS("fin wait 1");
    hear(1, 2, ACK, "");
    IS("fin wait 2");
    hear(1, 2, ACK, "more");                            /* they may still talk */
    SAYS(2, 5, ACK, 0);
    hear(5, 2, FIN | ACK, "");
    IS("time wait");
    SAYS(2, 6, ACK, 0);
    hear(5, 2, FIN | ACK, "");                          /* our last answer was lost */
    SAYS(2, 6, ACK, 0);
    now = c->timer;
    conn_timer(c, now);
    IS("closed");
    CHECK_INT(c->ending, GOOD);

    open_it();                                          /* they hang up first */
    hear(1, 1, FIN | ACK, "bye");
    IS("close wait");
    SAYS(1, 5, ACK, 0);
    write_(10);
    conn_close(c);
    CHECK_INT(conn_write(c, room, 1), 0);
    SAYS(1, 5, FIN | ACK, 10);
    IS("last ack");
    hear(5, 12, ACK, "");
    CHECK_INT(c->ending, GOOD);

    open_it();                                          /* both at the same time */
    conn_close(c);
    SAYS(1, 1, FIN | ACK, 0);
    hear(1, 1, FIN | ACK, "");
    IS("closing");
    SAYS(2, 2, ACK, 0);
    hear(2, 2, ACK, "");
    IS("time wait");
}

static void test_reset(void) {
    open_it();
    hear(5000, 1, RST, "");                             /* far away from what we expect */
    IS("established");
    hear(1, 1, RST, "");
    CHECK_INT(c->ending, RESET);
    open_it();
    conn_abort(c);
    SAYS(1, 1, RST | ACK, 0);
    IS("closed");
}

static void test_window(void) {
    open_it();
    write_(1000);
    for (uint32_t i = 0; i < 10; i++) SAYS(1 + i * 100, 1, ACK, 100);
    SILENT();
    hear(1, 1001, ACK, "");

    /* Our own buffer: 1000 bytes, and nobody reads */
    char text[101];
    memset(text, 'x', 100);
    text[100] = '\0';
    for (uint32_t i = 0; i < 10; i++) {
        hear(1 + i * 100, 1001, ACK, text);
        SAYS(1001, 101 + i * 100, ACK, 0);
        CHECK_INT(out.window, 900 - i * 100);
    }
    hear(1001, 1001, ACK, text);
    SAYS(1001, 1001, ACK, 0);
    CHECK_INT(c->in.size, 1000);
    conn_read(c, room, 100);
    SILENT();                                           /* 100 bytes of room aren't worth a packet */
    hear(1001, 1001, ACK, "x");                         /* but if they ask, there's room for this one */
    SAYS(1001, 1002, ACK, 0);
    CHECK_INT(out.window, 0);
    conn_read(c, room, 401);
    SAYS(1001, 1002, ACK, 0);
    CHECK_INT(out.window, 500);
}

static void test_lost(void) {
    open_it();
    write_(300);
    SAYS(1, 1, ACK, 100), SAYS(101, 1, ACK, 100), SAYS(201, 1, ACK, 100);
    now = c->timer - 1;
    conn_timer(c, now);
    SILENT();
    now++;
    conn_timer(c, now);
    uint64_t first = c->timer - now;
    SAYS(1, 1, ACK, 100);
    now += 50000;
    hear(1, 201, ACK, "");                              /* only the first one was missing, and the third one */
    SAYS(201, 1, ACK, 100);
    CHECK_INT(c->timeout, first);                       /* that answer says nothing about the time */
    now = c->timer;
    conn_timer(c, now);
    CHECK_INT(c->timeout, 2 * first);
    for (int i = 0; i < 20; i++) {
        while (conn_output(c, now, &out, room)) {}
        now = c->timer ? c->timer : now;
        conn_timer(c, now);
    }
    CHECK_INT(c->ending, NO_ANSWER);
}

static void test_time(void) {
    open_it();
    CHECK_INT(c->rtt, 50000);
    for (int i = 0; i < 100; i++) {                     /* the way becomes longer: 300 ms */
        write_(10);
        SAYS(1 + (uint32_t)i * 10, 1, ACK, 10);
        now += 300000;
        hear(1, 11 + (uint32_t)i * 10, ACK, "");
    }
    CHECK(c->rtt > 290000 && c->rtt <= 300000);
    CHECK(c->timeout > 300000 && c->timeout < 400000);
}

static void test_early(void) {
    uint8_t got[20];
    open_it();
    hear(5, 1, ACK, "efgh");
    SAYS(1, 1, ACK, 0);
    hear(11, 1, FIN | ACK, "kl");
    SAYS(1, 1, ACK, 0);
    hear(3, 1, ACK, "cdef");
    SAYS(1, 1, ACK, 0);
    CHECK_INT(c->nearly, 2);
    hear(1, 1, ACK, "abc");
    SAYS(1, 9, ACK, 0);
    hear(9, 1, ACK, "ij");
    SAYS(1, 14, ACK, 0);                                /* 12 letters, and the FIN that came long ago */
    IS("close wait");
    CHECK(conn_read(c, got, 20) == 12 && memcmp(got, "abcdefghijkl", 12) == 0);
    CHECK(conn_at_end(c));

    open_it();                                          /* more gaps than we can remember */
    for (uint32_t i = 0; i < 12; i++) hear(4 + i * 2, 1, ACK, "x");
    CHECK_INT(c->nearly, GAPS);
    hear(1, 1, ACK, "ab");                              /* what's needed next always finds a place */
    SAYS(1, 3, ACK, 0);
}

static void test_no_room(void) {
    open_it();
    struct segment full = { .seq = THEIRS + 1, .ack = OURS + 1, .flags = ACK, .window = 0 };
    conn_input(c, &full, now);
    write_(50);
    SILENT();
    CHECK(c->timer > now);                              /* or we'd wait forever, if the good news were lost */
    for (int i = 0; i < 30; i++) {
        now = c->timer;
        conn_timer(c, now);
        SAYS(1, 1, ACK, 1);
        SILENT();
        conn_input(c, &full, now);                      /* they're still there, so we don't give up */
    }
    IS("established");
    hear(1, 2, ACK, "");
    SAYS(2, 1, ACK, 49);
}

int main(void) {
    test_open();
    test_close();
    test_reset();
    test_window();
    test_lost();
    test_time();
    test_early();
    test_no_room();
    conn_free(c);
    return check_result();
}
```
:::

:::solution tests/test_world.c
```c
// Two computers and a network: whatever it does, the same bytes have to come out.
#include "check.h"
#include "world.h"
#include <stdlib.h>

static struct world w;

static struct plan quiet(void) {
    return (struct plan){ .road = { .delay = 20000 }, .seed = 1, .talks = 1, .up = 100, .down = 100000, .room = 65535, .patience = 3600 * (uint64_t)SECOND };
}

static enum result run(const struct plan *p) {
    world_open(&w, p);
    enum result r = world_run(&w);
    world_close(&w);
    return r;
}

static void test_quiet(void) {
    static const uint32_t sizes[] = { 0, 1, 1460, 1461, 65535, 65536, 300000 };
    struct plan p = quiet();
    for (int i = 0; i < 7; i++) {
        for (int k = 0; k < 7; k++) {
            p.up = sizes[i];
            p.down = sizes[k];
            CHECK_INT(run(&p), FINISHED);
        }
    }
    p.talks = TALKS;
    p.up = p.down = 10000;
    CHECK_INT(run(&p), FINISHED);
}

static void test_strangers(void) {
    static const uint64_t key[2] = { 1, 2 };
    struct stack s;
    struct segment g, call = { .from = 9, .to = 1, .from_port = 5, .to_port = 81, .seq = 77, .flags = SYN };
    uint8_t packet[PACKET];
    stack_init(&s, 1, 80, 1000, key);
    stack_input(&s, packet, wire_write(&call, packet), SECOND);
    CHECK(stack_output(&s, SECOND, packet) == HEADERS && wire_read(packet, HEADERS, &g));
    CHECK(g.flags == (RST | ACK) && g.ack == 78 && g.to == 9 && g.to_port == 5);       /* nobody lives at port 81 */
    call.flags = RST;
    stack_input(&s, packet, wire_write(&call, packet), SECOND);
    CHECK_INT(stack_output(&s, SECOND, packet), 0);     /* never answer a RST with a RST */
    stack_free(&s);
}

static void test_bad(void) {
    struct plan p = quiet();
    p.road = (struct road){ .lose = 100, .twice = 100, .damage = 50, .delay = 20000, .jitter = 50000 };
    for (p.seed = 1; p.seed <= 50; p.seed++) CHECK_INT(run(&p), FINISHED);
}

static void test_slow_reader(void) {
    struct plan p = quiet();
    p.sips = 700;
    CHECK_INT(run(&p), FINISHED);
    p.road.lose = 50;
    CHECK_INT(run(&p), FINISHED);
}

int main(void) {
    test_quiet();
    test_strangers();
    test_bad();
    test_slow_reader();
    return check_result();
}
```
:::

## Self-check

> [!CHECK]
> - Why can the sender never know whether the message or the answer was lost?
> - Why isn't a segment measured that was sent twice?
> - What happens if a message about new room gets lost?
> - When may a program give up?

## Checkpoint

Every byte arrives. This program is correct, and still nobody should let it loose on the internet. Why? Next: [F4.4: Share the road](/tracks/c-full-scale/f4-4-share-the-road).
