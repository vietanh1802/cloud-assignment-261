# Glossary

Shared terminology used across the codebase, web UI, README, report, and slides.

## Three designs

| Term | Meaning |
|---|---|
| **Stage 1 – Naive** | Lambda reads the seat count and then writes—two separate operations. Concurrent requests expose Overbooking. Code: `app/services/stage1/` |
| **Stage 2 – Atomic** | Lambda writes directly to DynamoDB using a conditional transaction. A burst overwhelms the provisioned table before it can scale, so students receive Failed responses. Code: `app/services/stage2/` |
| **Stage 3 – Buffered** | Main design. Receiver accepts the request → SQS → workers (up to N) → conditional transaction. Zero Overbooking, zero Failed; the trade-off is waiting for the result. Code: `app/services/stage3/` |
| **N** | Maximum concurrent Stage 3 workers (`max_concurrency` on the SQS event source). CDK context parameter `-c n=`, default `5` |

## Outcomes of a registration request

| Term | Meaning | In the API |
|---|---|---|
| **Accepted** | Stage 3 has received the request and enqueued it; outcome is not ready yet | `202`, `status: processing` |
| **Registered** | Registration succeeded; a `Registration` record exists | `status: ok` |
| **Rejected** | Legitimately declined by business rules: class is full or student already registered for that class | `status: full` / `duplicate` |
| **Failed** | System could not process the request (throttling, error). Distinct from Rejected: Failed is a system failure | `5xx` (Stages 1, 2), `status: failed` (Stage 3) |
| **Overbooking** | Seats beyond capacity: Σ max(0, count of `Registration` records − capacity) across all classes. Counts actual records rather than trusting the `enrolled` counter | |

## Latency metrics

| Term | Meaning |
|---|---|
| **Accept latency** | Time from sending `POST /register` until receiving the HTTP response (Stage 3: `202` response) |
| **Time to result** | Time from clicking register until the final outcome (Registered or Rejected) is known. Equals Accept latency in Stages 1 and 2; includes queue wait time in Stage 3 |

## Other

| Term | Meaning |
|---|---|
| **Burst** | A large volume of requests arriving within a few seconds, such as when a registration round opens |
| **Registration round (round)** | The time window during which an admin allows students to register (`Config.round`: `open` / `closed`) |
