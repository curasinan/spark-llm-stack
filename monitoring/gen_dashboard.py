#!/usr/bin/env python3
"""Spark LLM dashboard'unu uretir. --check: her sorgunun Prometheus'ta seri dondurdugunu dogrular."""
import json, sys, urllib.parse, urllib.request
from pathlib import Path

DS = {"type": "prometheus", "uid": "prometheus"}
OUT = Path(__file__).parent / "grafana/provisioning/dashboards/json/spark-llm.json"

def hq(q, m, w="5m"):
    return f"histogram_quantile({q}, sum by (le) (rate({m}[{w}])))"

PANELS = [
    ("Kuyruk", "short", [("calisan", "vllm:num_requests_running"),
                         ("bekleyen", "vllm:num_requests_waiting")]),
    ("Token hizi (tok/s)", "short", [("decode", "rate(vllm:generation_tokens_total[1m])"),
                                     ("prefill", "rate(vllm:prompt_tokens_total[1m])")]),
    ("TTFT", "s", [("p50", hq(0.5, "vllm:time_to_first_token_seconds_bucket")),
                   ("p95", hq(0.95, "vllm:time_to_first_token_seconds_bucket"))]),
    ("Token arasi gecikme p95", "s", [("p95",
        "histogram_quantile(0.95, sum by (le) (rate(vllm:inter_token_latency_seconds_bucket[5m])"
        " or rate(vllm:time_per_output_token_seconds_bucket[5m])))")]),
    ("KV cache dolulugu", "percentunit", [("kv", "vllm:kv_cache_usage_perc or vllm:gpu_cache_usage_perc")]),
    ("Prefix cache isabet orani", "percentunit", [("isabet",
        "sum(rate(vllm:prefix_cache_hits_total[5m])) / sum(rate(vllm:prefix_cache_queries_total[5m]))")]),
    ("Preemption /s", "short", [("preempt", "rate(vllm:num_preemptions_total[5m])")]),
    ("Birlesik bellek", "percentunit", [("kullanilan", "1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes"),
                                        ("page cache", "node_memory_Cached_bytes / node_memory_MemTotal_bytes")]),
    ("NVMe okuma", "Bps", [("okuma", 'sum(rate(node_disk_read_bytes_total{device=~"nvme.+"}[1m]))')]),
    ("CPU", "percentunit", [("kullanim", '1 - avg(rate(node_cpu_seconds_total{mode="idle"}[1m]))')]),
]

def panel(i, title, unit, targets):
    return {"id": i + 1, "type": "timeseries", "title": title, "datasource": DS,
            "gridPos": {"h": 8, "w": 12, "x": (i % 2) * 12, "y": (i // 2) * 8},
            "fieldConfig": {"defaults": {"unit": unit}, "overrides": []},
            "targets": [{"refId": chr(65 + j), "datasource": DS, "expr": e, "legendFormat": l}
                        for j, (l, e) in enumerate(targets)]}

def check():
    missing = 0
    for title, _, targets in PANELS:
        for label, expr in targets:
            url = "http://127.0.0.1:9090/api/v1/query?" + urllib.parse.urlencode({"query": expr})
            n = len(json.load(urllib.request.urlopen(url))["data"]["result"])
            print(f"{'OK ' if n else 'YOK'} {title} / {label}")
            missing += n == 0
    return missing

if __name__ == "__main__":
    dash = {"uid": "spark-llm", "title": "Spark LLM", "schemaVersion": 39,
            "time": {"from": "now-6h", "to": "now"}, "refresh": "30s",
            "panels": [panel(i, *p) for i, p in enumerate(PANELS)]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(dash, indent=2))
    print("yazildi:", OUT)
    if "--check" in sys.argv:
        sys.exit(1 if check() else 0)
