# System Design Mock 1: Rate Limiter

**Prompt:** We have a public API called by many clients. Some send too many requests (buggy scripts, abuse). Design a system that limits how many requests a client can make so no one can overwhelm the servers or hog capacity.

---

## 1. Requirements

### Functional
1. Limit each client to a set number of requests per time window (e.g. 100/min).
2. Each endpoint can have its own limit (e.g. `/login` → 5/min), defined by us in config. Admin tooling to edit rules is out of scope.
3. Identify clients by **user account or API key** when authenticated, and by **IP address** when not (e.g. login).
   - Per account, not per session: otherwise an abuser just logs in again for a fresh limit.
   - IP limits must be generous, since many users can share one IP (campus, office NAT).
4. Over the limit → reject with **`429 Too Many Requests`** and a **`Retry-After`** header.

### Non-functional
1. **Highly available, eventually consistent counts.** Letting ~105 requests through instead of 100 is acceptable; an outage is not.
2. **Failure mode:** if the central limiter is down, fall back to rough per-gateway in-memory limits. Don't fail fully open (abuse) or fully closed (the limiter becomes a 100% outage).
3. **Low latency:** adds < ~5ms per request (ideally ~1ms). Counters must be in memory.
4. **Scale:** ~50M clients, ~1M requests/sec at peak.

---

## 2. Core Entities
- **Rule**: `{ endpoint: "/login", limit: 5, window: 1 min, identify_by: IP }`
- **Client**: user ID / API key / IP
- **Request**: endpoint + client
- **Counter**: requests by this client to this endpoint in the current window, keyed by **client + endpoint** (so using search doesn't eat login attempts)

---

## 3. API
Internal only. The caller sends just who and what; the limiter looks up the rule and counter itself (never trust a caller-supplied counter).

```
POST /ratelimit/check
Request:  { clientId: "user_123", endpoint: "/login" }
Response: { allowed: false, remaining: 0, retryAfterSeconds: 42 }
```

- POST, not GET/PUT: the check increments a counter, so it isn't idempotent.
- The service turns `allowed: false` into `429` + `Retry-After`. Optionally send `X-RateLimit-Remaining` on every response.

---

## 4. High-Level Design

```
                          ┌──────────────┐
                          │  Rules DB    │  (rarely changes)
                          └──────┬───────┘
                                 │ cached in gateway memory, refresh ~30s
                                 ▼
Client ─▶ Load Balancer ─▶ API Gateway(s) ◀──INCR / check──▶ Redis Cluster (counters)
                                 │
                  allowed ───────┤──────── rejected → 429 + Retry-After
                                 ▼
                   Login / Search / ... services
```

**Why the gateway, not each service:**
- Rejects abusive requests earliest, before they use backend resources.
- One implementation instead of every team building its own.
- The gateway already authenticates, so it knows the client ID.
- Tradeoff: the gateway does more work and becomes more critical (hence the fallback).

**Why Redis for counters:** in memory (fast), atomic `INCR`, automatic key expiry fits time windows.

The gateway talks to Redis directly through a Redis client library with pooled connections (~0.5ms round trip). If the limiter were split into its own service, gateway → limiter would be gRPC.

---

## 5. Deep Dives

### Algorithm

**Fixed window counter**
```
key = "rl:user_123:/search:2026-11-27T14:05"   (minute in the key, no manual reset)
INCR key ; EXPIRE key 60 ; reject if count > 100
```
- Pros: 1 op, tiny memory, simple.
- Con: boundary burst. 100 requests at 14:04:59 + 100 at 14:05:00 = 200 in 2 seconds.

**Sliding window log**
- Store every request timestamp in a Redis sorted set; drop entries older than 60s; count the rest.
- Exact, but memory-heavy: 8 B × 100 × 50M = **40 GB**, realistically several hundred GB with sorted-set overhead.

**Sliding window counter** (chosen)
- Keep only the previous and current fixed-window counts, weighted by overlap:
```
at 14:05:15 → 45s of the previous minute still in the last 60s
estimate = current + previous × 45/60 = 30 + 80 × 0.75 = 90  → allow
```
- Assumes the previous window's requests were evenly spread. Close enough in practice.

| Algorithm | Memory | Accuracy | Boundary burst |
|---|---|---|---|
| Fixed window | 1 counter | Rough | Yes (up to 2×) |
| Sliding window log | Every timestamp | Exact | No |
| Sliding window counter | 2 counters | Very close | Mostly fixed |
| Token bucket | Tokens + last refill time | Good | Allows controlled bursts (AWS, Stripe) |

### Scaling Redis
- 1M checks/sec ÷ ~100K ops/sec per Redis = **at least 10 shards**. Plan ~15–20 for headroom, each with a replica for failover.
- **Shard key = client + endpoint**:
  1. Every check looks up exactly that key, so each check hits one shard.
  2. 50M clients hash evenly, so no hot shards. (Sharding by endpoint or time would create hot shards; random would force querying every shard.)
- This is key-based routing, not load balancing: a given counter lives on one specific shard.
- Use **consistent hashing** (Redis Cluster) so adding a shard moves only ~1/N of keys.
- **Hot key** (one abusive client hammering its shard): the gateway caches "user_123 blocked until 14:06:00" locally and rejects without calling Redis.

### Failure
- Redis call has a tight timeout (~5ms). On failure, use per-gateway local in-memory limits.

---

## 6. Not Covered
- **Race conditions:** two concurrent checks both read 99. Use atomic `INCR` or a Lua script for multi-step logic.
- **Multi-region:** global shared counters vs. per-region counters.

---

## 7. Feedback

**Went well**
- Good scoping (asked whether admin rule editing was in scope).
- Derived fixed window → found the boundary burst → sliding log → its memory cost → sliding window counter, without help.
- Revised answers when pushed and explained why (session → account, service → gateway, fail closed → fallback).
- Followed the structure: requirements → entities → API → high-level → deep dives.

**Work on**
1. Quantify everything. "Fast" became 200ms, about 40× too high. Know: memory ~100ns, SSD ~100µs, same-datacenter round trip ~0.5ms, cross-continent ~150ms.
2. Mental math with powers of ten (4 GB vs 40 GB slip). Thousand/million/billion/trillion = 3/6/9/12 zeros = KB/MB/GB/TB.
3. Say the *why* with the *what*.
4. Place the component being designed first; don't drift into designing unrelated services.
