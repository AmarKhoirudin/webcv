# CV Builder (FigCraft + Python)

Generator CV 2 halaman A4 (Bahasa Inggris & Bahasa Indonesia) dengan 3 varian profil (`ats`, `hrd`, `startup`) yang langsung menggambar frame di FigCraft dan meng-export PDF 2 halaman + PNG preview.

## Struktur File

- `cv.json`: Single source of truth untuk seluruh data CV (EN & ID) dan 3 varian ringkasan profil.
- `build_cv.py`: Script Python (stdlib murni, tanpa dependency eksternal) untuk render ke FigCraft dan export ke `out/`.
- `profile.jpg`: Foto profil yang dipakai di header CV.
- `out/`: Hasil export PDF 2 halaman (`CV_Amar_Khoirudin_<EN|ID>_<variant>.pdf`) dan PNG preview (`*_p1.png`, `*_p2.png`).

## Prasyarat

1. Binary `figcraft` dan `figcraft-cli` sudah ter-build di `/Users/amarkhoirudin/Kantor/belajar/figcraft/target/release/`.
   Jika belum ada `figcraft-cli`, build dulu sekali:
   ```bash
   cargo build --release --manifest-path /Users/amarkhoirudin/Kantor/belajar/figcraft/Cargo.toml -p figcraft-cli
   ```
2. Jalankan aplikasi FigCraft dengan control port `47800`:
   ```bash
   /Users/amarkhoirudin/Kantor/belajar/figcraft/target/release/figcraft --control 47800
   ```

## Cara Build CV

Jalankan dari root folder `desain/`:

```bash
# Render EN dan ID sekaligus (varian ATS)
python3 cv/build_cv.py --lang all --variant ats

# Render Bahasa Inggris saja (varian HRD)
python3 cv/build_cv.py --lang en --variant hrd

# Render Bahasa Indonesia saja (varian Startup)
python3 cv/build_cv.py --lang id --variant startup
```

### Opsi CLI

- `--lang`: `en`, `id`, atau `all` (default: `en`)
- `--variant`: `ats`, `hrd`, atau `startup` (default: `ats`)
- `--port`: port control FigCraft (default: `47800`)
- `--cli`: path ke binary `figcraft-cli` (otomatis cek `PATH`, fallback ke `/Users/amarkhoirudin/Kantor/belajar/figcraft/target/release/figcraft-cli`)
- `--data`: path ke file JSON (default: `cv/cv.json`)

## Cara Update Konten & Foto

1. **Edit teks / pengalaman / angka metrik:** buka `cv.json` (jangan lupa ganti placeholder `[~X]` dengan angka nyata sebelum mengirim PDF).
2. **Ganti foto profil:** timpa file `cv/profile.jpg` (disarankan rasio kotak 1:1 dengan latar netral).
3. **Build ulang:** jalankan `python3 cv/build_cv.py --lang all --variant ats`. Frame lama dengan nama yang sama di FigCraft otomatis diganti tanpa duplikat, dan PDF 2 halaman di `cv/out/` langsung diperbarui.

## Troubleshooting Singkat

- **`Connection refused` ke `127.0.0.1:47800`**: FigCraft belum jalan atau dibuka tanpa flag `--control 47800`. Jalankan ulang FigCraft dengan perintah di bagian Prasyarat.
- **MCP server di Antigravity stuck di `Refreshing...`**: cek apakah FigCraft sedang aktif di port `47800`, lalu jalankan `Cmd + Shift + P` -> `Developer: Reload Window` di Antigravity.
- **PDF terpisah jadi `p1.pdf` dan `p2.pdf`**: penggabungan otomatis memakai tool bawaan macOS (`/System/Library/Automator/Combine PDF Pages.action/Contents/MacOS/join`). Jika dijalankan di OS lain, gabungkan `p1.pdf` + `p2.pdf` secara manual.

