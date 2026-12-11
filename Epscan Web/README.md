# EPSCAN Pediatric System

EPSCAN adalah research prototype berbasis Flask untuk menampilkan alur analisis pola dari MRI otak atau EEG anak. Revisi ini mengikuti referensi UI pada `revisi.zip`: navigasi Beranda, Edukasi, Panduan, Periksa; halaman Panduan merupakan satu halaman berkesinambungan; serta input MRI dan EEG dipisahkan sebagai dua jalur pemeriksaan.

> EPSCAN bukan alat diagnosis medis. Mode prototype menghasilkan skor simulasi deterministik hanya untuk menguji alur website, preprocessing, dan integrasi antarmuka.

## Struktur utama

```text
Epscan Web/
├── app.py
├── config.py
├── CONTEXT.md
├── routes/
│   ├── main_routes.py
│   ├── education_routes.py
│   └── examination_routes.py
├── services/
│   ├── prediction_service.py
│   ├── preprocessing_service.py
│   ├── eeg_service.py
│   └── patient_service.py
├── models/
│   ├── epscan_model.py
│   └── model_loader.py
├── utils/
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── edukasi.html
│   ├── panduan.html
│   └── periksa.html
├── static/
│   ├── css/
│   ├── js/
│   └── images/
├── ml/weights/
│   ├── mri_model.pth
│   └── eeg_model.pth
└── tests/
```

## Prinsip penyusunan kode

Struktur menggunakan vocabulary deep-module dari referensi `skills-main`:

- route adalah caller tipis yang menangani HTTP dan rendering;
- `PredictionService` adalah module analisis utama;
- interface `predict_mri(path)` dan `predict_eeg(path)` menyembunyikan detail pipeline;
- `EpscanModel.infer(modality, tensor)` adalah seam inference;
- adapter prototype dan adapter PyTorch dapat diganti tanpa membuat route memahami detail model;
- tests diarahkan ke interface publik dan route, bukan method internal.

Lihat `CONTEXT.md` untuk vocabulary domain dan invariant keselamatan.

## Menjalankan di Windows

### Cara paling praktis

Double-click:

```text
run_windows.bat
```

Script akan membuat `.venv` jika belum ada, memasang dependency ringan, membuka browser, lalu menjalankan Flask pada:

```text
http://127.0.0.1:5000
```

### Lewat terminal VS Code

Buka terminal pada folder `Epscan Web`, lalu:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lite.txt
.\.venv\Scripts\python.exe app.py
```

Kemudian buka `http://127.0.0.1:5000`.

Jangan menjalankan template melalui Live Server port 5500. Template Flask menggunakan Jinja dan harus dirender oleh `app.py`.

## Alur Pemeriksaan

1. Isi ID pasien, usia, jenis kelamin, dan informasi pemeriksaan dasar.
2. Pilih modalitas MRI atau EEG.
3. Upload file pada panel modalitas aktif.
4. Jalankan tombol analisis modalitas tersebut.
5. File diproses melalui pipeline yang sesuai dan dihapus setelah request selesai.
6. Hasil menampilkan modalitas, skor pola sistem, status backend, dan disclaimer.

### MRI

Format: PNG, JPG, JPEG.

Pipeline runtime:

```text
Citra MRI
-> verifikasi citra
-> grayscale dan autocontrast
-> resize 224 x 224
-> normalisasi
-> model MRI / prototype adapter
-> Hasil EPSCAN
```

### EEG

Format: CSV, TXT, EDF. EDF membutuhkan dependency lengkap termasuk MNE.

Pipeline runtime:

```text
Sinyal EEG
-> cleaning dan sanitasi kanal
-> resampling / windowing
-> band-pass dan standardisasi
-> STFT / spectrogram
-> resize representasi
-> model EEG / prototype adapter
-> Hasil EPSCAN
```

## Checkpoint model

Arsitektur revisi memakai checkpoint terpisah:

```text
ml/weights/mri_model.pth
ml/weights/eeg_model.pth
```

Placeholder yang disertakan kosong sehingga mode `auto` akan memakai prototype. Untuk model penelitian asli, checkpoint harus cocok secara strict dengan implementation runtime. Jangan memakai `strict=False` untuk memaksa weights yang berbeda arsitektur.

## Mode runtime

`EPSCAN_MODEL_MODE` menerima:

- `auto`: coba checkpoint per modalitas, fallback ke prototype jika tidak tersedia/cocok;
- `prototype`: selalu gunakan adapter simulasi;
- `torch`: wajib memuat checkpoint sesuai arsitektur, jika gagal aplikasi tidak start.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests mencakup preprocessing MRI, preprocessing EEG, validasi, file handling, model loader, interface analisis MRI/EEG, sintaks template, render halaman publik, serta submit MRI dan EEG secara terpisah.
