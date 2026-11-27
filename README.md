# CO3141 Cloud Computing – Semester 261

Group repository for the **mini-project** and the **seminar** of CO3141 Cloud Computing (HCMUT, semester 261). Both run on **Amazon Web Services**.

| Member | GitHub |
|---|---|
| Việt Anh | [@vietanh1802](https://github.com/vietanh1802) |
| Khoa | [@Tehma123](https://github.com/Tehma123) |
| Nam | [@R1kk4-213](https://github.com/R1kk4-213) |

> **Status:** planning phase. We are currently smoke-testing the AWS services we need, in two regions (`us-east-1` and `ap-southeast-1`). Tasks are tracked in [GitHub Projects](https://github.com/users/vietanh1802/projects/2).

---

## Mini-project: A course registration system that survives "everyone clicks at once"

When registration opens, thousands of students hit the system in the same few seconds. We will build the same registration service in **three versions**, from naive to cloud-native. Then we will replay a simulated "registration opens" load spike and use measured data to show which version stays up and never overbooks a class.

### Questions we want to answer
1. When thousands of requests arrive at the same time, which architecture returns the fewest errors?
2. Which architecture guarantees that no class goes over capacity and no student is registered twice?
3. Putting a queue in the middle trades speed for safety. How much longer do users wait for a result, and how much does it cost?

### Architecture

```
Browser ──► CloudFront + S3 (static web UI)
        └─► API Gateway ──► Lambda "receiver" ──► SQS ──► Lambda "worker" (max N concurrent) ──► DynamoDB
                                 └── (versions 1 & 2: write directly) ─────────────────────────► DynamoDB

k6 on EC2 (same region) ──► load test against API Gateway
CloudWatch: queue depth, errors, throttling, latency
```

**AWS services:** API Gateway, Lambda, SQS, DynamoDB, S3, CloudFront, CloudWatch. We also use EC2 to run the load generator.

### Three versions

| Version | How it works | What it should show |
|---|---|---|
| **1 – Naive** | Lambda reads the remaining seats, then writes if a seat is free. | A race condition: two students can take the last seat, so the class is overbooked. |
| **2 – Atomic write, no queue** | DynamoDB conditional writes. | No overbooking, but under a burst the provisioned table gets throttled and requests fail. |
| **3 – Queue + atomic write** | Requests go into SQS, and a worker with limited concurrency processes them (*queue-based load leveling*). | No overbooking and no lost requests. Results arrive a bit later. |

### Key technical decisions
- **Atomic writes.** The worker uses a DynamoDB transaction with two operations. Either both succeed or neither does:
  - increment the class's enrolled count, on the condition `enrolled < capacity`;
  - create the registration record, on the condition `attribute_not_exists`.
- **Idempotency.** SQS delivers *at least once*, so the same message can arrive twice. Every request carries a client-generated `requestId`, and the result is written conditionally on that `requestId`, so retries never create duplicate registrations.
- **Throttle knob.** We set the maximum concurrency of the SQS event source to N = 2, 5 or 10. This lets us study the trade-off between throughput and pressure on DynamoDB.
- **Partial batch failures.** With `ReportBatchItemFailures`, only the failed messages are retried. A dead-letter queue catches messages that keep failing.
- **Async result delivery.** Version 3 immediately returns "processing" together with the `requestId`. The browser then polls the status endpoint until a result is ready.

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
- **Required:**
  - list classes and remaining seats, register, view the result;
  - all three versions;
  - infrastructure as code (AWS CDK);
  - load-test scripts;
  - an analysis notebook.
- **Stretch goals:**
  - Cognito sign-in;
  - a waitlist when a class is full;
  - WebSocket push instead of polling.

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

## Repository layout

This repository holds the source code (application code, AWS CDK infrastructure, tests and demo scripts) and the seminar slides with their demo runbook. Other documents, drafts and raw measurement files are kept outside GitHub.

```
project/        Mini-project: course registration system
  infra/        AWS CDK stacks (planned)
  backend/      Lambda functions: receiver, worker, versions 1–3 (planned)
  web/          Static web UI on S3 + CloudFront (planned)
  loadtest/     k6 scripts and the EC2 load generator (planned)
  analysis/     Analysis notebooks (planned)
  tests/smoke/  Smoke tests for the AWS toolchain
seminar/        Seminar: observability demos
  logs/         Structured logs, Logs Insights, metric filter + alarm, local Jaeger
  alarms/       Metrics, dashboard, SLO-based alarm + SNS email, TTD/TTR measurement
seminar-slides/ Seminar slides (LaTeX Beamer), PetAdoptions demo runbook, fill-in checklist, speaker notes
.github/        CI workflows
```
