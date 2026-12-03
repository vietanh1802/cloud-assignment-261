// Header dùng chung: tên trang, menu, tài khoản đang đăng nhập, nút đăng xuất.
const LINKS = [['index.html', 'Danh mục lớp', 'catalog'], ['my.html', 'Môn của tôi', 'my']];

document.addEventListener('DOMContentLoaded', () => {
  const here = location.pathname.split('/').pop() || 'index.html';
  const nav = LINKS.map(([href, text, id]) =>
    `<a href="${href}" data-testid="nav-${id}" class="${href === here ? 'font-semibold' : 'text-gray-500'}">${text}</a>`).join('');
  const header = document.createElement('header');
  header.className = 'bg-white border-b';
  header.innerHTML = `
    <div class="max-w-4xl mx-auto px-4 py-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
      <span class="font-semibold text-base mr-auto">Đăng ký môn học</span>
      <nav class="flex gap-4">${nav}</nav>
      <span class="text-gray-500" data-testid="student-id">${username()}</span>
      <button class="text-gray-500 underline" data-testid="logout" onclick="logout()">Đăng xuất</button>
    </div>`;
  document.body.prepend(header);
});
