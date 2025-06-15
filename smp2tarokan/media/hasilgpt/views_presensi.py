from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.utils import timezone
import json
from .models import Siswa, HasilPresensi

# Dummy fungsi deteksi wajah dari gambar
# Gantilah dengan ArcFace embedding sebenarnya
def deteksi_wajah_dengan_arcface(image):
    # Contoh hasil deteksi
    return [
        {"nama": "Budi", "score": 0.87},
        {"nama": "Ani", "score": 0.91},
    ]

@csrf_exempt
def kamera_presensi(request):
    if request.method == 'POST':
        image = request.FILES.get('image')
        hasil = deteksi_wajah_dengan_arcface(image)
        return JsonResponse({"hasil": hasil})


def get_nomor_induk(request):
    nama = request.GET.get('nama')
    try:
        siswa = Siswa.objects.get(nama=nama)
        return JsonResponse({"nomor_induk": siswa.nomor_induk})
    except Siswa.DoesNotExist:
        return JsonResponse({"error": "Siswa tidak ditemukan"}, status=404)

@csrf_exempt
def simpan_presensi(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        for item in data['data']:
            try:
                siswa = Siswa.objects.get(nomor_induk=item['nomor_induk'])
                presensi, created = HasilPresensi.objects.get_or_create(
                    siswa=siswa,
                    tanggal=timezone.now().date(),
                    defaults={'status': item['status']}
                )
                if not created:
                    presensi.status = item['status']
                    presensi.save()
            except Siswa.DoesNotExist:
                continue
        return JsonResponse({"message": "Presensi disimpan"})


def presensi_view(request):
    return render(request, 'presensi.html')