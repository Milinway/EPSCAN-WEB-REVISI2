# Model weights

Alur website revisi memisahkan inference per modalitas.

- `mri_model.pth`: checkpoint model MRI yang cocok dengan `TorchMRIBackend`.
- `eeg_model.pth`: checkpoint model EEG yang cocok dengan `TorchEEGBackend`.

File placeholder pada repository kosong. Dalam `EPSCAN_MODEL_MODE=auto`, checkpoint kosong otomatis memakai adapter prototype. Jangan mengaktifkan `strict=False` untuk memaksa checkpoint yang tidak cocok.
