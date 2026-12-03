# Nhánh `final-docs`: report, slide, kịch bản video

Nhánh này chứa tài liệu nộp của mini-project. **Không merge** vào `main` hay `final-mini-project` (nhánh nộp source code). Bản đồ công việc: issue #108.

| Thư mục | Nội dung | Issue | Người làm |
|---|---|---|---|
| `report/` | Report LaTeX, tiếng Anh, template HCMUT. Mỗi chương một file trong `chapters/` | #115 | |
| `report/figures/` | 5 sơ đồ drawio (`.drawio` để sửa, `.pdf` để chèn) và biểu đồ kết quả | #113 | |
| `slides/` | Slide Beamer, cùng template với `project-slides`, 17 slide | #116 | |
| `video/script.md` | Kịch bản video, tiếng Việt, khớp số slide | #117 | |
| ảnh chụp app, dashboard | Chèn vào chỗ `\shot{...}` (report) và `\placeholder{\#114}{...}` (slide) | #114 | |

## Quy ước trong khung

- `\guide{...}` (xám nghiêng): hướng dẫn viết, tiếng Việt. Xoá khi viết xong mục đó.
- `\todo{...}` (đỏ): việc còn thiếu.
- Trước khi nộp: không còn `\guide`, `\todo`, `\shot`, `\placeholder`, `TODO` nào (`git grep -nE "guide|todo|shot|placeholder|TODO" report slides`).
- Số đo chính là 17 lần chạy ngày 30/11 (pre-work). Số từ nút mô phỏng Demo Lab (03/12) chỉ để minh hoạ, luôn ghi rõ nguồn, không trộn.

## Build PDF (XeLaTeX)

```powershell
cd report; ./build.ps1     # ra report/report.pdf
cd slides; ./build.ps1     # ra slides/slides.pdf
```

Hoặc chạy tay: `xelatex -output-directory=build main.tex` (hai lần). Trên Overleaf chọn compiler XeLaTeX. PDF không commit; bản nộp xuất từ commit cuối.
