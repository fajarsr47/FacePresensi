// smp2tarokan/static/JavaScripts/presensi.js

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

const loadingIndicator = document.getElementById('loading-indicator');
let cameraIntervalId = null;
let videoStream = null;

let confirmedStudentsNisn = new Set();
let confirmedStudentCounter = 0;
let placeholderTerkonfirmasiRemoved = false;

const videoElement = document.getElementById('videoElement');
const imagePreviewElement = document.getElementById('imagePreviewElement');
const mediaPlaceholder = document.getElementById('mediaPlaceholder');

const mulaiDeteksiButton = document.getElementById('mulaiDeteksiButton');
const uploadOrStopButton = document.getElementById('uploadOrStopButton');
const uploadInput = document.getElementById('uploadInput');
const pilihBerkasButton = document.getElementById('pilihBerkasButton');
const uploadText = document.querySelector('.file-upload-text');
const simpanButton = document.getElementById('simpanButton');
const hasilTbody = document.getElementById('hasil-tbody');
const terpilihTbody = document.getElementById('terpilih-tbody');


let isDetecting = false;

function showVideo() {
    if (videoElement) videoElement.style.display = 'block';
    if (imagePreviewElement) imagePreviewElement.style.display = 'none';
    if (mediaPlaceholder) mediaPlaceholder.style.display = 'none';
}

function showImagePreview() {
    if (videoElement) videoElement.style.display = 'none';
    if (imagePreviewElement) imagePreviewElement.style.display = 'block';
    if (mediaPlaceholder) mediaPlaceholder.style.display = 'none';
}

function showPlaceholder() {
    if (videoElement) {
        videoElement.style.display = 'none';
        if (videoElement.srcObject) { // Hentikan stream jika ada
            videoElement.srcObject.getTracks().forEach(track => track.stop());
            videoElement.srcObject = null;
        }
    }
    if (imagePreviewElement) {
        imagePreviewElement.style.display = 'none';
        imagePreviewElement.src = "#"; // Kosongkan src juga
    }
    if (mediaPlaceholder) mediaPlaceholder.style.display = 'block';
    if (uploadText) uploadText.textContent = 'Tidak ada file';
    if (uploadInput) uploadInput.value = ''; // Reset input file jika ada
}

document.addEventListener('DOMContentLoaded', () => {
    if (mulaiDeteksiButton) {
        mulaiDeteksiButton.disabled = false;
        mulaiDeteksiButton.addEventListener('click', startCameraDetection);
    }
    if (uploadOrStopButton) {
        uploadOrStopButton.textContent = 'Upload Presensi';
        uploadOrStopButton.disabled = false;
        uploadOrStopButton.addEventListener('click', handleUploadOrStop);
    }
    if (pilihBerkasButton) {
        pilihBerkasButton.addEventListener('click', () => {
            if(uploadInput) uploadInput.click();
        });
    }
    if (uploadInput) {
        uploadInput.addEventListener('change', handleFileSelect);
    }
    if (simpanButton) {
        simpanButton.addEventListener('click', handleSimpanPresensi);
    }

    isDetecting = false;
    // Panggil showPlaceholder() untuk tampilan awal, bukan memulai kamera
    showPlaceholder();
    console.log("Halaman presensi dimuat. Menampilkan placeholder.");
});


function startCameraDetection() {
    console.log("[DETEKSI] Tombol Mulai Deteksi diklik.");
    if (isDetecting) {
        console.log("[DETEKSI] Deteksi sudah berjalan.");
        return;
    }
    isDetecting = true; // Set state di awal

    if (!videoElement || !mulaiDeteksiButton || !uploadOrStopButton || !loadingIndicator || !imagePreviewElement) {
        console.error("[DETEKSI] Error: Elemen UI penting tidak ditemukan!");
        isDetecting = false; return;
    }

    loadingIndicator.style.display = 'block';
    mulaiDeteksiButton.disabled = true;
    uploadOrStopButton.textContent = 'Memulai Kamera...';
    uploadOrStopButton.disabled = true;
    pilihBerkasButton.disabled = true;

    console.log("[DETEKSI] Meminta akses kamera...");
    if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
        navigator.mediaDevices.getUserMedia({ video: true })
            .then(stream => {
                console.log("[DETEKSI] Akses kamera berhasil.");
                videoStream = stream;
                videoElement.srcObject = stream;
                videoElement.onloadedmetadata = () => {
                    videoElement.play().then(() => {
                        loadingIndicator.style.display = 'none';
                        uploadOrStopButton.textContent = 'Stop Deteksi';
                        uploadOrStopButton.disabled = false;
                        pilihBerkasButton.disabled = true;
                        showVideo();

                        if (cameraIntervalId) { clearInterval(cameraIntervalId); }
                        const canvas = document.createElement('canvas');
                        const context = canvas.getContext('2d');

                        cameraIntervalId = setInterval(() => {
                            if (!isDetecting || videoElement.readyState < videoElement.HAVE_CURRENT_DATA || videoElement.videoWidth === 0) return;
                            canvas.width = videoElement.videoWidth; canvas.height = videoElement.videoHeight;
                            context.drawImage(videoElement, 0, 0, canvas.width, canvas.height);
                            canvas.toBlob(blob => {
                                if (!blob) return;
                                const formData = new FormData(); formData.append("image", blob, "frame.jpg");
                                fetch('/api/camera/', { method: 'POST', body: formData, headers: {'X-CSRFToken': getCookie('csrftoken')} })
                                    .then(res => res.ok ? res.json() : res.json().catch(()=>({})).then(err=>Promise.reject(new Error(err.error||`HTTP ${res.status}`))))
                                    .then(data => {
                                        if (data && data.hasil !== undefined) { tampilkanHasil(data.hasil); addToConfirmationTable(data.hasil); }
                                    }).catch(error => console.error('[DETEKSI] Interval Fetch Error:', error.message));
                            }, 'image/jpeg');
                        }, 1500);
                    }).catch(playError => {
                         console.error("[DETEKSI] Gagal memulai play video:", playError);
                         loadingIndicator.style.display = 'none';
                         isDetecting = false;
                         mulaiDeteksiButton.disabled = false;
                         uploadOrStopButton.textContent = 'Upload Presensi';
                         uploadOrStopButton.disabled = false;
                         pilihBerkasButton.disabled = false;
                         showPlaceholder();
                    });
                };
            })
            .catch(err => {
                console.error("[DETEKSI] Gagal akses kamera:", err.name, err.message);
                alert("Gagal mengakses kamera. Pastikan izin telah diberikan dan tidak ada aplikasi lain yang menggunakan kamera.");
                loadingIndicator.style.display = 'none';
                isDetecting = false;
                mulaiDeteksiButton.disabled = false;
                uploadOrStopButton.textContent = 'Upload Presensi';
                uploadOrStopButton.disabled = false;
                pilihBerkasButton.disabled = false;
                if (videoStream) {
                    videoStream.getTracks().forEach(track => track.stop());
                    videoStream = null;
                }
                if(videoElement) videoElement.srcObject = null;
                showPlaceholder();
            });
    } else {
        console.error("[DETEKSI] getUserMedia tidak didukung.");
        alert("Fitur kamera tidak didukung oleh browser Anda atau halaman tidak aman (HTTPS mungkin diperlukan).");
        loadingIndicator.style.display = 'none';
        isDetecting = false;
        mulaiDeteksiButton.disabled = false;
        uploadOrStopButton.textContent = 'Upload Presensi';
        uploadOrStopButton.disabled = false;
        pilihBerkasButton.disabled = false;
        showPlaceholder();
    }
}

function stopCameraDetection() {
    console.log("[DETEKSI] Menghentikan deteksi kamera.");
    if (cameraIntervalId) { clearInterval(cameraIntervalId); cameraIntervalId = null; }
    if (videoStream) {
        videoStream.getTracks().forEach(track => track.stop());
        videoStream = null;
    }
    if(videoElement) videoElement.srcObject = null;

    isDetecting = false;

    if (uploadOrStopButton) {
        uploadOrStopButton.textContent = 'Upload Presensi';
        uploadOrStopButton.disabled = false;
    }
    if (mulaiDeteksiButton) mulaiDeteksiButton.disabled = false;
    if (pilihBerkasButton) pilihBerkasButton.disabled = false;

    if (imagePreviewElement && imagePreviewElement.style.display === 'none') {
        showPlaceholder();
    } else if (imagePreviewElement && imagePreviewElement.style.display === 'block') {
        // Biarkan gambar preview tampil jika ada
    } else {
        showPlaceholder(); // Default ke placeholder
    }
    console.log("[DETEKSI] Deteksi kamera dihentikan.");
}

function handleFileSelect(event) {
    const file = event.target.files[0];
    if (file) {
        if (isDetecting) {
            stopCameraDetection();
        }
        const reader = new FileReader();
        reader.onload = (e) => {
            if (imagePreviewElement) {
                imagePreviewElement.src = e.target.result;
                showImagePreview();
            }
        }
        reader.readAsDataURL(file);
        if (uploadText) uploadText.textContent = file.name;
    } else {
        if (uploadText) uploadText.textContent = 'Tidak ada file';
        if (!isDetecting) {
            showPlaceholder();
        }
    }
}

function actualUploadImage() {
    console.log("[UPLOAD] Memulai proses upload gambar.");
    const file = uploadInput.files[0];
    if (!file) {
        alert("Pilih file gambar terlebih dahulu!");
        return;
    }

    const formData = new FormData();
    formData.append("image", file);

    loadingIndicator.style.display = 'block';
    uploadOrStopButton.disabled = true;
    mulaiDeteksiButton.disabled = true;
    pilihBerkasButton.disabled = true;

    fetch('/api/upload/', { method: 'POST', body: formData, headers: {'X-CSRFToken': getCookie('csrftoken')} })
        .then(res => {
            if (!res.ok) {
                return res.json().catch(()=>({})).then(err => Promise.reject(new Error(err.error || `Server error: ${res.status}`)));
            }
            return res.json();
        })
        .then(data => {
            if (data && data.hasil !== undefined) {
                tampilkanHasil(data.hasil);
                addToConfirmationTable(data.hasil);
            } else {
                console.warn("[UPLOAD] Respons API tidak sesuai:", data);
                tampilkanHasil([]);
            }
        }).catch(error => {
            console.error('[UPLOAD] Gagal mengupload atau memproses gambar:', error.message);
            alert(`Upload gagal: ${error.message}`);
            tampilkanHasil([]);
        }).finally(() => {
            loadingIndicator.style.display = 'none';
            uploadOrStopButton.disabled = false;
            mulaiDeteksiButton.disabled = false;
            pilihBerkasButton.disabled = false;
            if (!isDetecting && uploadOrStopButton) {
                 uploadOrStopButton.textContent = 'Upload Presensi';
            }
        });
}

function handleUploadOrStop() {
    if (isDetecting) {
        stopCameraDetection();
    } else {
        if (uploadInput && uploadInput.files.length > 0) {
            actualUploadImage();
        } else {
            alert("Pilih berkas gambar terlebih dahulu sebelum mengupload!");
        }
    }
}

function tampilkanHasil(data) {
    if (!hasilTbody) return;
    hasilTbody.innerHTML = '';
    if (!Array.isArray(data) || data.length === 0) {
        hasilTbody.innerHTML = `<tr><td colspan="3" style="text-align: center;">Tidak ada wajah terdeteksi atau tidak dikenali.</td></tr>`;
    } else {
        data.forEach((siswa, i) => {
            const percentage = Math.round(siswa.score * 100);
            const row = hasilTbody.insertRow();
            row.insertCell().textContent = i + 1;
            const namaCell = row.insertCell();
            const skorCell = row.insertCell();
            skorCell.style.textAlign = 'center';

            if (siswa.nisn && siswa.nisn !== 'Unknown') {
                namaCell.textContent = siswa.nama;
                skorCell.textContent = `${percentage}%`;
            } else {
                namaCell.textContent = 'Wajah tidak dikenali';
                skorCell.textContent = '-';
            }
        });
    }
}

function addToConfirmationTable(data) {
    if (!terpilihTbody) return;
    const placeholderRow = document.getElementById('placeholder-terpilih');

    data.forEach((siswa) => {
        if (siswa.nisn && siswa.nisn !== 'Unknown' && !confirmedStudentsNisn.has(siswa.nisn)) {
            if (placeholderRow && !placeholderTerkonfirmasiRemoved) {
                placeholderRow.remove();
                placeholderTerkonfirmasiRemoved = true;
            }
            confirmedStudentsNisn.add(siswa.nisn);
            confirmedStudentCounter++;
            const row = terpilihTbody.insertRow();
            row.insertCell().textContent = confirmedStudentCounter;
            row.insertCell().textContent = siswa.nisn;
            row.insertCell().textContent = siswa.nama;
            row.insertCell().textContent = siswa.jk || '-';
            row.insertCell().textContent = siswa.kelas || '-';
        }
    });
}

function handleSimpanPresensi() {
    console.log("Tombol Simpan Presensi diklik.");
    if (!terpilihTbody) return;

    const presentNisnArray = [];
    const rows = terpilihTbody.querySelectorAll('tr:not(#placeholder-terpilih)');
    rows.forEach(row => {
        const nisnCell = row.cells[1];
        if (nisnCell) {
            presentNisnArray.push(nisnCell.textContent.trim());
        }
    });

    console.log("NISN yang terkonfirmasi hadir:", presentNisnArray);
    if (presentNisnArray.length === 0) {
        alert("Belum ada siswa yang terkonfirmasi untuk disimpan.");
        return;
    }

    if (!confirm(`Anda akan menyimpan ${presentNisnArray.length} siswa sebagai hadir. Lanjutkan?`)) {
        console.log("Penyimpanan dibatalkan oleh pengguna.");
        return;
    }

    simpanButton.textContent = 'Menyimpan...';
    simpanButton.disabled = true;

    fetch('/api/simpan_presensi/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({ present_nisn: presentNisnArray })
    })
    .then(res => {
        if (!res.ok) {
            return res.json().catch(() => ({ message: `Gagal menyimpan data (HTTP ${res.status})` }))
                .then(errData => { throw new Error(errData.message); });
        }
        return res.json();
    })
    .then(data => {
        console.log("Respons dari server:", data);
        alert(data.message || "Presensi berhasil disimpan!");
        // Opsional: Reset tabel terkonfirmasi setelah berhasil
        // if (terpilihTbody) {
        //     terpilihTbody.innerHTML = '<tr id="placeholder-terpilih"><td colspan="5" style="text-align: center;">Belum ada siswa terkonfirmasi</td></tr>';
        // }
        // confirmedStudentsNisn.clear();
        // confirmedStudentCounter = 0;
        // placeholderTerkonfirmasiRemoved = false;
    })
    .catch(error => {
        console.error('Error saat menyimpan presensi:', error);
        alert(`Terjadi kesalahan: ${error.message}`);
    })
    .finally(() => {
        simpanButton.textContent = 'Simpan Presensi';
        simpanButton.disabled = false;
    });
}