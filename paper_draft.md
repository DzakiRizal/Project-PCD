# Peningkatan Ketahanan Digital Image Watermarking Menggunakan Kombinasi Least Significant Bit dan Hamming Code (7,4)

**[Nama Penulis]**  
[Program Studi / Fakultas / Universitas]  
[Kota, Indonesia]  
Email: [email@institusi.ac.id]

---

## Abstrak

Digital image watermarking pada domain spasial menggunakan metode *Least Significant Bit* (LSB) banyak digunakan untuk perlindungan hak cipta karena kesederhanaannya dan kualitas visual (*imperceptibility*) yang tinggi. Namun, metode LSB murni sangat rentan terhadap gangguan bit selama transmisi atau penyimpanan, sehingga bit watermark yang diekstraksi mudah mengalami kerusakan. Penelitian ini mengembangkan metode penyisipan watermark LSB dengan menambahkan pengkodean koreksi kesalahan **Hamming Code (7,4)** sebelum proses penyisipan bit watermark ke dalam citra host. Setiap empat bit data watermark dikodekan menjadi tujuh bit kode sehingga mampu mengoreksi satu kesalahan bit pada setiap blok tujuh bit saat proses ekstraksi. Pengujian dilakukan menggunakan sembilan citra host dari dataset Kaggle (*Watermarked / Not Watermarked Images*) dan watermark biner berukuran $64 \times 64$ piksel, dengan membandingkan metode LSB murni sebagai *baseline* dan kombinasi LSB + Hamming (7,4). Hasil eksperimen menunjukkan bahwa penambahan Hamming (7,4) hanya menurunkan rata-rata PSNR secara tipis dari 72,48 dB menjadi 70,00 dB dengan SSIM rata-rata tetap sebesar 0,999999 dan peningkatan kapasitas terpakai dari 0,74% menjadi 1,30%. Pada pengujian ketahanan (*robustness*), kombinasi LSB + Hamming (7,4) menurunkan *Bit Error Rate* (BER) secara signifikan pada gangguan bit acak, yakni dari 0,0083 menjadi 0,0005 pada serangan *bit-flip* 1% (NC meningkat dari 0,9946 menjadi 0,9997) dan dari 0,0259 menjadi 0,0056 pada *bit-flip* 3% (NC meningkat dari 0,9832 menjadi 0,9964). Sebaliknya, pada *Gaussian noise* ($\sigma = 1,0$) dan kompresi JPEG ($Q = 90$), kedua metode mengalami kerusakan tinggi (BER sekitar 0,47–0,50), yang mengonfirmasi batasan domain spasial LSB terhadap gangguan global dan kompresi *lossy*.

**Kata kunci:** *Digital Image Watermarking*, *Least Significant Bit* (LSB), *Hamming Code* (7,4), *Peak Signal-to-Noise Ratio* (PSNR), *Bit Error Rate* (BER).

---

## 1. Pendahuluan

Kemudahan distribusi citra digital melalui internet meningkatkan risiko penyalinan ilegal, manipulasi, dan penyalahgunaan hak kekayaan intelektual. *Digital watermarking* hadir sebagai teknik penyembunyian informasi kepemilikan (seperti logo atau identitas biner) ke dalam citra host agar kepemilikan karya dapat diverifikasi kembali melalui proses ekstraksi [1]. Sebuah sistem watermarking yang baik perlu menyeimbangkan empat aspek utama, yaitu *imperceptibility* (tidak terlihat oleh mata manusia), *robustness* (ketahanan terhadap gangguan atau serangan), *security*, dan *recovery* (kemampuan pemulihan watermark) [1].

Pada domain spasial, metode *Least Significant Bit* (LSB) merupakan teknik yang paling sederhana dan populer karena menyisipkan bit watermark langsung ke bit paling tidak signifikan dari piksel citra host, sehingga distorsi visualnya sangat kecil [1]. Setiawati dkk. (2023) mengimplementasikan watermarking LSB pada sembilan citra host dari dataset Kaggle dan memperoleh rata-rata *Peak Signal-to-Noise Ratio* (PSNR) sebesar 65 dB [1]. Meskipun demikian, penelitian tersebut baru mengevaluasi kualitas citra *stego* (PSNR) tanpa melakukan pengujian ketahanan kuantitatif terhadap gangguan bit maupun serangan citra, dan secara eksplisit menyarankan penggabungan LSB dengan algoritma lain pada penelitian lanjutan [1].

Kelemahan mendasar LSB murni terletak pada sifatnya yang rapuh terhadap perubahan bit. Apabila *stego-image* mengalami gangguan saluran transmisi atau derau ringan, bit LSB dapat berubah sehingga watermark hasil ekstraksi menjadi rusak [2], [3]. Untuk mengatasi hal tersebut, pengkodean koreksi kesalahan (*error-correcting code*) seperti **Hamming Code (7,4)** dapat diterapkan pada aliran bit pesan sebelum disisipkan ke media host [2], [4]. Mstafa dan Elleithy (2014) menunjukkan bahwa pengkodean Hamming (7,4) sebelum penyisipan LSB pada frame video mampu menjaga kualitas visual sekaligus menambah keandalan pemulihan logo biner [2]. Sejalan dengan itu, Kosuru dkk. (2023) menegaskan pentingnya deteksi dan koreksi kesalahan di sisi penerima menggunakan kode Hamming termodifikasi agar data hasil ekstraksi tetap pulih ketika *stego-image* melewati media transmisi yang rentan gangguan [3].

Berangkat dari celah penelitian Setiawati dkk. (2023) serta efektivitas koreksi kesalahan pada [2] dan [3], penelitian ini mengusulkan kombinasi **LSB dan Hamming Code (7,4)** untuk *digital image watermarking* pada citra diam RGB. Kontribusi utama penelitian ini adalah:
1. Mengintegrasikan pengkodean Hamming (7,4) sebelum penyisipan LSB 1-bit pada citra host dan dekoding sindrom pada tahap ekstraksi.
2. Mengevaluasi *trade-off* antara kualitas visual (*imperceptibility*: MSE, PSNR, SSIM), kapasitas penyisipan, dan ketahanan pemulihan watermark (*robustness*: BER dan NC) secara langsung terhadap *baseline* LSB murni pada dataset Kaggle yang sama.
3. Menganalisis secara empiris batas kemampuan koreksi Hamming (7,4) pada domain spasial terhadap berbagai jenis serangan, mulai dari *bit-flip* acak, *salt and pepper*, *Gaussian noise*, hingga kompresi JPEG.

---

## 2. Metode Penelitian

### 2.1 Dataset dan Citra Watermark

Penelitian ini menggunakan sembilan citra host RGB dari dataset publik Kaggle *Watermarked / Not Watermarked Images* (`archive/wm-nowm/train/no-watermark/`) yang bersesuaian dengan sembilan citra uji pada penelitian acuan Setiawati dkk. (2023) [1]. Citra watermark yang disisipkan berupa citra logo biner berukuran $64 \times 64$ piksel ($4.096$ bit data asli).

Sebelum proses penyisipan, dilakukan perhitungan kapasitas untuk memastikan citra host mampu menampung tambahan 75% bit paritas dari Hamming (7,4). Untuk watermark biner $64 \times 64$ ($4.096$ bit), pengkodean Hamming (7,4) menghasilkan $4.096 \times \frac{7}{4} = 7.168$ bit. Citra host terkecil pada dataset uji berukuran $467 \times 350$ piksel RGB yang memiliki kapasitas LSB 1-bit sebesar $467 \times 350 \times 3 = 490.350$ bit, sehingga kapasitas seluruh citra uji mencukupi dengan persentase penggunaan di bawah 1,5%.

### 2.2 Pengkodean Hamming Code (7,4)

Hamming Code (7,4) merupakan kode blok linear yang memetakan 4 bit data $\mathbf{m} = [m_1, m_2, m_3, m_4]$ menjadi 7 bit kode $\mathbf{x}$ dengan menambahkan 3 bit paritas [4]. Menggunakan matriks generator sistematis $\mathbf{G}$ berukuran $4 \times 7$:

$$\mathbf{G} = \begin{bmatrix}
1 & 0 & 0 & 0 & 1 & 1 & 0 \\
0 & 1 & 0 & 0 & 1 & 0 & 1 \\
0 & 0 & 1 & 0 & 0 & 1 & 1 \\
0 & 0 & 0 & 1 & 1 & 1 & 1
\end{bmatrix}$$

proses pengkodean dilakukan melalui perkalian modulo-2:

$$\mathbf{x} = (\mathbf{m} \cdot \mathbf{G}) \bmod 2$$

Pada tahap ekstraksi, setiap blok 7 bit yang diterima $\mathbf{r}$ diperiksa menggunakan matriks *parity-check* $\mathbf{H}$ berukuran $3 \times 7$:

$$\mathbf{H} = \begin{bmatrix}
1 & 1 & 0 & 1 & 1 & 0 & 0 \\
1 & 0 & 1 & 1 & 0 & 1 & 0 \\
0 & 1 & 1 & 1 & 0 & 0 & 1
\end{bmatrix}$$

Vektor sindrom $\mathbf{s} = (\mathbf{r} \cdot \mathbf{H}^T) \bmod 2$ bernilai $[0, 0, 0]$ apabila tidak terdapat kesalahan bit. Jika $\mathbf{s} \neq [0, 0, 0]$, pola sindrom dicocokkan terhadap kolom matriks $\mathbf{H}$ untuk menentukan posisi bit yang salah, lalu bit pada posisi tersebut dibalik (*bit-flip*) sebelum empat bit data pertama diambil kembali. Skema ini mampu mengoreksi tepat 1 kesalahan bit dalam setiap blok 7 bit [2], [4].

### 2.3 Alur Penyisipan dan Ekstraksi

**Proses Penyisipan (*Embedding*):**
1. Citra watermark dikonversi menjadi citra biner ($64 \times 64$) dan diratakan menjadi aliran bit 1-D sepanjang $4.096$ bit.
2. Aliran bit dibagi per blok 4 bit dan dikodekan menggunakan Hamming Code (7,4) menjadi $7.168$ bit (pada mode *baseline* LSB murni, langkah ini dilewati).
3. Bit hasil pengkodean disisipkan secara berurutan ke *Least Significant Bit* (bit ke-0) setiap kanal warna (R, G, B) pada citra host dengan operasi `(pixel & 0xFE) | bit` untuk menghasilkan *stego-image* (disimpan dalam format *lossless* PNG).

**Proses Ekstraksi (*Extraction*):**
1. *Stego-image* (atau *stego-image* yang telah diberi serangan) dibaca kanal RGB-nya secara berurutan.
2. Bit LSB diekstraksi menggunakan operasi `pixel & 1` sebanyak panjang bit yang disisipkan.
3. Aliran bit dibagi per blok 7 bit dan didekodekan menggunakan Hamming (7,4) beserta koreksi kesalahan 1 bit per blok.
4. Empat bit data dari tiap blok disusun kembali menjadi citra biner $64 \times 64$ sebagai watermark hasil pemulihan.

### 2.4 Skenario Pengujian dan Metrik Evaluasi

Evaluasi dilakukan dengan membandingkan **LSB Murni** dan **LSB + Hamming (7,4)** menggunakan dua kelompok metrik:

1. **Imperceptibility (tanpa serangan):**
   * *Mean Squared Error* (MSE) dan *Peak Signal-to-Noise Ratio* (PSNR) dalam satuan dB:
     $$\text{PSNR} = 10 \log_{10}\left(\frac{255^2}{\text{MSE}}\right)$$
   * *Structural Similarity Index* (SSIM) pada domain luminansi untuk mengukur kemiripan struktural antara citra host dan *stego-image*.
2. **Robustness (dengan simulasi serangan):**
   * *Bit-Flip* acak pada kanal LSB dengan probabilitas $1\%$, $3\%$, dan $5\%$.
   * *Salt & Pepper noise* dengan intensitas $0,5\%$ dan $1,0\%$.
   * *Gaussian noise* dengan $\sigma = 1,0$.
   * Kompresi *lossy* JPEG dengan kualitas $Q = 90$.
   * Kualitas watermark hasil pemulihan diukur menggunakan *Bit Error Rate* (BER) dan *Normalized Correlation* (NC):
     $$\text{BER} = \frac{\text{Jumlah bit salah}}{\text{Total bit watermark}}, \quad \text{NC} = \frac{\sum w_i \hat{w}_i}{\sqrt{\sum w_i^2 \sum \hat{w}_i^2}}$$

Seluruh eksperimen diimplementasikan menggunakan bahasa Python (`numpy`, `Pillow`, dan `matplotlib`).

---

## 3. Hasil dan Pembahasan

### 3.1 Hasil Pengujian Imperceptibility

Tabel 1 merangkum perbandingan kualitas *stego-image* antara metode LSB murni dan LSB + Hamming (7,4) pada sembilan citra host.

**Tabel 1. Perbandingan Kualitas Stego-Image (Imperceptibility) pada 9 Citra Host**

| Citra Host | Resolusi (px) | LSB Kapasitas (%) | LSB PSNR (dB) | LSB SSIM | Hamming (7,4) Kapasitas (%) | Hamming (7,4) PSNR (dB) | Hamming (7,4) SSIM |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `animal-cute-fur-white.jpg` | $525 \times 350$ | 0,7430 | 72,62 | 1,000000 | 1,3003 | 70,11 | 0,999999 |
| `animal-owl-eagle-owl-wisdom-48155.jpeg` | $488 \times 350$ | 0,7994 | 72,08 | 0,999999 | 1,3989 | 69,64 | 0,999999 |
| `animal-sitting-animals-inside.jpg` | $467 \times 350$ | 0,8353 | 71,91 | 1,000000 | 1,4618 | 69,46 | 0,999999 |
| `bouquet-young-animal-ostrich-farm-cute-162172.jpeg` | $525 \times 350$ | 0,7430 | 72,47 | 0,999999 | 1,3003 | 69,95 | 0,999998 |
| `canada-geese-geese-animals-water-53531.jpeg` | $595 \times 350$ | 0,6556 | 73,06 | 0,999998 | 1,1473 | 70,69 | 0,999997 |
| `grey-crowned-crane-bird-crane-animal-45853.jpeg` | $523 \times 350$ | 0,7459 | 72,52 | 0,999999 | 1,3053 | 70,00 | 0,999999 |
| `cat-feline-furry-pet-53446.jpeg` | $526 \times 350$ | 0,7416 | 72,40 | 0,999999 | 1,2978 | 69,89 | 0,999998 |
| `chihuahua-dog-puppy-cute-39388.jpeg` | $525 \times 350$ | 0,7430 | 72,49 | 1,000000 | 1,3003 | 70,04 | 0,999999 |
| `common-redstart-phoenicurus-phoenicurus-bird-garden.jpg` | $568 \times 350$ | 0,6868 | 72,78 | 1,000000 | 1,2019 | 70,25 | 0,999999 |
| **Rata-rata** | - | **0,7437** | **72,48** | **0,999999** | **1,3015** | **70,00** | **0,999999** |

Berdasarkan Tabel 1 dan Gambar 1, penambahan bit paritas Hamming (7,4) meningkatkan rata-rata pemakaian kapasitas sebesar 75% (dari 0,74% menjadi 1,30%). Konsekuensinya, rata-rata PSNR menurun sebesar 2,48 dB dari 72,48 dB menjadi 70,00 dB. Penurunan ini tergolong sangat kecil dan seluruh *stego-image* tetap berada jauh di atas ambang batas kualitas visual yang baik ($\ge 40$ dB) dengan nilai SSIM rata-rata 0,999999. Konsisten dengan temuan Setiawati dkk. (2023) [1], citra host beresolusi lebih besar (`canada-geese`, $595 \times 350$) menghasilkan PSNR tertinggi (70,69 dB), sedangkan citra beresolusi paling kecil (`animal-sitting-animals-inside`, $467 \times 350$) menghasilkan PSNR terendah (69,46 dB).

![Perbandingan PSNR](outputs/figures/fig1_psnr_comparison.png)  
**Gambar 1.** Perbandingan nilai PSNR (dB) pada sembilan citra host antara LSB murni dan LSB + Hamming (7,4).

### 3.2 Hasil Pengujian Robustness

Tabel 2 menyajikan rata-rata nilai BER dan NC dari sembilan citra uji pada delapan skenario pengujian.

**Tabel 2. Rata-rata Perbandingan BER dan NC pada Berbagai Skenario Serangan**

| Skenario Serangan | LSB BER | LSB NC | LSB + Hamming (7,4) BER | LSB + Hamming (7,4) NC |
| :--- | :---: | :---: | :---: | :---: |
| *No Attack* | 0,0000 | 1,0000 | 0,0000 | 1,0000 |
| *Bit-Flip* 1% | 0,0083 | 0,9946 | **0,0005** | **0,9997** |
| *Bit-Flip* 3% | 0,0259 | 0,9832 | **0,0056** | **0,9964** |
| *Bit-Flip* 5% | 0,0481 | 0,9687 | **0,0210** | **0,9864** |
| *Salt & Pepper* 0,5% | 0,0039 | 0,9975 | **0,0027** | **0,9983** |
| *Salt & Pepper* 1,0% | 0,0063 | 0,9959 | **0,0056** | **0,9964** |
| *Gaussian noise* ($\sigma = 1,0$) | 0,4815 | 0,6384 | 0,4990 | 0,6246 |
| JPEG ($Q = 90$) | 0,4712 | 0,6521 | 0,4750 | 0,6489 |

![Perbandingan BER](outputs/figures/fig2_robustness_ber.png)  
**Gambar 2.** Perbandingan rata-rata *Bit Error Rate* (BER) pada delapan skenario serangan.

![Perbandingan NC](outputs/figures/fig3_robustness_nc.png)  
**Gambar 3.** Perbandingan rata-rata *Normalized Correlation* (NC) pada delapan skenario serangan.

Dari Tabel 2, Gambar 2, dan Gambar 3 terlihat tiga temuan penting:
1. **Peningkatan ketahanan signifikan pada gangguan bit acak (*Bit-Flip*):** Pada gangguan *bit-flip* 1%, Hamming (7,4) menurunkan BER dari 0,0083 menjadi 0,0005 (perbaikan sekitar 16 kali lipat) dengan NC mendekati sempurna (0,9997). Pada *bit-flip* 3% dan 5%, BER juga turun drastis masing-masing dari 0,0259 menjadi 0,0056 dan dari 0,0481 menjadi 0,0210. Secara visual pada Gambar 4, bintik kesalahan pada watermark hasil ekstraksi *bit-flip* 3% berkurang nyata dibandingkan LSB murni.
2. **Perbaikan terbatas pada *Salt & Pepper noise*:** Pada *Salt & Pepper* 1,0%, BER turun tipis dari 0,0063 menjadi 0,0056. Hal ini terjadi karena satu piksel yang terkena *Salt & Pepper* mengubah ketiga kanal warna (R, G, B) secara bersamaan menjadi 0 atau 255, sehingga menimbulkan *burst error* sebanyak 3 bit berurutan. Ketika 2 atau 3 bit dalam satu blok 7 bit rusak sekaligus, Hamming (7,4) melampaui kapasitas koreksi 1 bit per blok.
3. **Keterbatasan terhadap *Gaussian noise* dan kompresi JPEG:** Pada *Gaussian noise* ($\sigma = 1,0$) dan kompresi JPEG ($Q = 90$), kedua metode mencatat BER sekitar 0,48 dan watermark tidak lagi terbaca (Gambar 4). Pembulatan intensitas piksel pada *Gaussian noise* dan kuantisasi frekuensi pada kompresi JPEG memodifikasi hampir seluruh bit LSB secara masif, sehingga membuktikan secara empiris bahwa Hamming (7,4) pada domain spasial LSB tidak tahan terhadap kompresi *lossy* dan derau aditif global.

![Perbandingan Visual](outputs/figures/fig4_visual_comparison.png)  
**Gambar 4.** Perbandingan visual watermark hasil ekstraksi pada sampel `animal-cute-fur-white.jpg`.

---

## 4. Kesimpulan

Pengembangan metode *digital image watermarking* dengan mengombinasikan **Least Significant Bit (LSB)** dan **Hamming Code (7,4)** berhasil meningkatkan ketahanan pemulihan watermark dibandingkan metode LSB murni pada penelitian acuan Setiawati dkk. (2023). Penambahan bit paritas sebesar 75% hanya menurunkan rata-rata PSNR dari 72,48 dB menjadi 70,00 dB (SSIM 0,999999), sehingga kualitas visual *stego-image* tetap terjaga sangat baik. Pada pengujian ketahanan, Hamming (7,4) mampu menurunkan BER secara drastis pada gangguan bit acak, yakni dari 0,0083 menjadi 0,0005 (*bit-flip* 1%) dan dari 0,0259 menjadi 0,0056 (*bit-flip* 3%).

Penelitian ini juga memvalidasi keterbatasan metode secara objektif, yakni kebutuhan kapasitas penyisipan 75% lebih besar serta kerentanan terhadap *burst error*, *Gaussian noise*, dan kompresi *lossy* JPEG (BER ~0,48). Untuk penelitian selanjutnya, metode ini dapat dikembangkan dengan menambahkan teknik *bit interleaving* sebelum penyisipan untuk memecah *burst error*, atau memindahkan domain penyisipan ke domain transformasi (DWT/DCT) agar tahan terhadap kompresi JPEG serta manipulasi geometris seperti *cropping* dan *resizing*.

---

## Daftar Pustaka

[1] I. Setiawati, M. T. Hermanto, dan E. I. H. Ujianto, "Implementation Of Digital Watermarking On Images Using The Least Significant Bit Method," *International Journal of Engineering, Technology and Natural Sciences*, vol. 5, no. 1, hlm. 10–18, 2023.

[2] R. J. Mstafa dan K. M. Elleithy, "A Highly Secure Video Steganography using Hamming Code (7, 4)," dalam *Proceedings of IEEE Long Island Systems, Applications and Technology Conference (LISAT)*, Farmingdale, NY, 2014, hlm. 1–6, doi: 10.1109/LISAT.2014.6845191.

[3] S. N. V. J. D. Kosuru, A. Pradhan, K. A. Basith, R. Sonar, dan G. Swain, "Digital Image Steganography With Error Correction on Extracted Data," *IEEE Access*, vol. 11, hlm. 80945–80957, 2023, doi: 10.1109/ACCESS.2023.3300918.

[4] R. W. Hamming, "Error detecting and error correcting codes," *Bell System Technical Journal*, vol. 29, no. 2, hlm. 147–160, 1950.
