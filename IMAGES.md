sha256:fc120ece0a388cc0aa1caad4a9f1cd92113484ab7ec2fd0efadd62585be05bf8

## vLLM imaj yedegi
- Uretimde degil (2026-10-19): Flash-Next bu makinede acilmaz; imaj ve yedegi diskte kalir.
- Index digest (compose'ta sabit): sha256:fc120ece0a388cc0aa1caad4a9f1cd92113484ab7ec2fd0efadd62585be05bf8
- arm64 manifest digest: sha256:3b0e188ffceb3d07e09c3cb5215433a0020eacf02d7f882ed3a8bfd15454477e
- Yedek: /opt/backups/vllm-qwen38-flash-next-arm64.tar (skopeo ile registry'den, docker-archive formati)
- Geri yukleme: docker load -i /opt/backups/vllm-qwen38-flash-next-arm64.tar
  Ardindan compose'taki image satirini vllm-backup:qwen38-flash-next-arm64 yap.
- Not: docker save bu Docker'da (29.6.2, containerd store) katmanlari icermeyen bir arsiv uretiyor
  ve hata vermiyor. Yedegi skopeo ile al, katman sayisini registry ile karsilastirarak dogrula.

## vLLM v0.31.0 (model eval adaylari, docs/llm-eval.md)
- Index digest (compose.eval.yml'de sabit): sha256:c1c9f6fd5c109ba7f0546a59f5b2f15fb87f64c77782e90a27b648b42a8e67c3
- arm64 manifest digest: sha256:3f7dd5b777d34d1724456ce71f87385dca288c3bb23029ab27dee358f5d2b971
- Yedek: /opt/backups/vllm-v0.31.0-arm64.tar (skopeo, docker-archive)
- Geri yukleme: docker load -i /opt/backups/vllm-v0.31.0-arm64.tar; image satiri vllm-backup:v0.31.0-arm64
- Ana docker-compose.yml bu imaji kullanir: servis qwen36, model Qwen3.6-35B-A3B-NVFP4, port 8000 (2026-10-19).

## vLLM v0.36.0 (Qwen4 denemesi, compose.eval.yml)
- Index digest (compose.eval.yml'de sabit): sha256:690e6f539ad5745f0637f6eb0aff180733778e80c3a15fbed66952b131456aa2
- arm64 manifest digest: sha256:9007d5ec6d68eaa46ce396b0c69fa260e970a7ac16be78e89d74c07ebba42fea (41 katman)
- Yedek: deneme suresince yok. Uretime gecerse skopeo ile alinir.
- Uretimde degil: docker-compose.yml v0.31.0 imajinda kalir.
