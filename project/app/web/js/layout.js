// Header dùng chung: tên trang, menu, tài khoản đang đăng nhập, nút đăng xuất.
const LINKS = [['index.html', 'Danh mục lớp'], ['my.html', 'Môn của tôi']];

document.addEventListener('DOMContentLoaded', () => {
  const here = location.pathname.split('/').pop() || 'index.html';
  const nav = LINKS.map(([href, text]) =>
    `<a href="${href}" data-testid="nav-${href}" class="${href === here ? 'font-semibold' : 'text-gray-500'}">${text}</a>`).join('');
  const adminNav = ADMIN_LINKS.map(([href, text]) =>
    `<a href="${href}" data-testid="nav-${href}" class="${href === here ? 'font-semibold' : 'text-gray-500'}">${text}</a>`).join('');
  const header = document.createElement('header');
  header.className = 'bg-white border-b';
  header.innerHTML = `
    <div class="max-w-4xl mx-auto px-4 py-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
      <span class="font-semibold text-base mr-auto">Đăng ký môn học</span>
      <nav class="flex gap-4">${nav}</nav>
      <span class="text-gray-500" data-testid="student-id">${username()}</span>
      <button class="text-gray-500 underline" data-testid="logout" onclick="logout()">Đăng xuất</button>
    </div>${!isAdmin() ? '' : `
    <nav class="max-w-4xl mx-auto px-4 pb-2 flex flex-wrap gap-x-4 gap-y-1 text-sm">
      <span class="text-gray-400">Phòng đào tạo:</span>${adminNav}
    </nav>`}`;
  document.body.prepend(header);
});

// Menu Phòng đào tạo: chỉ admin thấy; sinh viên mở các trang này bị chuyển về index.html.
const ADMIN_LINKS = [['admin-round.html', 'Đợt đăng ký'], ['admin-monitor.html', 'Theo dõi'],
                     ['admin-courses.html', 'Quản lý lớp'], ['admin-failed.html', 'Yêu cầu lỗi'], ['lab.html', 'Demo Lab']];
if (ADMIN_LINKS.some(([href]) => location.pathname.endsWith('/' + href)) && !isAdmin()) location.replace('index.html');
