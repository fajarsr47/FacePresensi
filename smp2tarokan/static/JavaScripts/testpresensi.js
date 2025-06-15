const video = document.getElementById('video');
        const hasilTabel = document.getElementById('hasilTabel');

        // Aktifkan webcam
        navigator.mediaDevices.getUserMedia({ video: true })
            .then(stream => {
                video.srcObject = stream;
            });

        function startCameraDetection() {
            const canvas = document.createElement('canvas');
            const context = canvas.getContext('2d');

            setInterval(() => {
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;
                context.drawImage(video, 0, 0);

                canvas.toBlob(blob => {
                    const formData = new FormData();
                    formData.append("image", blob, "frame.jpg");

                    fetch('/api/camera/', {
                        method: 'POST',
                        body: formData
                    })
                    .then(res => res.json())
                    .then(data => {
                        tampilkanKeTabel(data.hasil);
                    });
                }, 'image/jpeg');
            }, 3000); // tiap 3 detik
        }

        function tampilkanKeTabel(data) {
            hasilTabel.innerHTML = "";
            const tanggalHariIni = new Date().toISOString().split('T')[0];
            data.forEach((item, index) => {
                hasilTabel.innerHTML += `
                    <tr>
                        <td>${index + 1}</td>
                        <td>${item.nama}</td>
                        <td>${item.score}</td>
                        <td>Hadir</td>
                        <td>${tanggalHariIni}</td>
                    </tr>`;
            });
        }