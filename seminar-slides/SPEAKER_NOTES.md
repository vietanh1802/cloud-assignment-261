# Speaker notes: Observability on AWS

Generated from the `\note{}` text in the slide sources. Edit the `.tex` files, then regenerate this file.

## Slide 1: Title

Introduce the team and the subject. We explain the theory using David Eyers's Cloud Observability lecture as a foundation, then break a real AWS deployment of the PetAdoptions sample on purpose and investigate the payment incident. The orange blanks are reserved for measurements and screenshots from the group's experiment.

## Slide 2: Outline

Introduce the five sections in order: Introduction; Telemetry Signals; OpenTelemetry and Reliability; Demo: PetAdoptions on AWS; Conclusion. The theory is presented first, followed by one integrated application demonstration.

## Slide 3: Introduction (section divider)

Introduce this section and connect it with the previous one.

## Slide 4: Why Observability?

Imagine a cloud application whose processes are running, health endpoint reports ready and database is reachable. Those checks answer useful but limited questions. They do not establish that every user journey is correct, fast or efficient. For PetAdoptions, ask why payments fail while the storefront remains available. Keep the cause open at this point: the audience will investigate it later. More targeted checks can detect known problems; observability supports investigation when those checks do not explain the behaviour. Transition to the next slide by explaining the sequence from emitted data to investigation and action.

## Slide 5: Observability

The previous slide showed why a running service can still leave important questions unanswered. Cloud observability helps us understand internal behaviour through external outputs: data such as metrics, logs and traces emitted by the application and infrastructure. External does not mean outside AWS; it means evidence we can observe about the system. Walk through the diagram: telemetry is the emitted data, observability uses that evidence to investigate behaviour, and action follows what we learn. For PetAdoptions, we will use payment telemetry to investigate a failing checkout flow, roll back the configuration change and verify recovery. The boxes represent an analysis sequence, not three separate products or a claim that collecting data alone explains the cause.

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

This is the numerical example from L16, not a measurement from our deployment. The mean is correct, but it hides the experience of the slow request. Percentiles describe the distribution tail and depend on the sample and calculation method. In our demo, Application Signals tracks operation fault rate and latency percentiles directly from collected spans, rather than averaging pre-computed percentiles across separate minute bins.

## Slide 12: Logs

After the aggregate view provided by metrics, introduce logs as records of individual events. The timestamp tells us when the event occurred; service and outcome fields explain its context. Notice two complementary sources we will use in the demo: application logs explain why a payment failed and carry the trace ID, while audit or change logs such as AWS CloudTrail record who changed a parameter or resource configuration and when. The image is a conceptual illustration generated with image_gen. Next, show how structured fields make records easier to query and correlate.

## Slide 13: Structured Logs

Structured JSON logs let us filter on exact fields instead of searching unstructured text. This example mirrors the key fields emitted by payforadoption-go in our demo: level, trace_id, errorMode and degradation. In Step 4, Logs Insights filters directly on trace_id to pull the exact error lines for a single failed payment.

## Slide 14: Traces and Spans

Introduce the concepts before reading timings. A trace follows one request across the system; each span records one operation, including its timing and context. The surrounding box groups all three spans into one trace. In this simplified search example, the request span calls the search handler, which makes a database call. These are parent-child relationships, not three separate requests. Span names are chosen by instrumentation. Next, use a waterfall to see when these operations start and how long they take.

## Slide 15: Reading a Trace

Read the same search example as a waterfall. The horizontal axis is elapsed time; each bar begins when its operation starts and its length is the operation's duration. The overall search request lasts 830 ms, the handler starts at 30 ms and lasts 710 ms, and the database call starts at 650 ms and lasts 70 ms. Parent durations include child work, so adding all three durations double-counts time. In this illustration the database call occupies only a small part of the request. Inspect span boundaries, attributes and child spans before blaming a named dependency or treating the remaining time as CPU work. These timings are illustrative, not PetAdoptions measurements. Next, explain how trace context links spans across services.

## Slide 16: Trace Context

The arrow labels show trace ID / parent span ID. T01, A, B and C are simplified teaching identifiers, not real wire-header values. Context propagation allows separate services to contribute to a shared trace. W3C traceparent is a common HTTP format, and AWS also has its own trace-header format. Backends may format the same ID slightly differently: in our demo, X-Ray shows 1-<hex>-<hex> while payforadoption logs store the same 32-hex trace_id without the prefix and dashes. A missing trace can result from sampling or a broken exporter as well as from a request not reaching a service.

## Slide 17: OpenTelemetry and Reliability (section divider)

Introduce this section and connect it with the previous one.

## Slide 18: OpenTelemetry Pipeline

OpenTelemetry provides a common way to instrument applications. OTLP transports traces, metrics and logs to a collector or agent, which receives, processes and exports data to one or more backends. Decoupling instrumentation from backends lets teams change destinations via exporter configuration. On AWS, ADOT or the CloudWatch Agent can act as the collector. Connecting directly to our demo: the payment service uses this exact OTLP pipeline through the CloudWatch Agent sidecar for traces and Application Signals metrics, while its JSON logs take a separate route through the ECS awslogs driver, which we will inspect on the telemetry flow slide.

## Slide 19: SLIs, SLOs and SLAs

A good request must satisfy a clear definition. In our PetAdoptions demo, Application Signals measures the payment SLI as successful payments divided by valid payments on POST /api/completeadoption. The SLO sets a 99\% availability target over a 1-hour rolling window. A demo objective is not a customer contract (SLA), which would attach formal consequences.

## Slide 20: Error Budgets and Alerts

This is a request-based budget example. A period-based SLO has a different denominator, so we should not mix those calculations. Error budgets turn a target into an operational decision. A dashboard threshold, an SLO attainment calculation and a burn-rate alarm are related but distinct. In our demo, Application Signals evaluates the 99\% payment SLO over a 1-hour rolling window, and a CloudWatch burn-rate alarm pages as soon as the error budget burns too fast.

## Slide 21: Telemetry Design

This slide closes the theory foundation. Observability has its own architecture and failure modes. Data can be incomplete because of sampling, retention, permissions or export errors. Observe the application from outside as well as inside. In our demo, we combine user-facing SLO evidence with internal metrics, traces and logs, and confirm recovery on live data rather than treating missing data as a healthy service.

## Slide 22: Demo: PetAdoptions on AWS (section divider)

Introduce this section and connect it with the previous one.

## Slide 23: System Under Observation: PetAdoptions

This is the physical view of PetAdoptions, the sample shop used in the AWS One Observability workshop. Simulated users call the web front end, petsite, on Amazon EKS. Petsite calls four services on ECS Fargate. Each service uses a different language and a different instrumentation method; that variety is the purpose of the sample. All of them send logs, traces and metrics to CloudWatch, at the bottom. We follow the payment service, payforadoption. It reads one parameter from Parameter Store, and every change to that parameter is recorded by CloudTrail.

## Slide 24: Telemetry Flow of the Payment Service

This is the same map as before, with everything except the payment service greyed out. The payment service sends its telemetry to CloudWatch by two paths. First, it writes JSON log lines to standard error, and the ECS awslogs driver ships them to the service's own log group. Second, it creates spans with the OpenTelemetry SDK and sends them over OTLP to the CloudWatch agent sidecar, which forwards traces to X-Ray and derives latency and fault metrics for Application Signals. On the left is one log line from that log group. Its trace ID is the same as the ID of the trace in X-Ray, which is how we will move from a trace to its logs in step four.

## Slide 25: Alerting on the Payment SLO

In production nobody watches dashboards all day, so alerting decides when a person is involved. Application Signals measures the share of successful payments. The objective is ninety-nine percent over one hour, which leaves an error budget of one percent. A burn-rate alarm fires when the budget is spent much faster than allowed and sends an email through SNS. If seventy percent of payments fail, the budget burns seventy times too fast.

## Slide 26: Incident Scenario: Error Mode

To have something to observe, we use the error mode that the sample provides for workshops. The payment service reads this parameter on every request. When it is true, each payment follows one of four paths: three fail and one is only slow. The middle column is the exact value written to the log, which we will find in step four. A configuration change that breaks production is also a common cause of real incidents. Khoa enabled error mode a few minutes ago.

## Slide 27: Step 1: Detect the Incident

Presenter: Khoa. The investigation starts with the alert, not with a dashboard. The burn-rate alarm has fired and the email has arrived. On the SLO page, the payment SLO is breached and the error budget is burning fast. At this point we only know that customers are affected, not where or why.

## Slide 28: Step 2: Locate the Failing Service

Presenter: Khoa. Application Signals lists services and their operations. One operation of the payment service shows a jump in faults and latency, and the Aurora connection count rises. Traffic did not change, so this is not a load problem. Metrics tell us where the problem is, but not which step of the request fails.

## Slide 29: Step 3: Isolate the Failing Request

Presenter: Viet Anh. We open one failed payment. The timeline shows the petsite span and, inside it, the payforadoption span marked as a fault. The request crosses .NET on EKS and Go on ECS, yet it is a single trace because the trace context is propagated between the services. We copy the trace ID for the next step.

## Slide 30: Step 4: Explain the Failure from Logs

Presenter: Nam. Logs Insights queries the log group of the payment service. Because the logs are structured, we filter on the trace ID field instead of searching text. X-Ray writes the ID with a version prefix and a dash; without them it is the same thirty-two hexadecimal digits that the log stores. The lines show that error mode is on and which degradation path the request took. Logs explain why the request failed, but not who enabled error mode.

## Slide 31: Step 5: Identify the Change

Presenter: Nam. CloudTrail records every AWS API call. Filtering on PutParameter shows who updated /petstore/errormode1 and when, matching the exact start of the faults in step two. Note that AWS masks requestParameters.value as HIDDEN\_DUE\_TO\_SECURITY\_REASONS in CloudTrail for security, so we correlate this audit event with errorMode: On from step four logs to confirm the trigger. This gives a testable hypothesis: reverting the parameter should restore payments. CloudTrail events can appear about five minutes late.

## Slide 32: Step 6: Recover and Verify

Presenter: Viet Anh. We revert the parameter and watch the same graphs as in step two. Faults and latency return to their earlier level and the SLO stops burning, so the prediction holds. Held database connections are released within about forty-five seconds; memory leaked by the stress path stays until the ECS task is replaced, so we may force a new deployment.

## Slide 33: Summary: From Alert to Root Cause

To summarise the walkthrough: the alarm showed impact, metrics showed the place, the trace showed the failing step, logs gave the reason and CloudTrail gave the trigger. The rollback confirmed the explanation. No single signal was enough on its own; the trace ID and the timestamps connected them.

## Slide 34: Conclusion (section divider)

Introduce this section and connect it with the previous one.

## Slide 35: Demo Scope and Limitations

The demo validates a repeatable investigation workflow: alert on user impact, narrow down with metrics and traces, explain with structured logs, find the trigger in CloudTrail, and verify recovery after rollback. At the same time, it is important to stay honest about limits: we injected a known single-parameter fault, telemetry delivery has a delay of a few minutes, and production observability requires managing sampling, retention and security controls.

## Slide 36: Key Takeaways

Four ideas to remember. Page on user impact, measured by an SLI, not on a raw resource metric. Use each signal for the question it answers best and connect them with trace IDs and time. Instrument with an open standard so the backend can change. And treat a fix as an experiment: predict the effect, apply it, and check the evidence.

## Slide 37: Q&A

Invite questions about the SLO and burn rate, how the trace ID links traces and logs, OpenTelemetry on AWS, and CloudTrail auditing.

## Slide 38: References

Key references covering the theoretical foundation (David Eyers COSC349 Lecture 16 under CC BY-NC-SA 4.0, Google SRE, OpenTelemetry Collector) and the AWS implementation used in our demo (AWS One Observability Demo rev. 0ec6e5f, CloudWatch SLOs and CloudTrail Event History).
