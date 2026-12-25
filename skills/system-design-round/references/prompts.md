# Prompt bank

Nine original system design prompts, payments-flavoured and company-neutral. `scripts/report.py`
reads each `## <id>:` heading and the JSON block under it, so keep that shape. Concepts follow the
common four-step approach (use cases and constraints, high-level design, core components, scaling),
credited in the README to the system-design-primer; nothing here is copied from it.

Per prompt, the JSON block holds:

- `say`: the deliberately vague one-line prompt Leslie opens with (worded fresh each time).
- `hidden`: requirements and numbers revealed only when a question reaches them (`trigger`).
- `must_cover`: what a good design includes, each tied to an axis; `key: true` items set the caps.
- `probes`: deep-dive angles per interviewer (angles, never lines to speak).
- `curveballs`: scenario seeds `plan` can pick, beyond the general pool.
- `pitfalls`: common mistakes, for the debrief.
- `reference`: the reference design, shown only in the report: `simple` (the workable first version), a
  component list and a Mermaid diagram of the scaled design.

## wallet: Wallet
```json
{
 "id": "wallet",
 "title": "Wallet",
 "kind": "online",
 "say": "Design a wallet service, a bit like a PayPal balance, where users can add money, withdraw it and send it to each other.",
 "hidden": [
  {
   "id": "volume",
   "text": "10 million users; about 200 transfers per second at peak, five times that on paydays",
   "trigger": "a question about scale or traffic"
  },
  {
   "id": "currency",
   "text": "one currency (EUR) for now; multi-currency is out of scope",
   "trigger": "a question about currencies"
  },
  {
   "id": "rules",
   "text": "balances may never go negative; each user has a daily outgoing limit",
   "trigger": "a question about business rules, limits or overdraft"
  },
  {
   "id": "funding",
   "text": "top-ups come from a card provider and withdrawals go out in bank batches; both take time and can fail or be reversed",
   "trigger": "a question about how money gets in and out"
  },
  {
   "id": "targets",
   "text": "a transfer should complete in under 300ms at p99, availability 99.95%, and a balance must never be wrong",
   "trigger": "a question about latency, availability or correctness targets"
  },
  {
   "id": "history",
   "text": "users see their full history, and regulation requires keeping every movement for seven years",
   "trigger": "a question about history, audit or regulation"
  }
 ],
 "must_cover": [
  {
   "id": "ledger",
   "text": "an append-only double-entry ledger; balances derived from or reconciled against it",
   "axis": "api_data",
   "key": true
  },
  {
   "id": "atomic-transfer",
   "text": "debit and credit written in one transaction",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "no-double-spend",
   "text": "concurrent transfers cannot overdraw an account (row lock, conditional update or serialisable transaction)",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "idempotent-moves",
   "text": "idempotency keys on transfers, top-ups and withdrawals",
   "axis": "api_data",
   "key": true
  },
  {
   "id": "async-funding",
   "text": "top-ups and withdrawals as state machines (pending, completed, failed, reversed) reconciled with the provider and bank",
   "axis": "architecture",
   "key": true
  },
  {
   "id": "authz",
   "text": "users can only move their own money; stronger authentication for withdrawals and new payees",
   "axis": "security",
   "key": true
  },
  {
   "id": "balance-read",
   "text": "fast balance reads from a maintained balance column or cache, with the ledger as the source of truth",
   "axis": "scalability",
   "key": false
  },
  {
   "id": "partitioning",
   "text": "partitioning by account, and the trade-off for transfers across partitions (saga with compensation vs distributed transaction)",
   "axis": "scalability",
   "key": false
  },
  {
   "id": "audit",
   "text": "an immutable history kept for seven years",
   "axis": "security",
   "key": false
  },
  {
   "id": "holds",
   "text": "holds on pending withdrawals and handling of reversed top-ups so the balance never goes negative",
   "axis": "reliability",
   "key": false
  }
 ],
 "probes": {
  "Leslie": [
   "what a transfer request and response look like, and what a retry gets back",
   "how a balance is computed and kept consistent with the ledger",
   "a transfer between two accounts that live on different partitions"
  ],
  "Dennis": [
   "the card provider confirms the same top-up twice",
   "the database primary fails over in the middle of a transfer",
   "how you would notice a balance that drifted from the ledger"
  ]
 },
 "curveballs": [
  "a payroll partner moves payday: transfers jump tenfold for an hour, well beyond the stated fivefold peak"
 ],
 "pitfalls": [
  "a mutable balance column updated without a lock",
  "debit and credit in separate transactions",
  "no idempotency on transfers",
  "treating top-ups as instant and final"
 ],
 "reference": {
  "simple": "One wallet service and one PostgreSQL database: accounts with a balance column, an append-only entries table, and an idempotency table with a unique (user, key), all written in the same transaction. A transfer either locks both account rows in account-id order (so A to B and B to A cannot deadlock) or debits with a conditional UPDATE ... WHERE balance >= amount, then writes both entries. Top-ups and withdrawals are rows with a status that a worker moves on as the provider and bank reply; a pending withdrawal places a hold on the balance.",
  "components": [
   "API gateway with authentication and step-up for withdrawals",
   "wallet service (accounts, transfers, limits)",
   "PostgreSQL: accounts, ledger entries and idempotency keys in the same transaction (later partitioned by account id)",
   "funding service: card provider top-ups and bank payout batches as state machines",
   "reconciliation job comparing ledger, balances, provider and bank",
   "outbox and queue for events and notifications",
   "read replica or cache for history and balance reads"
  ],
  "mermaid": "flowchart LR\n  U[User app] --> GW[API gateway]\n  GW --> WS[Wallet service]\n  WS --> DB[(Accounts, ledger, idempotency keys)]\n  WS --> RR[(Read replica / cache)]\n  WS --> FS[Funding service]\n  FS --> CP[Card provider]\n  FS --> BK[Bank batches]\n  REC[Reconciliation] --> DB\n  REC --> FS\n  WS --> OB[(Outbox)]\n  OB --> Q[[Queue]]\n  Q --> N[Notifications]"
 }
}
```

## payment-links: Payment links
```json
{
 "id": "payment-links",
 "title": "Payment links",
 "say": "Design a service that lets merchants create a link their customer can open to pay.",
 "hidden": [
  {
   "id": "volume",
   "text": "about 2 million links created a day, 20% get paid; peak 3x on weekday afternoons",
   "trigger": "a question about scale or traffic"
  },
  {
   "id": "expiry",
   "text": "links expire (default 7 days) and can be single-use or reusable",
   "trigger": "a question about link lifecycle"
  },
  {
   "id": "payment-provider",
   "text": "the actual charge goes through an existing internal payments API that can be slow (p99 2s) and occasionally fails",
   "trigger": "a question about how the payment itself happens"
  },
  {
   "id": "notify",
   "text": "merchants must learn the outcome within a minute, by webhook",
   "trigger": "a question about what the merchant needs to know"
  },
  {
   "id": "targets",
   "text": "the pay page must be available 99.95% and load in under a second",
   "trigger": "a question about availability, latency or deadlines"
  }
 ],
 "must_cover": [
  {
   "id": "link-id",
   "text": "unguessable link ids (random, not sequential)",
   "axis": "security",
   "key": true
  },
  {
   "id": "link-store",
   "text": "a links table with status, amount, currency, expiry, single-use flag",
   "axis": "api_data",
   "key": true
  },
  {
   "id": "pay-idempotency",
   "text": "a double click or retry must not charge twice (idempotency key per link attempt)",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "async-provider",
   "text": "the call to the payments API is isolated (timeout, retry, async status) from the page",
   "axis": "reliability",
   "key": false
  },
  {
   "id": "webhook-delivery",
   "text": "merchant notification through a queue with retries",
   "axis": "architecture",
   "key": true
  },
  {
   "id": "read-cache",
   "text": "link lookups served from a cache or read replica",
   "axis": "scalability",
   "key": false
  },
  {
   "id": "rate-limit",
   "text": "rate limiting on link creation per merchant",
   "axis": "security",
   "key": false
  }
 ],
 "probes": {
  "Leslie": [
   "what stops a single-use link being paid twice at the same moment",
   "what the link's status is while a payment is in flight and the payments API times out",
   "how the merchant's webhook and the link's status stay consistent"
  ],
  "Dennis": [
   "the payments API is down for ten minutes: what does the customer see",
   "how you would know links are failing before merchants tell you",
   "what an attacker does with a link id"
  ]
 },
 "curveballs": [
  "a marketing campaign sends one reusable link to a million people at once"
 ],
 "pitfalls": [
  "sequential link ids",
  "charging synchronously inside the page request with no timeout",
  "no protection against double payment of single-use links"
 ],
 "reference": {
  "components": [
   "edge layer (CDN, WAF, rate limits) in front of both the merchant API and the public pay page",
   "link service (create, read, expire)",
   "links table in PostgreSQL, read replica",
   "Redis cache for hot link reads",
   "payment orchestrator calling the payments API with idempotency keys",
   "outbox and queue (Kafka or SQS) for status events",
   "webhook dispatcher with retries and a dead-letter queue"
  ],
  "mermaid": "flowchart LR\n  M[Merchant] --> EDGE[Edge: WAF + rate limits]\n  C[Customer] --> EDGE\n  EDGE --> LS[Link service]\n  EDGE --> P[Pay page]\n  P --> LS\n  LS --> DB[(Links DB + replica)]\n  LS --> RC[(Redis cache)]\n  P --> PO[Payment orchestrator]\n  PO --> PAY[Payments API]\n  PO --> OB[(Outbox)]\n  OB --> Q[[Queue]]\n  Q --> WD[Webhook dispatcher]\n  WD --> M",
  "simple": "One link service and one PostgreSQL database: a links table with a unique random id; the pay page calls the payments API with an idempotency key and a timeout, and a status change writes a webhook job to a table that a worker sends with retries."
 },
 "kind": "online"
}
```

## webhook-delivery: Webhook delivery
```json
{
 "id": "webhook-delivery",
 "title": "Webhook delivery",
 "say": "Design the system that tells merchants about events on their payments by calling their webhook URL.",
 "hidden": [
  {
   "id": "volume",
   "text": "about 50 million events a day, bursts of 5,000 per second",
   "trigger": "a question about volume"
  },
  {
   "id": "guarantee",
   "text": "at-least-once delivery; merchants dedupe by event id; order is not guaranteed",
   "trigger": "a question about delivery guarantees or ordering"
  },
  {
   "id": "slow-endpoints",
   "text": "some merchant endpoints are slow (10s) or down for days",
   "trigger": "a question about merchant endpoint behaviour"
  },
  {
   "id": "retry-window",
   "text": "merchants expect retries for up to 3 days, and support needs to see what happened to any event",
   "trigger": "a question about retries or giving up"
  },
  {
   "id": "targets",
   "text": "first delivery attempts should go out within 5 seconds of the event",
   "trigger": "a question about availability, latency or deadlines"
  }
 ],
 "must_cover": [
  {
   "id": "durable-queue",
   "text": "events persisted to a durable queue before delivery",
   "axis": "architecture",
   "key": true
  },
  {
   "id": "backoff",
   "text": "retries with exponential backoff and jitter, and a dead-letter store",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "isolation",
   "text": "one slow or dead merchant cannot block others (per-merchant queues or concurrency limits)",
   "axis": "scalability",
   "key": true
  },
  {
   "id": "signing",
   "text": "payloads signed (HMAC with a per-merchant secret) with a timestamp against replay",
   "axis": "security",
   "key": true
  },
  {
   "id": "event-id",
   "text": "a stable event id so merchants can dedupe",
   "axis": "api_data",
   "key": false
  },
  {
   "id": "ssrf",
   "text": "webhook URLs validated against internal addresses (SSRF)",
   "axis": "security",
   "key": false
  },
  {
   "id": "attempt-log",
   "text": "an attempts table for the dashboard and support",
   "axis": "api_data",
   "key": false
  }
 ],
 "probes": {
  "Leslie": [
   "the schema for events and attempts",
   "how a merchant tells a retry from a new event",
   "what order guarantee you promise and why"
  ],
  "Dennis": [
   "one merchant's endpoint hangs for 30 seconds on every call",
   "the queue backs up by two hours: what alerts",
   "someone registers http://169.254.169.254 as their URL"
  ]
 },
 "curveballs": [
  "a bug re-emits every event from the last 24 hours"
 ],
 "pitfalls": [
  "delivering inline from the payment flow",
  "fixed-interval retries with no jitter",
  "a shared worker pool that one dead endpoint can exhaust"
 ],
 "reference": {
  "components": [
   "event producer writes to an outbox",
   "Kafka topic partitioned by merchant for intake only",
   "dispatchers hand each delivery to per-merchant work queues with concurrency caps, so a slow merchant never blocks a partition",
   "retry topics by delay (1m, 10m, 1h) with backoff and jitter",
   "dead-letter store and dashboard after 3 days",
   "attempts table in PostgreSQL",
   "signing with per-merchant secrets from a secrets manager",
   "egress proxy that blocks internal ranges"
  ],
  "mermaid": "flowchart LR\n  PS[Payment services] --> OB[(Outbox)]\n  OB --> K[[Kafka intake]]\n  K --> D[Dispatchers]\n  D --> MQ[[Per-merchant queues]]\n  MQ --> W[Delivery workers]\n  W --> EP[Egress proxy]\n  EP --> MW[Merchant endpoint]\n  W --> RT[[Retry topics]]\n  RT --> MQ\n  W --> DLQ[(Dead letters)]\n  W --> AT[(Attempts DB)]",
  "simple": "Events written to a table in the same transaction as the payment change; a pool of workers polls pending deliveries, signs and sends them, and reschedules failures with backoff; attempts recorded in the same database."
 },
 "kind": "online"
}
```

## payouts: Merchant payouts
```json
{
 "id": "payouts",
 "title": "Merchant payouts",
 "say": "Design how merchants get their balance paid out to their bank account.",
 "hidden": [
  {
   "id": "schedule",
   "text": "daily payouts at a merchant-chosen time, plus on-demand payouts",
   "trigger": "a question about when payouts happen"
  },
  {
   "id": "volume",
   "text": "300,000 merchants, most paid daily; bank files go out in batches",
   "trigger": "a question about scale"
  },
  {
   "id": "bank-api",
   "text": "the bank accepts batch files and replies hours later; some payouts are rejected",
   "trigger": "a question about how money reaches the bank"
  },
  {
   "id": "holds",
   "text": "risk can put a hold on a merchant's balance at any time",
   "trigger": "a question about exceptions or risk"
  },
  {
   "id": "targets",
   "text": "payouts must reach the bank before the daily cut-off at 14:00; a missed cut-off delays every merchant a day",
   "trigger": "a question about availability, latency or deadlines"
  }
 ],
 "must_cover": [
  {
   "id": "ledger",
   "text": "balances derived from an append-only double-entry ledger",
   "axis": "api_data",
   "key": true
  },
  {
   "id": "exactly-once",
   "text": "each payout is created once even if the scheduler runs twice (unique key per merchant and period)",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "state-machine",
   "text": "a payout state machine (created, sent, confirmed, failed, returned)",
   "axis": "architecture",
   "key": true
  },
  {
   "id": "reconcile",
   "text": "reconciliation of bank replies against sent payouts",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "hold-race",
   "text": "a hold placed while a payout is being created is respected (locking or a consistent read)",
   "axis": "reliability",
   "key": false
  },
  {
   "id": "audit",
   "text": "an audit trail and four-eyes control on bank details changes",
   "axis": "security",
   "key": true
  }
 ],
 "probes": {
  "Leslie": [
   "how a balance is computed and why not a single balance column",
   "what makes the daily job safe to run twice",
   "the payout state transitions"
  ],
  "Dennis": [
   "the bank rejects 2% of a file",
   "the scheduler host dies halfway through the batch",
   "an attacker changes a merchant's bank account"
  ]
 },
 "curveballs": [
  "the bank's file endpoint is down at cut-off time"
 ],
 "pitfalls": [
  "a mutable balance column updated in place",
  "a cron job with no idempotency",
  "no reconciliation of what the bank actually paid"
 ],
 "reference": {
  "components": [
   "ledger service with double-entry postings in PostgreSQL",
   "payout scheduler (leader-elected) creating payouts with unique keys",
   "payout state machine",
   "bank file generator and SFTP/API connector",
   "reconciliation job matching bank replies",
   "holds checked in the same transaction as payout creation",
   "audit log of bank detail changes",
   "returned payouts post a reversal to the ledger so the balance is restored"
  ],
  "mermaid": "flowchart LR\n  SCH[Scheduler] --> PO[Payout service]\n  PO --> L[(Ledger)]\n  PO --> PDB[(Payouts)]\n  PO --> BF[Bank file generator]\n  BF --> BANK[Bank]\n  BANK --> REC[Reconciliation]\n  REC --> PDB\n  REC --> L\n  RISK[Risk holds] --> PO",
  "simple": "A daily job per merchant inside one service and one PostgreSQL database: compute the balance from ledger entries, insert a payout row with a unique (merchant, date) key, write the bank file, and mark rows sent; a second job applies the bank's replies."
 },
 "kind": "batch"
}
```

## idempotent-payments-api: Idempotent payments API
```json
{
 "id": "idempotent-payments-api",
 "title": "Idempotent payments API",
 "say": "Design the API merchants call to create a payment, so that retries never charge a customer twice.",
 "hidden": [
  {
   "id": "volume",
   "text": "4,000 payment creations per second at peak, 99.95% availability target",
   "trigger": "a question about load or availability"
  },
  {
   "id": "clients",
   "text": "client plugins retry on timeouts after 5 seconds, sometimes with a changed amount",
   "trigger": "a question about client behaviour"
  },
  {
   "id": "downstream",
   "text": "the card network call takes 1-3s and can time out with an unknown outcome",
   "trigger": "a question about the downstream call"
  },
  {
   "id": "regions",
   "text": "two regions active-active for availability",
   "trigger": "a question about deployment or regions"
  }
 ],
 "must_cover": [
  {
   "id": "key-scope",
   "text": "idempotency keys scoped per merchant, stored with a request fingerprint",
   "axis": "api_data",
   "key": true
  },
  {
   "id": "atomic-claim",
   "text": "an atomic claim of the key (unique constraint or conditional write) before any side effect",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "mismatch",
   "text": "a retry with a different payload is rejected, not replayed",
   "axis": "api_data",
   "key": true
  },
  {
   "id": "unknown-outcome",
   "text": "handling an unknown downstream outcome (pending state plus status query or reversal)",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "ttl",
   "text": "keys expire after a stated window",
   "axis": "api_data",
   "key": false
  },
  {
   "id": "multi-region",
   "text": "where the key lives with two active regions (home region or a globally consistent store)",
   "axis": "scalability",
   "key": false
  },
  {
   "id": "merchant-auth",
   "text": "keys and payments bound to the authenticated merchant, so one merchant's key never replays another's request",
   "axis": "security",
   "key": true
  }
 ],
 "probes": {
  "Leslie": [
   "two identical requests arrive 3ms apart",
   "the response a retry gets while the first is still in flight",
   "the idempotency table's columns and keys"
  ],
  "Dennis": [
   "one region goes down mid-request",
   "the card network times out",
   "the idempotency store becomes the bottleneck"
  ]
 },
 "curveballs": [
  "a client bug sends every request three times"
 ],
 "pitfalls": [
  "check-then-insert without a unique constraint",
  "keys not scoped per merchant",
  "replaying a stored response for a different payload"
 ],
 "reference": {
  "components": [
   "API gateway with auth",
   "payments service",
   "idempotency store (PostgreSQL unique (merchant, key) or DynamoDB conditional writes) with fingerprint and response",
   "pending/processing state for in-flight requests",
   "card network adapter with timeouts and status reconciliation",
   "home-region routing per merchant",
   "note: DynamoDB global tables do not give conditional writes across regions, so each merchant's keys live in its home region"
  ],
  "mermaid": "flowchart LR\n  M[Merchant] --> GW[API gateway]\n  GW --> PS[Payments service]\n  PS --> IS[(Idempotency store)]\n  PS --> PDB[(Payments DB)]\n  PS --> CN[Card network adapter]\n  CN --> NET[Card network]\n  REC[Status reconciler] --> CN",
  "simple": "One payments service and one PostgreSQL database: insert (merchant, key, request hash) with a unique constraint before calling the card network, store the response on that row, and return it on retries; a mismatched hash gets a 422."
 },
 "kind": "online"
}
```

## rate-limiter: API rate limiter
```json
{
 "id": "rate-limiter",
 "title": "API rate limiter",
 "say": "Design rate limiting for a public API used by many merchants.",
 "hidden": [
  {
   "id": "volume",
   "text": "60,000 requests per second across 40 API nodes",
   "trigger": "a question about traffic"
  },
  {
   "id": "limits",
   "text": "limits per merchant and per endpoint, e.g. 100 per second on payment creation, with short bursts allowed",
   "trigger": "a question about what the limits are"
  },
  {
   "id": "accuracy",
   "text": "a few percent over the limit is fine; adding more than 2ms latency is not",
   "trigger": "a question about accuracy or latency"
  },
  {
   "id": "failure",
   "text": "the API's availability target is 99.99%, and the limiter is on the request path",
   "trigger": "a question about the limiter's own failure"
  }
 ],
 "must_cover": [
  {
   "id": "algorithm",
   "text": "a named algorithm with its trade-off (token bucket, sliding window counter)",
   "axis": "tradeoffs",
   "key": true
  },
  {
   "id": "shared-state",
   "text": "shared counters across nodes (Redis with atomic scripts) or local limits with sync",
   "axis": "scalability",
   "key": true
  },
  {
   "id": "fail-open",
   "text": "a fail-open decision when the limiter store is unavailable",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "headers",
   "text": "429 with Retry-After and rate-limit headers",
   "axis": "api_data",
   "key": false
  },
  {
   "id": "config",
   "text": "limits configurable per merchant without a deploy",
   "axis": "architecture",
   "key": false
  },
  {
   "id": "identity",
   "text": "limits keyed on the authenticated merchant, not a spoofable header or the IP alone",
   "axis": "security",
   "key": true
  }
 ],
 "probes": {
  "Leslie": [
   "two nodes increment the same counter at once",
   "how a burst is allowed but sustained abuse is not",
   "what the merchant sees when limited"
  ],
  "Dennis": [
   "Redis has a failover and loses a minute of counters",
   "the limiter adds 10ms at p99",
   "one merchant gets DDoSed"
  ]
 },
 "curveballs": [
  "a large merchant asks for ten times their limit for one day"
 ],
 "pitfalls": [
  "a fixed window that allows 2x at the boundary",
  "a network round trip per request with no local fast path",
  "failing closed and taking the API down"
 ],
 "reference": {
  "components": [
   "limiter middleware in the API nodes",
   "Redis cluster with Lua token-bucket scripts",
   "local in-memory pre-check for very hot keys",
   "limits config service with cache",
   "fail-open with local fallback limits",
   "429 responses with Retry-After"
  ],
  "mermaid": "flowchart LR\n  C[Clients] --> LB[Load balancer]\n  LB --> API[API nodes + limiter middleware]\n  API --> R[(Redis cluster)]\n  API --> CFG[Limits config]",
  "simple": "A token bucket per merchant and endpoint kept in a single Redis, checked by middleware in each API node with an atomic script, failing open with a local limit if Redis is unreachable."
 },
 "kind": "online"
}
```

## fraud-scoring: Real-time fraud scoring
```json
{
 "id": "fraud-scoring",
 "title": "Real-time fraud scoring",
 "say": "Design a system that decides, while a payment is being made, whether it looks fraudulent.",
 "hidden": [
  {
   "id": "latency",
   "text": "the payment flow gives the fraud check a budget of 100ms at p99",
   "trigger": "a question about latency"
  },
  {
   "id": "features",
   "text": "signals include card velocity over 1 hour and 24 hours, device fingerprint, and merchant history",
   "trigger": "a question about what the decision uses"
  },
  {
   "id": "volume",
   "text": "3,000 payments per second at peak",
   "trigger": "a question about scale"
  },
  {
   "id": "feedback",
   "text": "chargebacks arrive weeks later and must feed back into the rules and model",
   "trigger": "a question about how it learns or improves"
  }
 ],
 "must_cover": [
  {
   "id": "feature-store",
   "text": "precomputed features in a low-latency store (velocity counters updated from a stream)",
   "axis": "architecture",
   "key": true
  },
  {
   "id": "timeout-default",
   "text": "a timeout with a defined default decision when scoring is slow",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "stream",
   "text": "a stream (Kafka) feeding feature updates asynchronously",
   "axis": "scalability",
   "key": true
  },
  {
   "id": "rules-model",
   "text": "rules plus a model, versioned, with shadow mode before rollout",
   "axis": "tradeoffs",
   "key": false
  },
  {
   "id": "pci",
   "text": "card data handled as PCI scope (tokens, not PANs)",
   "axis": "security",
   "key": true
  },
  {
   "id": "decision-log",
   "text": "every decision logged with its inputs for audit and training",
   "axis": "api_data",
   "key": false
  }
 ],
 "probes": {
  "Leslie": [
   "how the 24-hour card velocity is kept fresh",
   "what is stored per decision",
   "the scoring API contract"
  ],
  "Dennis": [
   "the feature store is slow for five minutes",
   "a new rule blocks 30% of good payments",
   "the stream falls an hour behind"
  ]
 },
 "curveballs": [
  "a fraud ring tests stolen cards with 1 euro payments across many merchants"
 ],
 "pitfalls": [
  "computing velocity with database queries at decision time",
  "no default when scoring times out",
  "raw card numbers in logs or features"
 ],
 "reference": {
  "components": [
   "scoring service called synchronously with a 100ms budget",
   "feature store (Redis or a key-value store) with velocity counters",
   "Kafka stream from payment events to feature updaters",
   "rules engine plus model server, versioned",
   "decision log to a data warehouse",
   "chargeback feedback pipeline for retraining"
  ],
  "mermaid": "flowchart LR\n  PAY[Payment flow] --> SC[Scoring service]\n  SC --> FS[(Feature store)]\n  SC --> RM[Rules + model]\n  PAY --> K[[Kafka]]\n  K --> FU[Feature updaters]\n  FU --> FS\n  SC --> DL[(Decision log)]\n  CB[Chargebacks] --> TR[Retraining]\n  TR --> RM",
  "simple": "A rules-only scoring service called synchronously with a 100ms timeout, reading velocity counters that a consumer of payment events keeps in Redis; a default decision when it times out."
 },
 "kind": "online"
}
```

## reconciliation: Settlement reconciliation
```json
{
 "id": "reconciliation",
 "title": "Settlement reconciliation",
 "say": "Design how we check that what the card schemes paid us matches the payments we recorded.",
 "hidden": [
  {
   "id": "files",
   "text": "each scheme and acquirer sends daily files in its own format, 5 to 50 million rows a day in total",
   "trigger": "a question about the input data"
  },
  {
   "id": "timing",
   "text": "files arrive late or twice, and corrections come days later",
   "trigger": "a question about arrival or corrections"
  },
  {
   "id": "matching",
   "text": "most rows match one-to-one by reference; some are fees, splits or batches",
   "trigger": "a question about how rows match"
  },
  {
   "id": "users",
   "text": "finance works the exceptions every morning and needs an audit trail",
   "trigger": "a question about who uses the output"
  },
  {
   "id": "targets",
   "text": "finance needs results by 08:00 each morning",
   "trigger": "a question about availability, latency or deadlines"
  }
 ],
 "must_cover": [
  {
   "id": "ingest-dedupe",
   "text": "file ingestion that is idempotent (file checksum or id, re-runs safe)",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "normalise",
   "text": "per-source parsers into one normalised record format",
   "axis": "architecture",
   "key": true
  },
  {
   "id": "matching-engine",
   "text": "a matching engine with exact and rule-based matching and an exceptions queue",
   "axis": "architecture",
   "key": true
  },
  {
   "id": "batch-scale",
   "text": "batch processing that scales (partitioned jobs, Spark or chunked workers)",
   "axis": "scalability",
   "key": true
  },
  {
   "id": "audit",
   "text": "an immutable audit trail of matches and manual resolutions",
   "axis": "security",
   "key": true
  },
  {
   "id": "late-data",
   "text": "late and corrected data re-opens or amends matches",
   "axis": "reliability",
   "key": false
  }
 ],
 "probes": {
  "Leslie": [
   "a file arrives twice",
   "a correction changes a row that was already matched",
   "how a one-to-many batch match stays consistent when one row is corrected"
  ],
  "Dennis": [
   "one acquirer's file is 10x bigger than usual",
   "the job fails at row 30 million",
   "finance says yesterday's numbers changed"
  ]
 },
 "curveballs": [
  "a scheme changes its file format without notice"
 ],
 "pitfalls": [
  "loading files without dedupe",
  "one giant job that must restart from zero",
  "editing matches in place with no audit"
 ],
 "reference": {
  "components": [
   "file landing zone (object storage) with checksums",
   "per-source parsers to a normalised format",
   "staging tables partitioned by date and source",
   "matching engine (batch, partitioned)",
   "exceptions queue and finance UI",
   "append-only audit log"
  ],
  "mermaid": "flowchart LR\n  SRC[Scheme files] --> LZ[(Object storage)]\n  LZ --> PR[Parsers]\n  PR --> ST[(Staging)]\n  ST --> ME[Matching engine]\n  PDB[(Payments)] --> ME\n  ME --> EX[Exceptions queue]\n  EX --> UI[Finance UI]\n  ME --> AU[(Audit log)]",
  "simple": "A nightly job that loads each file once (checksum recorded), normalises rows into a staging table, matches them to payments by reference in SQL, and writes unmatched rows to an exceptions table for finance."
 },
 "kind": "batch"
}
```

## notifications: Notification service
```json
{
 "id": "notifications",
 "title": "Notification service",
 "say": "Design a service other teams can use to send emails, SMS and push notifications to merchants.",
 "hidden": [
  {
   "id": "volume",
   "text": "20 million notifications a day, mostly email; they range from security codes to newsletters",
   "trigger": "a question about volume or the kinds of messages"
  },
  {
   "id": "providers",
   "text": "each channel uses an external provider with its own rate limits and outages",
   "trigger": "a question about how messages are sent"
  },
  {
   "id": "preferences",
   "text": "merchants can opt out of categories but never of security messages",
   "trigger": "a question about user preferences"
  },
  {
   "id": "templates",
   "text": "messages use templates in 6 languages",
   "trigger": "a question about content or localisation"
  },
  {
   "id": "targets",
   "text": "security codes must arrive within 10 seconds",
   "trigger": "a question about availability, latency or deadlines"
  }
 ],
 "must_cover": [
  {
   "id": "priority-queues",
   "text": "separate queues or priorities so bulk never delays urgent",
   "axis": "scalability",
   "key": true
  },
  {
   "id": "provider-failover",
   "text": "provider abstraction with retries and failover to a second provider",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "dedupe",
   "text": "dedupe so a retried request does not send twice",
   "axis": "reliability",
   "key": true
  },
  {
   "id": "prefs-check",
   "text": "preferences checked at send time, with security messages exempt",
   "axis": "api_data",
   "key": false
  },
  {
   "id": "pii",
   "text": "phone numbers and emails protected, message bodies with secrets not logged",
   "axis": "security",
   "key": true
  },
  {
   "id": "provider-throttle",
   "text": "per-provider throttling that respects each provider's rate limits",
   "axis": "scalability",
   "key": false
  },
  {
   "id": "receipts",
   "text": "bounces and delivery receipts fed back (suppression list, status)",
   "axis": "reliability",
   "key": false
  }
 ],
 "probes": {
  "Leslie": [
   "a caller retries the send after a timeout",
   "a merchant opts out while their message is in the queue",
   "the same message is sent once and the provider reports delivery twice"
  ],
  "Dennis": [
   "the SMS provider is down for 20 minutes",
   "a newsletter of 5 million emails starts at 9am",
   "a team sends the same message ten times by mistake"
  ]
 },
 "curveballs": [
  "a security incident requires notifying every merchant within an hour"
 ],
 "pitfalls": [
  "one queue for urgent and bulk",
  "logging one-time codes",
  "no dedupe on caller retries"
 ],
 "reference": {
  "components": [
   "notification API with idempotency keys",
   "priority queues (SQS or Kafka topics per priority)",
   "workers per channel with provider adapters and failover",
   "preferences service with cache",
   "template store, versioned, per language",
   "delivery status store and events",
   "dedupe store keyed by the caller's idempotency key; suppression list from bounces"
  ],
  "mermaid": "flowchart LR\n  T[Teams] --> API[Notification API]\n  API --> DD[(Dedupe store)]\n  API --> PQ[[Priority queues]]\n  PQ --> W[Channel workers]\n  W --> PR[Preferences]\n  W --> TPL[(Templates)]\n  W --> P1[Provider A]\n  W --> P2[Provider B]\n  P1 --> RC[Receipts + bounces]\n  RC --> ST[(Status store)]\n  W --> ST",
  "simple": "One notification service with an API that stores each request with an idempotency key, two queues (urgent and bulk), and workers that check preferences, render a template and call one provider per channel with retries."
 },
 "kind": "online"
}
```
