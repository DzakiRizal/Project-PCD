# Penjelasan Kode Program

Dokumen ini menjelaskan struktur, alasan pemilihan sintaks, serta fungsi-fungsi pada paket [watermarking/](watermarking/) dan dua skrip di [scripts/](scripts/).

---

## 1. Alur Kerja Antar Modul

1. [watermarking/](watermarking/): paket berisi seluruh fungsi inti, dipisah per tanggung jawab:
   * [hamming.py](watermarking/hamming.py): pengkodean dan dekoding Hamming (7,4).
   * [lsb.py](watermarking/lsb.py): konversi citra ↔ bit, penyisipan dan ekstraksi LSB.
   * [metrics.py](watermarking/metrics.py): MSE, PSNR, SSIM, BER, NC.
   * [attacks.py](watermarking/attacks.py): simulasi serangan.
   * [theory.py](watermarking/theory.py): model analitis untuk menjelaskan hasil eksperimen.
2. [scripts/run_experiments.py](scripts/run_experiments.py): memuat 9 citra host dari dataset Kaggle dan [assets/watermark.png](assets/watermark.png), menjalankan perbandingan **LSB Murni** vs **LSB + Hamming (7,4)**, lalu menyimpan hasil ke `results/*.csv`, `results/summary.json`, dan `results/samples/`.
3. [scripts/make_figures.py](scripts/make_figures.py): membaca CSV dari `results/` dan menghasilkan 6 grafik di `results/figures/`.

Kedua skrip dijalankan sebagai modul dari folder utama (`python -m scripts.run_experiments`) agar paket `watermarking` dapat diimpor tanpa mengubah `sys.path`.

---

## 2. Penjelasan [watermarking/hamming.py](watermarking/hamming.py)

### 2.1 Matriks Hamming (7,4) dan Tabel Sindrom

* **`G` (Generator Matrix $4 \times 7$):** Mengubah 4 bit data menjadi 7 bit kode (4 bit data asli di depan + 3 bit paritas di belakang). Tipe data `dtype=np.uint8` dipilih karena nilainya hanya `0` dan `1`, sehingga hemat memori dan kompatibel dengan operasi bitwise.
* **`H` (Parity-Check Matrix $3 \times 7$):** Digunakan pada tahap dekoding untuk mendeteksi posisi bit yang salah.
* **`SYNDROME_TO_POSITION`:** Array berukuran 8 yang diisi nilai awal `-1` menggunakan `np.full(8, -1, dtype=np.int8)`. Setiap kolom `H` merepresentasikan nilai biner 3-bit (`s0*4 + s1*2 + s2`) dari `1` sampai `7`. Saat dekoding, sindrom `0` memetakan ke `-1` (tidak ada error), sedangkan sindrom `1..7` langsung memetakan ke indeks kolom (0 sampai 6) yang harus diperbaiki. Teknik *lookup table* ini jauh lebih cepat daripada percabangan `if-elif`.

### 2.2 Fungsi

* **`encode(bits)`**
  * Jika jumlah bit tidak habis dibagi 4, `np.pad(...)` menambahkan padding `0` di akhir agar bisa dibentuk menjadi blok 4 bit.
  * `bits.reshape(-1, 4)`: Mengubah aliran bit 1D menjadi matriks $N \times 4$ (`-1` berarti NumPy menghitung jumlah baris secara otomatis).
  * `(blocks @ G) % 2`: Operator `@` adalah perkalian matriks, diikuti `% 2` (modulo 2) untuk aritmatika biner (XOR). Dengan vektorisasi ini, ribuan blok dikodekan sekaligus tanpa loop `for`.
  * Mengembalikan `(code_bits, original_length)` agar panjang bit asli tanpa padding tetap diketahui saat dekoding.
* **`correct(code_bits)`**
  * Memotong panjang bit menjadi kelipatan 7, lalu membentuk matriks blok $N \times 7$ dengan `.copy()` agar array asal tidak berubah.
  * `(blocks @ H.T) % 2`: Menghitung sindrom 3-bit untuk setiap blok secara paralel, lalu mengubahnya menjadi indeks `0..7` untuk dicari di `SYNDROME_TO_POSITION`.
  * `np.nonzero(position >= 0)` menemukan blok yang bermasalah, lalu `blocks[rows, position[rows]] ^= 1` membalik 1 bit yang salah (`0^1 = 1`, `1^1 = 0`).
  * Fungsi ini dipisah dari `decode` agar efek koreksi pada blok utuh dapat diuji (misalnya: blok dengan 2 error selalu salah dikoreksi menjadi 3 error).
* **`decode(code_bits, original_length)`**
  * `correct(...)[:, :4]` mengambil 4 bit data pertama dari tiap blok (membuang 3 bit paritas), lalu dipotong kembali sesuai `original_length`.

---

## 3. Penjelasan [watermarking/lsb.py](watermarking/lsb.py)

### 3.1 Konversi Citra dan Bit

* **`image_to_bits(watermark)`**
  * `convert("L")`: Mengonversi citra ke 1 kanal grayscale (8-bit, nilai `0..255`).
  * `(pixels >= 128).astype(np.uint8).ravel()` mengubah piksel menjadi biner `0` atau `1`, lalu `.ravel()` meratakan array 2D menjadi vektor 1D.
* **`bits_to_image(bits, shape)`**
  * Kebalikan dari `image_to_bits`: mengambil bit sesuai dimensi `(h, w)`, mengalikannya dengan `255`, lalu membentuk ulang citra melalui `Image.fromarray(..., mode="L")`.

### 3.2 Penyisipan dan Ekstraksi LSB

* **`embed_bits(host, bits)`**
  * `np.asarray(host.convert("RGB"), dtype=np.uint8).copy()`: Memastikan citra host bertipe RGB 3 kanal dan dapat dimodifikasi.
  * Validasi kapasitas: program langsung memberi pesan error yang jelas jika watermark melebihi jumlah nilai kanal RGB host.
  * `(flat[: bits.size] & 0xFE) | bits`: Inti algoritma LSB. Konstanta heksadesimal `0xFE` bernilai biner `11111110`. Operator `& 0xFE` menghapus bit paling kanan tanpa mengubah 7 bit lainnya, lalu operator `|` memasukkan bit watermark (`0` atau `1`) ke posisi tersebut.
* **`extract_bits(stego, count)`**
  * `flat[:count] & 1`: Operasi AND dengan `1` (`00000001`) mengambil hanya bit paling kanan dari setiap nilai kanal.

### 3.3 Pipeline Lengkap

* **`EmbedInfo`:** `dataclass` (beku/`frozen`) yang menyimpan `shape`, `use_hamming`, `data_bits`, dan `embedded_bits`. Informasi ini dibutuhkan ekstraktor agar tahu berapa bit yang harus dibaca dan apakah perlu dekoding Hamming. Dibanding `dict`, `dataclass` mencegah salah ketik nama kunci.
* **`embed(host, watermark, use_hamming=True)`:** Menggabungkan konversi bit, pengkodean Hamming opsional (`True` untuk metode usulan, `False` untuk *baseline* LSB murni), dan penyisipan LSB. Mengembalikan `(stego_image, info)`.
* **`extract(stego, info)`:** Membaca LSB sepanjang `info.embedded_bits`, mendekode Hamming jika `info.use_hamming`, lalu merekonstruksi citra watermark.

---

## 4. Penjelasan [watermarking/metrics.py](watermarking/metrics.py)

* **`mse` dan `psnr`:** Citra dikonversi ke `dtype=np.float64` sebelum pengurangan. Hal ini wajib karena pada `uint8` (`0..255`), pengurangan nilai kecil dengan nilai besar menyebabkan *underflow* (misal `10 - 12` menjadi `254`).
* **`ssim`:** SSIM standar (Wang dkk., 2004) pada kanal luminansi dengan jendela Gaussian $11 \times 11$, $\sigma = 1{,}5$:
  $\frac{(2\mu_a\mu_b + c_1)(2\sigma_{ab} + c_2)}{(\mu_a^2 + \mu_b^2 + c_1)(\sigma_a^2 + \sigma_b^2 + c_2)}$ dengan $c_1 = (0{,}01 \times 255)^2$ dan $c_2 = (0{,}03 \times 255)^2$, dihitung per jendela lalu dirata-ratakan. Filter Gaussian diimplementasikan secara *separable* (baris lalu kolom dengan `np.convolve`) agar tidak memerlukan pustaka tambahan seperti `scikit-image`.
* **`ber`:** Rata-rata ketidakcocokan bit, dari `0.0` (sempurna) hingga `1.0`. Nilai sekitar `0.5` berarti watermark setara tebakan acak.
* **`nc`:** *Normalized Correlation* antara bit asli dan hasil pemulihan; `1.0` berarti korelasi sempurna.

---

## 5. Penjelasan [watermarking/attacks.py](watermarking/attacks.py)

* Seluruh serangan acak memakai `np.random.default_rng(seed)` agar pola gangguan bersifat deterministik (*reproducible*), sehingga perbandingan LSB Murni dan LSB + Hamming (7,4) adil dan konsisten.
* **`bit_flip(image, prob, seed)`:** Membuat mask biner acak dengan probabilitas `prob`, lalu membalik LSB kanal RGB menggunakan `rgb ^ mask`. Ini model kanal biner simetris (error bit acak independen).
* **`salt_and_pepper(image, amount, seed)`:** Memilih sebagian piksel secara acak untuk diubah ketiga kanalnya menjadi `0` (*pepper*) atau `255` (*salt*). Karena satu piksel merusak 3 bit berurutan, error-nya cenderung menumpuk dalam satu blok Hamming.
* **`gaussian_noise(image, sigma, seed)`:** Menambahkan derau $\mathcal{N}(0, \sigma^2)$, membulatkan dengan `np.round`, dan membatasi nilai ke `0..255` dengan `np.clip`.
* **`jpeg(image, quality)`:** Menggunakan `BytesIO()` untuk mengompresi dan membuka ulang gambar JPEG di memori, sehingga tidak membuat file sementara di disk.

---

## 6. Penjelasan [watermarking/theory.py](watermarking/theory.py)

Modul ini berisi model matematis yang dipakai untuk menjelaskan hasil eksperimen, bukan hanya melaporkannya.

* **`expected_psnr(embedded_bits, channel_values)`:** Pada LSB, setiap nilai kanal yang disisipi berubah sebesar 1 dengan peluang 1/2, sehingga $\text{MSE} = B / (2V)$. Dipakai untuk memvalidasi PSNR hasil eksperimen.
* **`hamming_ber(p)`:** BER setelah dekoding Hamming (7,4) jika setiap bit terbalik dengan peluang `p`. Dihitung tepat dengan mencoba seluruh $2^7 = 128$ pola error (karena kode linear, hasilnya tidak bergantung pada data). Hasilnya setara rumus $9p^2q^5 + 19p^3q^4 + 16p^4q^3 + 12p^5q^2 + 7p^6q + p^7$.
* **`block_failure_prob(p)`:** Peluang satu blok 7 bit berisi ≥ 2 error, yaitu di luar kemampuan koreksi.
* **`crossover_p()` dan `max_tolerable_p(target)`:** Dicari dengan metode bagi dua (*bisection*). `crossover_p` adalah titik $p^*$ di atas mana Hamming justru lebih buruk daripada tanpa pengkodean; `max_tolerable_p` adalah derau terbesar yang masih menjaga BER di bawah target.
* **`gaussian_lsb_flip_prob(sigma)`:** Peluang LSB terbalik oleh derau Gaussian, yaitu peluang derau terbulatkan bernilai ganjil, dihitung dari fungsi distribusi kumulatif normal (`math.erf`).

---

## 7. Penjelasan [scripts/run_experiments.py](scripts/run_experiments.py)

* **`REFERENCE_SETUP`:** Daftar 9 citra host beserta resolusi, ukuran label (50×50, 80×80, 124×124), dan PSNR yang dilaporkan Tabel 1 Setiawati dkk. (2023). Host di-*resize* ke resolusi tersebut agar pengaturannya sama dengan penelitian acuan.
* **`make_label(size)`:** Logo [assets/watermark.png](assets/watermark.png) dikonversi ke grayscale, di-resize dengan `Image.Resampling.LANCZOS` (menjaga ketajaman garis tipis logo), lalu dibinerisasi dengan ambang `>= 200` agar logo berwarna cerah (seperti biru logo UNS) tidak hilang saat diubah ke hitam-putih.
* **`load_hosts()`:** Memuat dan me-resize host. Setiap host diberi `seed_offset` berbeda: karena penyisipan berurutan dari piksel pertama, memakai seed yang sama untuk semua host akan menghasilkan pola error yang identik pada bit-bit watermark di semua citra.
* **`ATTACKS`:** `dict` berisi nama serangan → fungsi `lambda`, sehingga semua skenario dijalankan dalam satu loop yang seragam. Serangan acak diulang dengan 5 seed; LSB dan LSB + Hamming menerima pola serangan yang sama sehingga dapat dibandingkan berpasangan.
* **Fungsi eksperimen:** `imperceptibility`, `robustness`, `robustness_summary`, `bitflip_sweep` (13 nilai `p` × 30 seed untuk membandingkan teori dan empiris), `block_errors` (distribusi error per blok salt & pepper vs error acak), dan `gaussian`. Setiap fungsi mengembalikan list `dict` yang ditulis ke CSV dengan `csv.DictWriter`.
* **`save_samples()`:** Menyimpan contoh visual untuk satu citra host (seed pertama) ke `results/samples/`: citra host asli (`host.png`), stego-image tiap metode (`stego_*.png`), stego-image setelah serangan (`attacked_*.png`), serta label asli dan label hasil ekstraksi. Semua disimpan dalam format PNG (lossless) agar bit LSB tidak berubah saat disimpan.
* **`summarize()`:** Merangkum rata-rata ± simpangan baku dan besaran teoretis (titik potong, toleransi derau) ke `summary.json`.

---

## 8. Penjelasan [scripts/make_figures.py](scripts/make_figures.py)

* **`matplotlib.use("Agg")`:** Backend non-interaktif sehingga grafik langsung disimpan sebagai PNG tanpa membuka jendela GUI.
* **`style()`:** Gaya grafik untuk naskah format IEEE: font Times New Roman 8 pt, lebar satu kolom 3,5 inci, resolusi 600 DPI, dengan palet `#475569` (LSB Murni) dan `#0F766E` (LSB + Hamming 7,4).
* **`fig_block_diagram()`:** Diagram alur penyisipan dan ekstraksi, digambar dengan `FancyBboxPatch` dan `FancyArrowPatch`.
* **`fig_psnr()`:** Grafik batang horizontal PSNR per citra: nilai penelitian acuan, replikasi LSB, dan LSB + Hamming.
* **`fig_host_images()`:** Grid 2 × 3 citra host sebelum dan sesudah penyisipan: host asli, stego-image LSB dan LSB + Hamming beserta PSNR-nya, peta piksel yang berubah (dihitung dengan `np.any(host != stego, axis=2)`), serta stego-image setelah salt & pepper dan JPEG beserta BER watermark hasil ekstraksinya.
* **`fig_visual()`:** Grid 2 × 5 watermark asli dan hasil ekstraksi pada beberapa serangan. Parameter `interpolation="nearest"` wajib pada `imshow()` agar piksel biner tampil tajam.
* **`fig_ber_curve()`:** Kurva BER terhadap probabilitas bit-flip pada skala log, membandingkan teori (garis) dan empiris (penanda), beserta titik potong $p^*$.
* **`fig_block_errors()`:** Proporsi blok dengan ≥ 2 error untuk salt & pepper dibanding error acak dan model teoretis.
* Angka desimal pada grafik ditulis dengan koma (`replace(".", ",")`) sesuai kaidah bahasa Indonesia.
