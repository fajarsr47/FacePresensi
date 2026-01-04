document.addEventListener('DOMContentLoaded', () => {
    const tbody = document.getElementById('daftar-siswa-body');
    if (!tbody) return;

    DATA_SISWA.forEach((siswa, index) => {
        const row = `
            <tr>
                <td>${index + 1}</td>
                <td>${siswa.nama}</td>
                <td>${siswa.nipd}</td>
                <td>${siswa.jk}</td>
                <td>${siswa.nisn}</td>
                <td>${siswa.tempat_lahir}</td>
                <td>${new Date(siswa.tanggal_lahir).toLocaleDateString('id-ID')}</td>
                <td>${siswa.nama_wali}</td>
                <td>${siswa.kelas}</td>
                <td>${siswa.no_ortu}</td>
            </tr>
        `;
        tbody.innerHTML += row;
    });
});