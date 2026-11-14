# TUBES 2 — Flock Lab / NetLogo

## Sumber requirement dan batas lingkup

- Wajib dari tugas: membuat implementasi NetLogo berdasarkan `../Birds-Swarm-Must-See.mp4`.
- Wajib dari arahan lisan dosen (dikonfirmasi pengguna): tepat **lima pemimpin**.
- Fitur yang dipertahankan dari prototipe: separation/alignment/cohesion, assigned leader, perubahan parameter, handover manual/otomatis/promosi peran tunggal, visualisasi, metrik, ekspor, seed reproducible.
- Analisis tambahan, bukan klaim requirement dosen: interval 5/15/30 detik dan recovery time.
- Tidak mengubah TUBES1, video, transkrip, situs/prototipe web lama, permission hosting, Git atau account. Tidak ada publikasi, commit, atau push.

## Artefak dan platform

Folder ini sebelumnya tidak ada. Model native `FlockLab.nlogo`, target NetLogo 6.4.0 (format klasik yang bisa dibuka oleh versi lebih baru, tetapi kompatibilitas versi lain harus diberi label belum diuji bila belum dicoba). Runtime portable user-local di `~/.local/share/netlogo/`; tidak mengubah Java sistem. Interface mengikuti pola model NetLogo (setup/go/step, kontrol kiri, world tengah, monitor/plot di kanan/bawah), bukan web dashboard. Model Info dan README berbahasa Indonesia.

## Kontrak model

- Dunia 2D 120×76 satuan abstrak; bounded, non-wrapping. Semuanya penyederhanaan rekaman burung nyata, bukan reproduksi biologis tervalidasi.
- Lima role 0–4. Default 140 burung, pengikut dibagi seimbang ke lima role. Leader diperjelas dengan ukuran/warna/label L1–L5. Selalu lima leader berbeda dan masing-masing valid.
- Interaksi tetangga lokal: separation, alignment, cohesion. Pengikut tertarik ke offset stabil di sekitar assigned leader; akses ke assigned leader adalah global dan harus dinyatakan pada Info. Leader diarahkan ke slot di sekitar virtual center bergerak sebagai asumsi implementasi yang dinyatakan, bukan fakta dari video.
- Update dua fase dari state lama; integrasi Euler semi-implisit; fixed timestep 1/30 simulated second. Tick integer adalah sumber waktu dan jadwal, bukan akumulasi floating-point. Batas speed/acceleration, soft boundary ditambah safety clamp. Kontrol rendering/playback tidak mengubah timestep fisik.
- Switch-all memilih lima pengikut berbeda, mengecualikan semua current leaders. Posisi dan velocity semua burung tetap kontinu; old leader menjadi pengikut group role lama. Hanya burung yang dipromosikan boleh berubah group. Single promotion mengganti tepat satu role. Pemilihan via klik atau input Bird ID + role diperbolehkan dengan interface native yang jelas.
- Setup memakai seed eksplisit. Tidak ada pengaruh drawing/random UI terhadap RNG model; urutan update deterministik. Populasi live boleh berubah dalam 30–300 tanpa menghapus leader; semua perubahan parameter dicatat.
- Preset Balanced / Close / Loose set parameter, reset dengan seed sama, dan tidak diam-diam mengubah seed. Parameter utama: population, max-speed, separation/alignment/cohesion/leader weights, perception radius, formation radius, noise, auto-handover?, interval, warmup, seed. Toggle trails/zones/links opsional tetapi jangan tampilkan kontrol mati.
- Jadwal auto: warmup default 20 detik lalu first handover pada warmup+interval; berikutnya tepat penambahan interval dalam integer ticks (5/15/30 detik harus tepat). Pergantian manual menjadwal ulang auto dari waktu manual. Mode/interval/warmup berubah menghasilkan event konfigurasi dan aturan penjadwalan terdokumentasi.

## Data dan recovery

- Metrik: global heading alignment 0–1; mean follower-to-assigned-leader distance; average speed; handover count; simulation time; optional within-group alignment untuk membantu interpretasi lima arah berbeda.
- Recovery adalah definisi operasional tambahan: baseline mean alignment/distance dari **3 detik sebelum switch**; sesudah switch alignment >= baselineAlignment-0.05 dan distance <= baselineDistance*1.10 harus terpenuhi terus **2 detik**. Recovery time adalah elapsed sampai window stabil 2 detik lengkap. Jangan klaim ini standar biologis. Baseline <3 detik => insufficient-baseline; switch berikutnya sebelum recovered => censored; akhir run saat menunggu => pending/right-censored dalam analisis, bukan 0.
- Riwayat numerik dan event disimpan lengkap selama run, tanpa ring-buffer yang menghilangkan data lama. Rendering chart boleh trailing window. Sampling integer setiap 0.2 detik cukup; event handover dan parameter dicatat tepat tick.
- Ekspor lokal satu prefix menghasilkan timeseries CSV + events CSV + run metadata (format CSV atau JSON), termasuk seed, timestep, all parameters, exact event type/time/tick, before/after leader IDs, status dan recovery time/baseline. Hindari overwrite file yang sudah ada. Semua output eksperimen synthetic dari model; jangan klaim hasil video/dunia nyata.
- Save/clear reference snapshot atau window untuk perbandingan opsional boleh dipertahankan bila betul berfungsi dan semantics dijelaskan. Minimal jangan menambah state palsu/placeholder.

## Verifikasi / acceptance

A. Model dibuka dan dikompilasi dengan **runtime NetLogo asli**, bukan parser/string-only.
B. Tepat lima role unik sebelum/sesudah setup, resize, manual switch, auto switch, single promotion.
C. Kontinuitas posisi/velocity saat handover; identitas baru bukan leader sebelumnya; perubahan role tunggal tepat.
D. Seed+setting+jadwal sama menghasilkan trajectory yang identik; seed berbeda tidak identik.
E. Seluruh posisi/velocity finite dan bounded; speed cap bekerja; perubahan flocking controls memengaruhi trajectory.
F. Auto pada 5/15/30 detik tepat tick target, warmup dipisah; tidak ada drift kumulatif.
G. CSV readback membuktikan metric/time/parameter/event lengkap dan tidak hilang setelah >10 menit simulasi; tidak overwrite.
H. Recovery state termasuk recovered, insufficient baseline, censored dan pending punya pengujian.
I. Interface model grafis dibuka dan dirender dengan runtime yang sama, screenshot ditinjau; fungsi kontrol native diuji bila automation tersedia.
J. Runner eksperimen reproducible 5/15/30 dengan matched seeds; eksekusi smoke seluruh kondisi, bukan mengklaim full study otomatis.
K. README: quick start, controls, model assumptions, mapping video/requirement, experiment instructions, exact commands/evidence, attribution dan limitation.

## Persetujuan pengiriman lanjutan

Batas tanpa Git pada tahap implementasi di atas telah dilanjutkan dengan persetujuan pengguna: repositori `SayyakuHajime/modsim-tubes2-flocking` bersifat private, dengan satu commit dan push awal untuk model, panduan, laporan beserta sumber, tes, serta data pilot. Video, runtime, autosave, transkrip, dan file sementara tetap tidak diunggah. Persetujuan ini bukan izin menjadikan repo public atau mengubah deployment web lama.

Progress ada pada todo list sesi; artefak lama harus tetap utuh.
