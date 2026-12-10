# Nhánh `final-docs`: report, slide, kịch bản video

Nhánh này chứa tài liệu nộp của mini-project. **Không merge** vào `main` hay `final-mini-project` (nhánh nộp source code). Bản đồ công việc: issue #108.

| Thư mục           | Nội dung                                                                                                                                                                             | Issue      |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- |
| `report/`         | Report LaTeX, tiếng Anh, template HCMUT. Mỗi chương một file trong `chapters/`                                                                                                 | #115       |
| `report/figures/` | 5 sơ đồ drawio (`.drawio` để sửa, `.pdf` để chèn), biểu đồ kết quả, ảnh chụp app trong `shots/`                                                                 | #113, #114 |
| `slides/`         | Slide Beamer, 15 slide + 4 slide backup, kể theo 4 hồi: burst → ba lần thử (mỗi lần sửa lộ ra lỗi tiếp theo) → kết quả → bài học. Ảnh chụp trong `images/shots/` | #116       |
| `video/script.md` | Lời thuyết trình tiếng Anh theo từng slide; phần demo quay riêng (xem file)                                                                                                    | #117       |

## Quy ước

- `\shot{tên}{...}`: ảnh `shots/<tên>.png`; chưa có ảnh thì hiện khung xám.
- `\todo{...}` (đỏ): thông tin còn thiếu. Trước khi nộp: `git grep -n "todo{" report slides` không còn kết quả.
- Số đo chính là 17 lần chạy ngày 30/11 (pre-work). Số từ nút mô phỏng Demo Lab (03/12, 06/12) chỉ để minh hoạ, luôn ghi rõ nguồn, không trộn.
- Mỗi slide có `\note{}` ghi Claim, Evidence, Why here: slide nói gì, dựa vào đâu, vì sao đứng ở vị trí đó.

## Build PDF (XeLaTeX)

```powershell
cd report; ./build.ps1     # ra report/report.pdf
cd slides; ./build.ps1     # ra slides/slides.pdf
```

Hoặc chạy tay: `xelatex -output-directory=build main.tex` (hai lần). Trên Overleaf chọn compiler XeLaTeX. PDF không commit; bản nộp xuất từ commit cuối.
