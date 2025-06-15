import requests

def kiriman(nomor, pesan):
    url = "https://app.saungwa.com/api/create-message"

    payload = {
        'appkey': 'bd4cfa65-4ce1-4c30-b29f-80f9c29689e0',
        'authkey': 'j9tDwS7BiB5ylbor8utpwAivBCM5MWoGG1R4UQ1O7nhlaAvy0h',
        'to': f'{nomor}',
        'message': f'{pesan}',
    }
    files = []
    headers = {}

    response = requests.request("POST", url, headers=headers, data=payload, files=files)

    print(f"Status pengiriman ke {nomor}: {response.text}") # Menambahkan informasi status

def pesan(nama, nomor):
    msg = f'anak anda ananda {nama}, sudah masuk sekolah'
    kiriman(nomor, msg)

# Daftar nama dan nomor telepon yang ingin dikirimi pesan
daftar_penerima = [
    {'nama': 'Budi', 'nomor': '6282301925759'},
    {'nama': 'Siti', 'nomor': '6288907374747'},
    # {'nama': 'Andi', 'nomor': '6285612345678'},
    # Tambahkan data penerima lainnya di sini
]

# Loop melalui daftar penerima dan kirim pesan
for penerima in daftar_penerima:
    nama_penerima = penerima['nama']
    nomor_penerima = penerima['nomor']
    pesan(nama_penerima, nomor_penerima)

print("Pengiriman pesan selesai.")