# Speaker notes: Observability on AWS

Generated from the `\note{}` text in the slide sources. Edit the `.tex` files, then regenerate this file.

## Slide 1: Title

Introduce the team and the subject. We explain the theory using David Eyers's Cloud Observability lecture as a foundation, then break a real AWS deployment of the PetAdoptions sample on purpose and investigate the payment incident. The orange blanks are reserved for measurements and screenshots from the group's experiment.

## Slide 2: Outline

Introduce the six sections in order: Introduction; Telemetry Signals; OpenTelemetry; Reliability and Telemetry; PetAdoptions Demo; Results and Conclusion. The theory is presented first, followed by one integrated application demonstration.

## Slide 3: Introduction (section divider)

Introduce this section and connect it with the previous one.

## Slide 4: Why Observability?

Imagine a cloud application whose processes are running, health endpoint reports ready and database is reachable. Those checks answer useful but limited questions. They do not establish that every user journey is correct, fast or efficient. For PetAdoptions, ask why one search type is slow while the service remains available. Keep the cause open at this point: the audience will investigate it later. More targeted checks can detect known problems; observability supports investigation when those checks do not explain the behaviour. The resource-efficiency question extends the lecture's motivation to the group's discussion. Transition to the next slide by explaining the sequence from emitted data to investigation and action.

## Slide 5: Observability

The previous slide showed why a running service can still leave important questions unanswered. Cloud observability helps us understand internal behaviour through external outputs: data such as metrics, logs and traces emitted by the application and infrastructure. External does not mean outside AWS; it means evidence we can observe about the system. Walk through the diagram: telemetry is the emitted data, observability uses that evidence to investigate behaviour, and action follows what we learn. For PetAdoptions, we will collect search telemetry, investigate a slow request, then test a mitigation and verify the user experience. The boxes represent an analysis sequence, not three separate products or a claim that collecting data alone explains the cause.

## Slide 6: Golden Signals

Transition from slide 5: Observability helps us investigate behaviour, but what should we look at first? Google SRE's four golden signals are a starting point for questions about service behaviour. Latency measures how long work takes; separate successes from failures because a fast failure can make an aggregate look healthy. Traffic describes incoming demand using a suitable rate. Errors include explicit failures as well as incorrect or degraded outcomes, so define correctness for the application. Saturation concerns limited capacity, such as busy workers, a growing queue or a nearly exhausted connection pool. These are questions about a service rather than four specific products, and they do not replace domain-specific checks. To introduce slide 7, ask: What evidence lets us assess these signals and investigate why they change? Metrics, logs and traces provide complementary evidence.

## Slide 7: Three Pillars of Observability

Keep this slide brief. Introduce only the names and broad ideas: metrics are measurements, logs record events and traces follow a request. Do not explain metric types, log schemas or spans here. Transition: We will now examine each pillar, starting with what a metric records and how it helps us see changes over time. The three-symbol illustration was generated with the built-in image_gen tool: chart for metrics, event record for logs and connected service nodes for traces. This is conceptual artwork, not a screenshot. Asset and exact prompt are in images/part2/.

## Slide 8: Telemetry Signals (section divider)

Introduce this section and connect it with the previous one.

## Slide 9: Metrics

Introduce the definition before naming metric types. A metric records a numeric observation along with time and identifying dimensions. Repeated observations let us inspect changes, calculate suitable rates and evaluate alert conditions. Request count, response time and memory describe different aspects of a service. Metrics reveal patterns across work; they usually do not explain the cause of one slow request on their own. The image is a conceptual illustration generated with image_gen, not an actual dashboard. Next, explain how counters, gauges and histograms represent different kinds of measurements.

## Slide 10: Metric Types

These plots use synthetic inputs to illustrate behaviour, not deployment results. A metric type determines how observations accumulate. A time series is also identified by its dimensions or labels. Use bounded dimensions such as operation and region to group related requests. Request identifiers are useful for individual investigation, but are a poor default metric label because the number of series can grow with every request.

## Slide 11: Latency Distributions

This is the numerical example from L16, not a measurement from our deployment. The mean is correct, but it hides the experience of the slow request. Percentiles describe the distribution tail and depend on the sample and calculation method. For the experiment we will calculate each phase's p95 from that phase's raw durations, rather than averaging p95 values from separate minute bins.

## Slide 12: Logs

After the aggregate view provided by metrics, introduce logs as records of individual events. The timestamp tells us when the event occurred; service and outcome fields explain its context. For a search request, a log might record that processing started, a downstream call failed or the result was returned. These are possible event types, not claims about the deployed log schema. Logs preserve details that aggregate metrics often omit. The image is a conceptual illustration generated with image_gen. Next, show how structured fields make records easier to query and correlate.

## Slide 13: Structured Logs

This schema illustrates good event design. It is not presented as a literal capture from PetAdoptions. Java logs may be text with trace context rather than the JSON fields shown here. During rehearsal we must inspect the actual messages, log group and trace identifier format, then save a query that matches that deployment. Service version is useful when testing whether behaviour changed with a release.

## Slide 14: Traces and Spans

A trace is assembled from spans and their relationships. The waterfall helps us distinguish time in the application from time in a downstream request. Parent durations include child work, so summing every bar double-counts time. Span names are labels chosen by instrumentation. We still need to check boundaries, attributes and child spans before blaming a named dependency.

## Slide 15: Trace Context

The arrow labels show trace ID / parent span ID. T01, A, B and C are simplified teaching identifiers, not real wire-header values. Context propagation allows separate services to contribute to a shared trace. W3C traceparent is a common HTTP format, and AWS also has its own trace-header format. Backends may display identifiers differently, so record both the backend trace ID and the log representation during rehearsal. A missing trace can result from sampling or a broken exporter as well as from a request not reaching a service.

## Slide 16: OpenTelemetry (section divider)

Introduce this section and connect it with the previous one.

## Slide 17: OpenTelemetry Pipeline

OpenTelemetry provides a common way to instrument applications. OTLP is a protocol used for transporting telemetry. A collector is a processing component, while a backend stores and queries the data. A collector is not required for every supported export path. The AWS distribution is ADOT. We will show the repository's actual service-specific path instead of claiming every signal uses one universal pipeline or that every backend is interchangeable without effort.

## Slide 18: Reliability and Telemetry (section divider)

Introduce this section and connect it with the previous one.

## Slide 19: SLIs, SLOs and SLAs

A good request must satisfy a clear definition. Our teaching example treats a search as good only if the returned result is correct, the request succeeds and its duration is below the chosen threshold. The objective includes a window. A classroom objective is not a customer contract. We must record the actual measurement point and denominator and distinguish client measurements from server-side Application Signals measurements.

## Slide 20: Error Budgets and Alerts

This is a request-based budget example. A period-based SLO has a different denominator, so we should not mix those calculations. Error budgets turn a target into an operational decision. A dashboard threshold, an SLO attainment calculation and a burn-rate alarm are related but distinct. For the demo, we will report whichever detection mechanism is actually configured, without relabeling a simple latency graph as an SLO breach.

## Slide 21: Telemetry Design

This slide closes the theory foundation. Observability has its own architecture and failure modes. Data can be incomplete because of sampling, retention, permissions or export errors. Observe the application from outside as well as inside. We will keep the experiment's load and observation windows explicit and will not interpret missing data as a successful request or a recovered service.

## Slide 22: PetAdoptions Incident Demo (section divider)

Introduce this section and connect it with the previous one.

## Slide 23: The Demo Application

This is the AWS sample application we deployed. It is not a toy written for the seminar: the frontend runs on EKS, the payment service on ECS Fargate, and the data lives in Aurora PostgreSQL, DynamoDB and SQS. A Lambda traffic generator simulates five users every two minutes, so there is always real traffic. We follow one step of the user journey, the payment. Notice the dashed box: the payment service reads one configuration value on every request. That value is our fault switch. The grey services share the same Aurora database, which matters later.

## Slide 24: From OpenTelemetry to AWS

This slide connects the OpenTelemetry section with AWS. The payment service is written in Go and instrumented with the OpenTelemetry SDK. It sends spans over OTLP to a CloudWatch agent sidecar, which forwards them to X-Ray and also derives Application Signals metrics such as latency, faults and request volume. Logs are JSON and carry the trace ID, so we can jump from a trace to its log lines. Container Insights and RDS give resource pressure, the canary gives the outside-in view, and CloudTrail records configuration changes. The other services in the sample use other approaches, such as ADOT auto-instrumentation, but the backend stays the same.

## Slide 25: The Fault Switch

The sample application already contains a fault switch. On every payment request the Go service reads the Parameter Store value slash petstore slash errormode1. If it is true, the request enters a degradation scenario. We do not modify or rebuild any code. One CLI call flips the switch, and the next requests behave differently. This also mimics a common real incident: somebody changes a configuration value and production breaks.

## Slide 26: What the Switch Breaks

These are the four branches in the code. Twenty percent of requests hit a fast failure, another twenty percent burn CPU and leak memory, thirty percent open one hundred real connections to Aurora and keep them for up to forty-five seconds, and the last thirty percent are slow but succeed. The percentages are code probabilities, not our measurements; our measured fault rate appears in the results. This one switch therefore produces errors, latency and saturation while the traffic generator keeps traffic constant. Because Aurora is shared, other services can be affected too, which shows blast radius on the trace map.

## Slide 27: Our Payment SLO

Here we turn the theory of SLIs, SLOs and error budgets into a concrete configuration. The SLI is availability of the payment operation, measured by Application Signals. Our objective is ninety-nine percent over a short rolling window, chosen so that the effect is visible during a classroom demo; a production team would use a longer window. The error budget is one percent. If seventy percent of requests fail, the budget burns seventy times faster than allowed, which is clearly a fast burn and justifies paging a human. We configure the SLO and a burn-rate alarm in the console; no code change is needed.

## Slide 28: Incident Storyline

This is the plan for the live part, and it follows the checkout incident on page nineteen of the L16 lecture. First we show a healthy system and flip the switch, like a configuration change gone wrong. Then the on-call engineer investigates with only the observability tools: the alert says users are affected, metrics say where, the trace says which step, logs say why, and CloudTrail says what changed. Finally we roll back and check that the SLI recovers, which tests our explanation. The next slides are screenshots of each step from our rehearsal; during the talk we show the live console and use the screenshots as backup.

## Slide 29: Step 0 · Normal Operation

Before breaking anything, we show what healthy looks like: the payment operation in Application Signals with low faults and normal latency, a low number of Aurora connections, and the SLO met. Remember these numbers, because the incident is a change from this baseline. Without a baseline, a metric value alone cannot tell us whether something is wrong.

## Slide 30: Steps 1–2 · Break It, Then Get Paged

Khoa flips the switch with one command and we note the time. Nobody looks at a dashboard yet. A few minutes later the burn-rate alarm fires and the email arrives: this is the page. The difference between the two timestamps is our detection delay for this one run. It includes metric aggregation and alarm evaluation periods, so it depends on how we configured the alarm. A shorter evaluation window detects faster but can be noisier.

## Slide 31: Step 3 · Metrics: Where Is It Broken?

Khoa explains the metrics. Traffic did not change, so this is not a load spike. Faults and latency jumped on one operation of one service, which tells us where to look. The RDS DatabaseConnections metric for Aurora also spikes, which is saturation. Metrics are cheap to keep and quick to scan, but they only show the pattern. They do not tell us which step inside a request failed.

## Slide 32: Step 4 · Trace: Which Step Fails?

Viet Anh opens one failed payment in X-Ray. The frontend span is the parent, and the payment service span is the child that carries the error. In the failure paths the request returns before the adoption transaction is written, so a slow database write is not the first suspect. Even though the two services use different languages and platforms, they share one trace ID because the trace context is propagated in the HTTP headers. We copy this trace ID for the next step.

## Slide 33: Step 5 · Logs: Why Does It Fail?

Nam takes the trace ID and searches the payment service logs. The log lines are structured JSON, so we filter on a field instead of searching text. For this request we see errorMode On followed by the degradation type. The second query counts the degradation types for the whole incident window; the counts should roughly follow the twenty, twenty, thirty, thirty split from the code. Note the ID format: X-Ray adds a version prefix and a dash, but the thirty-two hexadecimal digits are the same trace ID. Logs tell us why the request failed, but not who turned the error mode on.

## Slide 34: Step 6 · CloudTrail: What Changed?

The last question is what changed. CloudTrail records every AWS API call, including the PutParameter call that set errormode1 to true, with the caller and the time. Its time matches the start of the faults in the metrics. Now we have a hypothesis and, importantly, a prediction we can test: if the change caused the incident, reverting it should bring the SLI back. As the lecture says, evidence narrows hypotheses but does not prove a cause by itself.

## Slide 35: The Evidence Chain

This summarises the investigation before we fix anything. No single signal was enough. The alarm told us there was user impact but not where. Metrics showed where but not which step. The trace located the step but not the reason. Logs gave the reason but not the trigger. CloudTrail gave the trigger. This is why the lecture insists on correlating the three pillars, plus change events, through shared identifiers and time.

## Slide 36: Steps 7–8 · Roll Back and Verify

Viet Anh reverts the switch. We wait for the next metric periods and check all three signals: faults and latency return to the baseline, new traces have no errors, and the logs no longer show errorMode On. The predicted recovery happened, which strengthens our explanation. Two details: held Aurora connections are released after up to forty-five seconds, and memory leaked by the stress path stays in the running task until it is replaced, so we may force a new ECS deployment. The alarm returns to OK, and the error budget stops burning but is not refilled; it recovers only as the window moves on.

## Slide 37: Results and Conclusion (section divider)

Introduce this section and connect it with the previous one.

## Slide 38: Demo Results

Khoa summarises the run. The incident column should show a fault rate near the seventy percent predicted by the code, a higher p99 latency and a spike in Aurora connections, while the recovered column returns close to normal. The two delays are from one run of our configuration. They depend mostly on metric periods and alarm settings, so they are not an average MTTD or MTTR for real incidents.

## Slide 39: Costs and Limits

Most of the cost comes from the running application, not from observability itself. We report the deployment cost for the whole period it existed, and we deleted the stacks right after recording. The limits matter: we chose the fault and knew the answer in advance, so the demo shows the method rather than how hard real debugging is. Timing values include delivery delays of the AWS services.

## Slide 40: Key Takeaways

Four ideas to remember. Page on user impact, measured by an SLI, not on a raw resource metric. Use each signal for the question it answers best and connect them with trace IDs and time. Instrument with an open standard so the backend can change. And treat a fix as an experiment: predict the effect, apply it, and check the evidence.

## Slide 41: Q&A

Invite questions about the SLO and burn rate, how the trace ID links traces and logs, OpenTelemetry on AWS, and cost. The backup slides answer common questions about the demo.

## Slide 42: Theory References

The theory is adapted from David Eyers's lecture supplied by the user. The original PDF links to Creative Commons Attribution NonCommercial ShareAlike 4.0. We credit the author, name the source, identify the adaptation and retain that license for the adapted teaching material. HCMUT background artwork and third-party repository code retain their respective rights. See SOURCES.md for the slide-by-slide mapping and pinned implementation references.

## Slide 43: Implementation References

The code and the deployed environment must be distinguished. The listed source revision was inspected during authoring, but the group's deployed revision is still an intentionally empty result field. The fault switch, the degradation paths and the trace-aware logger come from the upstream Go payment service; the SLO and alarm are configured by the group in the console.

## Slide 44: Measurement Definitions

These definitions fix what each number on the results slide means. The switch times come from our command log and CloudTrail. The alarm time is the email receipt time. A dashboard observation, an alarm state change and an email are three different moments; we use the email because that is when a human is paged.

## Slide 45: Questions We Expect

Use these answers only when asked. The most common objection is that the fault is artificial. The trigger is artificial, but the evidence is produced by the real platform, which is exactly what we want to demonstrate. The shared Aurora cluster also gives a natural example of blast radius on the trace map.
