# VardiyaPlan - Python AHP/TOPSIS Prototipi

## Gereksinimler
- Python 3.10 veya üzeri
- İnternet bağlantısı (ilk kurulumda paketleri indirmek için)

## Kurulum
1. ZIP dosyasını çıkarın.
2. Terminal / Komut İstemi'ni proje klasöründe açın.
3. Sanal ortam oluşturun (isteğe bağlı):

   Windows:
   ```bash
   py -m venv .venv
   .venv\\Scripts\\activate
   ```

   macOS/Linux:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

4. Paketleri yükleyin:
   ```bash
   pip install -r requirements.txt
   ```

5. Uygulamayı başlatın:
   ```bash
   streamlit run app.py
   ```

Tarayıcıda genellikle http://localhost:8501 adresi açılır.

## Uygulama nasıl kullanılır?
1. **Personel kaydı** sekmesinden her personel için vardiya ve performans verilerini girin.
2. En az iki personel kaydı oluşturun.
3. **AHP ağırlıkları** sekmesinde kriterlerin ikili önem karşılaştırmalarını yapın.
4. CR değerinin 0,10 veya altında olmasını hedefleyin.
5. **TOPSIS analizi** sekmesinde personel sıralamasını inceleyin.
6. **Veri ve rapor** sekmesinden CSV çıktısı alın.

## Ölçüm tanımları
- Uyku süresi ve uyku kalitesi birlikte bir "uyku uygunluğu" puanına dönüştürülür.
- "Uyku dışındaki kişisel dinlenme" ve "vardiyalar arası boşluk" ayrı alanlardır.
- İş çıktısı ve iş kalitesi kullanıcı tarafından 0-100 arası girilir.
- Fazla mesai TOPSIS'te maliyet kriteridir; daha düşük olması tercih edilir.
- Vardiya tercihi eşleşirse 100, eşleşmezse 0 puan verilir.
- Vardiyalar arası dinlenme puanı prototipte 12 saatte 100'e ulaşır. Bu değer yalnızca örnek model varsayımıdır; mevzuat veya tıbbi güvenlik eşiği değildir.

## Önemli sınırlamalar
- Bu proje eğitim ve karar destek prototipidir; tıbbi değerlendirme, iş sağlığı/güvenliği onayı veya hukuki uygunluk kararı vermez.
- TOPSIS sonucu göreli bir sıralamadır. Tek personel varken sıralama anlamlı değildir; en az iki alternatif gerekir.
- Puanlar "gerçek verimlilik yüzdesi" olarak yorumlanmamalıdır. İşin türüne uygun, ölçülebilir çıktı ve kalite göstergeleriyle doğrulanmalıdır.
- Uyku/dinlenme yetersizliği yüksek iş çıktısıyla telafi edilmiş sayılmamalıdır. Kurumun güvenlik kuralları ayrıca uygulanmalıdır.
- Gerçek kullanımda kullanıcı yetkilendirmesi, yedekleme, veri gizliliği ve mevzuata uygun saklama eklenmelidir.
