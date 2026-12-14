# Kotoba Studio • JFT-Basic

Aplikasi latihan mandiri full-stack untuk HP dan komputer. Antarmuka HTML, CSS dan JavaScript terhubung ke server Python 3.10+ dan database SQLite lokal. File gambar, font, dan audio bawaan ada di dalam paket.

## Mulai cepat

1. Ekstrak ZIP dan buka terminal di folder `kotoba-studio` yang berisi `server.py`.
2. Jalankan `python server.py` atau `python3 server.py`. Di Windows bisa juga menggunakan `py server.py`.
3. Biarkan terminal terbuka. Buka [http://127.0.0.1:8000](http://127.0.0.1:8000) di browser perangkat yang menjalankan server.
4. Pilih **Tes audio**, lalu **Mulai simulasi**. Isi nama, tanggal lahir dan foto. Kamu bisa menggeser atau memperbesar foto. Kolom tambahan bersifat opsional.
5. Ketuk **Mulai ujian** untuk menyalakan timer 60 menit. Jawaban dan tanda ragu tersimpan di server. Timer tetap berjalan saat keluar. Buka **Riwayat** untuk melanjutkan.
6. Pilih **Kirim** atau **Kirim jawaban** dan konfirmasi. Laporan dapat disimpan sebagai PNG atau dicetak melalui menu browser. Pilih **Simpan sebagai PDF** bila tersedia.

Tidak perlu memasang paket pip, Node.js atau server database untuk menggunakan aplikasi. Internet tidak diperlukan setelah Python dan berkas aplikasi tersedia. Membuka `static/index.html` langsung akan melewati API sehingga aplikasi tidak berjalan.

### Android dengan Termux

Simpan ZIP dengan nama `Kotoba-Studio-FullStack-v2.zip` di folder Download. Beri izin penyimpanan saat diminta. Gunakan folder baru saat pertama kali memasang.

```sh
pkg install python unzip
termux-setup-storage
cd "$HOME"
unzip "$HOME/storage/downloads/Kotoba-Studio-FullStack-v2.zip"
cd "$HOME/kotoba-studio"
python server.py
```

Buka alamat lokal di Chrome. Pada penggunaan berikutnya cukup jalankan `cd "$HOME/kotoba-studio" && python server.py`. Tekan Ctrl+C di terminal untuk berhenti. Jika port sedang dipakai, jalankan `PORT=8080 python server.py` dan buka [http://127.0.0.1:8080](http://127.0.0.1:8080).

## Isi latihan

- 42 paket simulasi × 60 soal, masing-masing dengan 15 soal kosakata, percakapan, menyimak, dan membaca. Latihan terpisah tersedia untuk 5, 10, atau 15 soal. Paket VIP dapat diakses gratis.
- 135 ilustrasi soal di 15 konteks. Semua 60 gambar dalam satu paket berbeda, dan dua paket yang berurutan menggunakan kumpulan gambar yang berbeda. Gambar serta pola soal dapat muncul kembali di paket lain. Beberapa ilustrasi memberi konteks umum.
- 630 naskah menyimak dengan MP3 bahasa Jepang, 100 MP3 untuk kosakata, serta satu tes suara. Suara sintetis menggunakan Open JTalk dan model suara Mei melalui pyopenjtalk-plus, dengan pengaturan kecepatan dan tinggi nada. Transkrip tersedia dalam pembahasan. Belum ada peninjauan menyeluruh oleh penutur asli.
- Kontrol putar, jeda, ulang, geser posisi, dan kecepatan 0,75× sampai 1,25×. Audio berhenti ketika berganti soal. Memilih jawaban tidak memutus audio.
- Riwayat per akun, soal salah, statistik, peringkat akun di server lokal, 100 kosakata, 100 kartu kata berkanji, 50 pola tata bahasa, pengulangan terjadwal, mode gelap, dan panel admin.

## Membaca skor

Server membandingkan jawaban dengan kunci yang disimpan saat ujian dimulai. Soal kosong ikut dalam jumlah soal. Skor perkiraan dihitung dengan `round(10 + 240 × benar / jumlah_soal)`. Contohnya, 45 benar dari 60 soal memberi 190 poin. Persentase tiap sesi dihitung terpisah. Sesi yang tidak diujikan ditandai dengan garis.

| Skor simulasi | Level pada laporan |
| --- | --- |
| 10–144 | Di bawah A1 |
| 145–174 | A1 |
| 175–199 | A2.1 |
| 200–250 | A2.2 (A2) |

Laporan mencantumkan identitas Kotoba Studio dan nomor simulasi otomatis. Skor ini merupakan estimasi latihan, bukan hasil atau sertifikat resmi JFT-Basic. Skor latihan satu sesi tidak masuk peringkat ujian penuh.

## Profil dan privasi

- Gunakan **Masuk → Daftar** untuk menyimpan progres jangka panjang. Nama akun bisa tampil di peringkat. Foto, tanggal lahir, dan nama pada lembar ujian tidak dikirim ke peringkat.
- Sesi tamu berlaku 24 jam di browser yang sama. Saat pengguna tamu mendaftar, progres sesi ikut tersimpan. Saat masuk ke akun lain, riwayat tamu tidak digabungkan. Akhiri sesi tamu lewat menu akun untuk menghapus datanya. Server membersihkan tamu kedaluwarsa saat mulai, saat memeriksa sesi, atau saat membuat sesi tamu berikutnya.
- Browser membuat potongan foto JPEG berukuran 384 × 480 sebelum dikirim. Server memeriksa profil setiap kali ujian baru dimulai dan menyimpan salinannya per ujian. Perubahan profil pada ujian berikutnya tidak mengubah laporan yang sudah ada.
- **Riwayat → ikon tempat sampah** menghapus satu ujian beserta data peserta, jawaban, dan skornya. Hapus seluruh riwayat yang memuat foto tersebut bila ingin menghilangkannya dari semua ujian. File hasil yang telah diunduh dan cadangan terpisah perlu dikelola sendiri.
- Database `kotoba.db` dibuat otomatis di luar folder web. Lindungi perangkat dan cadangan. Data profil di SQLite tidak dienkripsi oleh aplikasi. Gunakan data contoh bila mencoba di perangkat bersama.
- Untuk membawa database lama, matikan server lama, buat cadangan, lalu salin `kotoba.db` ke folder baru sebelum menjalankan server. Kolom profil ditambahkan otomatis. Riwayat lama yang tidak memiliki data profil ditampilkan tanpa identitas. Ujian lama yang sedang berjalan tetap menggunakan soal yang sudah tersimpan dan diminta melengkapi profil.
- Paket ini dibuat untuk dijalankan lokal. Jangan langsung membuka server bawaan ke internet. Penayangan publik memerlukan konfigurasi HTTPS, kontrol akses, pengelolaan data pribadi, batas permintaan, dan pengujian keamanan tersendiri.

## Perawatan

- `python test_backend.py` menjalankan pengujian dengan database sementara, termasuk pemeriksaan gambar, audio, periode ujian, skor, profil, dan isolasi akun.
- `python build_preview.py` menghasilkan `Kotoba-Preview.html` di folder induk. Pratinjau berisi Paket 01 dengan MP3, ilustrasi, laporan, dan data sementara di memori. Data hilang saat halaman dimuat ulang. Kunci jawaban tersedia di kode pratinjau. Gunakan versi server untuk latihan tersimpan.
- Untuk mengaktifkan admin, tetapkan variabel lingkungan `KOTOBA_ADMIN_EMAIL` dan `KOTOBA_ADMIN_PASSWORD` sebelum menjalankan server. Gunakan email baru dan sandi unik minimal 10 karakter. Perubahan soal admin berlaku pada ujian baru dan tersimpan di SQLite.
- `build_bank.py` dan `listening.py` menyusun ulang `bank.json`. Jangan menjalankannya bila ingin mempertahankan suntingan manual pada berkas tersebut.
- MP3 memakai nama berdasarkan 20 karakter awal SHA-256 dari naskah UTF-8. Perubahan naskah tidak memutar file lama. Jika MP3 tidak tersedia, aplikasi mencoba suara Jepang bawaan browser. Untuk membuat ulang audio di komputer pengembangan, pasang `pyopenjtalk-plus scipy lameenc` dengan pip lalu jalankan `python generate_audio.py`. File yang sudah ada dilewati.
- Font DM Sans dan Manrope disertakan dengan lisensinya di `static/fonts`. Audio menggunakan model Mei dari koleksi MMDAgent. Proyek latihan ini tidak berafiliasi dengan penyelenggara ujian.

