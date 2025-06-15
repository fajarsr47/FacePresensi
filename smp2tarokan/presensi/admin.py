from django.contrib import admin
from .models import Siswa, HasilPresensi, Kelas, JenisKelamin
# Register your models here.

admin.site.register(Kelas)
admin.site.register(JenisKelamin)
admin.site.register(Siswa)
admin.site.register(HasilPresensi)