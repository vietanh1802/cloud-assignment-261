# Demo runbook: payment incident on PetAdoptions

Slides 22–36 tell this story. The trigger is the built-in error mode of `payforadoption-go`. It is switched with the SSM parameter `/petstore/errormode1`, so the demo needs no code change and no redeploy.

Source checked at upstream commit `0ec6e5f`:

| What | Where |
|---|---|
| The switch is read on every payment | `src/applications/microservices/payforadoption-go/payforadoption/repository.go`, lines 561–573 |
| Degradation paths (20% circuit breaker, 20% CPU and memory stress, 30% holds 100 Aurora connections, 30% slow but successful) | `payforadoption/utils.go`, lines 82–219 |
| JSON logs carry `trace_id` (32 hex digits) | `payforadoption/tracing_logger.go`; `main.go` uses `log.NewJSONLogger` |
| Traffic generator: 5 users every 2 minutes, journey includes `/Payment` | `src/applications/lambda/traffic-generator-node/index.js`; `src/cdk/bin/environment.ts` |

## Roles

| Person | Role in the story | Slides |
|---|---|---|
| Khoa | Breaks the system; reads metrics and the SLO | 27, 30, 31, 38 |
| Viet Anh | On-call engineer at the console; trace; rollback | 23–26, 32, 36 |
| Nam | Logs Insights and CloudTrail; evidence chain | 33–35 |

## 1. Deploy (2–3 days before the talk)

1. Confirm the AWS account allows CloudFormation with `CAPABILITY_NAMED_IAM`, CodeBuild, CodePipeline and EKS. A restricted lab account may not.
2. Create an AWS Budget alarm before deploying.
3. Deploy with the Quick Start, Method 1 (S3 source). Keep `ENABLE_OPENSEARCH`, `ENABLE_WAGGLE_AI_AGENTS` and the other optional features off. Leave `CONCURRENT_USERS` at 5 or more.
4. Wait for every pipeline stage to finish. Allow at least an hour.
5. Record the deployed commit, the Region and the petsite URL.

## 2. Prepare the observability setup (once, after the deployment)

1. Create the switch in its normal position:
   `aws ssm put-parameter --name /petstore/errormode1 --type String --value false --overwrite`
2. Open Application Signals. Confirm that the service `payforadoption-api-go` and the operation `POST /api/completeadoption` appear and receive traffic. Wait 10–15 minutes if they are not there yet.
3. Create the SLO: Application Signals → SLOs → Create.
   - Service: payforadoption. Operation: `POST /api/completeadoption`.
   - SLI: availability, request-based. Goal: 99%.
   - Interval: rolling, as short as the console allows (target 1 hour).
   - If the window or goal differs, update `\SloGoal` and `\SloWindow` in `results.tex`.
4. Add a burn-rate alarm to the SLO. Send it to an SNS topic with an email subscription. **Confirm the subscription email in advance.**
5. Find the payforadoption log group in CloudWatch Logs. Save the two Logs Insights queries from slide 33 against it.
6. Check that CloudTrail Event history shows a `PutParameter` event for step 1.

## 3. Rehearse and capture the evidence (1–2 days before)

Do one full run. Take the screenshots listed in `DEMO_FILL_INS.md`, and record the screen as a backup video.

| Step | Action | What to capture |
|---|---|---|
| 0 | Let the system run normally for 10 minutes | `baseline.png`; normal-phase numbers |
| 1 | `put-parameter ... --value true`; note the UTC time | Command and time |
| 2 | Wait for the alarm email (usually a few minutes) | `alarm.png`; alarm time |
| 3 | Application Signals: payforadoption operation. RDS: `DatabaseConnections` | `metrics.png`; fault %, p99, peak connections |
| 4 | Open a failed trace from the operation view | `trace.png`; trace ID, duration, failing span |
| 5 | Logs Insights with that trace ID, then the `stats` query | `logs.png`; degradation types seen |
| 6 | CloudTrail Event history, filter by event name `PutParameter` | `cloudtrail.png`; who and when (can lag about 5 minutes) |
| 7 | `put-parameter ... --value false`; note the UTC time | Command and time |
| 8 | Wait 5–10 minutes. If memory stays high, run `aws ecs update-service --force-new-deployment` for payforadoption | `recovery.png`; recovered-phase numbers |

After the rehearsal, set the switch back to `false` and let the SLO recover before the talk.

## 4. On the day (live)

- **15 minutes before:** open browser tabs for Application Signals (service page), the RDS metric, X-Ray traces, Logs Insights (saved queries), CloudTrail Event history and the mailbox. Confirm the switch is `false` and the SLO is healthy.
- **About 5 minutes before slide 28:** Khoa runs the `true` command. Metrics and the alarm need several minutes, so the theory slides cover the wait.
- **Slides 29–35:** switch to the live console. If something is slow or missing, show the slide screenshot instead and say it comes from the rehearsal.
- **Slide 36:** run the `false` command live. Recovery appears in the results through the rehearsal numbers, because it takes several minutes.

## 5. Proposed 25-minute schedule

- 0:00–2:30, Nam: slides 1–7, the question and the concepts.
- 2:30–5:30, Khoa: slides 8–11, metrics and latency.
- 5:30–7:00, Nam: slides 12–13, logs.
- 7:00–9:30, Viet Anh: slides 14–17, traces and OpenTelemetry.
- 9:30–12:00, Khoa: slides 18–21, SLOs and error budgets. **Flip the switch here.**
- 12:00–14:30, Viet Anh: slides 22–28, application, fault switch, SLO, storyline.
- 14:30–22:00, all three: slides 29–36, the live investigation and rollback.
- 22:00–24:00, Khoa: slides 37–40, results and takeaways.
- 24:00–25:00: slide 41, Q&A. Slides 42–45 are references and backup.

## 6. Clean up (right after the talk)

1. Set the switch to `false`.
2. Export the numbers and screenshots you need.
3. Run `cdk destroy --all`, then the cleanup script (`npm run cleanup -- --discover`) to find leftovers.
4. Check Cost Explorer the next day and fill in `\RecordedCost`.
