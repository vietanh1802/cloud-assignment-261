// Shared MyBK-styled header: BK logo, portal title, student links, user identity, logout, and admin sub-bar.
const ADMIN_LINKS = [
  ['admin-round.html', 'Rounds'],
  ['admin-monitor.html', 'Monitor'],
  ['admin-courses.html', 'Classes'],
  ['admin-failed.html', 'Failed requests'],
  ['lab.html', 'Demo Lab'],
];

if (ADMIN_LINKS.some(([href]) => location.pathname.endsWith('/' + href)) && !isAdmin()) {
  location.replace('index.html');
}

document.addEventListener('DOMContentLoaded', () => {
  const here = location.pathname.split('/').pop() || 'index.html';

  const navLink = ([href, text, icon]) => {
    const active = href === here;
    return `<a href="${href}" data-testid="nav-${href}"
      class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded text-xs sm:text-sm transition-colors ${
        active
          ? 'bg-white/20 text-white font-medium'
          : 'text-white/90 hover:bg-white/10 hover:text-white'
      }">${icon || ''}<span>${text}</span></a>`;
  };

  const adminLink = ([href, text]) => {
    const active = href === here;
    return `<a href="${href}" data-testid="nav-${href}"
      class="px-2.5 py-1 rounded text-xs sm:text-sm transition-colors ${
        active
          ? 'bg-[#3c8dbc] text-white font-medium'
          : 'text-gray-600 hover:bg-gray-100 hover:text-[#3c8dbc]'
      }">${text}</a>`;
  };

  const ICON_CATALOG = `<svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M4 6h16M4 12h16M4 18h10"/></svg>`;
  const ICON_HISTORY = `<svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>`;
  const ICON_USER = `<svg class="w-4 h-4 shrink-0" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M10 9a3 3 0 100-6 3 3 0 000 6zm-7 9a7 7 0 1114 0H3z" clip-rule="evenodd"/></svg>`;
  const ICON_LOGOUT = `<svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/></svg>`;

  const studentLinks = [
    ['index.html', 'Catalog', ICON_CATALOG],
    ['my.html', 'Registration History / My Classes', ICON_HISTORY],
  ];

  const header = document.createElement('header');
  header.innerHTML = `
    <div class="mybk-navbar">
      <div class="max-w-7xl mx-auto px-3 sm:px-4 py-2 flex flex-wrap items-center gap-x-4 gap-y-2">
        <a href="index.html" class="flex items-center gap-2.5 mr-auto text-white hover:opacity-95"
           onclick="sessionStorage.removeItem('selectedRound')">
          <img src="img/bk-logo.png" alt="BK" class="w-8 h-8 object-contain bg-white/95 rounded p-0.5 shadow-sm shrink-0">
          <span class="font-semibold tracking-wide text-sm sm:text-base uppercase whitespace-nowrap">Course Registration</span>
        </a>
        <nav class="flex flex-wrap items-center gap-1 sm:gap-2">${studentLinks.map(navLink).join('')}</nav>
        <div class="flex items-center gap-2 sm:gap-3 text-xs sm:text-sm">
          <span class="inline-flex items-center gap-1.5 text-white/95 px-2 py-1 rounded bg-black/10">
            ${ICON_USER}
            <span data-testid="student-id">${username()}</span>
          </span>
          <button class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded text-white/95 hover:bg-white/15 transition-colors"
                  data-testid="logout" onclick="sessionStorage.removeItem('selectedRound'); logout()">
            ${ICON_LOGOUT}
            <span>Log out</span>
          </button>
        </div>
      </div>
    </div>${!isAdmin() ? '' : `
    <div class="mybk-subbar">
      <nav class="max-w-7xl mx-auto px-3 sm:px-4 py-1.5 flex flex-wrap items-center gap-1.5 text-xs sm:text-sm">
        <span class="text-gray-400 font-medium mr-1">Registration office:</span>
        ${ADMIN_LINKS.map(adminLink).join('')}
      </nav>
    </div>`}`;
  document.body.prepend(header);
});
