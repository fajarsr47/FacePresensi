document.addEventListener('DOMContentLoaded', () => {
    const rekapBody = document.getElementById('rekap-body');
    const btnFilter = document.getElementById('btnFilter');

    function loadRekap(filterKelas = "Semua") {
        rekapBody.innerHTML = "";
        const dataTerfilter = filterKelas === "Semua" 
            ? DATA_REKAP 
            : DATA_REKAP.filter(d => d.kelas === filterKelas);

        if(dataTerfilter.length === 0) {
            rekapBody.innerHTML = '<tr><td colspan="5" style="text-align:center">Data tidak ditemukan</td></tr>';
            return;
        }

        dataTerfilter.forEach((item, index) => {
            const row = `
                <tr>
                    <td>${index + 1}</td>
                    <td>${item.nama}</td>
                    <td>${item.kelas}</td>
                    <td>${item.waktu}</td>
                    <td><span class="badge bg-success">${item.status}</span></td>
                </tr>
            `;
            rekapBody.innerHTML += row;
        });
    }

    btnFilter.addEventListener('click', () => {
        const kelas = document.getElementById('filterKelas').value;
        loadRekap(kelas);
    });

    // Load awal
    loadRekap();
});