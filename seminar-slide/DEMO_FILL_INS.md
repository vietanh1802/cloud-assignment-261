# Items to fill in after the demo rehearsal

The "ADD AFTER DEMO" placeholders and orange dashes on the slides are reserved for real evidence. Every number must come from the team's own run. See `DEMO_RUNBOOK.md` for the procedure.

## Screenshots to place in `images/demo/`

Save each screenshot with the exact filename below and run `build.ps1`; the placeholders will be replaced automatically.

| Slide | Filename | What to capture |
|---|---|---|
| 29 | `baseline.png` | Application Signals for the `payforadoption` service in normal state: low fault rate, SLO met, time range clearly visible |
| 30 | `alarm.png` | SNS alarm email (or alarm transitioning to ALARM): alarm name and timestamp |
| 31 | `metrics.png` | Fault rate, latency, and request count for `POST /api/completeadoption`, alongside RDS `DatabaseConnections`; mark when the toggle was enabled |
| 32 | `trace.png` | X-Ray trace of a failing payment request: `petsite-net` parent span and failing `payforadoption` span |
| 33 | `logs.png` | Logs Insights filtered by the `trace_id` from the trace above, showing `errorMode` and `degradation` |
| 34 | `cloudtrail.png` | CloudTrail Event history: `PutParameter`, parameter name, user, and timestamp |
| 36 | `recovery.png` | Metrics after disabling the toggle: fault rate and latency returning to baseline |

## Macros in `results.tex`

| Macro | Meaning and how to obtain |
|---|---|
| `SloGoal`, `SloWindow` | Pre-filled as `99` and `"1-hour rolling"`. Update if configured differently in the console |
| `NormalRequests`, `IncidentRequests`, `RecoveredRequests` | Request count for `POST /api/completeadoption` in each phase (Application Signals) |
| `...Faults` | Fault rate in %. Expected ~70% during the incident phase per the source code |
| `...Latency` | p99 latency in ms (Application Signals) |
| `...DbConn` | Peak RDS `DatabaseConnections` value in each phase |
| `...Slo` | SLO attainment (%) at the end of each phase |
| `InjectTime`, `RollbackTime` | UTC timestamp when running the `true` / `false` commands (from terminal or CloudTrail) |
| `AlarmTime` | UTC timestamp when the alarm email arrived |
| `DetectionDelay` | `AlarmTime − InjectTime`, formatted as `m:ss` |
| `RecoveredTime`, `RecoveryDelay` | Time when fault rate returned to baseline; `RecoveredTime − RollbackTime` |
| `IncidentTraceId`, `IncidentTraceMs`, `FailingSpan` | Selected trace: X-Ray format ID, total duration (ms), failing span name |
| `LogTraceId` | Same trace ID in 32-character hex format as logged |
| `DegradationSeen` | Degradation type seen in the request's log, e.g. `circuit breaker open` |
| `ChangeActor`, `ChangeEventTime` | User/role and timestamp from the CloudTrail event. Account ID may be partially masked |
| `EstimatedCost`, `RecordedCost` | USD, calculated across the full lifetime of the deployment |

Escape `%`, `_`, and `&` when filling in LaTeX (e.g. `circuit\_breaker`). Do not include units, as the slides already display them.

## Measurement notes

- The 20/20/30/30 split and 70% figure are probabilities in code, not measured results. Slides 26 and 27 already state this explicitly.
- Detection delay and recovery delay are single-run observations; do not refer to them as average MTTD/MTTR.
- CloudTrail events can take around 5 minutes to appear. Metrics and alarms also lag by several minutes depending on the configured period.
