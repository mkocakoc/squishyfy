from PIL import Image, ImageOps
import pillow_avif  # AVIF desteği için ekledik
import os
from pathlib import Path
import gc

def process_image(file_path, config):
    """
    Tek bir görseli optimize eder, boyutlandırır ve dönüştürür.
    Memory leak engellemek için agresif bir şekilde nesne temizliği yapar.
    """
    img = None
    try:
        # Hedef yolu oluştur ve klasörleri hazırla
        rel_path = os.path.relpath(file_path, config.source_dir)
        dest_path = Path(config.destination_dir) / rel_path
        dest_path = dest_path.with_suffix(f".{config.target_format}")
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Görseli aç
        img = Image.open(file_path)
        
        # 1. Madde: EXIF verilerini alalım (GPS, Tarih vb. korumak için)
        exif_data = img.info.get("exif")
        
        # EXIF bilgilerine göre otomatik döndürme (Fotoğraf yan durmasın diye)
        img = ImageOps.exif_transpose(img)
        
        # Orijinal boyutlar
        orig_width, orig_height = img.size
        
        # Hedef boyutları hesapla
        target_width, target_height = config.get_resize_dimensions(orig_width, orig_height)
        
        # 2. Madde: Görsel hedef boyuttan küçükse büyütme (Upscaling engelleme)
        # Sadece küçültme gerekiyorsa işlem yap
        if orig_width > target_width or orig_height > target_height:
            # Aspect ratio koruyarak küçült (thumbnail yöntemi ratio korumada en güvenlisidir)
            img.thumbnail((target_width, target_height), Image.Resampling.LANCZOS)
        
        # 1 & 3. Madde: Format dönüşümü ve Optimizasyon ayarları
        save_params = {
            "quality": config.quality,
            "optimize": True
        }
        
        # Format bazlı özel ayarlar
        target_fmt = config.target_format.lower()
        if target_fmt == "webp":
            # WebP için lossy (kayıplı) optimizasyon, kalite 80 idealdir
            save_params["method"] = 6  # En yüksek sıkıştırma hızı/kalite dengesi
        elif target_fmt == "avif":
            # 3. Madde: AVIF Desteği
            # AVIF en modern ve en verimli sıkıştırma formatıdır.
            save_params["speed"] = 6 # 0 (en yavaş/en iyi) ile 10 (en hızlı) arası
        elif target_fmt in ("jpg", "jpeg"):
            target_fmt = "JPEG"
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            save_params["progressive"] = True # Web için yükleme kolaylığı
        elif target_fmt == "png":
            save_params["optimize"] = True
            # PNG için kalite parametresi yerine sıkıştırma seviyesi kullanılır
            # Ancak Pillow'da save fonksiyonu bunu otomatik optimize eder.

        # Dosyayı kaydet
        save_params = {
            "fp": dest_path,
            "format": target_fmt.upper() if target_fmt != "jpg" else "JPEG",
            **save_params
        }

        # EXIF verisi varsa ekle
        if exif_data:
            save_params["exif"] = exif_data

        img.save(**save_params)
        
        return True, f"Başarılı: {rel_path}"

    except Exception as e:
        return False, f"Hata: {file_path} -> {str(e)}"
    
    finally:
        # 4. Madde: Bellek temizliği
        if img:
            img.close()
        del img
        # Explicit garbage collection büyük hacimli işlemlerde RAM'i korur
        # gc.collect() # Çok sık çağrılması performansı düşürebilir, opsiyonel.
