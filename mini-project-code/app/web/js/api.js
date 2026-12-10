// Shared API client and authentication helpers for all pages. config.js sets API_URL, and COGNITO when deployed.
// On AWS: Cognito Hosted UI (implicit grant) returns the ID token in #id_token=...; locally: login.html mocks it.
const API_URL = (window.API_URL || '').replace(/\/+$/, '');
const COGNITO = window.COGNITO;
const HOME = location.origin + '/';

const fromLogin = new URLSearchParams(location.hash.slice(1)).get('id_token');
if (fromLogin) {
  localStorage.setItem('token', fromLogin);
  history.replaceState(null, '', location.pathname);
}

function claims() {
  try {
    const p = localStorage.getItem('token').split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
    return JSON.parse(decodeURIComponent(escape(atob(p))));
  } catch (e) {
    return {};
  }
}

function username() {
  const c = claims();
  return c['cognito:username'] || c.username || '';
}

function isAdmin() {
  return (claims()['cognito:groups'] || []).includes('admin');
}

function loggedIn() {
  return claims().exp * 1000 > Date.now();
}

function login() {
  localStorage.removeItem('token');
  location.href = COGNITO
    ? `${COGNITO.domain}/login?client_id=${COGNITO.clientId}&response_type=token&scope=openid&redirect_uri=${encodeURIComponent(HOME)}`
    : 'login.html';
}

function logout() {
  localStorage.removeItem('token');
  location.href = COGNITO
    ? `${COGNITO.domain}/logout?client_id=${COGNITO.clientId}&logout_uri=${encodeURIComponent(HOME)}`
    : 'login.html';
}

async function api(method, path, body) {
  const headers = { 'Content-Type': 'application/json', Authorization: 'Bearer ' + localStorage.getItem('token') };
  const res = await fetch(API_URL + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  if (res.status === 401) login();
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(data.error || res.status), { status: res.status, data });
  return data;
}

if (!loggedIn() && !location.pathname.endsWith('login.html')) login();
