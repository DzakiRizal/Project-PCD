# Watermarking Citra Digital: LSB + Hamming Code (7,4)

Proyek mata kuliah Pengolahan Citra Digital. Metode *least significant bit* (LSB) dari Setiawati dkk. (2023) dikembangkan dengan menambahkan pengkodean **Hamming Code (7,4)** sebelum penyisipan watermark, lalu diuji ketahanannya dan dianalisis secara kuantitatif kapan koreksi Hamming membantu atau justru merugikan.

## Metode

**Penyisipan:** label biner N×N → aliran bit → encoder Hamming (7,4) (4 bit data → 7 bit kode) → disisipkan berurutan ke LSB kanal R, G, B citra host.

**Ekstraksi:** baca LSB → dekoding sindrom (koreksi 1 bit per blok 7 bit) → susun kembali label.

![Diagram metode](results/figures/fig1_diagram_metode.jpeg)

Eksperimen mereplikasi pengaturan penelitian acuan: sembilan citra host dengan resolusi dan ukuran label (50×50, 80×80, 124×124) yang sama, tujuh skenario serangan, masing-masing diulang dengan lima seed.

## Struktur Repositori

```
├── assets/
│   └── watermark.png          # citra logo yang dijadikan watermark
├── watermarking/              # implementasi metode
│   ├── hamming.py             # encoder/decoder Hamming (7,4)
│   ├── lsb.py                 # penyisipan dan ekstraksi LSB
│   ├── metrics.py             # MSE, PSNR, SSIM, BER, NC
│   ├── attacks.py             # bit-flip, salt & pepper, Gaussian, JPEG
│   └── theory.py              # model analitis (BER teoretis, titik potong, PSNR teoretis)
├── scripts/
│   ├── run_experiments.py     # menjalankan seluruh eksperimen → results/*.csv
│   └── make_figures.py        # membuat grafik → results/figures/
├── tests/                     # unit test (pytest)
└── results/                   # hasil eksperimen (CSV, summary.json, grafik, sampel)
```

Penjelasan rinci setiap fungsi dan alasan pemilihan sintaks ada di [CODE_EXPLANATION.md](CODE_EXPLANATION.md).

## Menjalankan

**1. Instalasi** (Python ≥ 3.10)

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

**2. Unit test** (tidak membutuhkan dataset)

```bash
python -m pytest
```

**3. Dataset.** Unduh [Watermarked / Not Watermarked Images](https://www.kaggle.com/datasets/felicepollano/watermarked-not-watermarked-images) dari Kaggle dan ekstrak ke folder `archive/` sehingga terdapat `archive/wm-nowm/train/no-watermark/`.

**4. Eksperimen dan grafik**

```bash
python -m scripts.run_experiments
python -m scripts.make_figures
```

Seluruh serangan acak memakai seed tetap, sehingga hasil di `results/` dapat direproduksi persis.

## Hasil

**Kualitas citra.** PSNR rata-rata turun dari 69,96 dB (LSB) menjadi 67,49 dB (LSB + Hamming), sesuai prediksi teoretis 10·log₁₀(7/4) = 2,43 dB; SSIM tetap ≥ 0,9998. Tren PSNR per citra sejalan dengan penelitian acuan (korelasi peringkat ρ = 0,98).

![Citra sebelum dan sesudah penyisipan](results/figures/fig3_citra_sebelum_sesudah.png)

Stego-image (b, c) tidak dapat dibedakan dari citra asli (a). Piksel yang berubah (d) terkumpul di baris teratas karena penyisipan dilakukan berurutan. Panel (e) dan (f) memperlihatkan stego-image setelah serangan. Citra asli, stego-image, dan citra hasil serangan tersimpan di `results/samples/`.

**Ketahanan** (BER watermark, rata-rata 9 citra × 5 seed):

| Serangan | LSB | LSB + Hamming | Hamming lebih baik |
|---|---|---|---|
| Bit-flip 1% | 0,0100 | **0,0009** | 45/45 |
| Bit-flip 3% | 0,0301 | **0,0077** | 45/45 |
| Bit-flip 5% | 0,0507 | **0,0202** | 45/45 |
| Salt & pepper 0,5% | **0,0023** | 0,0026 | 15/45 |
| Salt & pepper 1% | **0,0048** | 0,0055 | 14/45 |
| Gaussian σ = 1 | 0,4942 | 0,4963 | 19/45 |
| JPEG Q = 90 | 0,4772 | 0,4817 | 4/9 |

**Analisis kuantitatif.**

- Hamming (7,4) sangat efektif untuk error bit acak: pada target BER 1%, toleransi derau naik dari 1% menjadi 3,51%. Model BER teoretis sesuai dengan hasil empiris.
- Di atas titik potong p\* = 0,211, pengkodean justru merugikan.
- Salt & pepper merusak ketiga kanal satu piksel sekaligus, sehingga error menumpuk dalam satu blok (21× lebih sering daripada error acak). Blok dengan dua error selalu salah dikoreksi menjadi tiga error, sehingga Hamming tidak membantu.
- Derau Gaussian (σ = 1) dan JPEG membalik bit LSB dengan peluang ≈ 0,5, jauh di atas p\*; kedua metode gagal. Ini adalah batasan penyisipan pada domain spasial LSB.

![BER teori vs empiris](results/figures/fig5_ber_teori_empiris.png)

## Referensi

1. I. Setiawati, M. T. Hermanto, dan E. I. H. Ujianto, "Implementation of digital watermarking on images using the least significant bit method," *Int. J. Eng., Technol. Natural Sci.*, vol. 5, no. 1, hlm. 10–18, 2023.
2. R. J. Mstafa dan K. M. Elleithy, "A highly secure video steganography using Hamming code (7, 4)," *Proc. IEEE LISAT*, 2014, doi: [10.1109/LISAT.2014.6845191](https://doi.org/10.1109/LISAT.2014.6845191).
3. S. N. V. J. Devi Kosuru dkk., "Digital image steganography with error correction on extracted data," *IEEE Access*, vol. 11, hlm. 80945–80957, 2023, doi: [10.1109/ACCESS.2023.3300918](https://doi.org/10.1109/ACCESS.2023.3300918).
4. R. W. Hamming, "Error detecting and error correcting codes," *Bell Syst. Tech. J.*, vol. 29, no. 2, hlm. 147–160, 1950.
