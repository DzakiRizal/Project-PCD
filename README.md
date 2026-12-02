# Peningkatan Ketahanan Digital Image Watermarking Menggunakan Kombinasi Least Significant Bit dan Hamming Code (7,4)

Repositori eksperimen penelitian digital image watermarking yang mengembangkan metode Least Significant Bit (LSB) dengan penambahan pengkodean koreksi kesalahan **Hamming Code (7,4)** sebelum penyisipan bit watermark.

## Referensi

* **Referensi Utama (Baseline):** Intan Setiawati, M. Thoni Hermanto, dan EIH. Ujianto, *"Implementation Of Digital Watermarking On Images Using The Least Significant Bit Method"*, International Journal of Engineering, Technology and Natural Sciences, Vol. 5 No. 1, 2023.
* **Alur Hamming (7,4) + LSB:** R. J. Mstafa dan K. M. Elleithy, *"A Highly Secure Video Steganography using Hamming Code (7, 4)"*, Proc. IEEE LISAT, 2014.
* **Koreksi Error Data Ekstraksi:** S. N. V. J. D. Kosuru, A. Pradhan, K. A. Basith, R. Sonar, dan G. Swain, *"Digital Image Steganography With Error Correction on Extracted Data"*, IEEE Access, Vol. 11, 2023.

## Alur Metode

### Penyisipan (Embedding)
1. Gambar watermark (dikonversi ke biner `64×64`)
2. Konversi piksel menjadi aliran bit
3. Pengkodean **Hamming Code (7,4)** (4 bit data → 7 bit kode, kapasitas +75%)
4. Penyisipan pada 1-bit LSB citra host RGB
5. Menghasilkan *stego-image*

### Ekstraksi (Extraction)
1. Input *stego-image*
2. Ekstraksi bit LSB
3. Dekoding **Hamming Code (7,4)** (koreksi hingga 1 bit error per blok 7 bit)
4. Rekonstruksi citra watermark hasil pemulihan

## Struktur Proyek

* `watermark_lab.py`: Implementasi Hamming (7,4), LSB embedding/extraction, metrik evaluasi (`MSE`, `PSNR`, `SSIM`, `BER`, `NC`), dan simulasi serangan (*bit-flip*, *salt & pepper*, *Gaussian noise*, *JPEG compression*).
* `run_experiments.py`: Skrip utama untuk menjalankan perbandingan **LSB Murni** vs **LSB + Hamming (7,4)** pada 9 citra host dari dataset Kaggle.
* `generate_figures.py`: Skrip untuk membuat grafik perbandingan (PSNR, BER, NC) dan kolase visual hasil ekstraksi beresolusi 300 DPI.
* `paper_draft.md`: Draf naskah paper lengkap (IMRaD) yang merujuk hasil eksperimen dan ketiga referensi utama.
* `outputs/`: Hasil eksperimen (`imperceptibility_results.csv`, `robustness_results.csv`, watermark uji, sampel visual di `outputs/samples/`, dan grafik paper di `outputs/figures/`).

## Cara Menjalankan

1. **Siapkan dataset:**
   Unduh dataset Kaggle [Watermarked / Not Watermarked Images](https://www.kaggle.com/datasets/felicepollano/watermarked-not-watermarked-images) dan ekstrak ke folder `archive/` sehingga struktur citra bersih berada di `archive/wm-nowm/train/no-watermark/`.

2. **Install dependensi:**
   ```bash
   pip install numpy pillow matplotlib
   ```

3. **(Opsional) Gunakan watermark sendiri:**
   Letakkan file gambar bernama `watermark.png` di root folder proyek. Jika tidak ada, skrip akan otomatis membuat watermark uji `outputs/watermark_64x64.png`.

4. **Jalankan eksperimen:**
   ```bash
   python run_experiments.py
   ```

5. **Buat grafik & gambar perbandingan:**
   ```bash
   python generate_figures.py
   ```

## Ringkasan Hasil Eksperimen

Rata-rata hasil pengujian pada 9 citra host dengan watermark biner `64×64`:

* **Imperceptibility:**
  * LSB Murni: PSNR **72,48 dB**, SSIM **0,999999**, kapasitas terpakai **0,74%**
  * LSB + Hamming (7,4): PSNR **70,00 dB**, SSIM **0,999999**, kapasitas terpakai **1,30%**
* **Robustness:**
  * *Bit-Flip* 1%: BER turun dari `0,0083` (LSB) menjadi `0,0005` (Hamming 7,4)
  * *Bit-Flip* 3%: BER turun dari `0,0259` (LSB) menjadi `0,0056` (Hamming 7,4)
  * *Bit-Flip* 5%: BER turun dari `0,0481` (LSB) menjadi `0,0210` (Hamming 7,4)
  * *Salt & Pepper* 1%: BER `0,0063` (LSB) vs `0,0056` (Hamming 7,4)
  * *Gaussian* ($\sigma=1.0$) & *JPEG* ($Q=90$): keduanya mengalami kerusakan tinggi (BER ~`0,47–0,50`), memvalidasi batasan metode LSB spasial terhadap gangguan global dan kompresi lossy.
