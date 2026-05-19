# Digital Watermarking — Sistem Multimedia

Implementasi *invisible digital watermarking* pada foto wajah menggunakan metode **DCT (Discrete Cosine Transform)** dengan teknik **Quantization Index Modulation (QIM)**.

---

## Deskripsi

Watermarking adalah teknik menyisipkan informasi tersembunyi ke dalam media digital (gambar, audio, video) tanpa merusak kualitas visual secara signifikan. Pada tugas ini, watermark berupa **citra biner** (teks "SYAFAQ2112") disisipkan ke dalam foto wajah, kemudian dievaluasi ketahanannya terhadap kompresi JPEG pada berbagai nilai *Quality Factor* (QF).

---

## Metode

### DCT-QIM Watermarking

**Embedding:**
1. Konversi gambar RGB → YCbCr, ambil channel **Y** (luminance)
2. Bagi channel Y menjadi blok-blok **8×8 piksel**
3. Terapkan **2D-DCT** pada setiap blok
4. Sisipkan 1 bit watermark per blok menggunakan **QIM**:
   - `bit = 0` → kuantisasi ke kelipatan α terdekat
   - `bit = 1` → kuantisasi ke kelipatan (α + α/2) terdekat
5. Terapkan **IDCT** untuk rekonstruksi gambar

**Ekstraksi (blind — tanpa gambar asli):**
1. Terapkan DCT pada setiap blok 8×8
2. Hitung jarak koefisien ke grid kuantisasi bit-0 vs bit-1
3. Pilih bit dengan jarak terkecil

**Parameter:**
| Parameter | Nilai | Keterangan |
|---|---|---|
| `ALPHA` | 40 | Langkah kuantisasi (kekuatan embedding) |
| `COEFF_POS` | `(1, 2)` | Posisi koefisien DCT mid-frequency |
| `BLOCK_SIZE` | 8 | Ukuran blok DCT (piksel) |
| Ukuran watermark | 128 × 32 | 4096 bit |

---

## Struktur Direktori

```
watermarking-sismul/
├── watermark.py          # Implementasi DCT-QIM (embed + extract + metrik)
├── evaluate_qf.py        # Evaluasi kinerja pada berbagai nilai QF
├── requirements.txt
├── images/
│   ├── original.jpg      # Foto wajah asli
│   ├── watermarked.png   # Foto setelah embedding watermark
│   └── results/          # Gambar terkompresi + visualisasi evaluasi
└── watermarks/
    ├── watermark_original.png       # Watermark biner asli
    └── extracted_no_compression.png # Watermark hasil ekstraksi (tanpa kompresi)
```

---

## Cara Penggunaan

**Install dependensi:**
```bash
pip install -r requirements.txt
```

**Embed watermark:**
```bash
python watermark.py
```

**Evaluasi berbagai QF:**
```bash
python evaluate_qf.py
```

---

## Hasil Evaluasi

### Metrik yang Digunakan

- **PSNR** *(Peak Signal-to-Noise Ratio)*: mengukur kualitas visual gambar terkompresi. Semakin tinggi = semakin baik.
- **BER** *(Bit Error Rate)*: rasio bit watermark yang salah diekstrak. `0` = sempurna, `0.5` = acak total.
- **NC** *(Normalized Correlation)*: korelasi antara watermark asli dan yang diekstrak. `1` = identik, `0` = tidak berkorelasi.

### Tabel Hasil

| QF | BER | NC | PSNR (dB) | Status |
|:---:|:---:|:---:|:---:|:---:|
| 90 | 0.0017 | 0.9941 | 44.52 | ✅ Terekstrak |
| 80 | 0.0017 | 0.9941 | 44.49 | ✅ Terekstrak |
| 70 | 0.0017 | 0.9941 | 44.32 | ✅ Terekstrak |
| 60 | 0.0017 | 0.9941 | 42.60 | ✅ Terekstrak |
| 50 | 0.0017 | 0.9941 | 42.11 | ✅ Terekstrak |
| 40 | 0.0002 | 0.9992 | 41.31 | ✅ Terekstrak |
| 30 | 0.0017 | 0.9941 | 40.09 | ✅ Terekstrak |
| **20** | **0.1443** | **0.0581** | **36.94** | **❌ Gagal** |
| **10** | **0.1448** | **0.0000** | **32.71** | **❌ Gagal** |

> **Kesimpulan: Watermark tidak dapat diekstrak pada QF ≤ 20**

### Visualisasi

**BER & NC vs Quality Factor:**

![BER dan NC vs QF](images/results/ber_nc_vs_qf.png)

**PSNR vs Quality Factor:**

![PSNR vs QF](images/results/psnr_vs_qf.png)

**Hasil Ekstraksi Watermark per QF:**

![Extracted Watermarks](images/results/extracted_watermarks.png)

**Perbandingan Visual Kompresi:**

![Compression Comparison](images/results/compression_comparison.png)

---

## Analisis

### Mengapa QF ≤ 20 menyebabkan kegagalan?

JPEG menggunakan DCT internal yang sama persis dengan watermarking ini. Pada QF rendah (≤ 20), **tabel kuantisasi JPEG sangat agresif** — koefisien DCT mid-frequency dikuantisasi dengan langkah besar (>40), yang menghapus informasi yang disisipkan:

- Pada **QF ≥ 30**: Langkah kuantisasi JPEG untuk koefisien posisi `(1,2)` ≤ 40 (sama atau lebih kecil dari α), sehingga informasi watermark masih terpelihara.
- Pada **QF ≤ 20**: Langkah kuantisasi JPEG > 40, sehingga koefisien yang telah dimodifikasi oleh watermark kembali di-quantize ulang oleh JPEG, menghilangkan informasi bit yang tersimpan.

### Trade-off

| Aspek | Nilai Rendah (QF rendah) | Nilai Tinggi (QF tinggi) |
|---|---|---|
| Ukuran file | Kecil | Besar |
| Kualitas visual | Buruk | Baik |
| Ketahanan watermark | Rendah | Tinggi |

---

## Referensi

- Cox, I., Miller, M., Bloom, J., Fridrich, J., & Kalker, T. (2007). *Digital Watermarking and Steganography* (2nd ed.). Morgan Kaufmann.
- Chen, B., & Wornell, G. W. (2001). Quantization index modulation: A class of provably good methods for digital watermarking and information embedding. *IEEE Transactions on Information Theory*, 47(4), 1423–1443.

