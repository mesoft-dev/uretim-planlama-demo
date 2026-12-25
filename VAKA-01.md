# Vaka 01 · İki CNC tezgâhında üretim planlama

Sekiz sipariş saat 08.00'de hazır. Son parça en erken ne zaman çıkar?

**Örnek veride cevap 12.00.** İlk boşalan tezgâha sırayla iş verince son parça
12.50'de çıkıyor. Google OR-Tools ve Qiskit ile simüle edilen QAOA, farklı
atamalarla aynı bitiş saatine ulaştı. **50 dakika (%17,2) kazanç iş yükünü
dengelemekten geliyor.** Kesim süreleri ve parça sayısı aynı kalıyor.

[Son çalıştırmanın iş çizelgesi ve ölçümleri](SONUCLAR.md) · [İş emirleri](isler.json) · [Çözüm kodu](planlama.py)

## Tezgâhlar ne kadar süre çalışıyor?

Her blok 10 dakikayı gösteriyor. Satırlar soldan sağa saat 08.00'den başlıyor.

```text
İlk boşalan   A  ███████████████████            11.10
              B  █████████████████████████████  12.50

OR-Tools      A  ████████████████████████       12.00
              B  ████████████████████████       12.00

QAOA en iyi   A  ████████████████████████       12.00
              B  ████████████████████████       12.00
```

İlk kuralda A boşaldığında B'nin hâlâ 100 dakikalık işi var. Gövde tek parça
olduğu için o anda ikiye bölünemez. Önceden planlayınca iki tezgâha da 240'ar
dakikalık iş düşüyor. Toplam 480 dakikalık iş iki tezgâhta 240 dakikadan daha
erken tamamlanamaz. Bu alt sınıra ulaştığımız için sonucu elle de doğrulayabiliyoruz.

## Deneyi tekrarlama

[Kurulumdan](README.md#hızlı-başlangıç) sonra `python main.py` komutuyla [örnek raporu](SONUCLAR.md) yenileyebilirsiniz.

## İki yaklaşım nasıl çalışıyor?

İki tezgâh eş hızda. Her iş tam olarak bir tezgâhta kesintisiz işleniyor.
Takım değişimi, mola, malzeme bekleme, işler arası bağımlılık ve ayrı teslim
tarihleri yok. Bu yüzden her tezgâhtaki işlerin sırası son bitişi etkilemiyor.
Çizelge, atamadan sonra JSON dosyasındaki sırayı izliyor.

| | Google OR-Tools CP-SAT | Qiskit QAOA |
|---|---|---|
| Karar | Her iş için bir ikili değişken | Her iş için bir kübit |
| Hedef | Büyük olan tezgâh yükünü küçült | Yük farkının karesinin beklenen değerini küçült |
| Çıktı | Tek plan ve çözücü durumu | Ölçülen planlar ve tekrar sayıları |
| Güvence | Kod yalnızca `OPTIMAL` durumunu kabul eder | Ölçülen en iyi planın optimum olacağı garanti edilmez |
| Örnek çalıştırma | 2,682 ms | 561,815 ms, ideal CPU simülasyonu |

Süreler örnek çalıştırmadaki beş tekrarın medyanıdır. Kullanılan işlemci ve paket sürümleriyle değişir. OR-Tools bu örnekte optimumu kanıtladı ve daha kısa sürede hesapladı.

### Hedeflerin eşdeğerliği

Yükler A ve B ise son bitiş süresi `(A + B + |A − B|) / 2` olur.
Toplam yük sabit olduğundan en küçük mutlak farkı ve en küçük fark karesini
veren atamalar aynıdır. QAOA düşük maliyetli atamaların olasılığını artırmaya
çalışır. Devreden çıkan her örnek için ayrıca gerçek bitiş süresi hesaplanır.

Her iş için süreyi `dᵢ`, tezgâh seçimini `zᵢ = +1` (A) veya `−1` (B) alalım.
`S = Σ dᵢ²` ile ölçeklenen maliyet şu şekilde açılır.

```text
(A − B)² / S = (Σ dᵢ zᵢ)² / S = 1 + Σᵢ<ⱼ (2 dᵢ dⱼ / S) zᵢ zⱼ
```

Sabit 1 sıralamayı değiştirmez. Qiskit devresi Hadamard kapılarıyla başlar.
İki katmanın her birinde 28 iş çifti için RZZ, ardından her kübite RX uygulanır.
SciPy COBYLA dört açıyı en fazla 80 maliyet değerlendirmesiyle ayarlar.
Eğitimde ideal durum vektöründen beklenen maliyet hesaplanır. Son aşamada
256 ölçüm yapılır. CP-SAT çözümü devreye verilmez.

### Tek ölçüm ile en iyi ölçüm arasındaki fark

Varsayılan deneyde 256 ölçümün 12'si optimumdu (%4,69). Tek ölçüm başına
ortalama bitiş süresi 270,6 dakikaydı. Raporlanan 240 dakika, ölçülen
planlar arasındaki en iyi süredir.

Tüm 256 atamayı ayrı bir doğrulama adımında taradık. Dördü optimum.
Eşit olasılıkla rastgele atama yapsak tek denemede şansımız %1,56,
256 bağımsız denemede en az bir başarı şansımız yaklaşık %98,23 olurdu.
Dolayısıyla bu küçük örnekte optimumu görmek kuantum üstünlüğü kanıtlamaz.
Fiziksel işlemcideki gürültü, kuyruk, devre derleme ve çalışma maliyeti
ölçülmedi. Bu süreleri daha büyük fabrikalara genellemek mümkün değil.

## Deneyi değiştirin

Önce yalnızca son ölçüm sayısını azaltın. Ardından farklı tohumla tekrar deneyin.
`--repeat` zaman ölçümünü tekrarlar, bağımsız örneklem sayısını artırmaz.

```powershell
python main.py --shots 1 --seed 42 --repeat 1
python main.py --shots 32 --seed 7 --repeat 1
```

Farklı bir üretim günü için `isler.json` dosyasını `vardiya.json` adıyla
kopyalayıp süreleri değiştirin. Anahtarlar benzersiz iş adları, değerler
1–1440 arası tam dakikalar olmalı. Simülasyon ve doğrulama için 2–12 iş
desteklenir. İş sayısı n olduğunda durum vektörü 2ⁿ genlik içerir.

```powershell
python main.py --jobs vardiya.json
python -m unittest -v
python main.py
```

`--jobs` kullanıldığında rapor `yerel/SONUCLAR.md` içine yazılır. Son komut örnek raporu varsayılan verilerle yeniden üretir. Testler
örnek veriyi, atama maliyetlerini, devreyi, çizelgeyi ve ölçümlerin optimumu
kaçırdığı durumda raporun doğru hesaplandığını kontrol eder.

## Teknik kaynaklar

Google'ın [CP-SAT kılavuzu](https://developers.google.com/optimization/cp/cp_solver)
çözücü durumlarını açıklıyor. IBM'in [QAOA örneği](https://quantum.cloud.ibm.com/docs/en/tutorials/quantum-approximate-optimization-algorithm)
hibrit optimizasyon döngüsünü, [Statevector belgeleri](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.quantum_info.Statevector)
ise yerel durum vektörü ve örnekleme işlemlerini anlatıyor.
