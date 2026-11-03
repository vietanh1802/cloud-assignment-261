# Seminar: Observability on AWS

Demo code for the seminar *Observability on AWS with CloudWatch, X-Ray and OpenTelemetry*. Each folder is a self-contained AWS CDK app that can be deployed and destroyed on its own.

| Folder | Topic | Owner | CDK stack | Region |
|---|---|---|---|---|
| [`logs/`](logs/README.md) | Structured JSON logs, Logs Insights saved queries, metric filter + alarm, same handler traced locally with Jaeger | Nam | `SeminarNamLogs` | `us-east-1` |
| [`alarms/`](alarms/README.md) | Lambda metrics, dashboard, SLO-based error-rate alarm with SNS email, fault injection and TTD/TTR measurement scripts | Khoa | `SeminarKhoaAlarms` | `us-east-1` |

See each folder's README for AWS credentials and deploy steps. Remember to run `cdk destroy` after each demo.
