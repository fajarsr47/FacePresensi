function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            // Does this cookie string begin with the name we want?
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

let confirmedStudentsNisn = new Set(); // Untuk menyimpan NISN siswa yang sudah ditambahkan
let confirmedStudentCounter = 0;       // Untuk nomor urut di tabel kedua
let placeholderRemoved = false;       // Penanda apakah placeholder sudah dihapus
const video = document.getElementById('videoElement');
const uploadResult = document.getElementById('hasilvideo');
const cameraResult = document.getElementById('cameraResult');

const uploadInput = document.getElementById('uploadInput');
const uploadButton = document.querySelector('.file-upload-button');
const uploadText = document.querySelector('.file-upload-text');

if (uploadButton && uploadInput) { // Pastikan elemen ada
    console.log("Menambahkan listener ke tombol Pilih Berkas..."); // Cek 1
    uploadButton.addEventListener('click', () => {
        console.log("Tombol Pilih Berkas Diklik!"); // Cek 2
        uploadInput.click();
    });
    console.log("Listener berhasil ditambahkan."); // Cek 3
} else {
    console.error("Tombol atau Input file tidak ditemukan!");
}

// uploadButton.addEventListener('click', () => {
//     uploadInput.click();
// });

uploadInput.addEventListener('change', () => {
    if (uploadInput.files.length > 0) {
        uploadText.textContent = uploadInput.files[0].name;
    } else {
        uploadText.textContent = 'Tidak ada berkas yang dipilih';
    }
});










// Aktifkan webcam
navigator.mediaDevices.getUserMedia({ video: true })
    .then(stream => {
        video.srcObject = stream;
    });

    function uploadImage() {
        const input = document.getElementById('uploadInput');
        const file = input.files[0];
        if (!file) {
            alert("Pilih file gambar terlebih dahulu!");
            return;
        }
        const formData = new FormData();
        formData.append("image", file);
    
        fetch('/api/upload/', { // Pastikan URL API benar
            method: 'POST',
            body: formData
        })
        .then(res => {
            if (!res.ok) { // Cek jika status response bukan 2xx
                 // Coba baca error dari JSON jika ada, atau gunakan status text
                 return res.json().catch(() => null).then(errData => {
                     throw new Error(errData?.error || `HTTP error! status: ${res.status}`);
                 });
            }
            return res.json(); // Jika OK, proses sebagai JSON
        })
        .then(data => {
            console.log("API Response (Upload):", data); // Untuk debug
            if (data && data.hasil) {
                 tampilkanHasil(data.hasil);       // Update tabel hasil deteksi langsung
                 addToConfirmationTable(data.hasil); // Update tabel siswa terkonfirmasi
            } else {
                 console.error("Format respons API tidak sesuai:", data);
                 // Mungkin tampilkan pesan error ke pengguna di sini
            }
        })
        .catch(error => { // Tangani error jaringan atau error dari throw di atas
             console.error('Error saat upload gambar:', error);
             alert(`Terjadi kesalahan: ${error.message}`);
             // Reset tampilan atau beri tahu pengguna
             // Mungkin panggil tampilkanHasil([]) untuk mengosongkan tabel hasil
             // tampilkanHasil([]);
        });
    }

    function startCameraDetection() {
        const canvas = document.createElement('canvas');
        const context = canvas.getContext('2d');
        const video = document.getElementById('videoElement'); // Pastikan video element ada
    
        if (!video) {
            console.error("Video element tidak ditemukan!");
            return;
        }
    
        // Hentikan interval sebelumnya jika ada (opsional, tapi baik)
        if (window.cameraIntervalId) {
            clearInterval(window.cameraIntervalId);
        }
    
        window.cameraIntervalId = setInterval(() => { // Simpan ID interval
            if (video.readyState < video.HAVE_CURRENT_DATA) {
                 console.log("Video data not available yet.");
                 return; // Lewati jika video belum siap
            }
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            if (canvas.width === 0 || canvas.height === 0) return; // Jangan proses jika ukuran 0
    
            context.drawImage(video, 0, 0, canvas.width, canvas.height);
    
            canvas.toBlob(blob => {
                if (!blob) {
                    console.error("Gagal membuat blob dari canvas.");
                    return;
                }
                const formData = new FormData();
                formData.append("image", blob, "frame.jpg");
    
                fetch('/api/camera/', { // Pastikan URL API benar
                    method: 'POST',
                    body: formData
                })
                .then(res => {
                    if (!res.ok) {
                         return res.json().catch(() => null).then(errData => {
                            throw new Error(errData?.error || `HTTP error! status: ${res.status}`);
                        });
                    }
                    return res.json();
                })
                .then(data => {
                    console.log("API Response (Camera):", data); // Untuk debug
                    if (data && data.hasil) {
                        tampilkanHasil(data.hasil);       // Update tabel hasil deteksi langsung
                        addToConfirmationTable(data.hasil); // Update tabel siswa terkonfirmasi
                    } else {
                         console.error("Format respons API tidak sesuai:", data);
                    }
                })
                .catch(error => {
                     console.error('Error saat deteksi kamera:', error);
                     // Jangan tampilkan alert di interval agar tidak mengganggu
                     // Mungkin tampilkan pesan error di area tertentu di halaman
                });
            }, 'image/jpeg');
        }, 3000); // Interval 3 detik
    
        console.log("Deteksi kamera dimulai...");
        // Tambahkan tombol untuk stop deteksi jika perlu
    }

// function tampilkanHasil(data, target) {
//     target.innerHTML = "";
//     data.forEach((siswa, i) => {
//         target.innerHTML += `<div><strong>${i+1}. ${siswa.nama}</strong> (skor: ${siswa.score})</div>`;
//     });
// }

function tampilkanHasil(data) {
    const tableBody = document.getElementById('hasil-tbody'); // Tabel hasil deteksi langsung
    if (!tableBody) {
        console.error("Error: Element tbody dengan ID 'hasil-tbody' tidak ditemukan!");
        return;
    }
    tableBody.innerHTML = '';
    if (!Array.isArray(data) || data.length === 0) {
        const row = tableBody.insertRow();
        const cell = row.insertCell();
        cell.colSpan = 3;
        cell.textContent = 'Tidak ada hasil terdeteksi';
        cell.style.textAlign = 'center';
    } else {
        data.forEach((siswa, i) => {
            const percentage = Math.round(siswa.score * 100);
            const row = tableBody.insertRow();
            const cellNo = row.insertCell();
            cellNo.textContent = i + 1;
            const cellNama = row.insertCell();
            // Tampilkan nama, tambahkan (Unknown) jika tidak ada NISN (berarti tidak ada di DB atau tidak dikenali)
            cellNama.textContent = siswa.nisn ? siswa.nama : `${siswa.nama} (Data tidak ditemukan)`;
            const cellPersen = row.insertCell();
            // Tampilkan persentase hanya jika dikenali
            cellPersen.textContent = siswa.nama !== 'Unknown' ? `${percentage}%` : '-';
        });
    }
}

function addToConfirmationTable(data) {
    const tableBodyTerpilih = document.getElementById('terpilih-tbody');
    const placeholderRow = document.getElementById('placeholder-terpilih'); // Ambil elemen placeholder

    if (!tableBodyTerpilih) {
        console.error("Error: Element tbody dengan ID 'terpilih-tbody' tidak ditemukan!");
        return;
    }

    // Iterasi melalui data hasil deteksi yang diterima dari backend
    data.forEach((siswa) => {
        // PERIKSA: Apakah siswa ini dikenali (punya NISN dari backend)
        // DAN belum ada di Set (belum ditambahkan ke tabel kedua)?
        if (siswa.nisn && !confirmedStudentsNisn.has(siswa.nisn)) {

            // 1. Hapus placeholder jika belum dihapus
            if (placeholderRow && !placeholderRemoved) {
                placeholderRow.remove();
                placeholderRemoved = true; // Tandai sudah dihapus
            }

            // 2. Tandai NISN ini sudah ditambahkan
            confirmedStudentsNisn.add(siswa.nisn);
            confirmedStudentCounter++; // Naikkan nomor urut

            // 3. Buat baris baru dan sel-selnya untuk tabel terpilih
            const row = tableBodyTerpilih.insertRow(); // Tambah <tr>

            const cellNo = row.insertCell();       // Tambah <td> untuk No
            cellNo.textContent = confirmedStudentCounter;

            const cellNisn = row.insertCell();     // Tambah <td> untuk NISN
            cellNisn.textContent = siswa.nisn;

            const cellNama = row.insertCell();     // Tambah <td> untuk Nama
            cellNama.textContent = siswa.nama;

            const cellKelas = row.insertCell();    // Tambah <td> untuk Kelas
            cellKelas.textContent = siswa.kelas;
        }
    });
}

// Mengakses kamera
// const videoElement = document.getElementById('videoElement');

// async function startCamera() {
//     try {
//         const stream = await navigator.mediaDevices.getUserMedia({
//             video: {
//                 width: { ideal: 1280 },
//                 height: { ideal: 720 },
//                 facingMode: "user"
//             }
//         });
//         videoElement.srcObject = stream;
//     } catch (error) {
//         console.error("Error mengakses kamera:", error);
//         alert("Tidak dapat mengakses kamera. Pastikan Anda telah memberikan izin akses kamera.");
//     }
// }

// Memulai kamera saat halaman dimuat
// window.addEventListener('load', startCamera);

// Membersihkan stream saat halaman ditutup
// window.addEventListener('beforeunload', () => {
//     if (videoElement.srcObject) {
//         const tracks = videoElement.srcObject.getTracks();
//         tracks.forEach(track => track.stop());
//     }
// });

simpanButton.addEventListener('click', () => {
    console.log("Tombol Simpan Presensi diklik.");

    // 1. Kumpulkan NISN dari tabel terpilih
    const tableBodyTerpilih = document.getElementById('terpilih-tbody');
    const presentNisnArray = [];

    if (tableBodyTerpilih) {
        // Ambil semua baris kecuali placeholder (jika masih ada)
        const rows = tableBodyTerpilih.querySelectorAll('tr:not(#placeholder-terpilih)');
        rows.forEach(row => {
            // Asumsikan NISN ada di kolom kedua (index 1)
            const nisnCell = row.cells[1];
            if (nisnCell) {
                presentNisnArray.push(nisnCell.textContent.trim());
            }
        });
    }

    console.log("NISN yang terkonfirmasi hadir:", presentNisnArray);

    // Tambahkan konfirmasi sebelum menyimpan (opsional)
    if (!confirm(`Anda akan menyimpan ${presentNisnArray.length} siswa sebagai hadir. Lanjutkan?`)) {
        console.log("Penyimpanan dibatalkan oleh pengguna.");
        return; // Batalkan jika pengguna menekan Cancel
    }

    // 2. Kirim data ke backend
    // Menampilkan indikator sederhana (opsional)
    simpanButton.textContent = 'Menyimpan...';
    simpanButton.disabled = true;
    simpanButton.style.cursor = 'wait';

    // Dapatkan CSRF token (jika Anda tidak pakai @csrf_exempt di backend)
    const csrftoken = getCookie('csrftoken'); // Anda perlu fungsi getCookie

    fetch('/api/simpan_presensi/', { // URL API baru (akan kita buat di urls.py)
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrftoken // Sertakan token CSRF
        },
        body: JSON.stringify({
            present_nisn: presentNisnArray
            // Tanggal bisa diambil dari sesi di backend, tidak perlu dikirim dari sini
            // kecuali jika Anda ingin menentukannya dari frontend
        })
    })
    .then(res => {
        if (!res.ok) {
            // Coba baca error dari JSON, jika gagal gunakan status text
            return res.json().catch(() => ({ error: `HTTP error ${res.status}` })).then(errData => {
                throw new Error(errData.message || errData.error || `Gagal menyimpan (Status: ${res.status})`);
            });
        }
        return res.json(); // Jika OK, proses JSON
    })
    .then(data => {
        console.log("Respons dari server:", data);
        alert(data.message || "Presensi berhasil disimpan!"); // Tampilkan pesan sukses
        // Mungkin reset tabel atau navigasi ke halaman lain?
    })
    .catch(error => {
        console.error('Error saat menyimpan presensi:', error);
        alert(`Terjadi kesalahan: ${error.message}`); // Tampilkan pesan error
    })
    .finally(() => {
        // Kembalikan tombol ke state normal
        simpanButton.textContent = 'Simpan Presensi';
        simpanButton.disabled = false;
        simpanButton.style.cursor = 'pointer';
    });
});