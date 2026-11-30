# Verifikasi Akhir Flock Lab — TUBES 2

## Kesimpulan

Model native NetLogo telah diimplementasikan dan dijalankan dengan NetLogo 6.4.0. Syarat yang dikonfirmasi pengguna adalah implementasi NetLogo berdasarkan video dan tepat lima pemimpin. Fitur handover, kontrol, metrik, recovery, CSV dan eksperimen merupakan pendukung model. Model tetap lokal; tidak ada publikasi atau perubahan pada deployment web lama.

## Artefak yang diverifikasi

- Model mandiri: `FlockLab.nlogo`; kode dan tab Info sudah tertanam, tanpa `__includes` atau ketergantungan Python untuk membuka model.
- SHA-256 model final: `9bf7430ccc00b88fc451bd2418d639f825214d1d95cb1d7b3cb5c2af03849146`.
- SHA-256 bagian kode/fisika: `ab9f737b795cf2cfcd7d3ccac6c2a0d429f30c66ffbb5f75ceed585d1b4ccac1`.
- Runtime: NetLogo 6.4.0, extension csv bawaan; harness dikompilasi dengan `javac --release 17` dan dijalankan memakai OpenJDK 27.0.1.0.3 di Linux.

## Hasil eksekusi

### Suite model

```bash
python3 tests/run_tests.py --test all
```

**Exit code 0: 21 pemeriksaan model/regresi lulus, ditambah satu smoke test runner matched-seed lulus.** Log: `evidence/final-headless.log`.

Cakupan meliputi lima role unik, kontinuitas posisi/velocity saat pergantian, promosi tunggal, resize populasi, seed reproducible, batas dunia/kecepatan, separation yang benar-benar menolak, metrik tanpa efek pada RNG, timing berbasis integer tick, jendela baseline recovery, waktu recovery sejak gangguan, handover setelah role kehilangan pengikut, serta provenance parameter tiap sampel.

Tes retensi berjalan **620 detik simulasi**: 3.101 sampel tetap tersedia termasuk tick nol dan tick akhir 18.600; CSV berisi header dan seluruh sampel, tidak memotong data awal. Ekspor menolak target yang sudah ada tanpa menimpa file.

### Interface native

```bash
python3 tests/run_gui_smoke.py --output evidence/final-gui-layout
```

**Exit code 0.** Aplikasi NetLogo asli dibuka, bukan browser. Widget native diaktifkan dan hasilnya dibaca kembali untuk SETUP, STEP, GO/pause, handover lima pemimpin, promosi terpilih, preset serta tombol ekspor. Tampilan akhir menunjukkan 140 burung, lima pemimpin dan waktu 20 detik simulasi.

Screenshot diperiksa secara visual. Chooser interval sebelumnya bertumpuk dengan slider warmup karena tinggi minimum widget native; regresi geometri membuktikan overlap 11 piksel. Kontrol timing/promosi/ekspor dipindah ke bawah dunia dan test native rerun lulus. Perubahan layout tersebut tidak mengubah bagian kode fisika (hash tetap sama).

Bukti terbaru:

- `evidence/final-gui-layout/interface-setup.png`
- `evidence/final-gui-layout/interface-run.png`
- `evidence/final-gui-layout/world-run.png`
- `evidence/final-gui-layout/gui-results.txt`
- empat CSV hasil tombol ekspor dalam direktori yang sama.

Launcher `./run-netlogo.sh` juga sudah membuka window bertajuk `FlockLab - NetLogo` pada path model yang benar pada verifikasi sebelumnya; proses pengujian ditutup setelah pemeriksaan. `bash -n` dan opsi `--help` launcher lulus pada pemeriksaan akhir.

## Pilot matched-seed nyata

Perintah yang telah dijalankan:

```bash
python3 experiments/run_experiments.py \
  --seeds 101,202,303 --duration-seconds 60 --population 30 \
  --output runs/verified-pilot
```

Ada **9 run**: tiga seed dikalikan tiga interval. Tersimpan **37 CSV** (empat per run dan satu ringkasan). Setiap time series berisi 301 sampel dengan 22 kolom, dari 0 sampai 60 detik.

| Interval | Handover per run | Waktu handover (detik) |
|---|---:|---|
| 5 s | 8 | 25, 30, 35, 40, 45, 50, 55, 60 |
| 15 s | 2 | 35, 50 |
| 30 s | 1 | 50 |

Warmup 20 detik sama untuk seluruh kondisi. Waktu event telah dibaca ulang dari CSV dan cocok dengan tick target. Setiap switch-all mempunyai lima baris role; count dihitung per kejadian, bukan per baris. Data sebelum perlakuan untuk seed yang sama juga cocok pada pemeriksaan pilot awal.

Readback mencatat 14 kejadian `censored`, 16 `recovered`, dan 3 `pending`. Pending di akhir run adalah right-censored, bukan recovery nol. Data tersebut hanya bukti pilot fungsional; **bukan kesimpulan statistik atau temuan tentang burung nyata**. Ringkasan runner menyimpan metrik akhir, bukan otomatis analisis rerata seluruh run. Readback terstruktur: `evidence/pilot-readback.json`.

## Pemetaan acceptance

| Kontrak | Bukti |
|---|---|
| A — native runtime | HeadlessWorkspace + GUI NetLogo asli |
| B — lima pemimpin unik | setup, resize, handover, promotion tests |
| C — kontinuitas dan pergantian peran | handover-continuity, single-promotion, cross-role regression |
| D — seed dan determinisme | deterministic-seed, metrics-do-not-change-trajectory |
| E — dinamika dan batas | fixed-step-motion, presets, separation-repels, finite-caps-bounds |
| F — jadwal tepat tanpa drift | exact-auto-schedule dan timing-control regressions |
| G — riwayat dan ekspor lengkap | full-csv-export, 620-second retention, 22-column provenance |
| H — recovery dan censoring | recovery-states + delayed-recovery/baseline regressions |
| I — interface dirender dan dioperasikan | final native GUI smoke + screenshot |
| J — runner semua interval | smoke matched-seed dan sembilan run pilot |
| K — panduan dan asumsi | README.md, Info.md, tab Info tertanam |

## Batas dan perlindungan lingkup

- Kesesuaian dengan video bersifat **kualitatif**. Pemimpin mengikuti slot di sekitar pusat virtual; ini asumsi implementasi yang dijelaskan, bukan fakta biologis dari video.
- Normalisasi alignment, noise dan timestep berbeda dari prototipe JavaScript; jangan mencampur hasil kedua implementasi sebagai satu studi numerik.
- Versi NetLogo lain, validasi biologi, kalibrasi dari video dan studi statistik penuh belum diklaim.
- Pada tahap verifikasi implementasi ini belum ada commit/push. Pengiriman lanjutan kemudian disetujui hanya untuk repositori public `SayyakuHajime/modsim-tubes2-flocking` dengan lingkup model, panduan, laporan, tes, serta data eksperimen. Runtime dan video tidak didistribusikan; TUBES1, transkrip serta situs lama tetap tidak diedit.
- Autosave lokal `.FlockLab.tmp.nlogo` berbeda dari model final; dibiarkan utuh dan **tidak dibundel**. Artefak kanonis adalah `FlockLab.nlogo`.
