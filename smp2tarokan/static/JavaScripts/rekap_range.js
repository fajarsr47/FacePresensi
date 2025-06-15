document.addEventListener('DOMContentLoaded', function() {
    const kategoriFilter = document.getElementById('kategori_filter');
    const detailFilter = document.getElementById('detail_filter');
    const detailFilterLabel = document.getElementById('detail_filter_label');

    let kelasOptions = [];
    const kelasDataElement = document.getElementById('data-kelas-options');
    if (kelasDataElement && kelasDataElement.textContent.trim() !== "") {
        try {
            kelasOptions = JSON.parse(kelasDataElement.textContent);
        } catch (e) { console.error("Error parsing JSON data kelas:", e, kelasDataElement.textContent); }
    }

    let tingkatanOptions = [];
    const tingkatanDataElement = document.getElementById('data-tingkatan-options');
    if (tingkatanDataElement && tingkatanDataElement.textContent.trim() !== "") {
        try {
            tingkatanOptions = JSON.parse(tingkatanDataElement.textContent);
        } catch (e) { console.error("Error parsing JSON data tingkatan:", e, tingkatanDataElement.textContent); }
    }

    const selectedDetailValue = "{{ request.GET.detail|escapejs }}";

    function updateDetailFilterDropdown() {
        const selectedKategori = kategoriFilter.value;
        detailFilter.innerHTML = '';
        detailFilter.disabled = true;
        // detailFilterLabel.style.display = 'none';

        let currentOptions = [];
        let placeholderText = ""; // Opsi default jika tidak ada pilihan detail value
        let addAllOption = true; // Apakah perlu menambahkan opsi "Semua ..."

        if (selectedKategori === 'tingkatan') {
            detailFilterLabel.textContent = 'Pilih Tingkatan:';
            detailFilterLabel.style.display = 'block';
            currentOptions = tingkatanOptions;
            placeholderText = '-- Semua Tingkatan --';
            if (currentOptions.length > 0) detailFilter.disabled = false;
            else placeholderText = '-- Tidak ada tingkatan --';

        } else if (selectedKategori === 'kelas') {
            detailFilterLabel.textContent = 'Pilih Kelas:';
            detailFilterLabel.style.display = 'block';
            currentOptions = kelasOptions;
            placeholderText = '-- Semua Kelas --';
            if (currentOptions.length > 0) detailFilter.disabled = false;
            else placeholderText = '-- Tidak ada data kelas --';
        } else { // Kategori "Semua Siswa"
            detailFilterLabel.textContent = 'Semua Siswa:';
            addAllOption = false; // Tidak perlu dropdown detail
            detailFilter.innerHTML = '<option value="">Semua</option>'; // Tetap ada dropdown tapi disabled
        }

        if (addAllOption) {
            let allOption = new Option(placeholderText, ''); // value kosong untuk "Semua"
            detailFilter.add(allOption);
        }
        
        currentOptions.forEach(function(opt) {
            let optionElement = new Option(opt.text, opt.value);
            if (String(opt.value) === selectedDetailValue) {
                optionElement.selected = true;
            }
            detailFilter.add(optionElement);
        });
        
        // Auto-select logic
        if (selectedDetailValue && detailFilter.value !== selectedDetailValue) {
            // Jika selectedDetailValue ada tapi tidak terpilih (mungkin karena kategori berubah)
            // dan ada opsi "Semua" (value=''), pilih itu.
            const allOpt = Array.from(detailFilter.options).find(o => o.value === '');
            if (allOpt) allOpt.selected = true;
            else if (detailFilter.options.length > 0) detailFilter.selectedIndex = 0;
        } else if (!selectedDetailValue && detailFilter.options.length > 0) {
            // Jika tidak ada selectedDetailValue sebelumnya (load pertama), pilih "Semua" jika ada
            const allOpt = Array.from(detailFilter.options).find(o => o.value === '');
            if (allOpt) allOpt.selected = true;
        }
         // Jika setelah semua logika, tidak ada yang terpilih dan ada opsi, pilih yang pertama
        if (detailFilter.selectedIndex === -1 && detailFilter.options.length > 0) {
            detailFilter.selectedIndex = 0;
        }

    }

    kategoriFilter.addEventListener('change', updateDetailFilterDropdown);
    updateDetailFilterDropdown();

    const tglMulaiInput = document.getElementById('tanggal_mulai');
    const tglAkhirInput = document.getElementById('tanggal_akhir');

    if (tglMulaiInput && tglAkhirInput) {
        // Hanya set default jika tidak ada nilai dari GET parameter (halaman baru dimuat tanpa filter tanggal)
        if ("{{ request.GET.tanggal_mulai }}" === "" && "{{ request.GET.tanggal_akhir }}" === "") { 
            const today = new Date();
            const firstDayOfMonth = new Date(today.getFullYear(), today.getMonth(), 1);
            tglMulaiInput.value = firstDayOfMonth.toISOString().split('T')[0];
            tglAkhirInput.value = today.toISOString().split('T')[0];
        }
    }
});