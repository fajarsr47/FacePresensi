// Ganti bagian fetch API dengan simulasi data dummy
function simulateDetection() {
    // Simulasi hasil AI
    const hasilSimulasi = [
        { nama: DATA_SISWA[0].nama, nisn: DATA_SISWA[0].nisn, score: 0.98, jk: DATA_SISWA[0].jk, kelas: DATA_SISWA[0].kelas },
    ];
    
    tampilkanHasil(hasilSimulasi);
    addToConfirmationTable(hasilSimulasi);
}

// Ubah fungsi handleUploadOrStop dan startCameraDetection 
// agar memanggil simulateDetection() bukannya fetch ke /api/