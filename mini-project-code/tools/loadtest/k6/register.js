// Simulate "registration opening": STUDENTS virtual students submit evenly over DURATION.
//
//   k6 run -e BASE_URL=<ApiUrl>test/stage3 -e TEST_KEY=<key> -e STUDENTS=5000 k6/register.js
//
// BASE_URL is the test route for a stage (/test/stage1|stage2|stage3), and TEST_KEY is its secret key.
// Each student picks a random course and sends POST /register with a random requestId.
// If the API returns "processing" (Stage 3), the student polls GET /status/{requestId} until a final result arrives.
// Status: ok | full | duplicate | processing.
// A fraction of students double-click concurrently (same requestId) to test idempotency.

import http from 'k6/http';
import exec from 'k6/execution';
import { sleep } from 'k6';
import { Counter, Rate, Trend } from 'k6/metrics';

const BASE_URL = (__ENV.BASE_URL || 'http://127.0.0.1:8000/test/stage3').replace(/\/+$/, '');
const TEST_KEY = __ENV.TEST_KEY || 'local';
const STUDENTS = parseInt(__ENV.STUDENTS || '1000', 10);
const DURATION = __ENV.DURATION || '10s';
const DOUBLE_CLICK = parseFloat(__ENV.DOUBLE_CLICK || '0.1'); // fraction of students who double-click
const POLL_INTERVAL = parseFloat(__ENV.POLL_INTERVAL || '1'); // seconds between /status polls
const POLL_TIMEOUT = parseFloat(__ENV.POLL_TIMEOUT || '60'); // seconds before counting as TIMEOUT
const SUMMARY_PATH = __ENV.SUMMARY_PATH || 'k6-summary.json';
// Pre-allocate VUs for all students: in Stage 3 each VU stays busy for several seconds polling /status,
// so spawning VUs on the fly can lag and cause dropped_iterations. On weaker machines testing only Stage 1–2, PRE_VUS can be reduced.
const PRE_VUS = parseInt(__ENV.PRE_VUS || String(STUDENTS), 10);

export const options = {
  scenarios: {
    registration_opens: {
      executor: 'constant-arrival-rate', // fixed arrival rate independent of server speed
      rate: STUDENTS,
      timeUnit: DURATION,
      duration: DURATION,
      preAllocatedVUs: PRE_VUS,
      maxVUs: STUDENTS,
      gracefulStop: `${POLL_TIMEOUT + 30}s`, // allow Stage 3 VUs to finish polling /status
    },
  },
  summaryTrendStats: ['count', 'avg', 'min', 'med', 'max', 'p(90)', 'p(95)', 'p(99)'],
};

const acceptMs = new Trend('reg_accept_ms', true); // POST /register response time
const resultMs = new Trend('reg_result_ms', true); // end-to-end time from click to final outcome
const http5xx = new Rate('reg_5xx'); // fraction of POST /register requests returning 5xx
const polls = new Counter('poll_requests');
const outcome = {
  ok: new Counter('out_registered'),
  full: new Counter('out_full'),
  duplicate: new Counter('out_duplicate'),
  ERROR: new Counter('out_error'), // 5xx, 4xx, or connection failure
  TIMEOUT: new Counter('out_timeout'), // Stage 3 did not produce a result within POLL_TIMEOUT
};
// Double-click: student sees the "best" outcome across the 2 responses (ok > processing > duplicate > full > error).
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
      responseCallback: http.expectedStatuses(200, 404), // 404 = worker has not written result yet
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
  if (res.status !== 200) exec.test.abort(`GET /courses returned ${res.status}, check BASE_URL`);
  const courseIds = res.json().courses.map((c) => c.courseId);
  if (courseIds.length === 0) exec.test.abort('No courses found, run seed.py first');
  return { courseIds };
}

export default function (data) {
  if (exec.scenario.iterationInTest >= STUDENTS) return; // arrival-rate may trigger 1 extra iteration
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

// ---- Final report: write full JSON for verify.py/notebook, print a summary to stdout.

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
    `=== k6 Report: ${BASE_URL} ===`,
    `Virtual students  : ${STUDENTS} in ${DURATION} | completed ${done} | dropped (insufficient VUs) ${o('dropped_iterations')}`,
    `POST /register    : ${posts} requests | 5xx ${(val(data, 'reg_5xx', 'rate') * 100).toFixed(2)}%`,
    `Accept latency    : p50 ${ms('reg_accept_ms', 'med')} | p95 ${ms('reg_accept_ms', 'p(95)')} | max ${ms('reg_accept_ms', 'max')}`,
    `Time to result    : p50 ${ms('reg_result_ms', 'med')} | p95 ${ms('reg_result_ms', 'p(95)')} | max ${ms('reg_result_ms', 'max')}`,
    `Outcomes          : ok ${o('out_registered')} | full ${o('out_full')} | duplicate ${o('out_duplicate')} | error ${o('out_error')} | timeout ${o('out_timeout')}`,
    `/status polls     : ${o('poll_requests')} requests`,
    `Saved to          : ${SUMMARY_PATH}`,
    '',
  ].join('\n');
}

export function handleSummary(data) {
  return { [SUMMARY_PATH]: JSON.stringify(data, null, 2), stdout: report(data) };
}
