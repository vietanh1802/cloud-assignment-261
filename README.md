# CO3141 Cloud Computing – Semester 261

Group repository for the **mini-project** and the **seminar** of CO3141 Cloud Computing (HCMUT, semester 261). Both run on **Amazon Web Services**.

| Member | GitHub |
|---|---|
| Việt Anh | [@vietanh1802](https://github.com/vietanh1802) |
| Khoa | [@Tehma123](https://github.com/Tehma123) |
| Nam | [@R1kk4-213](https://github.com/R1kk4-213) |

> **Status:** the mini-project app is complete and deploys with one command (`cdk deploy --all`). How to deploy, sign in, run the Demo Lab, load test and run the tests: [project/README.md](project/README.md). The seminar demos are in `seminar/`.

---

## Mini-project: A course registration system that survives "everyone clicks at once"

When registration opens, thousands of students hit the system in the same few seconds. We built the same registration service in **three stages**, from naive to cloud-native, inside one web app: a student site, an admin site for the registrar's office, and a **Demo Lab** page that fires a simulated "registration opens" burst at any stage and shows the result live. Measurements for the report come from k6 runs.

### Questions we want to answer
1. When thousands of requests arrive at the same time, which architecture returns the fewest errors?
2. Which architecture guarantees that no class goes over capacity and no student is registered twice?
3. Putting a queue in the middle trades speed for safety. How much longer do users wait for a result, and how much does it cost?

### Architecture

```
Browser ──► CloudFront + S3 (static pages, Alpine.js, Tailwind)
        ├─► Cognito Hosted UI (sign-in; 3 demo students + 1 admin)
        └─► API Gateway HTTP API (JWT authorizer)
              ├─ student routes ──► Lambda receiver ──► SQS ──► Lambda worker (max N concurrent) ──► DynamoDB
              │                                          └─► DLQ ──► admin "retry" page
              ├─ admin routes   ──► round, monitor, courses, failed requests
              ├─ Demo Lab       ──► 20 "virtual student" Lambdas ──► test routes of stage 1 / 2 / 3
              └─ test routes (secret header) ──► stage 1 (read-then-write) / stage 2 (atomic) / stage 3
k6 (Docker or local) ──► test routes;  seed.py / verify.py read DynamoDB directly
CloudWatch dashboard: Lambda concurrency, queue depth, DynamoDB throttling, errors
```

**AWS services:** API Gateway, Lambda, SQS, DynamoDB, S3, CloudFront, Cognito, Secrets Manager, CloudWatch. All of it is one AWS CDK (Python) app: `cdk deploy --all` builds it and `cdk destroy --all` removes it.

### Three stages

| Stage | How it works | What it should show |
|---|---|---|
| **Stage 1 – Naive** | Lambda reads the remaining seats, then writes if a seat is free. | A race condition: two students can take the last seat, so the class is overbooked. |
| **Stage 2 – Atomic** | DynamoDB conditional writes. | No overbooking, but under a burst the provisioned table gets throttled and requests fail. |
| **Stage 3 – Buffered** | Requests go into SQS, and a worker with limited concurrency processes them (*queue-based load leveling*). | No overbooking and no lost requests. Results arrive a bit later. |

### Key technical decisions
- **Atomic writes.** The worker uses a DynamoDB transaction with two operations. Either both succeed or neither does:
  - increment the class's enrolled count, on the condition `enrolled < capacity`;
  - create the registration record, on the condition `attribute_not_exists`.
- **Idempotency.** SQS delivers *at least once*, so the same message can arrive twice. Every request carries a client-generated `requestId`, and the result is written conditionally on that `requestId`, so retries never create duplicate registrations.
- **Throttle knob.** We set the maximum concurrency of the SQS event source to N = 2, 5 or 10. This lets us study the trade-off between throughput and pressure on DynamoDB.
- **Partial batch failures.** With `ReportBatchItemFailures`, only the failed messages are retried. A dead-letter queue catches messages that keep failing.
- **Async result delivery.** Stage 3 immediately returns "processing" together with the `requestId`. The browser then polls the status endpoint until a result is ready.

### Experiment plan
- **Baseline scenario:** 20 classes × 50 seats (1,000 seats in total), and 5,000 virtual students clicking within 10 seconds.
- **Correct outcome:** exactly 1,000 successful registrations, and no class over 50.
- **Metrics:**
  - number of over-capacity seats;
  - number of duplicate registrations;
  - HTTP 5xx error rate;
  - p95 accept latency;
  - time until the final result;
  - queue depth over time;
  - DynamoDB throttled requests;
  - cost per 10,000 registrations.
- **Variables:**
  - number of requests (1k / 5k / 10k);
  - worker concurrency N;
  - DynamoDB capacity mode (provisioned or on-demand).

### Scope
- **Done:**
  - student pages: sign in (Cognito), class list with live seats, register, status, my classes, cancel;
  - admin pages: open/close the round, live monitor, edit capacity, add classes, CSV export, retry failed requests;
  - Demo Lab: all three stages side by side, simulated burst up to 5,000 students, live numbers, comparison table;
  - infrastructure as code (AWS CDK), CloudWatch dashboard;
  - k6, seed and verify scripts; one test suite (API + Playwright) that runs locally and against the deployed app.
- **Not done (future work):** a waitlist when a class is full, WebSocket push instead of polling, per-user rate limits.

---

## Seminar: Observability on AWS with CloudWatch, X-Ray and OpenTelemetry

**Central question:** when an application on AWS becomes slow or starts failing, how do we notice right away and pinpoint the broken part, while keeping monitoring costs under control and avoiding lock-in to a single tool?

**Key message:** good observability needs all three signal types (metrics, logs and traces). Alerts should be based on service-level objectives (SLOs). Instrumentation should use an open standard, so that switching backends is a configuration change only.

### Topics
1. **The three signal types:** metrics, logs and traces, and what each one is good for.
2. **SLI, SLO, SLA, error budget,** and the two indicators used to judge monitoring: **MTTD** (mean time to detect) and **MTTR** (mean time to recover).
3. **The AWS toolbox:**
   - CloudWatch (metrics, Logs Insights, alarms, dashboards);
   - X-Ray (distributed tracing, service map);
   - CloudTrail (who changed what).
4. **OpenTelemetry and ADOT (AWS Distro for OpenTelemetry):** the SDK, the Collector and OTLP.
5. **Cost control:**
   - what the free tier covers;
   - the three usual reasons costs blow up: verbose logs, high-cardinality metrics, and no log retention period.

### Live demo
1. A Python Lambda function that calls DynamoDB. It has two switches set through environment variables: a random error rate and an artificial latency.
2. Attach the ADOT Lambda layer and enable active tracing. This gives automatic instrumentation with no code changes.
3. A CloudWatch dashboard for invocations, errors and latency, with log retention set to 3–7 days.
4. A CloudWatch alarm that sends an email through SNS when errors cross a threshold.
5. Turn on the error switch and measure **MTTD**: the time from when the fault starts to when the alert email arrives.
6. Turn on the latency switch and use **X-Ray** to show exactly which step is slow.
7. Use **Logs Insights** to query the failed requests.
8. **No vendor lock-in:** run the same code locally and send traces to **Jaeger** by changing only the exporter configuration.

---

## Timeline

| Date | Milestone |
|---|---|
| 09/10/2026 | Project introduction (3 slides) and seminar topic submission |
| Weeks 12–14 | Seminar presentation in class |
| 12/12/2026 | Final submission: report, slides, source code, presentation videos |

## Repository layout (all-in-one branch `final-all`)

This branch combines the latest code, slides, report, and video script for both the mini-project and the seminar:

```
project/          Mini-project: course registration system (MyBK-styled UI, see project/README.md)
  app/            CDK app (9 stacks), Lambda code for stages 1–3, web UI, local server, tests
  tools/          k6 load test, seed, verify
  analysis/       17-run load-test analysis notebook & CloudWatch fetcher
report/           Mini-project final report (LaTeX source, figures, build.ps1)
slides/           Mini-project presentation slides (LaTeX Beamer)
video/            Mini-project video presentation script (script.md)
seminar/          Seminar: observability demos on AWS
  logs/           Structured logs, Logs Insights, metric filter + alarm, local Jaeger
  alarms/         Metrics, dashboard, SLO-based alarm + SNS email, TTD/TTR measurement
seminar-slides/   Seminar presentation slides, PetAdoptions demo runbook, speaker notes & assets
.github/          CI workflows
```
