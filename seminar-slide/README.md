# Seminar: theory and one PetAdoptions demo

English slides in 16:9 LaTeX Beamer. Retains the Madrid theme, blue color scheme, fonts, and HCMUT background image. Theory is based on David Eyers's lecture L16, with attribution and license recorded.

- Latest PDF: `seminar-preview.pdf`.
- 37 pages in the current build (including title slide, 5 section dividers, and Q&A).
- Source: `main.tex`; group and semester metadata: `info.tex`.

## Build

Windows PowerShell: `.\build.ps1`. Or compile `main.tex` twice with XeLaTeX. On Overleaf: zip the entire `seminar-slides/` folder and upload it, set the compiler to XeLaTeX, and set the main document to `main.tex`. Build output goes into `build-redesign/` and is not tracked in git.

## Sections

The overall Outline is on slide 2. Each section has its own divider slide, generated automatically via `\AtBeginSection` in `main.tex`:

1. Introduction: divider on slide 3.
2. Telemetry Signals: divider on slide 8.
3. OpenTelemetry and Reliability: divider on slide 17.
4. Demo: PetAdoptions on AWS: divider on slide 22, content on slides 23–33.
5. Conclusion: divider on slide 34.

Slide 4 introduces the problem: a running system does not guarantee correct results, fast responses, or efficient resource usage. Slide 5 follows the structure of slide 4 from L16: defining Observability and the Telemetry → Observability → Action pipeline.

Slide 7 only introduces the three pillars. Part 2 explains each in turn: Metrics (9), Metric Types (10), Latency Distributions (11), Logs (12), Structured Logs (13), Traces and Spans (14), Reading a Trace (15), Trace Context (16). Slide 14 illustrates the relationship between a trace and its spans; slide 15 shows how to read timing on a waterfall chart.

Images and charts in `images/part2/`: two conceptual illustrations created with image_gen, and three Matplotlib charts plotted from illustrative data. The original prompts and plotting scripts are saved in the same folder. These are not evidence from the demo.

## Post-demo fill-ins

- `results.tex`: empty macros awaiting real measurements (99% SLO and 1-hour window are pre-filled).
- `images/demo/`: place 7 appropriately named screenshots here to automatically replace the ADD AFTER DEMO placeholders.
- `DEMO_FILL_INS.md`: screenshot list and how to measure each metric.
- `DEMO_RUNBOOK.md`: script, revision prep, role assignments, and timing.
- `SPEAKER_NOTES.md`: English speaker notes per slide, regenerated from `\note{}` in the source using `python gen_notes.py .` (run inside this directory).
- `SOURCES.md`: L16 reference, license, and pinned PetAdoptions source commit.

## Editing content

Edit the `content/00-...`, `01-...` files included in `main.tex`. Older versions, draft files, and backups are kept only on Việt Anh's machine and are not pushed to GitHub.

Demo scenario: enable `payforadoption-go` error mode via SSM `/petstore/errormode1`. No code changes, no redeployment. Investigate along the chain SLO alarm → metrics → trace → logs → CloudTrail, then disable the toggle and verify SLI recovery.

Before submission: replace all placeholder images and figures with real measurements. The 20/20/30/30 split and 70% rate are probabilities hardcoded in source, not measured results.
