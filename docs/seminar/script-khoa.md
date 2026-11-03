# Script thuyết trình: Bộ công cụ AWS, chi phí và kết luận

**Seminar:** Observability trên AWS với CloudWatch, X-Ray và OpenTelemetry
**Task:** S04 (#62) · **Người phụ trách:** Khoa · **Bản nháp:** 25/10/2026 · **Cập nhật:** 29/10/2026
**Thời lượng:** khoảng 4 phút, 6 slide

> Phần này không giải thích lại ba loại tín hiệu (S03, Nam), SLI/SLO/MTTD/MTTR hay OpenTelemetry/ADOT (S05, Việt Anh). Khi cần thì chỉ nhắc tên và trỏ về phần của hai bạn.

---

## Slide 1: CloudWatch, bốn phần dùng nhiều nhất

**Ý chính**
- **Metrics:** các con số theo thời gian. Lambda tự gửi `Invocations`, `Errors`, `Duration`, `Throttles` mà không cần viết code.
- **Alarms:** canh một metric, vượt ngưỡng thì chuyển sang `ALARM` và gửi thông báo qua SNS.
- **Dashboards:** gom các biểu đồ lên một màn hình.
- **Logs Insights:** viết truy vấn để lọc và thống kê log, thay vì cuộn từng dòng.
- **Trong demo:** dashboard Invocations/Errors/Duration · alarm trên `Errors` gửi email · Logs Insights lọc các request lỗi.

**Lời nói**
Trên AWS, chỗ đầu tiên ta nhìn vào là CloudWatch. Em chỉ nói bốn phần mà demo dùng tới. Metrics là các con số theo thời gian: với Lambda, AWS tự gửi số lần gọi, số lỗi và thời gian chạy, mình không phải viết thêm dòng code nào. Alarm canh một metric. Trong demo, khi số lỗi vượt ngưỡng, alarm chuyển sang trạng thái ALARM và gửi email qua SNS, đó chính là lúc ta phát hiện sự cố. Dashboard đặt các biểu đồ đó cạnh nhau trên một màn hình. Còn khi đã biết là có lỗi và muốn biết lỗi gì, ta mở Logs Insights, viết một câu truy vấn để lấy đúng những request thất bại trong vài phút vừa rồi.

---

## Slide 2: X-Ray, request chậm ở khâu nào?

**Ý chính**
- **Trace:** toàn bộ hành trình của một request, gắn với một trace ID.
- **Segment:** phần việc của một dịch vụ, ví dụ hàm Lambda. **Subsegment:** một bước nhỏ bên trong, ví dụ lời gọi DynamoDB.
- **Service map:** sơ đồ dịch vụ vẽ tự động từ trace, tô màu theo tỉ lệ lỗi và độ trễ.
- **Trong demo:** bật biến độ trễ, mở một trace chậm, timeline cho thấy thời gian nằm ở lời gọi DynamoDB hay ở code của hàm.

**Lời nói**
Metric cho ta biết hệ thống đang chậm, nhưng không nói chậm ở đâu. Đó là việc của X-Ray. Mỗi request là một trace. Trong trace, mỗi dịch vụ đi qua là một segment, và mỗi bước nhỏ bên trong, như một lần gọi DynamoDB, là một subsegment, có thời điểm bắt đầu và kết thúc riêng. Ghép nhiều trace lại, X-Ray vẽ ra service map: các dịch vụ gọi nhau thế nào, chỗ nào đang đỏ. Trong demo, sau khi bật biến độ trễ, ta mở một trace chậm và nhìn timeline: thanh dài nhất chính là khâu cần sửa. Không cần đoán là do DynamoDB hay do code của mình.

---

## Slide 3: CloudTrail, và tóm tắt bộ công cụ

**Ý chính**
- CloudTrail ghi lại các lời gọi API quản trị trên tài khoản: **ai** (IAM user/role), **làm gì**, **lúc nào**, **từ đâu** (IP).
- Khác với log ứng dụng: log ứng dụng kể chuyện bên trong code, còn CloudTrail kể chuyện ai đã thay đổi hạ tầng.
- **Trong demo:** sự kiện `UpdateFunctionConfiguration` cho biết ai đã sửa cấu hình hàm, tức là đổi `ERROR_RATE`, vào lúc nào.

| Công cụ | Loại tín hiệu | Trả lời câu hỏi |
|---|---|---|
| CloudWatch Metrics | Metric | Hệ thống có khỏe không? Lỗi, độ trễ tăng từ lúc nào? |
| CloudWatch Alarms | Metric (theo ngưỡng) | Khi nào cần báo cho người trực? |
| CloudWatch Dashboards | Metric (và kết quả truy vấn log) | Nhìn toàn cảnh trên một màn hình |
| CloudWatch Logs Insights | Log | Request nào lỗi, lỗi gì, chi tiết ra sao? |
| X-Ray | Trace | Request chậm hay lỗi ở khâu nào? |
| CloudTrail | Sự kiện kiểm toán (audit) | Ai đã thay đổi gì, lúc nào? |

**Lời nói**
Công cụ cuối cùng hay bị quên là CloudTrail. Log của ứng dụng cho biết code đã làm gì, nhưng không cho biết ai đã đổi cấu hình. Trong demo, lỗi tăng vọt vì có người đặt biến ERROR_RATE lên cao. Log của Lambda chỉ thấy lỗi xuất hiện, còn CloudTrail thì ghi lại đúng người nào đã sửa cấu hình hàm và vào phút nào. Bảng này tóm lại cả bộ công cụ: mỗi công cụ trả lời một câu hỏi khác nhau, và khi có sự cố, ta thường đi lần lượt từ trên xuống.

> Ghi chú cho demo (stack `SeminarKhoaAlarms`, đã kiểm tra ngày 29/10/2026): trong CloudTrail, tên sự kiện đầy đủ có hậu tố phiên bản API (`UpdateFunctionConfiguration20150331v2`). Sự kiện ghi đúng IAM user, thời điểm và IP, nhưng **giá trị biến môi trường bị ẩn** (`"environment": {}`). Vì vậy khi nói: CloudTrail cho biết *ai* sửa cấu hình và *lúc nào*, không cho biết giá trị mới của `ERROR_RATE`.

---

## Slide 4: Chi phí, free tier đủ cho demo

**Ý chính** (số liệu tra ngày 25/10/2026, xem phần Nguồn)

| Dịch vụ | Miễn phí mỗi tháng |
|---|---|
| CloudWatch Metrics | Metric cơ bản do dịch vụ AWS gửi · 10 custom metric · 1 triệu API request (trừ `GetMetricData`, `GetInsightRuleReport`, `GetMetricWidgetImage`) |
| CloudWatch Logs | 5 GB, tính chung cho ghi log, lưu trữ và dữ liệu Logs Insights quét |
| CloudWatch Dashboards | 3 dashboard, mỗi cái tối đa 50 metric |
| CloudWatch Alarms | 10 alarm metric (loại standard resolution) |
| X-Ray | 100.000 trace ghi nhận · 1.000.000 trace truy xuất/quét |
| CloudTrail | Event history 90 ngày · bản sao đầu tiên của management events vào S3 (vẫn tính phí lưu S3) |

Vượt free tier (us-east-1): ghi log **$0,50/GB** · lưu log **$0,03/GB-tháng** · Logs Insights **$0,005/GB quét** · custom metric **$0,30/metric-tháng** · alarm **$0,10/alarm metric-tháng** · X-Ray **$5/triệu trace** ghi nhận.

**Lời nói**
Câu hỏi thường gặp là: giám sát thế này có tốn tiền không? Với quy mô demo thì gần như không. Metric mặc định của Lambda là miễn phí, có 10 alarm, 3 dashboard, 5 GB log và 100 nghìn trace mỗi tháng. CloudTrail cũng giữ 90 ngày lịch sử thao tác miễn phí. Nhưng free tier là có hạn. Dòng giá cuối slide cho thấy tiền thật sự đến từ đâu: lượng log ghi vào, số metric, và dung lượng log lưu lâu dài.

---

## Slide 5: Ba nguyên nhân chi phí tăng vọt, và chi phí thật của demo

**Ý chính**

| Nguyên nhân | Vì sao tốn | Cách phòng |
|---|---|---|
| **Log quá chi tiết** | Trả tiền theo GB ghi vào. Ví dụ ước tính: 1 triệu request/ngày, mỗi request 2 KB log DEBUG ≈ 60 GB/tháng ≈ $30, so với ≈ $3 nếu chỉ ghi 200 byte ở mức INFO. | Production để mức INFO, chỉnh mức log bằng biến môi trường · không ghi cả payload · lấy mẫu (sampling) log chi tiết |
| **Metric nhiều chiều (high-cardinality)** | Mỗi tổ hợp giá trị dimension là một metric riêng. Dùng `userId` làm dimension cho 5.000 sinh viên tạo ra 5.000 metric, tức 5.000 × $0,30 = $1.500/tháng. | Dimension chỉ dùng giá trị ít biến động (tên hàm, mã trạng thái) · ID người dùng và requestId để trong log, khi cần thì truy vấn bằng Logs Insights |
| **Không đặt thời hạn lưu log** | Log group mặc định **Never expire**, nên dung lượng lưu và tiền lưu tăng mãi theo thời gian. | Đặt retention ngay khi tạo, bằng IaC: demo dùng 7 ngày (CDK: `logs.LogGroup(..., retention=logs.RetentionDays.ONE_WEEK)`) |

**Chi phí thật của demo** (Cost Explorer, lọc theo tag `Project=cloud-261-seminar`, stack `SeminarKhoaAlarms`):
- **Ước tính** (tính tay, ngày 29/10/2026): 1 lần chạy đo gồm ca chậm + 3 chu kỳ lỗi/reset, 14:10–14:29 UTC; ≈ 2.100 lần gọi Lambda, ≈ 2.100 trace X-Ray, vài MB log, 1 alarm (metric math 2 metric), 1 dashboard. Tất cả nằm trong free tier → **dưới $0,01** (khoản duy nhất ngoài free tier là vài lần gọi `GetMetricWidgetImage` để xuất ảnh dashboard, cỡ $0,001).
- **Đã ghi nhận** (Cost Explorer): ___ USD. Cost Explorer cập nhật chậm tới 24 giờ và cần kích hoạt cost allocation tag `Project`; bổ sung ở S17.

**Lời nói**
Hóa đơn giám sát thường tăng vọt vì ba lý do. Thứ nhất là log quá chi tiết: AWS tính tiền theo từng GB ghi vào, nên để mức DEBUG ở production có thể làm chi phí tăng gấp mười lần. Thứ hai là metric có quá nhiều chiều: nếu lấy mã sinh viên làm dimension, năm nghìn sinh viên thành năm nghìn metric, khoảng một nghìn rưỡi đô mỗi tháng. Thông tin kiểu đó nên để trong log. Thứ ba là quên đặt thời hạn lưu log: mặc định log được giữ vĩnh viễn, nên hóa đơn lưu trữ tăng đều mỗi tháng. Demo của em đặt sẵn thời hạn 7 ngày trong code hạ tầng. Còn chi phí của chính demo: em ước tính dưới một xu vì mọi thứ nằm trong free tier, và số đã ghi nhận trên Cost Explorer theo tag của project là ___ đô.

---

## Slide 6: Kết luận

**Ý chính**
1. **Dùng đủ ba loại tín hiệu:** metric để phát hiện, trace để khoanh vùng, log để tìm nguyên nhân. Thêm CloudTrail để biết ai đã thay đổi gì.
2. **Cảnh báo theo SLO,** không theo cảm tính: alarm gắn với mục tiêu mà người dùng thực sự cảm nhận.
3. **Đo đạc bằng chuẩn mở (OpenTelemetry):** đổi backend chỉ là đổi cấu hình, không phải viết lại code.
4. **Giám sát cũng là chi phí:** chọn mức log, dimension và retention ngay từ đầu.

**Lời nói**
Tóm lại, nhóm em muốn mọi người nhớ ba điều. Một: dùng đủ ba loại tín hiệu. Metric báo có chuyện, trace chỉ ra chỗ hỏng, log cho biết vì sao, và CloudTrail cho biết ai đã thay đổi gì. Hai: đặt cảnh báo theo SLO, để alarm chỉ kêu khi người dùng thực sự bị ảnh hưởng. Ba: đo đạc bằng chuẩn mở như OpenTelemetry, để hôm nay dùng X-Ray mà mai chuyển sang Jaeger cũng chỉ là đổi cấu hình. Và đừng quên giám sát cũng tốn tiền: ba quyết định nhỏ về log, metric và retention từ đầu sẽ giữ hóa đơn ở mức gần bằng không. Cảm ơn thầy cô và các bạn đã lắng nghe.

---

## Nguồn tham khảo (tra ngày 25/10/2026)

- Amazon CloudWatch Pricing: https://aws.amazon.com/cloudwatch/pricing/ (free tier của CloudWatch và X-Ray; giá ghi log, lưu log, custom metric, alarm, X-Ray trace)
- AWS CloudTrail Pricing: https://aws.amazon.com/cloudtrail/pricing/ (event history 90 ngày, bản sao management events miễn phí, giá data events)
- Amazon CloudWatch FAQs: https://aws.amazon.com/cloudwatch/faqs/ (Logs Insights tính phí theo dữ liệu quét)
- CloudWatch Logs User Guide, *Working with log groups and log streams*: https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/Working-with-log-groups-and-streams.html ("By default, log data is stored in CloudWatch Logs indefinitely")
- AWS X-Ray Developer Guide, *Concepts* (segment, subsegment, trace, service map): https://docs.aws.amazon.com/xray/latest/devguide/xray-concepts.html
- AWS CloudTrail User Guide, *CloudTrail concepts*: https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-concepts.html
