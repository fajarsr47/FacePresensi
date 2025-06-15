from django.shortcuts import render
from .models import Kelas, Siswa, HasilPresensi
from datetime import datetime, date, timedelta
# from .ambilsesi import Sesi

from django import VERSION as django_version

import locale
from django.shortcuts import redirect
from django.utils import timezone
from urllib.parse import quote

from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json
# import os
import pickle
import cv2
import numpy as np

from insightface.app import FaceAnalysis
from sklearn.metrics.pairwise import cosine_similarity


from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_POST # Hanya izinkan metode POST
from django.utils.decorators import method_decorator # Jika pakai class-based view
from django.db import transaction # Untuk transaksi database atomik
import requests
from django.conf import settings

import logging
logger = logging.getLogger(__name__)

from django.db.models import Count, Q, Case, When, Value, FloatField, F, ExpressionWrapper, DurationField, IntegerField
from django.db.models.functions import Coalesce
from django.http import HttpResponse
import re
# import csv
import openpyxl # <-- Impor openpyxl
from openpyxl.utils import get_column_letter # Untuk mengatur lebar kolom
from openpyxl.styles import Font, Alignment, Border, Side # Untuk styling dasar (opsional)


def get_tingkatan_from_kelas_nama(kelas_nama_str):
    if kelas_nama_str:
        match = re.match(r'^(?:Kelas\s*)?(1[0-2]|[1-9])', str(kelas_nama_str), re.IGNORECASE)
        if match:
            return match.groups()[-1]
    return None

def rekap_range_view(request):
    rekap_data_list_for_template = None
    selected_kelas_object = None
    error_message = None

    tanggal_mulai_str = request.GET.get('tanggal_mulai')
    tanggal_akhir_str = request.GET.get('tanggal_akhir')
    kategori = request.GET.get('kategori', 'semua')
    detail_value = request.GET.get('detail', '')
    export_format = request.GET.get('export') # Akan kita cek untuk 'excel'

    print(f"DEBUG VIEWS: export_format = '{export_format}', kategori = '{kategori}', detail = '{detail_value}'")
    print(f"DEBUG VIEWS: tanggal_mulai_str = '{tanggal_mulai_str}', tanggal_akhir_str = '{tanggal_akhir_str}'")

    # --- Persiapan data untuk dropdown filter (sama seperti sebelumnya) ---
    kelas_objects = Kelas.objects.all().order_by('kelas')
    daftar_kelas_options = [{'value': str(k.id), 'text': k.kelas} for k in kelas_objects]
    tingkatan_set = set()
    for k_obj in kelas_objects:
        tingkat = get_tingkatan_from_kelas_nama(k_obj.kelas)
        if tingkat:
            tingkatan_set.add(tingkat)
    try:
        daftar_tingkatan_options = [{'value': t, 'text': f'Tingkatan {t}'} for t in sorted(list(tingkatan_set), key=lambda x: int(x) if x.isdigit() else float('inf'))]
    except ValueError:
        daftar_tingkatan_options = [{'value': t, 'text': f'Tingkatan {t}'} for t in sorted(list(tingkatan_set))]
    if not daftar_tingkatan_options:
        daftar_tingkatan_options = [{'value': '7', 'text': 'Tingkatan 7'}, {'value': '8', 'text': 'Tingkatan 8'}, {'value': '9', 'text': 'Tingkatan 9'}]
    
    # --- Proses Filter dan Pengambilan Data (sama seperti sebelumnya) ---
    if tanggal_mulai_str and tanggal_akhir_str:
        try:
            tanggal_mulai = datetime.strptime(tanggal_mulai_str, '%Y-%m-%d').date()
            tanggal_akhir = datetime.strptime(tanggal_akhir_str, '%Y-%m-%d').date()

            if tanggal_akhir < tanggal_mulai:
                error_message = "Tanggal akhir tidak boleh sebelum tanggal mulai."
                rekap_data_list_for_template = [] 
            else:
                siswa_queryset = Siswa.objects.select_related('kelas', 'jk').all().order_by('kelas__kelas', 'nama')
                if kategori == 'tingkatan' and detail_value:
                    kelas_ids_in_tingkatan = [k.id for k in kelas_objects if get_tingkatan_from_kelas_nama(k.kelas) == detail_value]
                    siswa_queryset = siswa_queryset.filter(kelas_id__in=kelas_ids_in_tingkatan) if kelas_ids_in_tingkatan else siswa_queryset.none()
                elif kategori == 'kelas' and detail_value:
                    try:
                        selected_kelas_id = int(detail_value)
                        siswa_queryset = siswa_queryset.filter(kelas_id=selected_kelas_id)
                        selected_kelas_object = Kelas.objects.get(id=selected_kelas_id)
                    except (ValueError, Kelas.DoesNotExist):
                        error_message = "Pilihan kelas tidak valid."
                        siswa_queryset = siswa_queryset.none()
                
                relevant_siswa_ids = siswa_queryset.values_list('id', flat=True)
                presensi_records_all_relevant_siswa = HasilPresensi.objects.filter(
                    siswa_id__in=relevant_siswa_ids,
                    tanggal__range=(tanggal_mulai, tanggal_akhir)
                ).order_by('tanggal')

                processed_rekap_data = []
                total_hari_kalender_rentang = (tanggal_akhir - tanggal_mulai).days + 1

                for siswa_obj in siswa_queryset: # siswa_queryset sudah diurutkan oleh Meta.ordering di model Siswa
                    siswa_presensi_for_this_student = presensi_records_all_relevant_siswa.filter(siswa_id=siswa_obj.id)
                    hadir_count = siswa_presensi_for_this_student.filter(status=True).count()
                    total_presensi_records_for_student = siswa_presensi_for_this_student.count()
                    tidak_hadir_count = total_presensi_records_for_student - hadir_count
                    total_hari_efektif_siswa = total_presensi_records_for_student
                    persentase_hadir = (hadir_count / total_hari_efektif_siswa * 100) if total_hari_efektif_siswa > 0 else 0.0

                    processed_rekap_data.append({
                        'siswa_id': siswa_obj.id,
                        'siswa__nisn': siswa_obj.nisn or "", # <-- GANTI DARI NIPD KE NISN
                        'siswa__nama': siswa_obj.nama.upper(),
                        'siswa__kelas__kelas': siswa_obj.kelas.kelas,
                        'total_hari_kalender': total_hari_kalender_rentang,
                        'hadir_count': hadir_count,
                        'tidak_hadir_count': tidak_hadir_count,
                        'total_hari_efektif': total_hari_efektif_siswa,
                        'persentase_hadir': round(persentase_hadir, 2),
                    })
                
                rekap_data_list_for_template = processed_rekap_data
                print(f"DEBUG VIEWS: Jumlah item di processed_rekap_data (untuk template/Excel): {len(processed_rekap_data)}")

                # --- Logika untuk Export Excel ---
                if export_format == 'excel': # <-- GANTI DARI 'csv' KE 'excel'
                    print("DEBUG VIEWS: Kondisi export_format == 'excel' TERPENUHI.")
                    if processed_rekap_data:
                        print("DEBUG VIEWS: Masuk blok export EXCEL karena ADA DATA.")
                        
                        # Buat workbook dan sheet Excel
                        wb = openpyxl.Workbook()
                        ws = wb.active
                        ws.title = "Rekap Presensi"

                        # Style untuk Header (opsional)
                        header_font = Font(bold=True, color="FFFFFFFF") # Putih
                        header_fill = openpyxl.styles.PatternFill(start_color="FF4F81BD", end_color="FF4F81BD", fill_type="solid") # Biru
                        center_alignment = Alignment(horizontal='center', vertical='center')
                        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))

                        # Tulis Header ke Excel
                        headers = [
                            'No', 'NISN', 'Nama Siswa', 'Kelas', # <-- GANTI NIPD KE NISN
                            'Total Hari Dlm Rentang', 'Jml Hadir', 'Jml Tdk Hadir', 
                            'Total Hari Efektif Siswa', 'Persentase Hadir (%)'
                        ]
                        for col_num, header_title in enumerate(headers, 1):
                            cell = ws.cell(row=1, column=col_num, value=header_title)
                            cell.font = header_font
                            cell.fill = header_fill
                            cell.alignment = center_alignment
                            cell.border = thin_border
                        
                        # Tulis data baris per baris ke Excel
                        for row_num, item in enumerate(processed_rekap_data, 2): # Mulai dari baris 2
                            ws.cell(row=row_num, column=1, value=row_num - 1).alignment = center_alignment # No
                            ws.cell(row=row_num, column=2, value=item['siswa__nisn']) # <-- GANTI DARI NIPD KE NISN
                            ws.cell(row=row_num, column=3, value=item['siswa__nama'])
                            ws.cell(row=row_num, column=4, value=item['siswa__kelas__kelas']).alignment = center_alignment
                            ws.cell(row=row_num, column=5, value=item['total_hari_kalender']).alignment = center_alignment
                            ws.cell(row=row_num, column=6, value=item['hadir_count']).alignment = center_alignment
                            ws.cell(row=row_num, column=7, value=item['tidak_hadir_count']).alignment = center_alignment
                            ws.cell(row=row_num, column=8, value=item['total_hari_efektif']).alignment = center_alignment
                            ws.cell(row=row_num, column=9, value=item['persentase_hadir']).alignment = center_alignment
                            
                            # Tambahkan border ke sel data (opsional)
                            for col_idx in range(1, len(headers) + 1):
                                ws.cell(row=row_num, column=col_idx).border = thin_border

                        # Atur lebar kolom secara otomatis (perkiraan)
                        for col_num, header_title in enumerate(headers, 1):
                            max_length = len(str(header_title))
                            for row_num in range(2, ws.max_row + 1):
                                cell_value = ws.cell(row=row_num, column=col_num).value
                                if cell_value:
                                    max_length = max(max_length, len(str(cell_value)))
                            adjusted_width = (max_length + 2) * 1.2 # Tambahkan padding
                            ws.column_dimensions[get_column_letter(col_num)].width = adjusted_width


                        # Buat HttpResponse untuk file Excel
                        response = HttpResponse(
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                        )
                        
                        # Buat nama file dinamis
                        filename_parts = ["rekap_presensi"]
                        if kategori != 'semua' and detail_value:
                            if kategori == 'kelas' and selected_kelas_object:
                                nama_kelas_bersih = str(selected_kelas_object.kelas).replace(' ', '_').replace('/', '-')
                                nama_kelas_bersih = nama_kelas_bersih.replace('\r', '').replace('\n', '')
                                filename_parts.append(f"kelas_{nama_kelas_bersih}")
                            elif kategori == 'tingkatan':
                                detail_value_bersih = str(detail_value).replace('\r', '').replace('\n', '')
                                filename_parts.append(f"tingkat_{detail_value_bersih}")
                        
                        tanggal_mulai_bersih = tanggal_mulai_str.replace('\r', '').replace('\n', '')
                        tanggal_akhir_bersih = tanggal_akhir_str.replace('\r', '').replace('\n', '')
                        filename_parts.append(f"{tanggal_mulai_bersih}_sd_{tanggal_akhir_bersih}.xlsx") # <-- Ganti ekstensi ke .xlsx
                        
                        final_filename = "_".join(filename_parts)
                        final_filename = re.sub(r'[^\w\._-]', '', final_filename)
                        if len(final_filename) > 150:
                            final_filename = final_filename[:145] + ".xlsx" # Sisakan ruang untuk ekstensi

                        response['Content-Disposition'] = f'attachment; filename="{final_filename}"'
                        print(f"DEBUG VIEWS: Nama file EXCEL akan menjadi: {final_filename}")

                        # Simpan workbook ke response
                        wb.save(response)
                        print("DEBUG VIEWS: Selesai menulis data ke EXCEL, akan return response EXCEL.")
                        return response
                    else:
                        print("DEBUG VIEWS: Mau export EXCEL tapi processed_rekap_data KOSONG atau None.")
                        error_message = "Tidak ada data untuk diexport ke Excel berdasarkan filter yang dipilih."
                
        except ValueError as e:
            error_message = f"Terjadi kesalahan pada nilai atau format data. Detail: {e}"
            print(f"ERROR VIEWS (ValueError): {e} (Mulai: {tanggal_mulai_str}, Akhir: {tanggal_akhir_str})")
            rekap_data_list_for_template = []
        except Exception as e:
            error_message = f"Terjadi kesalahan sistem saat memproses permintaan: {type(e).__name__} - {e}"
            print(f"ERROR VIEWS (Exception Umum): {type(e).__name__} - {e}")
            rekap_data_list_for_template = []
    
    elif (tanggal_mulai_str or tanggal_akhir_str) and not (tanggal_mulai_str and tanggal_akhir_str) :
        error_message = "Harap isi kedua field tanggal (Tanggal Mulai dan Tanggal Akhir)."

    locale.setlocale(locale.LC_TIME, 'id_ID.UTF-8')
    sesi = request.session['hariini']
    context = {
        'stylehalaman' : 'range.css',

        # IMPORT MODEL
        'Hari' : sesi,
        'script' : 'rekap_range.js',

        'judulhalaman' : 'DAFTAR SISWA',
        'sekolah' : 'SMP NEGERI 2 TAROKAN',

        'daftar' : 'tombol-nonaktif',
        'presensi' : 'tombol-nonaktif',
        'rekap' : 'tombol-aktif',
        'icondaftar' : 'daftarsiswa.png',
        'iconpresensi' : 'presensi.png',
        'iconrekap' : 'rekap-aktif.png',


        'rekap_data': rekap_data_list_for_template,
        'daftar_kelas_options_json': json.dumps(daftar_kelas_options),
        'daftar_tingkatan_options_json': json.dumps(daftar_tingkatan_options),
        'selected_kelas_object': selected_kelas_object,
        'error_message': error_message,
        'request': request,
    }
    print(f"DEBUG VIEWS: Akan merender template HTML. Error message: '{error_message}'. Jumlah rekap data: {len(rekap_data_list_for_template if rekap_data_list_for_template is not None else [])}")
    return render(request, 'presensi/rekap_range.html', context)


# Create your views here.
def daftar(request):
    locale.setlocale(locale.LC_TIME, 'id_ID.UTF-8')
    ambil_hari_ini = date.today()
    # ubah_format_hari = ambil_hari_ini.strftime('%d %B %Y') #bulan e ketok
    ubah_format_hari2 = ambil_hari_ini.strftime('%Y-%m-%d') # bulan e gak ketok
    request.session['hariini'] = ubah_format_hari2
    print(request.session['hariini'])

    sesi = request.session['hariini']
    siswa = Siswa.objects.all()
    context = {
        'stylehalaman' : 'daftar.css',

        # IMPORT MODEL
        'DaftarSiswa' : siswa,
        'Hari' : sesi,

        'judulhalaman' : 'DAFTAR SISWA',
        'sekolah' : 'SMP NEGERI 2 TAROKAN',

        'daftar' : 'tombol-aktif',
        'presensi' : 'tombol-nonaktif',
        'rekap' : 'tombol-nonaktif',
        'icondaftar' : 'daftarsiswa-aktif.png',
        'iconpresensi' : 'presensi.png',
        'iconrekap' : 'rekap.png',
    }
    return render(request,'presensi/daftar.html',context)

def presensi(request):
    today_str = date.today().strftime('%Y-%m-%d')
    session_date_str = request.session.get('hariini')

    # Jika sesi belum ada ATAU tanggal sesi tidak sama dengan hari ini
    if not session_date_str or session_date_str != today_str:
        request.session['hariini'] = today_str # Update sesi
        logger.info(f"Tanggal sesi diperbarui ke {today_str} di view presensi.")
        sesi = today_str
    else:
        sesi = session_date_str
    siswa = Siswa.objects.all()
    context = {
        'siswa_list' : siswa,
        'stylehalaman' : 'presensi.css',
        'script' : 'presensi.js',
        'Hari' : sesi,

        'judulhalaman' : 'PRESENSI SISWA',
        'sekolah' : 'SMP NEGERI 2 TAROKAN',

        'daftar' : 'tombol-nonaktif',
        'presensi' : 'tombol-aktif',
        'rekap' : 'tombol-nonaktif',
        'icondaftar' : 'daftarsiswa.png',
        'iconpresensi' : 'presensi-aktif.png',
        'iconrekap' : 'rekap.png',
    }
    return render(request,'presensi/presensi.html',context)

def rekap(request,Hari):
    today_str = date.today().strftime('%Y-%m-%d')
    session_date_str = request.session.get('hariini')

    # Jika sesi belum ada ATAU tanggal sesi tidak sama dengan hari ini
    if not session_date_str or session_date_str != today_str:
        request.session['hariini'] = today_str # Update sesi
        logger.info(f"Tanggal sesi diperbarui ke {today_str} di view presensi.")
        sesi = today_str
    else:
        sesi = session_date_str
    sesi
    #Query tanggal
    tanggal_hasil = HasilPresensi.objects.values('tanggal').distinct().order_by('-tanggal')
    #Query kehadiran
    reformat = datetime.strptime(Hari, '%Y-%m-%d').date()

    kehadiran = HasilPresensi.objects.filter(tanggal=reformat)
    
    # Menghitung jumlah kehadiran per kelas
    kelas_kehadiran = {}
    for presensi in kehadiran:
        kelas_nama = presensi.siswa.kelas.kelas  # Ambil nama kelas
        if kelas_nama not in kelas_kehadiran:
            # Hitung total siswa dalam kelas
            total_siswa = Siswa.objects.filter(kelas=presensi.siswa.kelas).count()
            kelas_kehadiran[kelas_nama] = {'hadir': 0, 'total': total_siswa}
        
        # Hanya hitung jika status kehadiran adalah True
        if presensi.status:  # Jika siswa hadir
            kelas_kehadiran[kelas_nama]['hadir'] += 1

    # Mengonversi dict ke list untuk dikirim ke template
    # hasil_kelas = [{
    #     'kelas': kelas,
    #     'hadir': data['hadir'], 
    #     'total': data['total']} 
    #     for kelas, data in kelas_kehadiran.items()]

    hasil_kelas = []
    for kelas, data in kelas_kehadiran.items():
        # Hitung jumlah yang tidak hadir
        tidak_hadir = data['total'] - data['hadir']

        # Tambahkan ke dictionary hasil untuk kelas ini
        hasil_kelas.append({
            'kelas': kelas,
            'hadir': data['hadir'],
            'total': data['total'],
            'tidak_hadir': tidak_hadir  # <-- Variabel/Key baru ditambahkan di sini
        })
    
    # print(dina)
    # print(tanggal,hariini)
    hari_pilihan = Hari
    context = {
        'dina' : reformat,
        'Hari' : sesi,
        'Tanggal' : tanggal_hasil,
        # 'kelas' : hasil_kehadiran,
        'kelas': hasil_kelas,

        'stylehalaman' : 'rekap.css',

        'judulhalaman' : 'REKAP PRESENSI',
        'sekolah' : 'SMP NEGERI 2 TAROKAN',

        'daftar' : 'tombol-nonaktif',
        'presensi' : 'tombol-nonaktif',
        'rekap' : 'tombol-aktif',
        'icondaftar' : 'daftarsiswa.png',
        'iconpresensi' : 'presensi.png',
        'iconrekap' : 'rekap-aktif.png',
    }
    return render(request,'presensi/rekap.html',context)

def rekaphari(request,kelas_id,Hari):
    locale.setlocale(locale.LC_TIME, 'id_ID.UTF-8')
    sesi = request.session['hariini']

    tanggalan = datetime.strptime(Hari, '%Y-%m-%d').date()
    formatted_date = tanggalan.strftime('%d %B %Y')
    presensi = HasilPresensi.objects.filter(siswa__kelas__kelas=kelas_id, tanggal=Hari)
    # print(presensi)
    context = {
        'Presensi' : presensi,
        'stylehalaman' : 'daftar.css',

        'Hari' : sesi,

        'judulhalaman' : 'PRESENSI ' + kelas_id.upper(),
        'sekolah' : 'Tanggal : ' + formatted_date,

        'daftar' : 'tombol-nonaktif',
        'presensi' : 'tombol-nonaktif',
        'rekap' : 'tombol-aktif',
        'icondaftar' : 'daftarsiswa.png',
        'iconpresensi' : 'presensi.png',
        'iconrekap' : 'rekap-aktif.png',
    }
    return render(request,'presensi/rekaphari.html',context)

# def rekap_range(request):
#     locale.setlocale(locale.LC_TIME, 'id_ID.UTF-8')
#     sesi = request.session['hariini']
#     context = {
#         'stylehalaman' : 'range.css',

#         'Hari' : sesi,

#         'judulhalaman' : 'DAFTAR SISWA',
#         'sekolah' : 'SMP NEGERI 2 TAROKAN',

#         'daftar' : 'tombol-aktif',
#         'presensi' : 'tombol-nonaktif',
#         'rekap' : 'tombol-nonaktif',
#         'icondaftar' : 'daftarsiswa-aktif.png',
#         'iconpresensi' : 'presensi.png',
#         'iconrekap' : 'rekap.png',
#     }
#     return render(request,'presensi/rekap_range.html',context)


# 00000000000000000000000000000000000000000000000000
# 0                                                0
# 0                 TEST HALAMAN                   0
# 0                                                0
# 00000000000000000000000000000000000000000000000000



# 00000000000000000000000000000000000000000000000000
# 0                                                0
# 0               save ke database                 0
# 0                                                0
# 00000000000000000000000000000000000000000000000000
# --- Konfigurasi Notifikasi WA (LEBIH BAIK di settings.py) ---
# Di settings.py Anda, tambahkan:
# SAUNGWA_APPKEY = 'bd4cfa65-4ce1-4c30-b29f-80f9c29689e0' # Ganti dengan key Anda
# SAUNGWA_AUTHKEY = 'j9tDwS7BiB5ylbor8utpwAivBCM5MWoGG1R4UQ1O7nhlaAvy0h' # Ganti dengan key Anda
# SAUNGWA_API_URL = "https://app.saungwa.com/api/create-message"
# Lalu ambil di view:

SAUNGWA_APPKEY = getattr(settings, 'SAUNGWA_APPKEY', None)
SAUNGWA_AUTHKEY = getattr(settings, 'SAUNGWA_AUTHKEY', None)
SAUNGWA_API_URL = getattr(settings, 'SAUNGWA_API_URL', "https://app.saungwa.com/api/create-message")

# --- Fungsi Helper Notifikasi (Modifikasi dari kode Anda) ---
def kirim_wa_notifikasi(nomor, pesan):
    """
    Mengirim pesan WA menggunakan API SaungWA dengan logging validasi detail.
    Mengembalikan True jika request berhasil dikirim (API merespons sukses),
    False jika terjadi error konfigurasi, validasi nomor gagal, timeout,
    atau API mengembalikan status gagal.
    """
    # 1. Cek Konfigurasi Kunci API
    if not SAUNGWA_APPKEY or not SAUNGWA_AUTHKEY:
        logger.error("Konfigurasi SaungWA (APPKEY/AUTHKEY) tidak ditemukan di settings.py. Tidak bisa mengirim notifikasi.")
        return False

    # 2. Validasi Nomor Telepon Input
    logger.debug(f"Memulai validasi untuk nomor input: '{nomor}' (Tipe: {type(nomor)})")
    nomor_valid = None
    nomor_clean = None
    is_length_ok = False

    if isinstance(nomor, str) and nomor: # Pastikan string dan tidak kosong
        nomor_clean = nomor.strip().replace('-', '').replace(' ', '')
        logger.debug(f"Nomor setelah dibersihkan: '{nomor_clean}'")
        # Normalisasi ke format 62...
        if nomor_clean.startswith('0'):
            nomor_valid = '62' + nomor_clean[1:]
        elif nomor_clean.startswith('+62'):
            nomor_valid = '62' + nomor_clean[3:]
        elif nomor_clean.startswith('62') and len(nomor_clean) >= 10: # Harus dimulai 62 dan cukup panjang
             nomor_valid = nomor_clean
        # Jika tidak cocok format di atas, nomor_valid akan tetap None
        logger.debug(f"Nomor setelah normalisasi '62': '{nomor_valid}'")

        # Cek panjang HANYA jika normalisasi berhasil
        if nomor_valid:
             current_length = len(nomor_valid)
             logger.debug(f"Panjang nomor ternormalisasi: {current_length}")
             # Sesuaikan rentang panjang jika perlu (misal: 10 sampai 15)
             is_length_ok = (10 <= current_length <= 15)
             logger.debug(f"Apakah panjang valid (10-15)? {is_length_ok}")
        else:
             logger.debug("Normalisasi ke format '62' gagal atau format awal tidak valid.")
    else:
        logger.warning(f"Input nomor bukan string yang valid: '{nomor}' (Tipe: {type(nomor)})")

    # 3. Pengecekan Final Validasi
    if not nomor_valid or not is_length_ok:
        # Log warning yang sama seperti sebelumnya
        logger.warning(f"Nomor tujuan tidak valid atau format/panjang salah: Input='{nomor}', Cleaned='{nomor_clean}', Normalized='{nomor_valid}', LengthOK={is_length_ok}. Notifikasi dilewati.")
        return False # Gagal validasi

    # --- Jika Lolos Validasi, Lanjutkan Pengiriman ---

    # 4. Siapkan Payload untuk API
    payload = {
        'appkey': SAUNGWA_APPKEY,
        'authkey': SAUNGWA_AUTHKEY,
        'to': nomor_valid, # Gunakan nomor yang sudah divalidasi & dinormalisasi
        'message': pesan,
    }
    headers = {} # API ini tampaknya tidak butuh header khusus
    files = []   # Tidak ada file yang dikirim

    logger.info(f"Mengirim notifikasi WA ke: {nomor_valid}")

    # 5. Kirim Request ke API SaungWA
    try:
        # Gunakan timeout yang wajar (misal 20-30 detik)
        response = requests.post(SAUNGWA_API_URL, headers=headers, data=payload, files=files, timeout=20)
        # Lempar error jika status HTTP bukan 2xx (misal 401, 403, 500 dari SaungWA)
        response.raise_for_status()
        # Coba parse respons sebagai JSON
        response_data = response.json()
        logger.info(f"Response API SaungWA ke {nomor_valid}: Status={response.status_code}, Body={response_data}")

        # 6. Cek Status Sukses dari Respons JSON API SaungWA
        #    (Sesuaikan 'message_status' dan 'Success' dengan dokumentasi API)
        if response_data.get('message_status') == 'Success':
            logger.info(f"Pengiriman WA ke {nomor_valid} SUKSES menurut API.")
            return True
        else:
            logger.error(f"API SaungWA mengembalikan status gagal atau format tidak dikenal untuk {nomor_valid}: {response_data}")
            return False

    # 7. Tangani Error Spesifik dari 'requests'
    except requests.exceptions.Timeout:
        logger.error(f"Timeout (>20s) saat mengirim WA ke {nomor_valid}.")
        return False
    except requests.exceptions.HTTPError as http_err:
        logger.error(f"HTTP Error saat mengirim WA ke {nomor_valid}: {http_err} - Response: {http_err.response.text}")
        return False
    except requests.exceptions.ConnectionError as conn_err:
        logger.error(f"Error koneksi saat mengirim WA ke {nomor_valid}: {conn_err}")
        return False
    except requests.exceptions.RequestException as req_err:
        logger.error(f"Error request library saat kirim WA ke {nomor_valid}: {req_err}")
        return False
    # 8. Tangani Error Lain (termasuk JSONDecodeError jika response bukan JSON)
    except Exception as e:
        logger.error(f"Error tak terduga saat kirim/proses response WA ke {nomor_valid}: {e}", exc_info=True)
        return False

def format_pesan_masuk(nama_siswa):
    locale.setlocale(locale.LC_TIME, 'id_ID.UTF-8')
    tanggal_hari_ini = datetime.now().strftime("%A, %d %B %Y")
    """Membuat format pesan standar untuk siswa yang baru hadir."""
    # Sesuaikan format pesan sesuai keinginan
    # return f'Terima kasih. Putra/Putri Anda ananda: \n\n*{nama_siswa}*\n\nTelah tercatat hadir di sekolah hari ini.'
    return f'Assalamualaikum Bapak/Ibu, pemberitahuan kehadiran Ananda:\n\n*{nama_siswa}*\n\nTelah tercatat hadir di sekolah pada {tanggal_hari_ini}.'


# Fungsi view baru untuk menyimpan presensi
# @csrf_exempt # Gunakan jika Anda TIDAK mengirim token CSRF dari JS (tidak disarankan)
# --- View Utama untuk Simpan Presensi ---
@csrf_protect # Membutuhkan token CSRF dari frontend
@require_POST  # Hanya izinkan metode POST
@transaction.atomic # Bungkus dalam transaksi database
def simpan_presensi_view(request):
    """API Endpoint: Menyimpan data presensi dan mengirim notifikasi WA."""
    try:
        # 1. Ambil & Validasi Tanggal dari Sesi
        target_date_str = request.session.get('hariini')
        if not target_date_str:
            return JsonResponse({'status': 'error', 'message': 'Sesi tanggal tidak ditemukan. Harap kembali ke halaman daftar siswa.'}, status=400)
        try:
            target_date = datetime.strptime(target_date_str, '%Y-%m-%d').date()
        except ValueError:
            logger.warning(f"Format tanggal sesi tidak valid: '{target_date_str}'")
            return JsonResponse({'status': 'error', 'message': 'Format tanggal sesi tidak valid.'}, status=400)

        # 2. Ambil & Validasi Data NISN dari Request Body
        try:
            data = json.loads(request.body)
            present_nisn_input = data.get('present_nisn')
            if not isinstance(present_nisn_input, list):
                 raise ValueError("Input 'present_nisn' harus berupa list (array).")
            present_nisn_set = set(str(nisn).strip() for nisn in present_nisn_input if nisn) # Pastikan string & hapus spasi
        except (json.JSONDecodeError, ValueError, TypeError) as e:
            logger.error(f"Error parsing JSON body atau validasi 'present_nisn': {e}", exc_info=True)
            return JsonResponse({'status': 'error', 'message': f'Format data request tidak valid: {e}'}, status=400)

        # 3. Tentukan Cakupan Siswa & Ambil Data Existing
        # Ganti filter all() jika perlu (misal hanya siswa aktif / kelas tertentu)
        all_students = Siswa.objects.select_related('kelas').all()
        if not all_students.exists():
             return JsonResponse({'status': 'error', 'message': 'Tidak ada data siswa di database untuk diproses.'}, status=400)

        existing_presensi = { hp.siswa_id: hp for hp in HasilPresensi.objects.filter(tanggal=target_date) }

        # 4. Proses Update/Create & Kumpulkan Siswa untuk Notifikasi
        updates_needed = []
        creates_needed = []
        students_to_notify = [] # List siswa yang statusnya menjadi True
        processed_count = 0
        skipped_true_count = 0

        for siswa in all_students.iterator(): # Gunakan iterator() untuk efisiensi memori
            processed_count += 1
            is_present = siswa.nisn in present_nisn_set # Cek kehadiran
            existing_record = existing_presensi.get(siswa.id)
            notify_this_student = False

            if existing_record:
                # Update hanya jika sebelumnya False dan sekarang True
                if not existing_record.status and is_present:
                    existing_record.status = True
                    updates_needed.append(existing_record)
                    notify_this_student = True
                elif existing_record.status and not is_present:
                    skipped_true_count += 1 # Pertahankan status True
            else:
                # Buat record baru
                new_record = HasilPresensi(siswa=siswa, tanggal=target_date, status=is_present)
                creates_needed.append(new_record)
                if is_present: # Jika record baru statusnya True
                    notify_this_student = True

            if notify_this_student:
                students_to_notify.append(siswa)

        # 5. Operasi Database (DI DALAM Transaksi)
        created_count = 0
        updated_count = 0
        if creates_needed:
            created_objs = HasilPresensi.objects.bulk_create(creates_needed)
            created_count = len(created_objs)
            logger.info(f"DB: Created {created_count} new presensi records for {target_date}.")

        if updates_needed:
            # Cek versi Django untuk bulk_update
            if django_version >= (2, 2):
                 updated_count = HasilPresensi.objects.bulk_update(updates_needed, ['status'])
                 logger.info(f"DB: Bulk updated {updated_count} presensi records for {target_date}.")
            else: # Fallback
                 logger.warning("DB: Using fallback update one-by-one for presensi.")
                 for record in updates_needed: record.save(update_fields=['status'])
                 updated_count = len(updates_needed)
                 logger.info(f"DB: Fallback updated {updated_count} presensi records for {target_date}.")

        # 6. Kirim Notifikasi WA (Setelah DB sukses)
        #    Ini tetap di dalam blok try utama, tapi di luar @transaction.atomic
        #    jika Anda memisahkannya. Tapi karena kita pakai @transaction.atomic
        #    di level fungsi, ini akan dieksekusi sebelum commit jika tidak ada error.
        #    Jika notifikasi gagal, transaksi DB TIDAK akan rollback.
        #    Jika butuh rollback jika notif gagal, letakkan di luar view (misal pakai signal)
        #    atau tangani error notifikasi secara berbeda.
        notification_success_count = 0
        notification_fail_count = 0
        if students_to_notify:
            logger.info(f"Memulai pengiriman {len(students_to_notify)} notifikasi WA untuk {target_date}...")
            for siswa_notify in students_to_notify:
                if siswa_notify.no_ortu and siswa_notify.no_ortu.strip():
                    pesan_wa = format_pesan_masuk(siswa_notify.nama)
                    if kirim_wa_notifikasi(siswa_notify.no_ortu, pesan_wa):
                        notification_success_count += 1
                    else:
                        notification_fail_count += 1
                else:
                    logger.warning(f"Siswa {siswa_notify.nama} (NISN: {siswa_notify.nisn}) tidak punya no_ortu, notifikasi dilewati.")
                    notification_fail_count += 1

            logger.info(f"Pengiriman Notifikasi WA selesai: {notification_success_count} sukses, {notification_fail_count} gagal/dilewati.")
        else:
            logger.info(f"Tidak ada siswa yang perlu dinotifikasi WA untuk {target_date} pada request ini.")

        # 7. Kirim Respons Sukses ke Frontend
        msg = f'Presensi tgl {target_date} disimpan ({created_count} baru, {updated_count} update).'
        if students_to_notify:
            msg += f' Notifikasi WA: {notification_success_count} sukses, {notification_fail_count} gagal/dilewati.'

        return JsonResponse({
            'status': 'success', 'message': msg,
            'created': created_count, 'updated': updated_count, 'skipped_true': skipped_true_count,
            'notif_success': notification_success_count, 'notif_fail': notification_fail_count
        })

    except Exception as e: # Tangkap error tak terduga lainnya
        logger.error(f"Error kritis saat simpan presensi untuk tanggal {target_date_str if 'target_date_str' in locals() else 'N/A'}: {e}", exc_info=True)
        return JsonResponse({'status': 'error', 'message': f'Terjadi kesalahan internal server.'}, status=500)

# 00000000000000000000000000000000000000000000000000
# 0                                                0
# 0                    MODEL                       0
# 0                                                0
# 00000000000000000000000000000000000000000000000000


# --- Bagian Model Inference ---
try:
    # Load ArcFace model sekali saja saat server start
    # Pastikan path ke model/provider sudah benar
    face_app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    face_app.prepare(ctx_id=0) # ctx_id=0 biasanya untuk GPU, -1 untuk CPU
                           # Sesuaikan providers dan ctx_id dengan environment Anda
except Exception as e:
    logger.error(f"Error loading FaceAnalysis model: {e}")
    # Handle error, maybe raise ImproperlyConfigured or log critical error
    face_app = None # Set to None agar bisa dicek nanti

try:
    # Load database embedding siswa
    # Pastikan path ke file .pkl sudah benar relatif terhadap manage.py
    with open("data/arcface2.pkl", "rb") as f:
        # Pastikan struktur data di pkl: {'names': [...], 'embeddings': [...]}
        data_pkl = pickle.load(f)
        # Validasi sederhana struktur data
        if 'names' not in data_pkl or 'embeddings' not in data_pkl:
             raise ValueError("Format file embedding tidak sesuai (harus ada 'names' dan 'embeddings')")
        logger.info("Sukses memuat data embedding.")
except FileNotFoundError:
    logger.error("Error: File 'data/arcface2.pkl' tidak ditemukan.")
    data_pkl = None # Set to None
except Exception as e:
    logger.error(f"Error loading embedding file: {e}")
    data_pkl = None # Set to None


THRESHOLD = 0.6 # Sesuaikan threshold similarity jika perlu

@csrf_exempt
def recognize_from_upload(request):
    # Pastikan model dan data embedding sudah termuat
    if face_app is None or data_pkl is None:
        logger.error("Face recognition service not ready (model or embedding failed to load).")
        return JsonResponse({"error": "Layanan pengenalan wajah belum siap"}, status=503) # Service Unavailable

    if request.method == "POST" and request.FILES.get("image"):
        try:
            image_file = request.FILES["image"]
            image_data = np.frombuffer(image_file.read(), np.uint8)
            img = cv2.imdecode(image_data, cv2.IMREAD_COLOR)
            if img is None:
                raise ValueError("Gagal membaca atau decode gambar.")
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        except Exception as e:
            logger.error(f"Error processing uploaded image: {e}")
            return JsonResponse({"error": f"Gagal memproses gambar: {e}"}, status=400)

        try:
            faces = face_app.get(img_rgb)
            hasil = []

            for face in faces:
                emb = face.embedding
                # Pastikan data_pkl['embeddings'] tidak kosong
                if not data_pkl['embeddings']:
                     logger.warning("Embedding database kosong.")
                     continue # Lanjut ke wajah berikutnya jika db kosong

                sims = cosine_similarity([emb], data_pkl['embeddings'])
                best_idx = np.argmax(sims)
                best_score = float(sims[0][best_idx])

                # Dapatkan nama dari pkl jika similarity di atas threshold
                recognized_nisn = data_pkl['nisn'][best_idx] if best_score >= THRESHOLD else "Unknown"
                recognized_name = data_pkl['names'][best_idx]

                # Siapkan dictionary dasar untuk hasil
                siswa_result_data = {
                    "nama": None,
                    "score": round(best_score, 2),
                    "bbox": list(map(int, face.bbox)), # Pastikan bbox ada
                    'jk' : None,
                    "nisn": recognized_nisn, # Default None
                    "kelas": None  # Default None
                }

                # Jika nama dikenali (bukan "Unknown"), coba cari data siswa di DB
                if recognized_nisn != "Unknown":
                    try:
                        # Asumsi: `nama` di pkl SAMA PERSIS dengan `nama` di model Siswa
                        # select_related('kelas') untuk efisiensi query data kelas
                        siswa_obj = Siswa.objects.filter(nisn=recognized_nisn).select_related('kelas','jk').first()
                        if siswa_obj:
                            # Jika siswa ditemukan, tambahkan NISN dan Kelas ke hasil
                            siswa_result_data["nama"] = siswa_obj.nama
                            siswa_result_data["kelas"] = siswa_obj.kelas.kelas # Ambil nama kelasnya
                            siswa_result_data["jk"] = siswa_obj.jk.jk
                        else:
                             logger.warning(f"Nomor Nisn '{recognized_nisn}' dikenali tapi tidak ditemukan di database Siswa.")
                    except Exception as e:
                        # Tangani jika ada error saat query DB
                        logger.error(f"Error saat query database Siswa untuk nama '{recognized_nisn}': {e}")

                hasil.append(siswa_result_data)

            return JsonResponse({"jumlah": len(hasil), "hasil": hasil})

        except Exception as e:
            logger.error(f"Error during face recognition process: {e}")
            return JsonResponse({"error": f"Terjadi kesalahan saat pengenalan wajah: {e}"}, status=500)

    return JsonResponse({"error": "Request tidak valid (harus POST dengan file 'image')"}, status=400)

@csrf_exempt
def recognize_from_camera(request):
    # Logika sama persis dengan upload, hanya sumber gambarnya dari request yang sama
    return recognize_from_upload(request)