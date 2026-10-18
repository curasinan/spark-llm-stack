# Model seçimi eval'i: Flash-Next, Qwen3.6-35B-A3B, Qwen3.8-27B

## Kurallar

- Kazanan seçilene kadar `docker-compose.yml` değişmez. Adaylar `compose.eval.yml` ile ayrı bir
  projede (`llm-eval`), her biri kendi profilinde, tek tek ve 8001 portunda kalkar.
- Protokol, her aday için aynı: KV cache 4 GiB (`--kv-cache-memory=4294967296`),
  `--max-model-len 32768`, aynı vakalar (`forecast-model/data/llm_eval_cases.json`, 22 vaka × 3
  tekrar), aynı istek ayarları (max_tokens 8192, reasoning_effort low, temperature sunucunun
  varsayılanı). `scripts/llm_eval.py run` protokol dışı bir container'ı ölçmeden reddeder,
  `report` ise farklı vaka/ayar/protokolle alınmış sonuçları karşılaştırmaz.
- Pencere: haber hattının boşta olduğu bir zaman, cutover'dan ayrı bir gün. Tahmini süre 1-1,5
  saat (ölçülmedi). En uzun parça Flash-Next'in iki kez açılması (~10'ar dakika).
- `/opt/models/Qwen3.8-Flash-Next-NVFP4` klasörüne hiçbir adım yazmaz.

## 1. İndirmeler (pencereden önce, herhangi bir gün)

Her model kendi klasörüne iner. `--local-dir` asla `/opt/models` kökü ya da Flash-Next klasörü
olmamalı.

```bash
df -h /opt                      # gereken: ~22 GB + ~22 GB model, ~10 GB imaj, ~10 GB imaj yedeği
command -v hf || ~/.local/bin/uv tool install "huggingface_hub[cli]"

hf download nvidia/Qwen3.6-35B-A3B-NVFP4 --local-dir /opt/models/Qwen3.6-35B-A3B-NVFP4
hf download nvidia/Qwen3.8-27B-NVFP4     --local-dir /opt/models/Qwen3.8-27B-NVFP4
# 401 veya "gated" hatası: hf auth login, sonra aynı komut.
# Aynı iki komutu bir kez daha çalıştırın: hiçbir şey indirmemeli. Sonra yarım kalan dosya olmamalı:
find /opt/models/Qwen3.6-35B-A3B-NVFP4 /opt/models/Qwen3.8-27B-NVFP4 -name '*.incomplete'

# Manifest (model.sha256 ile aynı amaç): ~/stack'e yazılır, commit edilir
cd /opt/models/Qwen3.6-35B-A3B-NVFP4 && find . -type f -not -path './.cache/*' -print0 | sort -z \
  | xargs -0 sha256sum > ~/stack/model-qwen36-35b-a3b.sha256
cd /opt/models/Qwen3.8-27B-NVFP4 && find . -type f -not -path './.cache/*' -print0 | sort -z \
  | xargs -0 sha256sum > ~/stack/model-qwen38-27b.sha256
```

İki aday aynı vLLM imajını kullanır (v0.31.0; Qwen3.6 NVFP4 için vLLM ≥ 0.28 gerekiyor). Digest
ile çekilir, `IMAGES.md`'deki kurala göre skopeo ile yedeklenir:

```bash
docker pull vllm/vllm-openai:v0.31.0@sha256:c1c9f6fd5c109ba7f0546a59f5b2f15fb87f64c77782e90a27b648b42a8e67c3
skopeo copy docker://docker.io/vllm/vllm-openai@sha256:3f7dd5b777d34d1724456ce71f87385dca288c3bb23029ab27dee358f5d2b971 \
  docker-archive:/opt/backups/vllm-v0.31.0-arm64.tar:vllm-backup:v0.31.0-arm64
# Katman sayıları eşit olmalı:
skopeo inspect docker://docker.io/vllm/vllm-openai@sha256:3f7dd5b777d34d1724456ce71f87385dca288c3bb23029ab27dee358f5d2b971 | python3 -c "import json,sys;print(len(json.load(sys.stdin)['Layers']))"
skopeo inspect docker-archive:/opt/backups/vllm-v0.31.0-arm64.tar | python3 -c "import json,sys;print(len(json.load(sys.stdin)['Layers']))"
```

cgroup kontrolü için torch'lu ayrı bir venv (araştırma `.venv`'ine torch girmez):

```bash
~/.local/bin/uv venv ~/work/wx-dl/.venv --python 3.13
~/.local/bin/uv pip install --python ~/work/wx-dl/.venv/bin/python "torch==2.14.1"
```

## 2. Kodun Spark'a gelmesi

- forecast-model: `scripts/llm_eval.py`, `scripts/spark/cgroup_cuda_check.py` ve
  `data/llm_eval_cases.json` araştırma klonunda olmalı. Dal main'e merge edildikten sonra
  Zenbook'tan `git push spark main` (forecast-model runbook'u, bölüm 2).
- spark-llm-stack: `cd ~/stack && git pull`, merge'den sonra. `compose.eval.yml` ve bu dosya
  gelir; `docker-compose.yml` aynı kalır.

## 3. Pencere günü

Komutlar `scura` olarak çalışır. `forecast-model` adımları araştırma klonundan
(`cd ~/work/forecast-model`), `docker compose` adımları `~/stack`'ten.

```bash
mkdir -p ~/llm_eval
wait_healthy() { until [ "$(docker inspect -f '{{.State.Health.Status}}' "$1" 2>/dev/null)" = healthy ]; do sleep 30; done; echo "$1 healthy"; }

# 0. Üretim LLM'ini durdur; taban ölçüm LLM yokken alınır
cd ~/stack && docker compose stop qwenflash
cd ~/work/forecast-model && .venv/bin/python scripts/llm_eval.py baseline --out ~/llm_eval/baseline.json

# 1. cgroup kontrolü (resmi doğrulama): LLM yokken, 1G tavan altında 2 GiB GPU ayırır
bash scripts/spark/research_run.sh --memory 1G -- ~/work/wx-dl/.venv/bin/python \
  scripts/spark/cgroup_cuda_check.py --alloc-gib 2 --out ~/llm_eval/cgroup_cuda_check.json; echo "exit=$?"

# 2. Flash-Next önce: PLE sidecar hâlâ page cache'teyken
cd ~/stack && docker compose -f compose.eval.yml --profile flashnext up -d && wait_healthy eval-flashnext
cd ~/work/forecast-model && .venv/bin/python scripts/llm_eval.py run --label flash-next \
  --model Qwen3.8-Flash-Next-NVFP4 --container eval-flashnext --baseline ~/llm_eval/baseline.json \
  --hot-dir /opt/models/Qwen3.8-Flash-Next-NVFP4/ple-sidecar/ples_nvfp4 --out ~/llm_eval/flash-next.json
cd ~/stack && docker compose -f compose.eval.yml --profile flashnext down

# 3. Qwen3.6-35B-A3B
docker compose -f compose.eval.yml --profile qwen36-35b up -d && wait_healthy eval-qwen36-35b
cd ~/work/forecast-model && .venv/bin/python scripts/llm_eval.py run --label qwen36-35b \
  --model Qwen3.6-35B-A3B-NVFP4 --container eval-qwen36-35b --baseline ~/llm_eval/baseline.json \
  --out ~/llm_eval/qwen36-35b.json
cd ~/stack && docker compose -f compose.eval.yml --profile qwen36-35b down

# 4. Qwen3.8-27B
docker compose -f compose.eval.yml --profile qwen38-27b up -d && wait_healthy eval-qwen38-27b
cd ~/work/forecast-model && .venv/bin/python scripts/llm_eval.py run --label qwen38-27b \
  --model Qwen3.8-27B-NVFP4 --container eval-qwen38-27b --baseline ~/llm_eval/baseline.json \
  --out ~/llm_eval/qwen38-27b.json
cd ~/stack && docker compose -f compose.eval.yml --profile qwen38-27b down

# 5. Rapor
cd ~/work/forecast-model && .venv/bin/python scripts/llm_eval.py report ~/llm_eval/flash-next.json \
  ~/llm_eval/qwen36-35b.json ~/llm_eval/qwen38-27b.json --out ~/llm_eval/report.md

# 6. Üretime dönüş (~10 dk). ple-warm.service yalnız açılışta çalışır; adaylar sidecar'ı
#    page cache'ten atmış olabilir, o yüzden aynı ısıtma elle yapılır:
cat /opt/models/Qwen3.8-Flash-Next-NVFP4/ple-sidecar/ples_nvfp4/* > /dev/null
cd ~/stack && docker compose start qwenflash && wait_healthy qwenflash
cd ~/work/forecast-model && .venv/bin/python scripts/llm_smoke.py
```

Bir aday kalkmazsa (log: `docker logs eval-qwen38-27b`), o profili `down` edip sonrakine geçin.
Sonuç dosyası olmayan aday raporda yer almaz. Her şey ters giderse: eval profillerini
`down`, `docker compose start qwenflash`.

`run` çıkışları: 0 ölçüm tamam; 1 bir istek taşıma ya da HTTP hatası verdi, sonuç yazıldı ama
aday yeniden koşulmalı; 2 ölçmeden reddedildi (container sağlıklı değil, protokol dışı ya da
model adı yanlış).

## 4. Okuma

- **Geçerli JSON**: şemaya uyan yanıt oranı. vLLM şemaya göre üretir, bu yüzden %100'ün altı
  çoğunlukla yanıtın kesildiğini (`length`) gösterir.
- **Alan doğruluğu**: tüm çağrılardaki tüm alanlar üzerinden doğru alan oranı. Altın değerlerde
  büyük-küçük harf, aksan ve boşluk farkı sayılmaz, sayılarda 1e-9 tolerans var.
- **tok/s**: uçtan uca (prefill ve reasoning dahil), tek istek. Ham decode hızı değil.
- **Bellek**: `held` LLM yokken alınan tabana göre MemAvailable düşüşü. `+ hot files` Flash-Next'in
  mmap ile okuduğu PLE sidecar'ının boyutu (page cache'te "available" görünür ama gerekli).
  `footprint` ikisinin toplamı. vLLM sidecar'ı bellekte kilitliyorsa (Unevictable büyür) o
  sayfalar zaten `held` içindedir; `run` bunu uyarı olarak yazar, o zaman footprint üst sınırdır.
  nvidia-smi ve vLLM log satırları sonuç JSON'unda çapraz kontrol olarak durur.
- Kendi ölçümünüzle sağlama: Flash-Next KV 10 GiB ile ~87 GiB tutuyordu; 4 GiB KV ile `held`
  ~81 GiB civarında, sidecar eklenince footprint ~115 GiB civarında çıkmalı. Çok farklıysa
  ölçüme bakın, sonuca değil.

Sonuç dosyaları ve `report.md` Zenbook'a alınıp forecast-model'de kanıt olarak commit edilir.
