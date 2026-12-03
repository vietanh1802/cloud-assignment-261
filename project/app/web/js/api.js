// Gọi API dùng chung cho mọi trang. API_URL lấy từ config.js (server ở máy hoặc CDK sinh ra).
const API_URL = (window.API_URL || '').replace(/\/+$/, '');

async function api(method, path, body) {
  const headers = { 'Content-Type': 'application/json' };
  const token = localStorage.getItem('token');
  if (token) headers.Authorization = 'Bearer ' + token;
  const res = await fetch(API_URL + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(data.error || res.status), { status: res.status, data });
  return data;
}
