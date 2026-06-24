# Squishify Pro 🗜️✨

Görsellerinizi oyun hamuru gibi esnetin, kaliteden ödün vermeden sıkıştırın.

## 🚀 Özellikler
- **Çoklu Çekirdek Desteği:** 30 GB'lık arşivleri bile dakikalar içinde optimize edin.
- **Akıllı Durum Yönetimi:** İşlem yarıda kalırsa kaldığı yerden devam eder (SQLite tabanlı).
- **Format Desteği:** WebP, AVIF, JPG, PNG dönüştürme ve sıkıştırma.
- **Modern Arayüz:** CustomTkinter ile karanlık mod destekli şık ve kolay kullanım.

## 🛠️ Kurulum ve Çalıştırma

### Windows (Hazır EXE)
`dist/SquishifyPro.exe` dosyasını doğrudan çalıştırabilirsiniz.

### Mac / Geliştirici Kurulumu
1. Depoyu klonlayın: `git clone https://github.com/KULLANICI_ADINIZ/Squishify.git`
2. Bağımlılıkları kurun:
   ```bash
   pip install -r requirements.txt
   ```
3. Uygulamayı başlatın:
   ```bash
   python gui.py
   ```

### Mac İçin Paketleme (.app oluşturma)
```bash
python3 -m PyInstaller --noconfirm --onefile --windowed --name "SquishifyPro" --add-data "optimizer:optimizer" --collect-all customtkinter gui.py
```
