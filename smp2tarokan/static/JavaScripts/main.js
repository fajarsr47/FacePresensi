document.addEventListener('DOMContentLoaded', function() {
    const sidebar = document.getElementById('sidebar');
    const mainContent = document.getElementById('mainContent'); // Pastikan ID ini masih digunakan jika perlu
    const toggleSidebarDesktopBtn = document.getElementById('toggleSidebarDesktopBtn');
    const mobileMenuBtn = document.getElementById('mobileMenuBtn');
    const mobileDropdown = document.getElementById('mobileDropdown');

    // Fungsi untuk toggle sidebar di desktop
    if (toggleSidebarDesktopBtn && sidebar) {
        // Inisialisasi ikon dan teks tombol
        const toggleIcon = toggleSidebarDesktopBtn.querySelector('i');
        const toggleText = toggleSidebarDesktopBtn.querySelector('.nav-text');

        function updateToggleButton(isCollapsed) {
            if (isCollapsed) {
                if (toggleIcon) {
                    toggleIcon.classList.remove('fa-chevron-left');
                    toggleIcon.classList.add('fa-chevron-right');
                }
                if (toggleText) toggleText.textContent = 'Luaskan';
            } else {
                if (toggleIcon) {
                    toggleIcon.classList.remove('fa-chevron-right');
                    toggleIcon.classList.add('fa-chevron-left');
                }
                if (toggleText) toggleText.textContent = 'Ciutkan';
            }
        }

        // Set initial state of the button based on sidebar's class
        // Jika Anda ingin sidebar defaultnya collapsed, tambahkan class 'collapsed' di HTML pada div sidebar
        updateToggleButton(sidebar.classList.contains('collapsed'));


        toggleSidebarDesktopBtn.addEventListener('click', function() {
            sidebar.classList.toggle('collapsed');
            const isCollapsed = sidebar.classList.contains('collapsed');
            updateToggleButton(isCollapsed);

            // Jika Anda menggunakan mainContent untuk penyesuaian margin:
            // if (mainContent) {
            //     if (isCollapsed) {
            //         mainContent.classList.add('sidebar-collapsed');
            //         mainContent.classList.remove('sidebar-active');
            //     } else {
            //         mainContent.classList.remove('sidebar-collapsed');
            //         mainContent.classList.add('sidebar-active');
            //     }
            // }
        });
    }

    // Fungsi untuk toggle dropdown menu di mobile
    if (mobileMenuBtn && mobileDropdown) {
        mobileMenuBtn.addEventListener('click', function(event) {
            mobileDropdown.classList.toggle('show');
            event.stopPropagation(); // Mencegah event klik menyebar ke document
        });
    }

    // Menutup dropdown jika diklik di luar area dropdown
    document.addEventListener('click', function(event) {
        if (mobileDropdown && mobileDropdown.classList.contains('show')) {
            // Pastikan klik bukan pada tombol menu itu sendiri
            if (!mobileDropdown.contains(event.target) && !mobileMenuBtn.contains(event.target)) {
                mobileDropdown.classList.remove('show');
            }
        }
    });

    // (Opsional) Menutup dropdown saat item menu diklik
    if (mobileDropdown) {
        const dropdownLinks = mobileDropdown.querySelectorAll('a');
        dropdownLinks.forEach(link => {
            link.addEventListener('click', function() {
                mobileDropdown.classList.remove('show');
            });
        });
    }
});