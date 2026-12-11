# EPSCAN Context

EPSCAN adalah research prototype Flask untuk membantu menampilkan pola dari dua modalitas pemeriksaan neurologis anak: MRI dan EEG. Aplikasi ini adalah alat pendukung evaluasi, bukan alat diagnosis medis. UI dan kode tidak boleh mengubah skor sistem menjadi pernyataan diagnosis pasti.

## Vocabulary

Gunakan istilah berikut secara konsisten dalam desain kode:

- **Module**: bagian kode yang menyembunyikan implementation di balik interface yang kecil.
- **Interface**: semua yang perlu diketahui caller untuk memakai module dengan benar.
- **Seam**: lokasi interface tempat perilaku dapat diganti tanpa mengubah caller.
- **Adapter**: implementation konkret pada sebuah seam.
- **Depth**: leverage yang didapat caller dari interface yang kecil.
- **Locality**: perubahan, pengetahuan, dan verifikasi terkonsentrasi di module yang tepat.

Folder `services/` dipertahankan karena format project yang sudah dipakai, tetapi istilah desain yang digunakan dalam dokumentasi adalah module.

## Domain terms

- **Pemeriksaan**: satu request analisis yang berisi data pemeriksaan dasar dan tepat satu modalitas aktif.
- **Modalitas**: jenis data yang dianalisis. Nilai yang valid adalah `MRI` atau `EEG`.
- **Analisis MRI**: jalur mandiri dari citra MRI ke hasil EPSCAN.
- **Analisis EEG**: jalur mandiri dari sinyal EEG ke hasil EPSCAN.
- **Hasil EPSCAN**: informasi pendukung yang selalu menyebut modalitas dan status backend. Bukan diagnosis.
- **Panduan**: satu halaman berkesinambungan yang memuat langkah penggunaan, cara kerja, teknologi, serta arsitektur MRI dan EEG.

## Main modules

### PredictionService

Interface utama:

```python
predict_mri(mri_path: Path) -> AnalysisResult
predict_eeg(eeg_path: Path) -> AnalysisResult
```

Caller memilih satu interface sesuai modalitas. Detail preprocessing, representasi input, inference, label hasil, dan pesan keselamatan tetap berada di balik module ini.

### PreprocessingService

Module MRI. Bertanggung jawab pada validasi citra, grayscale, autocontrast, resize 224 x 224, dan normalisasi tensor.

### EEGService

Module EEG. Bertanggung jawab pada parsing CSV/TXT/EDF, sanitasi kanal, resampling, band-pass, standardisasi, STFT/spectrogram, dan resize representasi.

### EpscanModel

Seam inference untuk dua modalitas. Caller menggunakan satu interface `infer(modality, tensor)`. Adapter prototype selalu tersedia. Adapter PyTorch dapat aktif per modalitas jika checkpoint yang sesuai tersedia dan dapat dimuat secara strict.

## Safety invariants

- Jangan menampilkan kalimat yang menetapkan diagnosis epilepsi.
- Jangan menyebut skor prototype sebagai probabilitas diagnosis.
- Hasil harus selalu menyebut modalitas yang dianalisis.
- MRI dan EEG diproses sebagai jalur yang terpisah pada alur website.
- Jangan menampilkan accuracy, precision, recall, atau F1 tanpa angka evaluasi yang terverifikasi.
- Checkpoint mismatch harus gagal strict loading. Jangan memakai `strict=False` hanya agar model dapat dimuat.
- Upload bersifat sementara dan dihapus setelah request selesai.
- Prototype ini tidak menyimpan database pasien.

## Route ownership

- `main_routes.py`: beranda, panduan, compatibility route arsitektur/SOP, dan status backend.
- `education_routes.py`: halaman edukasi.
- `examination_routes.py`: halaman periksa dan submit satu modalitas.

Route hanya menangani HTTP dan rendering. Analisis tetap berada di `PredictionService`.
