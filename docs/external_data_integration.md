# DOKUMENTASI INTEGRASI DATA EKSTERNAL

## 1. Olist Customer Reviews
Data ulasan pelanggan diperoleh dari dataset Olist. Data berjumlah 98.410 ulasan dan digunakan untuk menganalisis tingkat kepuasan pelanggan.

## 2. IBGE Regional Data
Data wilayah diperoleh dari API IBGE Brasil. Sebanyak 27 wilayah digunakan sebagai informasi pendukung analisis geografis.

## 3. Frankfurter Exchange Rates
Data nilai tukar BRL terhadap USD diperoleh dari API Frankfurter sebanyak 730 data.

## 4. Proses Integrasi
Pengambilan data dilakukan menggunakan Python dan library Requests serta Pandas. Data disimpan dalam format Apache Parquet pada lapisan Bronze, kemudian dibersihkan dan disimpan pada lapisan Silver.

## 5. Integrasi DuckDB
Data eksternal dimasukkan ke DuckDB untuk mendukung analisis ulasan pelanggan, wilayah, dan nilai tukar.

## 6. Kesimpulan
Integrasi data eksternal memperluas informasi pada Data Lake sehingga analisis e-commerce menjadi lebih lengkap dan mendukung pengambilan keputusan bisnis.