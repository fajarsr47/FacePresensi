// main.js - Fungsi dasar sidebar
const sidebar = document.getElementById('sidebar');
const toggleBtn = document.getElementById('toggleSidebarDesktopBtn');
const mobileMenuBtn = document.getElementById('mobileMenuBtn');
const mobileDropdown = document.getElementById('mobileDropdown');

if (toggleBtn) {
    toggleBtn.addEventListener('click', () => {
        sidebar.classList.toggle('collapsed');
        document.getElementById('mainContent').classList.toggle('expanded');
    });
}

if (mobileMenuBtn) {
    mobileMenuBtn.addEventListener('click', () => {
        mobileDropdown.classList.toggle('active');
    });
}