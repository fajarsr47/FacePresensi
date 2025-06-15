from django.urls import path
from . import views

# app_name = 'presensi'

urlpatterns = [
    path("", views.daftar, name="daftar"),
    path('presensi/', views.presensi, name='presensi'),

    path('rekap/<str:Hari>/', views.rekap, name='rekap'),
    path("rekaphari/<str:kelas_id>/<str:Hari>/", views.rekaphari, name="rekaphari"),

    # path("rekap_range/", views.rekap_range, name="rekap_range"),
    
    path('api/upload/', views.recognize_from_upload, name='upload'),
    path('api/camera/', views.recognize_from_camera, name='camera'),

    path('api/simpan_presensi/', views.simpan_presensi_view, name='simpan_presensi'),
    path('rekap-presensi-rentang/', views.rekap_range_view, name='rekap_presensi_rentang'),
    ]