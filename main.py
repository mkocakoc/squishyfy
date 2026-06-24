import os
import time
import multiprocessing
from optimizer.config_loader import Config
from optimizer.bulk_worker import run_bulk_optimization

def get_dir_size(path):
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if not os.path.islink(fp):
                total_size += os.path.getsize(fp)
    return total_size

def format_bytes(size):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0

def main():
    print("="*50)
    print("      PHOTOPTIMIZER - CLI GÖRSEL OPTİMİZASYON")
    print("="*50)

    # Konfigürasyonu yükle
    try:
        config = Config()
    except Exception as e:
        print(f"[-] Konfigürasyon yüklenirken hata oluştu: {e}")
        return

    # Klasörlerin varlığını kontrol et ve oluştur
    if not os.path.exists(config.source_dir):
        print(f"\n[!] HATA: Kaynak klasör bulunamadı: {config.source_dir}")
        print("[!] Lütfen config.json içindeki 'source_dir' yolunu kontrol edin.")
        return
    
    os.makedirs(config.destination_dir, exist_ok=True)

    # Güvenlik Kontrolü: Aynı Klasör Engeli
    src_abs = os.path.abspath(config.source_dir)
    dest_abs = os.path.abspath(config.destination_dir)
    if src_abs == dest_abs:
        print("\n[!] GÜVENLİK HATASI: Kaynak ve Hedef klasör aynı olamaz!")
        print(f"[!] Yol: {src_abs}")
        print("[!] Orijinal dosyaların üzerine yazılmasını engellemek için işlem durduruldu.")
        return
    
    # Başlangıç disk boyutunu hesapla
    print(f"[*] Analiz ediliyor: {config.source_dir}")
    initial_size = get_dir_size(config.source_dir)
    start_time = time.time()

    print(f"[*] Başlangıç boyutu: {format_bytes(initial_size)}")
    print(f"[*] Hedef format: {config.target_format.upper()} | Kalite: %{config.quality}")
    print("-" * 50)

    # Bulk işlemi başlat
    try:
        run_bulk_optimization(config)
    except KeyboardInterrupt:
        print("\n\n[!] İşlem kullanıcı tarafından durduruldu.")
    except Exception as e:
        print(f"\n[!] Kritik hata: {e}")

    # Bitiş analizi
    end_time = time.time()
    final_size = get_dir_size(config.destination_dir)
    duration = end_time - start_time

    saved_size = initial_size - final_size
    saving_ratio = (saved_size / initial_size) * 100 if initial_size > 0 else 0

    print("\n" + "="*50)
    print("               İŞLEM ÖZETİ")
    print("="*50)
    print(f"[*] Toplam Süre      : {duration:.2f} saniye")
    print(f"[*] Orijinal Boyut   : {format_bytes(initial_size)}")
    print(f"[*] Optimize Boyut   : {format_bytes(final_size)}")
    print(f"[*] Kazanılan Alan   : {format_bytes(saved_size)}")
    print(f"[*] Tasarruf Oranı   : %{saving_ratio:.2f}")
    print("="*50)
    print("[+] Bozuk veya hatalı dosyalar state.db (SQLite) üzerine kaydedildi.")
    print("[+] Çıkmak için bir tuşa basın...")

if __name__ == "__main__":
    # Windows'ta multiprocessing ve PyInstaller (EXE) için kritik güvenlik kilidi
    multiprocessing.freeze_support()
    main()
