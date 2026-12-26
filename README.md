# spark-llm-stack

A self-hosted LLM inference stack for a single NVIDIA DGX Spark (GB10, arm64), defined as
Docker Compose. It serves one quantized model through vLLM's OpenAI-compatible API, with a chat
UI, tracing, and monitoring next to it.

This is the configuration of one machine I own and operate, published as a reference. Paths such
as `/opt/models` and the memory figures in the comments are specific to that machine.

## Services

Every service listens on `127.0.0.1` only. Nothing is published to the LAN or the internet.

| Service | Image | Address | Compose file |
|---|---|---|---|
| vLLM (`qwen36`), serving Qwen3.6-35B-A3B-NVFP4 | `vllm/vllm-openai:v0.31.0` | `127.0.0.1:8000` | `docker-compose.yml` |
| Open WebUI | `ghcr.io/open-webui/open-webui` | `127.0.0.1:8080` | `docker-compose.yml` |
| Portainer | `portainer/portainer-ce` | `127.0.0.1:9000` | `docker-compose.yml` |
| Arize Phoenix (UI, OTLP gRPC) | `arizephoenix/phoenix` | `127.0.0.1:6006`, `127.0.0.1:4317` | `docker-compose.yml` |
| Prometheus | `prom/prometheus` | `127.0.0.1:9090` | `compose.monitoring.yml` |
| node_exporter | `prom/node-exporter` | `127.0.0.1:9100` | `compose.monitoring.yml` |
| Grafana | `grafana/grafana` | `127.0.0.1:3001` | `compose.monitoring.yml` |
| Eval candidates (one at a time) | `vllm/vllm-openai:v0.31.0` | `127.0.0.1:8001` | `compose.eval.yml` |

## Security posture

- **Loopback only.** Host-networked services are started with an explicit `127.0.0.1` bind
  address, and published ports are written as `127.0.0.1:host:container`.
- **Images pinned by digest.** Every `image:` line carries an `@sha256:` digest, so a moved tag
  cannot change what runs. `IMAGES.md` covers the vLLM images only: their index and arm64
  manifest digests and where their offline backups live. The other digests are in the compose
  files.
- **Model weights verified and read-only.** Model directories are mounted `:ro`. The
  `model-*.sha256` files are SHA-256 manifests of the downloaded weights.
- **Secrets stay out of the repo.** `.env` files are git-ignored. The Grafana admin password is
  read from `GRAFANA_ADMIN_PASSWORD`, the Telegram bot token and chat id from
  `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`. Container environment variables are visible in
  `docker inspect` and to Portainer admins.
- **Bounded logs.** All containers share a 50 MB x 3 log rotation policy.

### Known limitations

- The vLLM API has no authentication (`--api-key` is not set). Any local process on the host can
  call it. The loopback bind is the only boundary.
- Portainer mounts `/var/run/docker.sock`, which is equivalent to root on the host for anyone
  who can log in to Portainer.
- Open WebUI, vLLM, and the monitoring services use `network_mode: host`, so they are not
  isolated from each other at the network level.

## Usage

Requirements: Docker with the Compose plugin and the NVIDIA Container Toolkit, and the model
downloaded to `/opt/models/Qwen3.6-35B-A3B-NVFP4`.

Verify the weights against the manifest:

```bash
cd /opt/models/Qwen3.6-35B-A3B-NVFP4 && sha256sum -c /path/to/spark-llm-stack/model-qwen36-35b-a3b.sha256
```

Start the main stack:

```bash
docker compose up -d
```

Start monitoring. First create a `.env` file (mode 600) with `GRAFANA_ADMIN_PASSWORD=...`,
`TELEGRAM_BOT_TOKEN=...` and `TELEGRAM_CHAT_ID=...`; Compose refuses to run this file without the
two Telegram values:

```bash
docker compose -f compose.monitoring.yml up -d
```

vLLM takes a few minutes to load the model. Check it with:

```bash
curl -s http://127.0.0.1:8000/health && docker ps --filter name=qwen36
```

## Alerts

Grafana evaluates three rules every minute and sends a Telegram message when one fires and when
it resolves. The files are in `monitoring/grafana/provisioning/alerting/`.

| Rule | Fires after |
|---|---|
| `node-exporter down` | 5 minutes |
| `prometheus down` | 5 minutes |
| `vllm down` | 15 minutes, because loading the model takes a few minutes |

A rule fires when `up` is 0, when the series is missing, and when the query fails. If Prometheus
itself is down, all three fire, so look at Prometheus first. A reminder is sent every 24 hours.

Limits:

- If the whole machine, Grafana, or the internet connection is down, no message is sent. Covering
  that needs a check that runs outside this machine.
- Only these three targets are watched. Open WebUI, Portainer, and Phoenix are not.
- Stopping vLLM on purpose for more than 15 minutes, for example for an eval, also alerts.
  Create a silence in Grafana first.
- Deleting the files does not remove the alerts from Grafana's database. Use `deleteRules`,
  `resetPolicies`, and `deleteContactPoints` in a provisioning file.

## Repository layout

| Path | Contents |
|---|---|
| `docker-compose.yml` | Main stack: vLLM, Open WebUI, Portainer, Phoenix |
| `compose.monitoring.yml` | Prometheus, node_exporter, Grafana |
| `compose.eval.yml` | Model-selection eval candidates, a separate Compose project on port 8001 |
| `monitoring/` | Prometheus scrape config, Grafana provisioning (datasource, dashboards, alerts), dashboards as code (`gen_dashboard.py`) |
| `IMAGES.md` | vLLM image digests and their backup and restore procedure (skopeo) |
| `model-*.sha256`, `model.sha256` | SHA-256 manifests of model weights (`model.sha256` belongs to a retired model) |
| `systemd/` | A unit from the retired model's setup, kept for reference |
| `docs/llm-eval.md` | Model-selection eval procedure (Turkish) |
| `docs/postmortem-2026-10-05-node-exporter.md` | Postmortem of a node_exporter scrape-slot leak on GB10 (Turkish) |

Inline comments and the documents under `docs/` are written in Turkish.

## License

MIT. See [LICENSE](LICENSE).
