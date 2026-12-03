// Header dùng chung: tên trang, menu, MSSV đang dùng.
const LINKS = [['index.html', 'Danh mục lớp']];

document.addEventListener('DOMContentLoaded', () => {
  const c = claims();
  const here = location.pathname.split('/').pop() || 'index.html';
  const nav = LINKS.map(([href, text]) =>
    `<a href="${href}" class="${href === here ? 'font-semibold' : 'text-gray-500'}">${text}</a>`).join('');
  const header = document.createElement('header');
  header.className = 'bg-white border-b';
  header.innerHTML = `
    <div class="max-w-4xl mx-auto px-4 py-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
      <span class="font-semibold text-base mr-auto">Đăng ký môn học</span>
      <nav class="flex gap-4">${nav}</nav>
      <span class="text-gray-500" data-testid="student-id">${c['cognito:username'] || c.username || ''}</span>
    </div>`;
  document.body.prepend(header);
});
