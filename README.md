# CloudComputing_UAS — Aplikasi Voting Terdistribusi

Proyek UAS Cloud Computing berbasis arsitektur microservices tercontainerisasi (adaptasi dari Docker `example-voting-app`) menggunakan **Python (Flask)**, **Redis**, **.NET**, **PostgreSQL**, **Node.js (Express + Socket.IO)**, **Docker Compose / Swarm**, dan **Kubernetes**.

## Arsitektur Sistem

![Architecture diagram](architecture.excalidraw.png)

1. **`vote` (Python / Flask)** — Frontend & API polling (`http://localhost:8080`). Menyediakan halaman voting, endpoint `GET /health`, dan `GET /api/config`, lalu mengirim suara ke antrean Redis.
2. **`redis` (Redis Alpine)** — Message queue sementara (`votes`) yang menampung suara masuk.
3. **`worker` (.NET 7)** — Background worker yang mengambil suara dari Redis dan menyimpannya secara persisten ke PostgreSQL.
4. **`db` (PostgreSQL 15 Alpine)** — Penyimpanan relasional dengan Docker volume (`db-data`).
5. **`result` (Node.js + Socket.IO)** — Dashboard hasil voting real-time (`http://localhost:8081`).

## Cara Menjalankan

### 1. Menggunakan Docker Compose (Lokal)

Salin berkas konfigurasi environment terlebih dahulu (opsional, karena `docker-compose.yml` memiliki nilai default):

```shell
cp .env.example .env
docker compose up --build
```

- Aplikasi **Vote**: [http://localhost:8080](http://localhost:8080)
- Healthcheck **Vote**: [http://localhost:8080/health](http://localhost:8080/health)
- Config API **Vote**: [http://localhost:8080/api/config](http://localhost:8080/api/config)
- Aplikasi **Result**: [http://localhost:8081](http://localhost:8081)

Untuk mengisi data suara awal (seed):

```shell
docker compose --profile seed up -d
```

### 2. Menjalankan Unit Test Service `vote`

```shell
cd vote
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

### 3. Menggunakan Docker Swarm

```shell
docker swarm init
docker stack deploy --compose-file docker-stack.yml vote
```

### 4. Menggunakan Kubernetes

```shell
kubectl create -f k8s-specifications/
```

- Service `vote` tersedia pada NodePort `31000`
- Service `result` tersedia pada NodePort `31001`

Untuk menghapus resource Kubernetes:

```shell
kubectl delete -f k8s-specifications/
```

---

## Pembagian Tugas Tim (4 Anggota)

Detail teknis, target berkas, dan kriteria selesai untuk 3 tugas rekan tim ada di [TASKS.md](TASKS.md).

| No | Anggota / PIC | Fokus Tugas | Status |
| --- | --- | --- | --- |
| 1 | `msultanchaniago` | Kustomisasi & peningkatan service `vote` (env config, validasi input, `/health`, `/api/config`, UI modern, unit test), `.env.example`, `docker-compose.yml` (bagian `vote`), serta dokumentasi tim (`README.md`, `TASKS.md`). | ✅ Selesai |
| 2 | Rekan 1 | Sinkronisasi & peningkatan service `result` dan `worker` (`OPTION_A`/`OPTION_B` dinamis, fix bug `path` di `result/server.js`, `/health` & `/api/results`, env config & graceful shutdown di `worker/Program.cs`). | ⏳ Tersedia |
| 3 | Rekan 2 | Reverse Proxy **Nginx** (`/` → `vote`, `/result` & `/socket.io` → `result`), container hardening, healthcheck service `result`, dan resource limits di `docker-compose.yml` & `docker-stack.yml`. | ⏳ Tersedia |
| 4 | Rekan 3 | Kubernetes Production Manifests (`ConfigMap`, `Secret`, probes, `resources`, `HPA`, `Ingress`) di `k8s-specifications/` dan perbaikan CI/CD workflow test & build di `.github/workflows/`. | ⏳ Tersedia |
