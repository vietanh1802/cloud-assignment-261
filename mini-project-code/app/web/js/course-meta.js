// Deterministic presentation metadata for HCMUT MyBK-style course cards & accordions.
// Keeps 100% compatibility with the existing /courses and /me/registrations API payload.
(function () {
  const ROOMS = [
    'C5-403', 'A4-508', 'B4-302', 'C6-603', 'H1-201',
    'B1-204', 'C4-305', 'H2-304', 'A5-102', 'B6-401',
  ];
  const CREDITS = ['3.0', '4.0', '3.0', '3.0', '4.0'];
  const WEEKS = [
    '123--6789-12345678----------',
    '123--678--2-45678901--------',
    '123456789-123456------------',
  ];

  function hashId(id) {
    let h = 0;
    const s = String(id || '');
    for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
    return h;
  }

  function parsePeriodGrid(schedule) {
    const m = String(schedule || '').match(/periods?\s*(\d+)\s*[-–]\s*(\d+)/i);
    if (!m) return schedule ? String(schedule) : '--';
    const start = Math.max(1, parseInt(m[1], 10));
    const end = Math.min(15, parseInt(m[2], 10));
    let out = '';
    for (let p = 1; p <= 15; p++) {
      out += (p >= start && p <= end) ? (p >= 10 ? String(p) : String(p)) : '-';
    }
    return out;
  }

  function parseDay(schedule) {
    const s = String(schedule || '');
    const m = s.match(/^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)/i);
    if (!m) return s || 'TBA';
    const map = {
      mon: 'Monday', tue: 'Tuesday', wed: 'Wednesday',
      thu: 'Thursday', fri: 'Friday', sat: 'Saturday', sun: 'Sunday',
    };
    return map[m[1].toLowerCase()] || m[1];
  }

  window.ROUND_INFO = {
    code: 'HK_262',
    title: 'Course Registration & Adjustment – Semester 2 / 2026-2027 (Undergraduate & Graduate)',
    shortTitle: 'Semester 2 / 2026-2027 Course Registration',
    start: '08/12/2026 14:00',
    end: '16/12/2026 07:00',
  };

  window.courseMeta = function courseMeta(course) {
    const h = hashId(course && course.courseId);
    const numMatch = String((course && course.courseId) || '').match(/\d+/);
    const n = numMatch ? parseInt(numMatch[0], 10) : h;
    return {
      credits: CREDITS[n % CREDITS.length],
      group: 'CC01',
      lectureGroup: 'CC01',
      language: 'EN',
      courseType: n % 3 === 0 ? 'Elective' : 'Core',
      day: parseDay(course && course.schedule),
      periodGrid: parsePeriodGrid(course && course.schedule),
      room: ROOMS[n % ROOMS.length],
      campus: (n % 2) + 1,
      weeks: WEEKS[n % WEEKS.length],
    };
  };
})();
