# Postmortem: node_exporter scrape slot sızıntısı (GB10 cpufreq)

## Özet
node_exporter, açılıştan ~54 dakika sonra tüm isteklere HTTP 503 dönmeye başladı.
Sebep: cpufreq collector'ının sysfs okuması GB10'da aralıklı olarak takılıyor; takılan her
scrape bir istek slotunu kalıcı olarak tutuyor, 40 slot (--web.max-requests) dolunca exporter kilitleniyor.

## Zaman çizelgesi (Istanbul saati)
- 2026-10-05 06:03  İzleme yığını ayağa kalktı, node hedefi up.
- 06:05-06:57       Aralıklı başarısızlık (up 0/1 arası gidip geliyor), ~40 başarısız scrape.
- 06:57             Kalıcı up=0.
- ~23:19            Dashboard sorguları node metriklerini bulamayınca fark edildi (tespit gecikmesi ~16 saat).
- 23:25             Restart sonrası desen bir dakika içinde tekrarladı.
- 2026-10-07        --no-collector.cpufreq uygulandı.
- 2026-10-09        Doğrulama: 2615 örnek / 654 dk / 1 reboot, 0 başarısız scrape.

## Teşhis
1. Veri yolu hop hop kontrol edildi: exporter -> scrape -> TSDB -> sorgu. Kopukluk exporter'da: HTTP 503,
   gövde "Limit of concurrent requests reached (40)".
2. up serisindeki başarısız scrape sayısı (~40) eşzamanlılık sınırıyla eşleşti: her başarısızlık sızan bir istek.
3. Tek seferlik collector testi temiz çıktı (aralıklı olay tek denemede kaçar). 49 collector x 60 tekrarlı test:
   sadece cpufreq takıldı (8/60, ~%13).
4. Tailscale kurulumu zaman çakışması nedeniyle şüpheliydi; up serisi bozulmanın kurulumdan 11 saat önce
   başladığını gösterince elendi.

## Düzeltme
compose.monitoring.yml: --no-collector.cpufreq. Kaybedilen: CPU frekans metrikleri (dashboard'da kullanılmıyor;
termal durum hwmon/thermal_zone'dan geliyor). Ek olarak udev yolu düzeltildi, log rotasyonu eklendi.

## Dersler
- Tek seferlik "up" kontrolü sağlık kanıtı değildir; up zaman serisi olarak izlenmeli (dashboard'a eklendi).
- Aralıklı hatalar tekrarlı ve izole testlerle avlanır.
- Tespit gecikmesi 16 saatti: alarm yoktu.

## Açık aksiyon
- [ ] Prometheus alarm kuralı: up == 0, 5 dakika -> Telegram.
