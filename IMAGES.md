sha256:fc120ece0a388cc0aa1caad4a9f1cd92113484ab7ec2fd0efadd62585be05bf8

## vLLM imaj yedegi
- Index digest (compose'ta sabit): sha256:fc120ece0a388cc0aa1caad4a9f1cd92113484ab7ec2fd0efadd62585be05bf8
- arm64 manifest digest: sha256:3b0e188ffceb3d07e09c3cb5215433a0020eacf02d7f882ed3a8bfd15454477e
- Yedek: /opt/backups/vllm-qwen38-flash-next-arm64.tar.zst
- Geri yukleme: zstd -dc /opt/backups/vllm-qwen38-flash-next-arm64.tar.zst | docker load
  Ardindan compose'taki image satirini vllm-backup:qwen38-flash-next-arm64 yap.
- Not: docker save --platform linux/arm64 index uzerinden calismiyor (Docker 29.6.2, containerd store).
