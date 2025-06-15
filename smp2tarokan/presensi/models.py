from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator

# Create your models here.
class Kelas(models.Model):
    kelas = models.CharField(max_length=10, unique=True)

    def __str__(self):
        return self.kelas

class JenisKelamin(models.Model):
    jk = models.CharField(verbose_name="Jenis Kelamin",max_length=5)

    def __str__(self):
        return self.jk

class Siswa(models.Model):
    nama = models.CharField(max_length=50)
    nipd = models.CharField(
        max_length=4,
        null=True,
        blank=True  # Panjang maksimum untuk menyimpan nisn
    )
    jk = models.ForeignKey(JenisKelamin,on_delete=models.CASCADE)
    validnisn = RegexValidator(
        regex=r'^\d{10}$',  # Regex untuk memvalidasi nisn
        message="NISN harus 10 digit"
    )
    nisn = models.CharField(
        validators=[validnisn],
        max_length=10,  # Panjang maksimum untuk menyimpan nisn
        unique=True,  # Menjamin bahwa nisn unik
    )
    tempat_lahir = models.CharField(verbose_name="Tempat Lahir",default='KEDIRI',max_length=50)
    tanggal_lahir = models.DateField(verbose_name="Tanggal Lahir")
    nama_ayah = models.CharField(verbose_name="Nama Ayah",null=True,blank=True, max_length=50)
    nama_ibu = models.CharField(verbose_name="Nama Ibu",null=True,blank=True,max_length=50)
    nama_wali = models.CharField(verbose_name="Nama wali",null=True,blank=True,max_length=50)
    kelas = models.ForeignKey(Kelas, on_delete=models.CASCADE)
    no_siswa = models.CharField(max_length=20,null=True,blank=True)
    no_ortu = models.CharField(max_length=20,null=True,blank=True)
    # nomor = models.CharField(
    #     max_length=15,  # Panjang maksimum untuk menyimpan nomor
    #     validators=[
    #         RegexValidator(regex=r'^\d+$', message="Nomor harus terdiri dari angka saja."),  # Hanya angka
    #         MinLengthValidator(10),  # Minimal 10 digit
    #         MaxLengthValidator(15)   # Maksimal 15 digit
    #     ]
    # )
    
    def __str__(self):
        return f"{self.nama} - {self.kelas.kelas}"

class HasilPresensi(models.Model):
    siswa = models.ForeignKey(Siswa, on_delete=models.CASCADE)
    status = models.BooleanField(default=False)
    tanggal = models.DateField(
        # auto_now_add=True
        )
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['siswa', 'tanggal'], name='unique_presensi')
        ]
    
    def __str__(self):
        return f"{self.siswa.nama} - {self.status} | {self.tanggal}"