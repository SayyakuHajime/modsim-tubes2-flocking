<a id="top"></a>
<div align="center">
<h1>Flock Lab — Simulasi Kawanan NetLogo</h1>
<p>Model native NetLogo 6.4.0 untuk menjelajahi lima pemimpin, handover, metrik, dan recovery.</p>
<p>
<img alt="NetLogo 6.4.0" src="https://img.shields.io/badge/NetLogo-6.4.0-55A7A6">
<img alt="Model native" src="https://img.shields.io/badge/interface-native%20NetLogo-2F6E8E">
<img alt="Bahasa" src="https://img.shields.io/badge/docs-Bahasa%20Indonesia-CE412B">
</p>
</div>

## Daftar Isi

- [Tujuan dan cakupan](#tujuan-dan-cakupan)
- [Struktur folder](#struktur-folder)
- [Prasyarat](#prasyarat)
- [Menjalankan model](#menjalankan-model)
- [Kontrol dan API](#kontrol-dan-api)
- [Asumsi dan metrik](#asumsi-dan-metrik)
- [Riwayat dan ekspor CSV](#riwayat-dan-ekspor-csv)
- [Eksperimen matched-seed](#eksperimen-matched-seed)
- [Laporan dan hasil pilot](#laporan-dan-hasil-pilot)
- [Pengujian dan bukti](#pengujian-dan-bukti)
- [Atribusi dan batasan](#atribusi-dan-batasan)

## Tujuan dan cakupan

`FlockLab.nlogo` adalah implementasi NetLogo native yang terinspirasi oleh video tugas `../Birds-Swarm-Must-See.mp4`. Ketentuan yang dikonfirmasi untuk tugas adalah menggunakan NetLogo dan mempertahankan **tepat lima pemimpin berbeda**. Separation, alignment, cohesion, assigned leader, pengaturan parameter, promosi peran, tampilan metrik, ekspor dan seed eksplisit disediakan dalam satu model, bukan sebagai pengganti web.

Versi native bukan port numerik identik: timestep 1/30 detik, aturan noise dan normalisasi alignment berbeda dari prototipe JavaScript. Karena itu hasil dua platform tidak boleh dicampur sebagai satu studi. Metrik dibaca tanpa mengubah RNG simulasi.

Interval handover 5/15/30 detik dan analisis recovery adalah fasilitas eksperimen tambahan. Semua keluaran adalah simulasi sintetis; model tidak mengekstrak posisi dari video dan tidak mengklaim validasi biologis. Lima pemimpin mengikuti target di sekitar pusat virtual, sehingga beberapa subkelompok/gerakan melingkar bisa muncul; kemiripan video masih kualitatif, bukan hasil kalibrasi.

## Struktur folder

```text
TUBES2/
├── FlockLab.nlogo                 # model, interface, dan Info NetLogo
├── README.md                      # petunjuk berbahasa Indonesia
├── Info.md                        # sumber tab Info yang tertanam di model
├── run-netlogo.sh                 # pembuka lokal model desktop
├── experiments/
│   ├── ExperimentRunner.java      # runner headless berbasis NetLogo API
│   └── run_experiments.py         # CLI compile/run
├── tests/
│   ├── NetLogoTests.java          # acceptance tests terhadap runtime asli
│   ├── ReviewRegressions.java     # delapan regresi hasil review independen
│   ├── GuiSmoke.java              # aktivasi widget native + screenshot
│   ├── run_gui_smoke.py           # runner GUI, memerlukan display
│   ├── run_tests.py               # compile dan jalankan test pilihan/semua
│   └── test_experiment_runner.py  # smoke matched-seed runner
├── tools/build_interface.py       # pembangun widget section native
├── report/                       # PDF, LaTeX modular, analisis dan tes
│   ├── Laporan-FlockLab.pdf       # laporan Indonesia 9 halaman
│   └── main.tex                  # entry point sumber LaTeX
├── runs/verified-pilot/           # 9 run nyata, 37 CSV
└── evidence/                     # bukti akhir headless dan GUI
```

## Prasyarat

- NetLogo **6.4.0** dan extension `csv` yang ikut terbundel. Runtime uji lokal berada di `~/.local/share/netlogo/NetLogo-6.4.0-64`.
- Java compiler/runtime; build harness menggunakan `javac --release 17`. Java 27 sistem teruji pada runtime lokal.
- Python 3 standard library.

Jika NetLogo berada di lokasi lain, atur `NETLOGO_HOME` untuk perintah test dan eksperimen.

## Menjalankan model

1. Buka NetLogo 6.4.0.
2. Buka `FlockLab.nlogo` di akar repositori melalui **File → Open**.
3. Atur seed dan parameter sebelum **SETUP**.
4. Tekan **SETUP**, lalu klik **GO** sekali untuk berjalan dan klik lagi untuk berhenti. **STEP** memajukan satu tick saat GO berhenti.

Di mesin ini, pembuka model tersedia dari folder `TUBES2`:

```bash
./run-netlogo.sh
```

Model `.nlogo` berdiri sendiri untuk dibuka di NetLogo; file `Info.md` adalah sumber dokumentasi yang sudah disematkan ke tab Info.

Interface memakai kontrol NetLogo: parameter di kiri, dunia kawanan di tengah, monitor/plot di kanan. Dunia berbatas (tanpa wrapping). Ukuran simulasi 120 × 76 satuan abstrak; satu tick selalu 1/30 detik simulasi.

## Kontrol dan API

- **SETUP** memulai run baru dengan `seed-value` eksplisit dan menghapus riwayat run sebelumnya.
- **BALANCED / CLOSE / LOOSE** memilih parameter flocking tanpa mengubah seed. Klik SETUP untuk memulai preset tersebut dari seed yang sama.
- **MANUAL HANDOVER (5 LEADERS)** memilih lima follower berbeda dari seluruh kawanan, mengecualikan semua current leaders. Posisi dan velocity semua burung tidak berubah di saat switch; pemimpin lama tetap follower role asal.
- `auto-handover?` mengaktifkan pergantian otomatis. `handover-interval-seconds` hanya menyediakan 5, 15 atau 30 detik. Handover pertama dijadwalkan pada warmup + interval; handover berikutnya menambah jumlah tick interval secara tepat. Handover manual menjadwalkan ulang interval berikutnya.
- Perubahan `population` (30–300) diterapkan pada `go` selanjutnya. Penambahan mengisi role yang paling sedikit populasinya; pengurangan hanya menghapus follower.
- `promotion-bird-id` + `promotion-role` dan tombol **PROMOTE BIRD TO ROLE** mengganti tepat satu role. ID adalah NetLogo `who`; bila ID di atas rentang slider, gunakan command center.

Command center yang tersedia:

```netlogo
setup
go
manual-handover
promote-bird 6 2
apply-balanced
apply-close
apply-loose
export-history
```

Reporters utama: `leader-count`, `simulation-time`, `global-alignment`, `within-group-alignment`, `assigned-leader-distance`, `average-speed`, `handover-count`, `recovery-status`, dan `recovery-time` (`-1` bila belum recovered). Rincian semua parameter dan reporter ada di tab **Info** model.

## Asumsi dan metrik

Model memakai update dua fase dari keadaan lama seluruh burung: hitung `next-vx/next-vy`, kemudian terapkan velocity dan posisi (Euler semi-implisit). Pemimpin diarahkan ke slot di sekitar virtual center bergerak; ini asumsi implementasi, bukan fakta yang disimpulkan dari video. Follower menggabungkan separation lokal (ternormalisasi $1/\sqrt{m_i}$), alignment, cohesion, dan tarikan ke pemimpin role yang ditugaskan dengan saturasi halus di luar `formation-radius`. Kecepatan dan akselerasi dibatasi; soft-boundary dan clamp mencegah burung keluar arena.

- `global-alignment` adalah panjang vektor jumlah velocity dibagi jumlah speed pada seluruh burung (0–1).
- `within-group-alignment` adalah rerata keselarasan arah di dalam masing-masing dari lima kelompok pemimpin (0–1), membedakan ketidakselarasan global akibat perbedaan arah antar-subkelompok dari ketidakteraturan internal.
- `assigned-leader-distance` adalah rerata jarak follower ke current leader role-nya.
- Monitor juga menampilkan rata-rata speed, waktu simulasi dan jumlah handover.
- **Recovery (analisis tambahan):** baseline adalah rerata alignment dan jarak selama 3 detik sebelum switch. Pulih jika alignment ≥ baseline − 0,05 dan jarak ≤ 1,10 × baseline secara terus-menerus selama 2 detik penuh. Jika belum ada baseline 3 detik: `insufficient-baseline`. Jika belum stabil: `pending`; switch lain sebelum pulih mengubah catatan sebelumnya menjadi `censored`; run yang selesai saat `pending` adalah right-censored, bukan recovery time nol. Ini definisi operasional, bukan standar biologi.

## Riwayat dan ekspor CSV

Model menyimpan riwayat lengkap (tidak memakai ring buffer), sampling setiap 6 tick/0,2 detik dan saat event. List disimpan newest-first. `export-history` menulis riwayat dalam urutan tick menaik:

- `<prefix>_timeseries.csv`: 23 kolom—tick/waktu, metrik (termasuk `within_group_alignment`), seed asli run, jumlah handover, ID pemimpin, dan seluruh parameter pada saat sampel. Perubahan kontrol tidak menulis ulang sampel lama.
- `<prefix>_events.csv`: tick/waktu, jenis event, role, ID leader sebelum/sesudah dan detail. Handover all-role membuat lima baris role pada tick yang sama.
- `<prefix>_recovery.csv`: switch, tick, baseline, status, awal window stabil dan recovery time.
- `<prefix>_metadata.csv`: seed, populasi final, seluruh bobot/radius/noise, mode/interval/warmup, timestep, waktu akhir, handover dan status recovery.

`export-prefix` adalah path lokal tanpa ekstensi; direktori parent harus sudah ada. Tombol **EXPORT FULL CSV (NO OVERWRITE)** atau command `export-history` menolak jika salah satu dari empat target sudah ada. Gunakan prefix baru untuk ekspor lain.

## Eksperimen matched-seed

Contoh dari direktori `TUBES2`:

```bash
export NETLOGO_HOME="$HOME/.local/share/netlogo/NetLogo-6.4.0-64"
python3 experiments/run_experiments.py \
  --seeds 101,202,303 \
  --duration-seconds 60 \
  --population 30 \
  --output runs/study-01
```

Setiap seed eksplisit digunakan kembali pada interval 5, 15 dan 30 detik dengan parameter flocking yang sama. Runner menulis `matched-seed-summary.csv` dan empat CSV lengkap untuk setiap pasangan seed/interval. Summary mencatat tick akhir, jumlah handover dan metrik akhir. Output yang sudah ada ditolak; pilih direktori output baru. Runner ini alat eksekusi, bukan klaim bahwa analisis statistik studi penuh telah dilakukan.

## Laporan dan hasil pilot

[Laporan PDF](report/Laporan-FlockLab.pdf) memuat rancangan model, persamaan, verifikasi, rancangan pilot, tabel, grafik, dan batas kesimpulan. Sumber modularnya dimulai dari [report/main.tex](report/main.tex).

Pilot memakai 30 burung, seed 101/202/303, durasi 60 detik dan warmup 20 detik. Rerata waktu dihitung pada jendela 20–60 detik, lalu diringkas antarseed:

| Interval | Alignment, rerata ± SD | Jarak ke pemimpin, rerata ± SD |
|---|---:|---:|
| 5 s | 0,327 ± 0,042 | 8,194 ± 0,597 |
| 15 s | 0,215 ± 0,014 | 6,406 ± 0,693 |
| 30 s | 0,191 ± 0,016 | 5,001 ± 0,370 |

Ini hasil deskriptif pilot, bukan bukti interval optimal. Jumlah kejadian dan horizon pascahandover berbeda; recovery tersensor tidak dihitung sebagai nol. Pencocokan seed memberi kondisi awal yang sama, bukan jaminan noise pascahandover identik.

Untuk menghitung ulang dari CSV yang disertakan dan membangun PDF (memerlukan TeX Live dengan paket yang digunakan sumber serta `latexmk`):

```bash
python3 -m unittest discover -s report -p test_analysis.py
python3 report/analyze_pilot.py
(cd report && latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex)
```

PDF hasil kompilasi berada di `report/build/main.pdf`; `report/Laporan-FlockLab.pdf` adalah salinan hasil build yang diperiksa. Data video dan runtime NetLogo tidak diperlukan untuk kompilasi laporan dan tidak disertakan di repositori.

## Pengujian dan bukti

Jalankan suite lengkap terhadap NetLogo HeadlessWorkspace 6.4.0 (termasuk simulasi 620 detik (lebih dari 10 menit), export readback, dan runner matched-seed):

```bash
export NETLOGO_HOME="$HOME/.local/share/netlogo/NetLogo-6.4.0-64"
python3 tests/run_tests.py --test all
```

Test pilihan dapat dijalankan, misalnya:

```bash
python3 tests/run_tests.py --test exact-auto-schedule
python3 tests/run_tests.py --test full-history-retention
python3 tests/test_experiment_runner.py
```

Kasus mencakup tepat lima leader, kontinuitas posisi/velocity saat handover, dinamika fixed-step, jadwal 5/15/30 dengan warmup/manual reschedule/perubahan konfigurasi, promosi tunggal, resize populasi, preset, empat status recovery, export CSV tanpa overwrite, reproduksibilitas seed, speed/bounds, kelengkapan history 620 detik yang dibaca kembali dari CSV, dan smoke runner matched-seed dengan proteksi overwrite. Siklus RED/GREEN tercatat di `evidence/tdd.log`; test aktual selalu memakai runtime NetLogo, bukan mock parser.

## Verifikasi Native GUI

```bash
python3 tests/run_gui_smoke.py
```

Membuka aplikasi NetLogo asli, mengaktifkan tombol native SETUP/STEP/GO/pause, handover, promosi, preset dan ekspor, serta menyimpan screenshot. Perlu graphical display; bukan uji browser/web. Bukti final ada di `evidence/verification.md`.

## Atribusi dan batasan

- Video sumber adalah `../Birds-Swarm-Must-See.mp4` yang disediakan untuk tugas; tidak disalin ke folder ini atau didistribusikan ulang oleh model.
- Model dibuat untuk proyek mata kuliah dan bukan salinan model web/prototipe lama. NetLogo 6.4.0 adalah platform terpisah; lihat dokumentasi dan ketentuan distribusi resmi [NetLogo](https://ccl.northwestern.edu/netlogo/). Runtime tidak dibundel di folder TUBES2.
- Hanya NetLogo 6.4.0 yang diuji. Versi lain, validitas biologi, estimasi parameter dari video, dan inferensi tentang burung nyata belum diuji/diklaim.

[↑ Kembali ke atas](#top)
