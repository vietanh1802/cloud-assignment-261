// Gọi API dùng chung cho mọi trang. API_URL lấy từ config.js (server ở máy hoặc CDK sinh ra).
const API_URL = (window.API_URL || '').replace(/\/+$/, '');

function b64url(s) {
  return btoa(unescape(encodeURIComponent(s))).replace(/=+$/, '').replace(/\+/g, '-').replace(/\//g, '_');
}

// Chưa có đăng nhập: mỗi trình duyệt một MSSV ngẫu nhiên, gửi dạng token không ký.
function ensureToken() {
  if (localStorage.getItem('token')) return;
  const sid = 'S' + Math.random().toString().slice(2, 9);
  const claims = { sub: sid, 'cognito:username': sid };
  localStorage.setItem('token', b64url('{"alg":"none"}') + '.' + b64url(JSON.stringify(claims)) + '.');
}

function claims() {
  try {
    const p = localStorage.getItem('token').split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
    return JSON.parse(decodeURIComponent(escape(atob(p))));
  } catch (e) {
    return {};
  }
}

async function api(method, path, body) {
  const headers = { 'Content-Type': 'application/json' };
  const token = localStorage.getItem('token');
  if (token) headers.Authorization = 'Bearer ' + token;
  const res = await fetch(API_URL + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(data.error || res.status), { status: res.status, data });
  return data;
}

ensureToken();
