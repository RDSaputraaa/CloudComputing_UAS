# Daftar Tugas Tim — CloudComputing_UAS

Dokumen ini merinci pembagian 4 tugas proyek UAS agar seluruh anggota tim dapat bekerja paralel tanpa saling menimpa pekerjaan satu sama lain.

---

## ✅ Tugas 1 — `msultanchaniago` (Selesai)

**Ruang Lingkup:** Service `vote`, konfigurasi environment dasar, unit test `vote`, dan dokumentasi proyek.

Yang sudah dikerjakan:
- Memperbarui [vote/app.py](vote/app.py) dengan dukungan environment variable (`VOTE_TITLE`, `OPTION_A`, `OPTION_B`, `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB`), validasi pilihan (`a`/`b`), penanganan error Redis (`503`), endpoint `GET /health`, dan `GET /api/config`.
- Memperbarui tampilan UI di [vote/templates/index.html](vote/templates/index.html) dan [vote/static/stylesheets/style.css](vote/static/stylesheets/style.css) agar responsif, bertema *Cloud Computing Poll*, dan bebas ketergantungan script HTTP eksternal.
- Menambahkan unit test di [vote/tests/test_app.py](vote/tests/test_app.py) menggunakan `unittest` dan `unittest.mock`.
- Menambahkan [.env.example](.env.example) dan menyesuaikan konfigurasi `vote` pada [docker-compose.yml](docker-compose.yml) (env vars + healthcheck `/health`).
- Menyusun dokumentasi proyek & pembagian tugas di [README.md](README.md) dan `TASKS.md`.

---

## ⏳ Tugas 2 — Rekan 1: Sinkronisasi & Peningkatan Service `result` dan `worker`

**Target Berkas:**
- `result/server.js`
- `result/views/index.html`
- `result/views/app.js`
- `result/views/stylesheets/style.css`
- `worker/Program.cs`
- `docker-compose.yml` (env untuk `result` dan `worker`)

**Checklist Pekerjaan:**
1. **Perbaiki bug & sinkronkan tema di `result`:**
   - Tambahkan `path = require('path')` di `result/server.js` (saat ini baris `path.resolve(...)` belum mengimpor modul `path`).
   - Baca `VOTE_TITLE`, `OPTION_A`, `OPTION_B`, dan `DATABASE_URL` / `POSTGRES_*` dari environment variable (jangan hardcode `"Cats"` dan `"Dogs"` di `result/views/index.html`).
   - Tambahkan endpoint `GET /health` (cek koneksi PostgreSQL) dan `GET /api/results` (mengembalikan JSON jumlah suara & persentase).
   - Perbarui tampilan `result/views/index.html` dan `result/views/stylesheets/style.css` agar selaras dengan tema `vote`.
2. **Konfigurasi dinamis di `worker/Program.cs`:**
   - Baca host/user/password/database PostgreSQL dan host Redis dari environment variable (fallback ke default `db`/`postgres`/`redis`).
   - Tambahkan penanganan `SIGTERM` / `SIGINT` agar worker melakukan graceful shutdown saat container dihentikan.
3. **Verifikasi:**
   - Uji `node --check result/server.js` dan jalankan stack dengan `docker compose up --build` untuk memastikan vote yang dikirim dari `vote` tampil real-time di `result` dengan label `OPTION_A` / `OPTION_B`.

---

## ⏳ Tugas 3 — Rekan 2: Nginx Reverse Proxy, Resource Limits, & Container Hardening

**Target Berkas:**
- `nginx/nginx.conf` (baru)
- `nginx/Dockerfile` (opsional jika custom image)
- `docker-compose.yml`
- `docker-stack.yml`
- `docker-compose.images.yml`

**Checklist Pekerjaan:**
1. **Tambahkan Reverse Proxy Nginx:**
   - Buat `nginx/nginx.conf` agar seluruh aplikasi dapat diakses melalui satu pintu (port `80`):
     - `/` → diteruskan ke service `vote:80`
     - `/result` (atau `/results`) dan `/socket.io/` → diteruskan ke service `result:80` (pastikan dukungan WebSocket `Upgrade` & `Connection` header aktif untuk Socket.IO).
   - Daftarkan service `nginx` pada `docker-compose.yml` di network `front-tier`.
2. **Healthcheck, Restart Policy, & Resource Limits:**
   - Tambahkan `healthcheck` untuk service `result` di `docker-compose.yml`.
   - Terapkan `restart: unless-stopped` dan batasan resource (`deploy.resources.limits` / `cpus` & `memory`) untuk tiap service di `docker-compose.yml` dan `docker-stack.yml`.
   - Sinkronkan environment variable `.env` untuk `db` (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`) di `docker-compose.yml`.
3. **Verifikasi:**
   - Jalankan `docker compose config` untuk memastikan sintaks Compose valid tanpa error, lalu uji akses `http://localhost/` dan `http://localhost/result`.

---

## ⏳ Tugas 4 — Rekan 3: Kubernetes Production Manifests & CI/CD Pipeline

**Target Berkas:**
- `k8s-specifications/*`
- `.github/workflows/ci-test.yaml` (baru)
- `.github/workflows/call-docker-build-*.yaml`

**Checklist Pekerjaan:**
1. **Lengkapi Manifest Kubernetes (`k8s-specifications/`):**
   - Buat `configmap.yaml` (untuk `VOTE_TITLE`, `OPTION_A`, `OPTION_B`, `REDIS_HOST`) dan `secret.yaml` (untuk kredensial PostgreSQL, menggantikan nilai plaintext di `db-deployment.yaml`).
   - Tambahkan `livenessProbe`, `readinessProbe`, dan `resources` (`requests` & `limits`) pada `vote-deployment.yaml`, `result-deployment.yaml`, `worker-deployment.yaml`, `redis-deployment.yaml`, dan `db-deployment.yaml`.
   - Tambahkan `hpa.yaml` (`HorizontalPodAutoscaler`) untuk `vote` dan `worker`, serta `ingress.yaml` untuk routing `/` (`vote`) dan `/result` (`result`).
   - Sesuaikan image container di manifest dengan registry tim (misal `ghcr.io/rdsaputraaa/...`).
2. **Perbaiki & Tambah CI/CD GitHub Actions (`.github/workflows/`):**
   - Buat workflow `ci-test.yaml` yang otomatis berjalan pada `push` dan `pull_request` ke `main` untuk:
     - Menjalankan unit test Python (`python -m unittest discover -s vote/tests -v`).
     - Memvalidasi sintaks Node.js (`node --check result/server.js`).
     - Memvalidasi sintaks `docker compose config` dan file YAML Kubernetes.
   - Sesuaikan `.github/workflows/call-docker-build-vote.yaml`, `call-docker-build-result.yaml`, dan `call-docker-build-worker.yaml` agar target `image-names` mengarah ke GHCR milik repositori ini (`ghcr.io/rdsaputraaa/cloudcomputing_uas-*`), bukan `dockersamples`.
3. **Verifikasi:**
   - Pastikan seluruh workflow CI lulus di GitHub Actions pada branch `main` / Pull Request.
