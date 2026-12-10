# Sources and adaptation record

Authoring date: 24 November 2026.

## Theory foundation

David Eyers, **Cloud Observability**, COSC349 Lecture 16, 2026. Supplied source: `../L16-observability.pdf`. Its metadata identifies the author and its title page links to https://creativecommons.org/licenses/by-nc-sa/4.0/ .

Theory is rewritten, condensed and redrawn by Team S3curity. Adapted teaching material is under **CC BY-NC-SA 4.0**, with attribution on relevant slides and slide 39. HCMUT background artwork and upstream code retain their respective rights/notices.

| New slide | L16 pages | Adaptation |
|---|---|---|
| 4 | 3 | Service availability, limits of predefined checks and investigation questions; resource efficiency added by the group |
| 5 | 4 | Observability definition, analysis steps and editable Telemetry / Observability / Action diagram; HCMUT format retained |
| 6 | 6 | Reworded service questions, interpretation guidance and application-specific correctness |
| 7 | 7 | Brief introduction to three evidence types; detailed definitions moved to Part 2 |
| 9 | 7-8 | Metrics definition, uses and conceptual illustration |
| 10 | 8,18 | Metric types, synthetic plots, labels and cardinality |
| 11 | 9 | Same illustrative 9×100 ms + 1×1600 ms example; redrawn chart |
| 12 | 7,10 | Logs definition, uses and conceptual illustration |
| 13 | 10 | Structured events and illustrative PetAdoptions schema |
| 14 | 11 | Trace and span definitions with an editable parent-child diagram |
| 15 | 11 | Illustrative waterfall, start times, durations and overlapping spans |
| 16 | 12,18 | Context and sampling |
| 18 | 13 | Redrawn conceptual pipeline |
| 19 | 15 | SLI/SLO/SLA; group-proposed 2 s/99%/5 min example |
| 20 | 16–17 | Budget adapted to 1000 requests/99%, alert responses |
| 21 | 14,18,20 | Observation points and telemetry controls |
| 27 | 15–17 | Payment SLO, error budget and burn rate applied to the demo |
| 28, 34, 35 | 19 | Incident storyline, hypothesis and evidence chain |
| 40 | 19–20 | Key takeaways |

Teaching objectives and code constants are not measured results. All experiment results remain blank.

## PetAdoptions implementation

Repository: https://github.com/aws-samples/one-observability-demo

Inspected revision: `0ec6e5fec70777a051146b53ce22ebf6f3f235d5`.

- Service architecture: https://github.com/aws-samples/one-observability-demo/blob/0ec6e5fec70777a051146b53ce22ebf6f3f235d5/docs-site/docs/microservices/index.md
- Instrumentation/log routing: https://github.com/aws-samples/one-observability-demo/blob/0ec6e5fec70777a051146b53ce22ebf6f3f235d5/docs-site/docs/architecture/observability.md
- Error-mode switch (SSM `/petstore/errormode1`): https://github.com/aws-samples/one-observability-demo/blob/0ec6e5fec70777a051146b53ce22ebf6f3f235d5/src/applications/microservices/payforadoption-go/payforadoption/repository.go
- Degradation paths: https://github.com/aws-samples/one-observability-demo/blob/0ec6e5fec70777a051146b53ce22ebf6f3f235d5/src/applications/microservices/payforadoption-go/payforadoption/utils.go
- Error-mode check in the adoption flow: https://github.com/aws-samples/one-observability-demo/blob/0ec6e5fec70777a051146b53ce22ebf6f3f235d5/src/applications/microservices/payforadoption-go/payforadoption/service.go
- Trace ID in logs: https://github.com/aws-samples/one-observability-demo/blob/0ec6e5fec70777a051146b53ce22ebf6f3f235d5/src/applications/microservices/payforadoption-go/payforadoption/tracing_logger.go
- Traffic generator: https://github.com/aws-samples/one-observability-demo/blob/0ec6e5fec70777a051146b53ce22ebf6f3f235d5/src/applications/lambda/traffic-generator-node/index.js
- Instrumentation docs: https://aws-samples.github.io/one-observability-demo/architecture/observability/
- Cleanup: https://aws-samples.github.io/one-observability-demo/operations/cleanup/

The demo section (slides 22–36) was redesigned on 25 November 2026 around the payforadoption error mode. The SLO and burn-rate alarm are configured by the group; they are not part of the upstream CDK. All measured values remain blank until the group's rehearsal.

## Additional primary references

- Google SRE: https://sre.google/sre-book/monitoring-distributed-systems/
- OpenTelemetry Collector: https://opentelemetry.io/docs/collector/
- CloudWatch SLO concepts: https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-ServiceLevelObjectives.html

## Format and earlier deck

Supplied HCMUT 16:9 Beamer Madrid design, blue palette, fonts and `images/FrontBackground.pdf`, `images/Background.pdf`, `images/BK.png` are retained. No separate Lambda mini-demo screenshots are used as PetAdoptions evidence.

## Part 2 visual assets

Two conceptual illustrations were generated with the built-in image_gen tool on 25 November 2026. Assets and exact prompts: images/part2/metrics-concept.png, logs-concept.png and IMAGE_PROMPTS.txt. They are not deployment evidence.

The metric-type, latency and trace figures were made with Matplotlib from explicit illustrative inputs. Reproducible source: images/part2/generate_charts.py. The ten-request latency example is adapted from L16 page 9. These figures contain no measured PetAdoptions results. The trace-context diagram remains editable in LaTeX.

Slide 7 adds a conceptual three-pillar illustration generated with the built-in image_gen tool. Asset: images/part2/three-pillars.png. Exact prompt: images/part2/THREE_PILLARS_PROMPT.txt. This artwork is not deployment evidence.
