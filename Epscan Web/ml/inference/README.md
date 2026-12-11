# Inference

Seam inference runtime berada di `models/epscan_model.py`. Website memanggil `EpscanModel.infer(modality, tensor)` melalui `PredictionService`, sehingga route tidak perlu mengetahui adapter prototype atau PyTorch yang sedang aktif.
