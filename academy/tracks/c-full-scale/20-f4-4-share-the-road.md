---
title: "F4.4: Share the road"
group: "Level 4: Expert (pyrewire)"
summary: Watch a correct program block the network for everybody, and add what has kept the internet running since 1988 - a sender that notices when it's too much.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, algorithms, performance]
---
## What you'll build

20 downloads share a line that carries 500 KB per second. 4 MB in total, so it can't take less than 8 seconds:

```text
$ pyrewire sim -c 20 -b 500 -q 30 -n 200000
finished after 8.64 s
  6158 packets: 0 lost, 0 doubled, 0 damaged, 504 found no room
  561 segments were sent again
  4002000 bytes arrived, and all of them were right: 464 KB/s
  the first of 20 connections was done after 3.49 s, the last one after 8.62 s
```

## What you'll learn

- **Congestion collapse**: how everybody is busy, and nothing gets through
- Finding out how much a network can take, although nobody tells you
- Noticing a loss without waiting for the clock
- When this method is the wrong one

## Break it: the last lesson

You don't have to write anything for this. Take the program as it was yesterday, with the same line and the same 20 downloads:

```text
$ pyrewire sim -c 20 -b 500 -q 30 -n 200000
finished after 1002.96 s
  18445 packets: 0 lost, 0 doubled, 0 damaged, 11590 found no room
  12199 segments were sent again
  4002000 bytes arrived, and all of them were right: 4 KB/s
  the first of 20 connections was done after 1.31 s, the last one after 1002.94 s
```

A **thousand** seconds, and not nine. All tests passed, all bytes are right, and it's a hundred times too slow.

What's happening? Each connection sends as much as the receiver has room for, 64 KB at once. With 20 of them, that's 1.3 MB. In front of the narrow part, there's room for 30 KB, and the rest is thrown away. Then everybody repeats what's missing, at the same time, and most of that is thrown away again. The line is full of copies of things that have arrived long ago.

In October 1986, that really happened. The line between two institutes in Berkeley, only 400 yards apart, went down from 32,000 bits per second to 40. Van Jacobson then found out how to do it better, and his method is still in every computer today.

## Step 1: feel your way forward

Nobody tells us how wide the road is. We only notice when it's too much, because then something gets lost. So we remember a second limit, `road`. It's how much we may have on the way at once, and the standard calls it `cwnd`:

```c
/* `n` new bytes have arrived. */
static void went_well(struct conn *c, uint32_t n) {
    c->same = 0;
    if (c->repair && seq_before(c->una, c->repair_end)) {
        c->resend = true;                   /* the next hole begins right here */
        c->road = (c->road > n ? c->road - n : 0) + c->mss;
    } else if (c->repair) {
        c->repair = false;
        c->road = c->slow;
    } else if (c->road < c->slow) {
        c->road += smaller(n, c->mss);      /* twice as much with each round */
    } else {
        c->road += smaller(c->mss, c->mss * c->mss / c->road + 1);      /* one segment more with each round */
    }
    c->road = smaller(c->road, 1 << 20);
}
```

- At the beginning we allow ourselves 10 segments. For each one that arrives, there's one more. That doubles with each round: 10, 20, 40. It's called **slow start**, because before that, everybody sent everything at once.
- When something gets lost, we cut it in half and remember this place in `slow`.
- From there on, it's only one segment more per round. Carefully, but always a little further, because somebody else may have finished in the meantime.

Up slowly, down quickly. If all connections do this, they end up with about equal shares, although none knows about the others. That's the beautiful part of it: a fair rule without anybody in charge.

## Step 2: the third time

When a segment gets lost, the ones behind it still arrive. For each one, the other side answers with the same number: "I'm still waiting for that one". One such answer means little, as packets also overtake each other. With the third one, we take it for a loss, and send only the missing piece, at once:

```c
/* The other side repeats itself: something arrives there, but not what it's waiting for. */
static void says_the_same(struct conn *c) {
    c->same++;
    if (c->repair) {
        c->road = smaller(c->road + c->mss, 1 << 20);   /* one more has left the road */
    } else if (c->same == 3 && !seq_before(c->una, c->repair_end)) {
        too_much(c);
        c->road = c->slow + 3 * c->mss;
        c->repair = c->resend = true;
        c->repair_end = c->max;
        c->timing = false;
    }
}
```

That's called **fast retransmit**. Waiting for the clock takes at least 200 ms, and this way it's only one round. It's also a much milder sign. If answers are coming, then packets are still getting through. So we only go down to half. Only if the clock runs out, nothing's coming at all, and we begin again with a single segment.

Often several are missing. When the answer to the repeated piece shows that the next hole follows, then that one is sent right away. The standard for this is called NewReno, [RFC 6582](https://www.rfc-editor.org/rfc/rfc6582).

> [!NOTE]
> The simulation had a mistake here at first. It delivered all packets of the same moment, and only then asked for answers. So there was only one answer for ten segments, never three equal ones, and this whole step did nothing. All tests were green, it was just slow. Only a look at the list of packets with `-t` showed it.

## Step 3: look at it

The solution of the first practice draws `road` every tenth of a second, for one download over a narrow line:

```text
  0.1 s  10 ##########
  0.2 s  38 ######################################
  0.3 s  53 #####################################################
  0.4 s  53 #####################################################
  0.5 s   2 ##
  0.6 s   5 #####
  0.7 s  15 ###############
  0.8 s  23 #######################
  0.9 s  24 ########################
  1.0 s  25 #########################
  1.1 s  27 ###########################
  1.2 s  23 #######################
  1.3 s  14 ##############
  2.2 s  28 ############################
  2.3 s  14 ##############
  2.4 s  16 ################
  3.2 s  33 #################################
  3.3 s  15 ###############
  3.4 s  17 #################
```

(Some lines are left out.) At the beginning it goes up steeply, and far too high. After that, you see the saw: up slowly, a loss, half of it, up again. If you ever look at a long download in a monitoring tool, you'll recognize this picture.

## Step 4: what it costs

The method assumes that a loss means "too full". With a bad radio link that's not true. There, packets are lost although the road is empty:

| 1 MB with | F4.3 | F4.4 |
|---|---|---|
| nothing lost | 1,471 KB/s | 1,389 KB/s |
| 1 % lost | 641 KB/s | 379 KB/s |
| 3 % lost | 309 KB/s | 180 KB/s |

The polite program is slower here. It slows down for no reason. Newer methods such as BBR don't look at losses, but measure how much gets through and how the time grows. Linux uses CUBIC by default, which is close to ours, but goes up faster on wide and long roads.

## Practice

**1.** Draw `road` over time, as above.

:::hint
`world_run` returns `TOO_SLOW` when the patience is over, and can be called again after that.
:::

:::solution
In `main.c`, with one more line that calls it for the command `draw`:

```c
static int draw(struct plan p) {
    static struct world w;
    enum result r;
    p.patience = SECOND;
    world_open(&w, &p);
    do {
        w.plan.patience += SECOND / 10;
        r = world_run(&w);
        const struct conn *b = w.talks[0].ends[1];
        uint32_t n = b ? b->road / b->mss : 0;
        printf("%5.1f s %3u %.*s\n", (double)(w.plan.patience - SECOND) / 1e6, n, n < 60 ? (int)n : 60, "############################################################");
    } while (r == TOO_SLOW);
    world_close(&w);
    return r != FINISHED;
}
```
:::

**2.** Your colleague wants to make downloads faster, and has them use 8 connections at the same time. Does it work, and why isn't it nice?

:::answer
It works. Shares are given per connection, so with 8 of them you get up to 8 times as much as somebody with one. The others pay for it. That's one reason why HTTP/2 puts everything into a single connection.
:::

**3.** The queue in front of the narrow part gets a hundred times as much room, so nothing is ever lost. Is that better?

:::answer
No. Since nothing gets lost, everybody goes on speeding up, and the queue is always full. Each packet then waits for seconds. Downloads run well, but talking on the phone becomes impossible. The problem is called *bufferbloat*, and many home routers had it. Try it with `-q 10000` and look at how long the first connection takes.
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

    /* How much the network can take, as far as we know */
    uint32_t road, slow;                /* the standard calls them cwnd and ssthresh */
    int same;                           /* answers in a row that say nothing new */
    bool repair;                        /* something in the middle is missing */
    uint32_t repair_end;
    bool resend;                        /* the segment at una is missing */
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
    c->road = 10 * c->mss;
    c->slow = UINT32_MAX;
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
    c->road = 10 * c->mss;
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

static uint32_t smaller(uint32_t a, uint32_t b) { return a < b ? a : b; }

/* Something was lost, so the road is full. Next time, begin to be careful at half of what's on it now. */
static void too_much(struct conn *c) {
    uint32_t half = (c->max - c->una) / 2;
    c->slow = half > 2 * c->mss ? half : 2 * c->mss;
}

/* `n` new bytes have arrived. */
static void went_well(struct conn *c, uint32_t n) {
    c->same = 0;
    if (c->repair && seq_before(c->una, c->repair_end)) {
        c->resend = true;                   /* the next hole begins right here */
        c->road = (c->road > n ? c->road - n : 0) + c->mss;
    } else if (c->repair) {
        c->repair = false;
        c->road = c->slow;
    } else if (c->road < c->slow) {
        c->road += smaller(n, c->mss);      /* twice as much with each round */
    } else {
        c->road += smaller(c->mss, c->mss * c->mss / c->road + 1);      /* one segment more with each round */
    }
    c->road = smaller(c->road, 1 << 20);
}

/* The other side repeats itself: something arrives there, but not what it's waiting for. */
static void says_the_same(struct conn *c) {
    c->same++;
    if (c->repair) {
        c->road = smaller(c->road + c->mss, 1 << 20);   /* one more has left the road */
    } else if (c->same == 3 && !seq_before(c->una, c->repair_end)) {
        too_much(c);
        c->road = c->slow + 3 * c->mss;
        c->repair = c->resend = true;
        c->repair_end = c->max;
        c->timing = false;
    }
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
        went_well(c, n);
    } else if (s->ack == c->una && c->una != c->max && segment_length(s) == 0 && s->window == c->window) {
        says_the_same(c);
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
    if (c->max != c->una) {
        if (c->tries == 1) too_much(c);
        c->road = c->mss;
        c->repair = c->resend = false;
        c->repair_end = c->max;
        c->same = 0;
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
    if (c->road < most) most = c->road;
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
        if (c->resend) {
            c->resend = false;
            uint32_t n = smaller(c->out.size, c->mss);
            c->timer = now + c->timeout;
            send_piece(c, s, room, c->una, n, now);
            return true;
        }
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

static void test_repair(void) {
    open_it();
    write_(1000);
    for (uint32_t i = 0; i < 10; i++) SAYS(1 + i * 100, 1, ACK, 100);
    hear(1, 101, ACK, "");
    uint64_t before = now;
    hear(1, 101, ACK, ""), hear(1, 101, ACK, "");
    SILENT();
    hear(1, 101, ACK, "");
    SAYS(101, 1, ACK, 100);                             /* the third time: no need to wait for the clock */
    SILENT();
    CHECK_INT(c->slow, 450);
    hear(1, 301, ACK, "");                              /* that filled the hole, but there's another one */
    SAYS(301, 1, ACK, 100);
    hear(1, 1001, ACK, "");
    CHECK(!c->repair);
    CHECK_INT(c->road, 450);
    CHECK_INT(now, before);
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
    test_repair();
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

/* 20 downloads share a narrow road. They need 8 s if nothing is wasted, and should get close to that. */
static void test_narrow(void) {
    struct plan p = quiet();
    p.road.rate = 500000;
    p.road.queue = 30000;
    p.talks = 20;
    p.down = 200000;
    CHECK_INT(run(&p), FINISHED);
    CHECK(w.now < 11 * SECOND);
}

int main(void) {
    test_quiet();
    test_strangers();
    test_bad();
    test_slow_reader();
    test_narrow();
    return check_result();
}
```
:::

## Self-check

> [!CHECK]
> - How can a network be completely full, and yet hardly anything arrives?
> - What do three equal answers tell you that the clock doesn't?
> - Why does it go up slowly and down quickly?
> - On which network is this method unnecessarily slow?

## Checkpoint

The program is correct and polite, as far as we know. But how far do we know it? Next: [F4.5: The case that breaks it](/tracks/c-full-scale/f4-5-the-case-that-breaks-it), where a machine looks for it.
