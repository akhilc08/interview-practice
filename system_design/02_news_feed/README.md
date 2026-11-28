# System Design Mock 2: News Feed

**Prompt:** Design a social news feed where users follow other users, publish posts, and see a personalized, reverse-chronological feed of posts from people they follow.

**Result:** Lean No Hire (graded against a mid-to-senior bar). Second mock ever.

---

## My Attempt

### Requirements
**Functional**
- Users can follow / unfollow other users
- Users can post / delete posts (mostly text, optional image or short video, Twitter-like)
- Users see a feed of posts from people they follow, in reverse chronological order

**Non-functional**
- Availability > consistency, eventual consistency
- Scale: 200M DAU, 50M new posts/day (20% with media), ~200 follows per user, a few accounts with tens of millions of followers
- Feed loads under 500 ms (p99)

### Estimates
- Reads: 2×10^8 DAU × 10 opens = 2×10^9/day ÷ 10^5 s ≈ **20K QPS**, ×5 peak = **100K QPS**
- Writes: 50M posts + ~200M follow/unfollow events ≈ 2.5×10^8/day ≈ **2,500/s**, ×5 peak = **12.5K/s**
- Follows, not posts, are most of the raw writes

### Core Entities
User, Following, Post, Feed

### API (final version on the board)
```
GET    /feed            params: timeoflastpost, lastpostID
POST   /posts           params: post text, post image
POST   /followee        params: followee
DELETE /posts/id
DELETE /followee/id
```
- User ID comes from the JWT, not a parameter
- Cursor = (timestamp, postID); ties broken by post ID; no cursor = start from newest
- Follow and unfollow are both idempotent

### High-Level Design
```
Client ─▶ API Gateway ─┬─▶ Feed service ──▶ Feed cache ◀─┐
                       ├─▶ Follow/unfollow ─▶ Follower DB │
                       └─▶ Upload/delete ──▶ Queue ───────┴─▶ Posts DB ◀─▶ Image/video store
```
- Feed cache: per reader, filled on first open, batches of 20
- Posts table PK: (userID, timestamp, postID), sharded by user ID
- Celebrities (>1M followers): flagged on the follow record, their posts fetched at read time and merged instead of copied into every cache
- Fan-out happens **after** the post request returns, through a queue with ack-after-confirm retries
- Cache entries keyed by reader + post ID, so duplicate writes are harmless

---

## Grader Scores
| Area | Score |
|---|---|
| Requirements and scoping | 3/4 |
| Capacity estimation | 2/4 |
| API and data model | 2/4 |
| High-level design | 2/4 |
| Deep dives and trade-offs | 2/4 |
| Communication | 2/4 |

**Strengths**
- Clear requirements and read-QPS math
- Spotted the celebrity fan-out problem and worked toward a hybrid read-time merge
- Async fan-out after the response, retries, idempotent cache writes
- Self-corrected on the follower-table direction

**Work on**
1. Quantify write amplification first in feed-style problems
2. REST conventions (lost a lot of time here)
3. Don't defer the data model: for every store, write the key and the queries it serves
4. Close open questions: give a rough guess, flag it, come back

---

## What Was Missing (Corrected Design)

### The key number
**50M posts/day × ~200 followers ≈ 10 billion cache writes/day (~100K/s).** This is why fan-out is the central problem.

### API, cleaned up
```
GET    /feed?cursor=<opaque>&limit=20   → { posts: [...], nextCursor }
POST   /posts                           → create a post
DELETE /posts/{postId}                  → delete a post
POST   /follows/{userId}                → follow
DELETE /follows/{userId}                → unfollow
```
Rules: plural nouns, IDs in the path, the verb says the action. Cursor can be one opaque value (time-sortable post IDs make it a single ID).

### Corrected high-level design
```
Client ─▶ API Gateway ─┬─▶ Feed service ──▶ Feed cache (post IDs per reader)
                       │        │                + celebrity posts merged at read time
                       │        └─▶ Post cache / Posts DB (hydrate IDs → full posts)
                       │
                       ├─▶ Follow service ─▶ Follower DB (stored both directions)
                       │
                       └─▶ Post service ─▶ Posts DB ─▶ Queue ─▶ Fan-out workers ─▶ follower feed caches
                                                                     │
                                                                     └─ "who follows X?" from Follower DB

Media: client ─(pre-signed URL)─▶ Object store (S3) ─▶ CDN ─▶ viewers
```

### The four fixes
1. **Fan-out workers** between the queue and the caches. Consume the post-created event, look up followers by followee ID, batch-write post IDs to each follower's feed cache, retry idempotently, remove IDs on delete. Skip celebrities (pull at read time) and optionally inactive users.
2. **Follower graph stored twice**: keyed by followee (for fan-out: "who follows X?") and keyed by follower (for cold feed builds: "who does Y follow?"). Every follow/unfollow writes both.
3. **Feed cache holds a capped, time-ordered list of post IDs only**, not full content. Posts are hydrated from a post cache. Keeps feeds small, and edits/deletes happen in one place.
4. **Media out of band**: client uploads directly to object storage with a pre-signed URL, served via CDN, post stores only the reference.

Also: shard and replicate the databases to remove single points of failure.
