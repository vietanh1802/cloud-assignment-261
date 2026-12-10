// Giả lập "mở đăng ký": STUDENTS sinh viên ảo bấm đăng ký đều trong DURATION.
//
//   k6 run -e BASE_URL=<ApiUrl>test/stage3 -e TEST_KEY=<mã> -e STUDENTS=5000 k6/register.js
//
// BASE_URL là route kiểm thử của một stage (/test/stage1|stage2|stage3), TEST_KEY là mã bí mật của route đó.
// Mỗi sinh viên chọn ngẫu nhiên 1 lớp, gửi POST /register với requestId ngẫu nhiên.
// Nếu API trả "processing" (Stage 3) thì hỏi GET /status/{requestId} tới khi có kết quả.
// Status: ok | full | duplicate | processing.
// Một phần sinh viên bấm 2 lần cùng lúc (cùng requestId) để thử idempotency.

import http from 'k6/http';
import exec from 'k6/execution';
import { sleep } from 'k6';
import { Counter, Rate, Trend } from 'k6/metrics';

const BASE_URL = (__ENV.BASE_URL || 'http://127.0.0.1:8000/test/stage3').replace(/\/+$/, '');
const TEST_KEY = __ENV.TEST_KEY || 'local';
const STUDENTS = parseInt(__ENV.STUDENTS || '1000', 10);
const DURATION = __ENV.DURATION || '10s';
const DOUBLE_CLICK = parseFloat(__ENV.DOUBLE_CLICK || '0.1'); // tỉ lệ sinh viên bấm 2 lần
const POLL_INTERVAL = parseFloat(__ENV.POLL_INTERVAL || '1'); // giây giữa 2 lần hỏi /status
const POLL_TIMEOUT = parseFloat(__ENV.POLL_TIMEOUT || '60'); // giây, quá thì tính TIMEOUT
const SUMMARY_PATH = __ENV.SUMMARY_PATH || 'k6-summary.json';
// Cấp sẵn VU cho mọi sinh viên: Stage 3 mỗi VU bận nhiều giây để hỏi /status, tạo thêm VU giữa chừng
// không kịp thì k6 bỏ lượt (dropped_iterations). Máy yếu, chỉ đo Stage 1–2 thì có thể giảm PRE_VUS.
const PRE_VUS = parseInt(__ENV.PRE_VUS || String(STUDENTS), 10);

export const options = {
  scenarios: {
    registration_opens: {
      executor: 'constant-arrival-rate', // tốc độ đến cố định, không phụ thuộc server nhanh hay chậm
      rate: STUDENTS,
      timeUnit: DURATION,
      duration: DURATION,
      preAllocatedVUs: PRE_VUS,
      maxVUs: STUDENTS,
      gracefulStop: `${POLL_TIMEOUT + 30}s`, // cho Stage 3 kịp hỏi xong /status
    },
  },
  summaryTrendStats: ['count', 'avg', 'min', 'med', 'max', 'p(90)', 'p(95)', 'p(99)'],
};

const acceptMs = new Trend('reg_accept_ms', true); // thời gian POST /register trả lời
const resultMs = new Trend('reg_result_ms', true); // từ lúc bấm tới khi biết kết quả cuối
const http5xx = new Rate('reg_5xx'); // tỉ lệ POST /register bị 5xx
const polls = new Counter('poll_requests');
const outcome = {
  ok: new Counter('out_registered'),
  full: new Counter('out_full'),
  duplicate: new Counter('out_duplicate'),
  ERROR: new Counter('out_error'), // 5xx, 4xx, mất kết nối
  TIMEOUT: new Counter('out_timeout'), // Stage 3 không có kết quả trong POLL_TIMEOUT
};
// Bấm 2 lần: sinh viên thấy kết quả "tốt nhất" trong 2 response (ok > processing > duplicate > full > lỗi).
const PRIORITY = ['ok', 'processing', 'duplicate', 'full'];

const JSON_HEADERS = { 'Content-Type': 'application/json', 'x-test-key': TEST_KEY };

function uuidv4() {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    return (c === 'x' ? r : (r & 0x3) | 0x8).toString(16);
  });
}

function bodyStatus(res) {
  if (res.status < 200 || res.status >= 300) return 'ERROR';
  try {
    return res.json().status || 'ERROR';
  } catch (e) {
    return 'ERROR';
  }
}

function pollStatus(requestId) {
  const deadline = Date.now() + POLL_TIMEOUT * 1000;
  while (Date.now() < deadline) {
    sleep(POLL_INTERVAL);
    const res = http.get(`${BASE_URL}/status/${requestId}`, {
      tags: { name: 'GET /status' },
      responseCallback: http.expectedStatuses(200, 404), // 404 = worker chưa ghi kết quả
    });
    polls.add(1);
    if (res.status === 200) {
      const s = bodyStatus(res);
      if (s !== 'processing') return s;
    }
  }
  return 'TIMEOUT';
}

export function setup() {
  const res = http.get(`${BASE_URL}/courses`);
  if (res.status !== 200) exec.test.abort(`GET /courses trả ${res.status}, kiểm tra BASE_URL`);
  const courseIds = res.json().courses.map((c) => c.courseId);
  if (courseIds.length === 0) exec.test.abort('Không có lớp nào, chạy seed.py trước');
  return { courseIds };
}

export default function (data) {
  if (exec.scenario.iterationInTest >= STUDENTS) return; // arrival-rate có thể chạy dư 1 lượt
  const studentId = 'S' + String(exec.scenario.iterationInTest + 1).padStart(5, '0');
  const courseId = data.courseIds[Math.floor(Math.random() * data.courseIds.length)];
  const requestId = uuidv4();
  const req = {
    method: 'POST',
    url: `${BASE_URL}/register`,
    body: JSON.stringify({ requestId, studentId, courseId }),
    params: { headers: JSON_HEADERS, tags: { name: 'POST /register' } },
  };

  const start = Date.now();
  const responses = Math.random() < DOUBLE_CLICK ? http.batch([req, req]) : [http.request(req.method, req.url, req.body, req.params)];
  for (const r of responses) {
    acceptMs.add(r.timings.duration);
    http5xx.add(r.status >= 500);
  }

  const statuses = responses.map(bodyStatus);
  let status = PRIORITY.find((s) => statuses.includes(s)) || 'ERROR';
  if (status === 'processing') status = pollStatus(requestId);

  (outcome[status] || outcome.ERROR).add(1);
  if (status !== 'ERROR' && status !== 'TIMEOUT') resultMs.add(Date.now() - start);
}

// ---- Báo cáo cuối: ghi JSON đầy đủ cho verify.py/notebook, in bản tóm tắt ra màn hình.

function val(data, metric, stat) {
  const m = data.metrics[metric];
  return m && m.values[stat] !== undefined ? m.values[stat] : 0;
}

function report(data) {
  const ms = (metric, stat) => `${Math.round(val(data, metric, stat))} ms`;
  const posts = val(data, 'reg_5xx', 'passes') + val(data, 'reg_5xx', 'fails');
  const o = (name) => val(data, name, 'count');
  const done = Object.values(outcome).reduce((sum, c) => sum + o(c.name), 0);
  return [
    '',
    `=== Báo cáo k6: ${BASE_URL} ===`,
    `Sinh viên ảo      : ${STUDENTS} trong ${DURATION} | đã chạy ${done} | bị bỏ (thiếu VU) ${o('dropped_iterations')}`,
    `POST /register    : ${posts} request | 5xx ${(val(data, 'reg_5xx', 'rate') * 100).toFixed(2)}%`,
    `Thời gian nhận    : p50 ${ms('reg_accept_ms', 'med')} | p95 ${ms('reg_accept_ms', 'p(95)')} | max ${ms('reg_accept_ms', 'max')}`,
    `Tới khi có kết quả: p50 ${ms('reg_result_ms', 'med')} | p95 ${ms('reg_result_ms', 'p(95)')} | max ${ms('reg_result_ms', 'max')}`,
    `Kết quả           : ok ${o('out_registered')} | full ${o('out_full')} | duplicate ${o('out_duplicate')} | lỗi ${o('out_error')} | timeout ${o('out_timeout')}`,
    `Hỏi /status       : ${o('poll_requests')} lần`,
    `Đã lưu            : ${SUMMARY_PATH}`,
    '',
  ].join('\n');
}

export function handleSummary(data) {
  return { [SUMMARY_PATH]: JSON.stringify(data, null, 2), stdout: report(data) };
}
