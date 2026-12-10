# Branch `final-docs`: report, slides, video script

This branch holds the mini-project submission documents. **Do not merge** into `main` or `final-mini-project` (the source-code submission branch). Work roadmap: issue #108.

| Directory         | Contents                                                                                                                                                                          | Issue      |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- |
| `report/`         | LaTeX report in English using the HCMUT template. One chapter per file under `chapters/`                                                                                          | #115       |
| `report/figures/` | 5 draw.io diagrams (`.drawio` for editing, `.pdf` for embedding), result charts, and app screenshots in `shots/`                                                                  | #113, #114 |
| `slides/`         | Beamer slides, 15 main slides + 4 backup slides, structured in 4 acts: burst → three attempts (each fix reveals the next failure) → results → lessons. Screenshots in `images/shots/` | #116       |
| `video/script.md` | English narration script per slide; demo segment recorded separately (see file)                                                                                                   | #117       |

## Conventions

- `\shot{name}{...}`: image `shots/<name>.png`; renders a grey placeholder frame if the image does not exist yet.
- `\todo{...}` (red): missing information. Before submission, `git grep -n "todo{" report slides` must return no matches.
- Primary measurements come from the 17 runs on Nov 30 (pre-work). Numbers from the Demo Lab simulator (Dec 03, Dec 06) are illustrative only—always label the source clearly and never mix them.
- Each slide includes a `\note{}` recording Claim, Evidence, and Why here: what the slide says, what backs it up, and why it is placed there.

## Build PDF (XeLaTeX)

```powershell
cd report; ./build.ps1     # outputs report/report.pdf
cd slides; ./build.ps1     # outputs slides/slides.pdf
```

Or compile manually: `xelatex -output-directory=build main.tex` (twice). On Overleaf, choose the XeLaTeX compiler. PDFs are not committed; the submitted copy is exported from the final commit.
