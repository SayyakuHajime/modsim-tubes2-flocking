## Flock Lab — Implementasi NetLogo TUBES 2

Model ini mengimplementasikan kawanan burung 2D yang terinspirasi video Birds-Swarm-Must-See.mp4. Ketentuan yang dikonfirmasi adalah **menggunakan NetLogo** dan **tepat lima pemimpin**. Pergantian pemimpin, metrik dan eksperimen interval merupakan fasilitas tambahan dari prototipe, bukan klaim bahwa semua fitur tersebut diwajibkan dosen.

### Cara menjalankan

1. Klik **SETUP** untuk memulai run baru dari seed dan parameter saat ini.
2. Klik **GO** sekali untuk berjalan terus; klik lagi untuk berhenti. Ini tombol toggle, bukan tombol yang harus ditahan.
3. **STEP** memajukan satu tick saat GO berhenti. Satu tick sama dengan 1/30 detik simulasi.
4. **MANUAL HANDOVER (5 LEADERS)** mengganti kelima pemimpin dengan lima pengikut berbeda dari seluruh kawanan. Semua pemimpin lama dikecualikan dari kandidat. Posisi dan velocity tidak diubah oleh handover.
5. Untuk mengganti satu peran, pilih **promotion-bird-id** dan **promotion-role**, lalu klik **PROMOTE BIRD TO ROLE**. Bird ID menggunakan `who` NetLogo (mulai 0); role 0–4 ditampilkan sebagai L1–L5. Perintah `promote-bird <id> <role>` dapat dipakai untuk ID di luar rentang slider setelah banyak resize.
6. **BALANCED / CLOSE / LOOSE** mengubah parameter interaksi tanpa mengubah seed. Klik SETUP sesudah memilih preset untuk perbandingan dari kondisi awal dengan seed sama.
7. Perubahan populasi 30–300 diterapkan pada `go` berikutnya; hanya pengikut yang dihapus saat populasi berkurang. Lima pemimpin tetap ada.
8. **auto-handover?** mengaktifkan jadwal otomatis. Pilihan interval 5, 15, 30 detik; handover pertama pada warmup + interval. Sesudah itu jadwal bertambah tepat sejumlah tick interval tanpa drift floating-point. Handover manual atau promosi tunggal menjadwalkan interval berikutnya dari waktu kejadian tersebut.
9. Mengubah mode otomatis, interval atau warmup mencatat event dan memulai ulang jadwal pada waktu saat ini + warmup + interval. Perubahan alignment atau parameter flocking lainnya tidak menunda jadwal.
10. Slider kecepatan bawaan NetLogo hanya mengatur kecepatan pemutaran, bukan timestep model.

### Aturan dan asumsi

- Agen berada pada bidang berbatas x = -60..60 dan y = -38..38. Wrapping dimatikan: burung di sisi berlawanan bukan tetangga melalui tepi dunia.
- Lima pemimpin dibedakan melalui warna, ukuran lebih besar dan label L1–L5. Setiap pengikut mempunyai role penugasan. Penugasan tidak berubah kecuali burung dipromosikan; pemimpin lama menjadi pengikut dari role lamanya.
- **Separation** mendorong burung menjauh dari tetangga menggunakan arah berlawanan terhadap delta posisi, dibobot terbalik dengan kuadrat jarak dan diskalakan dengan $1/\sqrt{m_i}$ agar gaya tolak tetap responsif pada kepadatan tinggi. **Alignment** mengarah ke rerata velocity tetangga. **Cohesion** mengarah ke rerata posisi tetangga. Tetangga diukur dalam perception-radius; tidak ada jaminan bebas tabrakan.
- Pengikut tertarik ke offset stabil di sekitar pemimpin role-nya. Gaya tarik pemimpin disaturasi secara halus hingga magnitudo maksimum 3,0 di luar `formation-radius` agar separation, alignment, dan cohesion tetap bekerja saat pengikut mengejar dari jarak jauh. Follower mempunyai pengetahuan global mengenai assigned leader, meskipun pemimpin di luar radius persepsi lokal.
- Pemimpin diarahkan ke slot di sekitar pusat virtual bergerak secara koheren (orbit terpadu) agar kelima sub-kelompok tetap membentuk satu kawanan besar yang mengalir. Lintasan ini asumsi implementasi untuk mengarahkan kawanan, bukan mekanisme biologis yang dapat dibuktikan dari video.
- Update memakai dua fase: semua next-velocity dihitung dari state lama, lalu velocity dan posisi seluruh burung diterapkan. Integrasi Euler semi-implisit, timestep 1/30 detik, batas speed/acceleration, soft boundary dan clamp koordinat.
- Kondisi awal pengikut tersebar acak lalu berkumpul mengikuti role. Noise merupakan gaya acak uniform yang dikendalikan seed; bukan turbulensi fisik atau inferensi dari rekaman.
- `seed-value` baru efektif saat SETUP. `run-seed` mempertahankan seed asli run saat kontrol seed diubah di tengah jalan. Membaca metrik tidak mengonsumsi RNG simulasi atau mengubah trajectory.
- Model mengabaikan ketinggian, perspektif kamera, energi, aerodinamika, cuaca, predator dan variasi biologis. Ini model pendidikan, bukan reproduksi frame demi frame atau prediksi ilmiah yang telah dikalibrasi.

### Metrik dan recovery

- **global-alignment** = panjang jumlah vektor velocity / jumlah speed seluruh burung, pada rentang 0–1. Dua subkelompok teratur yang bergerak berlainan arah dapat memiliki alignment global lebih rendah.
- **within-group-alignment** = rata-rata alignment berbobot speed di dalam masing-masing dari lima sub-kelompok role (0–4), untuk membedakan kekompakan internal sub-kelompok dari keselarasan global.
- **assigned-leader-distance** = rerata jarak pengikut ke pemimpin role-nya; pemimpin tidak termasuk pembagi.
- Monitor juga menampilkan average-speed, simulation-time, leader-count dan handover-count.
- Recovery adalah definisi operasional tambahan. Baseline dihitung dari sampel pada 3 detik **sebelum** switch, tidak termasuk tick switch. Alignment harus >= baseline alignment − 0.05 dan jarak <= baseline jarak × 1.10 terus selama dua detik penuh. Pemeriksaan dilakukan setiap tick.
- **recovery-time** adalah waktu sejak handover sampai jendela stabil dua detik selesai, termasuk waktu gangguan sebelumnya; bukan selalu dua detik.
- Status `insufficient-baseline`: data pre-switch belum cukup tiga detik. `pending`: pemulihan belum lengkap. `censored`: ada switch berikutnya sebelum pulih. `recovered`: syarat stabil terpenuhi. Pending saat run berakhir adalah right-censored, bukan recovery nol. Reporter mengembalikan -1 jika belum recovered.

### Riwayat dan ekspor

Riwayat disimpan lengkap, newest-first, bukan ring buffer. Sampling setiap enam tick/0.2 detik ditambah kejadian; baris pada tick yang sama diperbarui menjadi state terakhir. Event log tetap menyimpan setiap handover.

Set `export-prefix` ke nama file lokal tanpa ekstensi; direktori parent harus sudah ada. Klik **EXPORT FULL CSV (NO OVERWRITE)** untuk menghasilkan:

- `_timeseries.csv`: 23 kolom; tick, waktu simulasi, metrik global, run seed, handover count, lima leader IDs berurutan role, seluruh parameter saat sampel, dan `within_group_alignment`. Header adalah skema kanonis.
- `_events.csv`: tick, waktu, tipe event, role, before/after leader ID dan detail perubahan parameter. Satu switch-all menghasilkan lima baris role pada tick sama.
- `_recovery.csv`: switch ID, start tick, tipe, baseline, status, stable-start tick dan elapsed recovery.
- `_metadata.csv`: seed asli, requested seed control, parameter terakhir, timestep, waktu akhir dan interpretasi recovery.

Salah satu target sudah ada => ekspor ditolak, tidak menimpa data. Semua keluaran adalah data sintetis dari model. Setup menghapus riwayat run sebelumnya, jadi ekspor dahulu jika perlu menyimpannya.

Skema list internal:

- `time-series-history`: lima kolom metrik awal seperti header CSV, lalu `run_seed`, `handover_count`, `leader_ids`, kemudian `parameter-signature`.
- `parameter-signature`: population, seed-value, max-speed, max-acceleration, separation-weight, alignment-weight, cohesion-weight, leader-weight, perception-radius, formation-radius, noise-amplitude, auto-handover?, handover-interval-seconds, warmup-seconds.
- `events-history`: `[tick time_s event_type role_id before_leader_id after_leader_id details]`.
- `recovery-history`: `[switch_id start_tick event_type baseline_alignment baseline_distance status stable_start_tick recovery_time_s]`.

### Eksperimen matched-seed

Dari folder TUBES2:

```bash
python3 experiments/run_experiments.py --seeds 101,202,303 --duration-seconds 60 --population 30 --output runs/study-01
```

Setiap seed dipakai kembali pada kondisi interval 5/15/30, dengan parameter lain tetap dan warmup 20 detik. Runner menghasilkan ringkasan dan empat CSV per kondisi. Durasi 60 detik / populasi 30 adalah pilot teknis, bukan studi statistik final. Untuk kesimpulan ilmiah, tentukan durasi, seed, transient exclusion dan analisis censored recovery sebelum menjalankan studi.

### Referensi dan batas verifikasi

Konsep separation/alignment/cohesion mengikuti keluarga model Boids (Craig Reynolds, 1987). Model lima role ini implementasi tersendiri, bukan salinan kode model Flocking NetLogo; lihat https://ccl.northwestern.edu/netlogo/models/Flocking untuk referensi pembanding. Video tugas tetap berada di folder parent dan tidak dibundel/distribusikan ulang.

Model dan harness diuji menggunakan NetLogo 6.4.0 dengan extension csv bawaan. Versi NetLogo lain belum diuji. Implementasi tetap lokal: tidak membutuhkan hosting, akun, API key atau layanan jaringan.
