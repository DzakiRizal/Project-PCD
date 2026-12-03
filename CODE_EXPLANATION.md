# Penjelasan Kode Program

Dokumen ini menjelaskan struktur, alasan pemilihan sintaks, serta fungsi-fungsi yang ada pada tiga skrip utama proyek: [watermark_lab.py](watermark_lab.py), [run_experiments.py](run_experiments.py), dan [generate_figures.py](generate_figures.py).

---

## 1. Alur Kerja Antar Skrip

1. [watermark_lab.py](watermark_lab.py): Berisi seluruh fungsi inti (pengkodean Hamming (7,4), penyisipan/ekstraksi LSB, metrik evaluasi, dan simulasi serangan).
2. [run_experiments.py](run_experiments.py): Mengimpor `watermark_lab` sebagai `wl`, memuat 9 citra host dari dataset Kaggle dan `watermark.png`, menjalankan perbandingan **LSB Murni** vs **LSB + Hamming (7,4)**, lalu menyimpan hasilnya ke `outputs/*.csv` dan `outputs/samples/`.
3. [generate_figures.py](generate_figures.py): Membaca CSV dan gambar sampel dari `outputs/`, lalu menghasilkan 4 grafik 300 DPI di `outputs/figures/`.

---

## 2. Penjelasan [watermark_lab.py](watermark_lab.py)

### 2.1 Matriks Hamming (7,4) dan Tabel Sindrom

* **`_G` (Generator Matrix $4 \times 7$):** Digunakan untuk mengubah 4 bit data menjadi 7 bit kode (4 bit data asli di depan + 3 bit paritas di belakang). Tipe data `dtype=np.uint8` dipilih karena nilainya hanya `0` dan `1`, sehingga hemat memori dan kompatibel dengan operasi bitwise.
* **`_H` (Parity-Check Matrix $3 \times 7$):** Digunakan pada tahap dekoding untuk mendeteksi posisi bit yang salah.
* **`_SYNDROME_TO_POS`:** Array berukuran 8 yang diisi nilai awal `-1` menggunakan `np.full(8, -1, dtype=np.int8)`. Setiap kolom `_H` merepresentasikan nilai biner 3-bit (`s0*4 + s1*2 + s2`) dari `1` sampai `7`. Saat dekoding, sindrom `0` memetakan ke `-1` (tidak ada error), sedangkan sindrom `1..7` langsung memetakan ke indeks kolom (0 sampai 6) yang harus diperbaiki. Teknik *lookup table* ini jauh lebih cepat daripada percabangan `if-elif`.

### 2.2 Konversi Citra dan Bit

* **`image_to_bits(img, mode="1")`**
  * `img.convert("L")`: Mengonversi citra ke 1 kanal grayscale (8-bit, nilai `0..255`).
  * Pada `mode="1"`, ekspresi `(arr >= 128).astype(np.uint8).ravel()` mengubah piksel menjadi biner `0` atau `1`, lalu `.ravel()` meratakan array 2D menjadi vektor 1D tanpa membuat salinan memori jika tidak diperlukan.
  * Pada `mode="L"`, `np.unpackbits(...)` memecah setiap byte (8 bit) menjadi 8 elemen bit terpisah.
* **`bits_to_image(bits, shape, mode="1")`**
  * Kebalikan dari `image_to_bits`: mengambil sejumlah bit sesuai dimensi `(h, w)`, mengalikannya dengan `255` untuk citra biner (`mode="1"`), atau menggabungkan kembali per 8 bit dengan `np.packbits` (`mode="L"`), lalu membentuk ulang citra melalui `Image.fromarray(..., mode="L")`.

### 2.3 Pengkodean dan Dekoding Hamming (7,4)

* **`hamming74_encode(bits)`**
  * `rem = orig_len % 4`: Jika jumlah bit tidak habis dibagi 4, `np.pad(bits, (0, 4 - rem), constant_values=0)` menambahkan padding `0` di akhir agar bisa dibentuk menjadi blok 4 bit.
  * `blocks = bits.reshape(-1, 4)`: Mengubah aliran bit 1D menjadi matriks berbaris $N$ dan 4 kolom (`-1` berarti NumPy menghitung jumlah baris secara otomatis).
  * `encoded = (blocks @ _G) % 2`: Operator `@` adalah perkalian matriks di Python/NumPy, diikuti `% 2` (modulo 2) untuk operasi aritmatika biner (XOR). Dengan cara vektorisasi ini, ribuan blok dikodekan sekaligus tanpa loop `for`.
  * Mengembalikan `(encoded_bits, orig_len)` agar panjang bit asli tanpa padding tetap diketahui saat dekoding.
* **`hamming74_decode(encoded_bits, original_len)`**
  * `usable = (encoded_bits.size // 7) * 7`: Memastikan panjang bit yang diproses merupakan kelipatan 7, lalu membentuk matriks `blocks` berukuran $N \times 7$ dengan `.copy()` agar tidak mengubah array asal.
  * `syndromes = (blocks @ _H.T) % 2`: Menghitung sindrom 3-bit untuk setiap baris blok secara paralel.
  * `syn_idx = syndromes[:, 0] * 4 + syndromes[:, 1] * 2 + syndromes[:, 2]`: Mengubah 3 bit sindrom menjadi indeks desimal `0..7`.
  * `err_pos = _SYNDROME_TO_POS[syn_idx]`: Mengambil posisi bit error untuk setiap baris.
  * `if np.any(has_err)`: Menggunakan *boolean indexing* (`err_pos >= 0`) dan `np.nonzero` untuk menemukan baris yang bermasalah, lalu membalik 1 bit yang salah dengan operasi XOR `blocks[row_idx, err_pos[has_err]] ^= 1` (`0^1 = 1`, `1^1 = 0`).
  * `blocks[:, :4].ravel()[:original_len]`: Mengambil 4 bit data pertama dari tiap blok (membuang 3 bit paritas) dan memotong kembali sesuai `original_len`.

### 2.4 Penyisipan dan Ekstraksi LSB

* **`embed_lsb(host_img, bits)`**
  * `np.asarray(host_img.convert("RGB"), dtype=np.uint8).copy()`: Memastikan citra host bertipe RGB 3 kanal dan dapat dimodifikasi (`.copy()`).
  * `if bits.size > flat.size`: Validasi kapasitas agar program langsung memberi pesan error yang jelas jika ukuran watermark melebihi jumlah nilai kanal RGB host.
  * `flat[: bits.size] = (flat[: bits.size] & 0xFE) | bits.astype(np.uint8)`: Inti algoritma LSB. Konstanta heksadesimal `0xFE` bernilai biner `11111110`. Operator `& 0xFE` menghapus bit paling kanan (mengubahnya jadi `0`) tanpa mengubah 7 bit lainnya, lalu operator `|` memasukkan bit watermark (`0` atau `1`) ke posisi bit paling kanan tersebut.
* **`extract_lsb(stego_img, num_bits)`**
  * `(flat[:num_bits] & 1)`: Operasi bitwise AND dengan `1` (`00000001`) mengekstrak hanya bit paling kanan dari setiap kanal piksel sebanyak `num_bits`.

### 2.5 Pipeline Lengkap

* **`embed_watermark(host_img, watermark_img, use_hamming=True, wm_mode="1")`**
  * Menggabungkan konversi bit, pengkodean Hamming opsional (`use_hamming=True` untuk metode usulan, `False` untuk *baseline* LSB murni), dan penyisipan LSB.
  * Mengembalikan `(stego_img, meta)` di mana `meta` menyimpan `wm_shape`, `wm_mode`, `use_hamming`, `orig_bits`, dan `embedded_bits` agar proses ekstraksi mengetahui konfigurasi yang tepat.
* **`extract_watermark(stego_img, meta)`**
  * Mengekstrak bit LSB sepanjang `meta["embedded_bits"]`, melakukan dekoding Hamming jika `meta["use_hamming"]` bernilai `True`, lalu merekonstruksi citra watermark.

### 2.6 Metrik Evaluasi

* **`compute_mse` dan `compute_psnr`:** Citra dikonversi ke `dtype=np.float64` sebelum pengurangan `(a - b) ** 2`. Hal ini wajib dilakukan karena pada `uint8` (`0..255`), pengurangan nilai yang lebih kecil dengan lebih besar akan menyebabkan *underflow* (misal `10 - 12` menjadi `254`).
* **`compute_ssim`:** Menghitung SSIM global pada kanal luminansi (`"L"`) menggunakan rumus standar $\frac{(2\mu_a\mu_b + c_1)(2\sigma_{ab} + c_2)}{(\mu_a^2 + \mu_b^2 + c_1)(\sigma_a^2 + \sigma_b^2 + c_2)}$ dengan konstanta $c_1 = (0{,}01 \times 255)^2$ dan $c_2 = (0{,}03 \times 255)^2$. Implementasi manual ini dipilih agar tidak memerlukan pustaka tambahan seperti `scikit-image`.
* **`compute_ber`:** Menghitung rata-rata ketidakcocokan bit `np.mean(orig != rec)` dalam rentang `0.0` (sempurna) hingga `1.0`.
* **`compute_nc`:** Menghitung *Normalized Correlation* antara vektor bit asli dan hasil pemulihan; nilai `1.0` berarti korelasi sempurna.

### 2.7 Simulasi Serangan (*Attacks*)

* Seluruh fungsi serangan acak memakai `np.random.default_rng(seed)` dengan `seed=42`. Tujuannya agar pola gangguan acak bersifat deterministik (*reproducible*), sehingga perbandingan antara LSB Murni dan LSB + Hamming (7,4) adil dan konsisten.
* **`attack_lsb_bit_flip(stego_img, prob, seed)`:** Membuat mask biner acak dengan probabilitas `prob`, lalu membalik LSB kanal RGB menggunakan `rgb ^ mask`.
* **`attack_salt_and_pepper(stego_img, amount, seed)`:** Memilih sebagian piksel secara acak untuk diubah ketiga kanalnya menjadi `0` (*pepper*, hitam) atau `255` (*salt*, putih).
* **`attack_gaussian_noise(stego_img, sigma, seed)`:** Menambahkan derau distribusi normal $\mathcal{N}(0, \sigma^2)$, membulatkan dengan `np.round`, dan membatasi rentang nilai piksel ke `0..255` dengan `np.clip`.
* **`attack_jpeg_compression(stego_img, quality)`:** Menggunakan `BytesIO()` untuk mengompresi dan membuka ulang gambar berformat JPEG di memori RAM, sehingga tidak mengotori disk dengan file sementara.

---

## 3. Penjelasan [run_experiments.py](run_experiments.py)

* **`DATASET_DIR` & `HOST_FILES`:** Menggunakan `pathlib.Path` agar jalur file kompatibel lintas sistem operasi (Windows/Linux) dan mendaftarkan 9 nama file citra host dari Kaggle yang sesuai dengan penelitian acuan Setiawati dkk. (2023).
* **`load_or_create_watermark(path, size=(64, 64))`:**
  * Jika `watermark.png` ada di folder utama, gambar dikonversi ke grayscale, di-resize dengan `Image.Resampling.LANCZOS` (menjaga ketajaman garis tipis pada logo), lalu dibinerisasi dengan ambang batas `>= 200` agar logo berwarna cerah (seperti biru logo UNS) tidak hilang saat diubah ke hitam-putih, kemudian disimpan ke `outputs/watermark_64x64.png`.
  * Jika `watermark.png` tidak ada, fungsi menggambar logo uji geometris otomatis menggunakan `ImageDraw`.
* **`main()`:**
  * Membuat daftar 8 skenario `attacks` dalam bentuk pasangan `(nama_serangan, fungsi_lambda)` agar seluruh skenario dapat dijalankan dalam satu loop yang seragam.
  * Menguji kedua metode (`"LSB"` dan `"LSB+Hamming74"`) pada setiap citra host.
  * Menyimpan sampel visual hanya untuk citra pertama (`if idx == 0`) agar folder `outputs/samples/` tetap ringkas.
  * Menulis hasil per gambar ke `imperceptibility_results.csv` dan `robustness_results.csv` menggunakan `csv.DictWriter`, lalu mencetak ringkasan rata-rata ke terminal.

---

## 4. Penjelasan [generate_figures.py](generate_figures.py)

* **`os.environ.setdefault("MPLCONFIGDIR", ...)` & `matplotlib.use("Agg")`:** Mengarahkan direktori cache Matplotlib ke folder lokal yang dapat ditulis dan mengaktifkan backend non-interaktif `Agg` sehingga grafik dapat disimpan langsung sebagai PNG tanpa membuka jendela GUI.
* **`SHORT_IMAGE_LABELS`:** Memetakan nama file dataset yang panjang menjadi label pendek agar sumbu-X pada grafik tidak bertumpuk.
* **`setup_plot_style()`:** Mengatur gaya visual global Matplotlib (font sans-serif, grid tipis `#E2E8F0`, latar putih bersih) dan memakai palet kontras `#475569` (LSB Murni) vs `#0F766E` (LSB + Hamming 7,4).
* **`plot_psnr_comparison()`:** Membuat grafik batang berkelompok (*grouped bar chart*) untuk PSNR 9 citra host dengan label nilai di atas tiap batang (`ax.annotate`).
* **`plot_robustness_metric()`:** Fungsi generik yang dipakai ulang untuk membuat grafik **BER** (`fig2_robustness_ber.png`) dan **NC** (`fig3_robustness_nc.png`) dengan mengagregasi nilai rata-rata dari `robustness_results.csv`.
* **`plot_visual_comparison()`:** Menyusun grid 2 baris $\times$ 5 kolom (`plt.subplots(2, 5)`) untuk menampilkan perbandingan visual watermark asli dan hasil ekstraksi pada 4 skenario. Parameter `interpolation="nearest"` wajib digunakan pada `imshow()` agar piksel biner `64×64` tampil tajam dan tidak buram.
