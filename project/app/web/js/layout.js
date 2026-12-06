// Header dùng chung: tên trang, menu, tài khoản đang đăng nhập, nút đăng xuất.
const LINKS = [['index.html', 'Catalog'], ['my.html', 'My classes']];

document.addEventListener('DOMContentLoaded', () => {
  const here = location.pathname.split('/').pop() || 'index.html';
  const link = ([href, text]) =>
    `<a href="${href}" data-testid="nav-${href}" class="${href === here ? 'text-indigo-600 font-medium' : 'text-gray-600 hover:text-gray-900'}">${text}</a>`;
  const header = document.createElement('header');
  header.className = 'bg-white border-b border-gray-200';
  header.innerHTML = `
    <div class="max-w-5xl mx-auto px-4 py-3 flex flex-wrap items-center gap-x-6 gap-y-2 text-sm">
      <span class="font-semibold text-base mr-auto">Course Registration</span>
      <nav class="flex gap-4">${LINKS.map(link).join('')}</nav>
      <div class="flex items-center gap-3">
        <span class="text-gray-500" data-testid="student-id">${username()}</span>
        <button class="px-2 py-1 rounded-md border border-gray-300 bg-white text-gray-700 hover:bg-gray-50" data-testid="logout" onclick="logout()">Log out</button>
      </div>
    </div>${!isAdmin() ? '' : `
    <div class="border-t border-gray-100">
      <nav class="max-w-5xl mx-auto px-4 py-2 flex flex-wrap gap-x-4 gap-y-1 text-sm">
        <span class="text-gray-400">Registration office:</span>${ADMIN_LINKS.map(link).join('')}
      </nav>
    </div>`}`;
  document.body.prepend(header);
});

// Menu Phòng đào tạo: chỉ admin thấy; sinh viên mở các trang này bị chuyển về index.html.
const ADMIN_LINKS = [['admin-round.html', 'Rounds'], ['admin-monitor.html', 'Monitor'],
                     ['admin-courses.html', 'Classes'], ['admin-failed.html', 'Failed requests'], ['lab.html', 'Demo Lab']];
if (ADMIN_LINKS.some(([href]) => location.pathname.endsWith('/' + href)) && !isAdmin()) location.replace('index.html');
