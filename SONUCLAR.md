# CNC planlama deneyi

**8 iş, iki tezgâh, toplam 480 tezgâh-dakika.** İlk boşalan tezgâh kuralına göre optimum plan üretimin bitişini 50 dakika (%17.2) öne çekiyor. Toplam kesim süresi değişmiyor.

| Yöntem | A (dk) | B (dk) | Bitiş | Geçen dakika | Hesaplama (ms) |
|---|---:|---:|---:|---:|---:|
| İlk boşalan | 190 | 290 | 12:50 | 290 | ölçülmedi |
| OR-Tools CP-SAT | 240 | 240 | 12:00 | 240 | 2.682 |
| QAOA · 256 ölçümün en iyisi | 240 | 240 | 12:00 | 240 | 561.815 |

## Ne kazandık?

- OR-Tools sonucu OPTIMAL. 256 olası atamayı tek tek tarayınca da en kısa süre 240 dakika çıkıyor.
- QAOA'nın seçtiği plan ile optimum arasındaki fark 0 dakika. OR-Tools'a göre ek üretim kazancı yok. Yerel simülasyonun hesaplama süresi CP-SAT süresinin 209.5 katı.
- QAOA ölçüm başına ortalama 270.6 dakikalık plan üretti. 256 ölçümden 12 tanesi (%4.69) optimuma ulaştı. Bu oran yalnızca bu örneklem için geçerli.
- Eşit olasılıkla rastgele tek atamada optimum şansı 4/256 (%1.56). 256 bağımsız rastgele denemede en az bir optimum bulma olasılığı %98.23. En iyi örneğin optimuma ulaşması tek başına kuantum avantajı göstermez.

## İş çizelgesi

Saat 08:00'de başlanır. Her tezgâh kendi işlerini listedeki sırayla işler.

| İş | Dakika | İlk boşalan | OR-Tools | QAOA |
|---|---:|---|---|---|
| Flanş | 45 | A · 08:00–08:45 | B · 08:00–08:45 | B · 08:00–08:45 |
| Mil | 60 | B · 08:00–09:00 | A · 08:00–09:00 | A · 08:00–09:00 |
| Burç | 35 | A · 08:45–09:20 | A · 09:00–09:35 | B · 08:45–09:20 |
| Kapak | 50 | B · 09:00–09:50 | A · 09:35–10:25 | B · 09:20–10:10 |
| Braket | 70 | A · 09:20–10:30 | B · 08:45–09:55 | B · 10:10–11:20 |
| Kasnak | 55 | B · 09:50–10:45 | A · 10:25–11:20 | A · 09:00–09:55 |
| Pim | 40 | A · 10:30–11:10 | A · 11:20–12:00 | B · 11:20–12:00 |
| Gövde | 125 | B · 10:45–12:50 | B · 09:55–12:00 | A · 09:55–12:00 |

## Ölçüm koşulları

Süreler aynı girdilerle 5 çalıştırmanın medyanıdır. Her tekrarda aynı tohum (42) kullanıldı. Örneklem son çalıştırmaya ait. Python başlangıcı, modül yükleme, dosya işlemleri ve doğrulama taraması süreye dahil edilmedi.

CP-SAT tek iş parçacığıyla model kurma ve çözme süresini içerir. QAOA süresine 8 kübitlik iki katmanlı devrenin kurulması, COBYLA ile 80 maliyet değerlendirmesi, ideal durum vektörü simülasyonu, örnekleme ve plan seçimi dahildir. Fiziksel kuantum işlemci kullanılmadı. Bu küçük deney donanım hızını ölçmez.
