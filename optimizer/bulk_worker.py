import os
import json
import sqlite3
import time
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import Manager
from tqdm import tqdm
from pathlib import Path
from optimizer.processor import process_image

def safe_print(*args, **kwargs):
    """Stdout kapalıyken (EXE modu) print hatasını engeller."""
    if sys.stdout is not None:
        try:
            print(*args, **kwargs)
        except AttributeError:
            pass

class StateManager:
    def __init__(self, db_path="state.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS processed_files (
                    file_path TEXT PRIMARY KEY,
                    status TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

    def is_processed(self, file_path):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT 1 FROM processed_files WHERE file_path = ? AND status = 'success'", (file_path,))
            return cursor.fetchone() is not None

    def mark_processed(self, file_path, status):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("INSERT OR REPLACE INTO processed_files (file_path, status) VALUES (?, ?)", (file_path, status))
            conn.commit()

def run_bulk_optimization(config):
    state = StateManager()
    
    # 1. Klasör tarama
    safe_print(f"Klasör taranıyor: {config.source_dir}")
    valid_extensions = ('.jpg', '.jpeg', '.png', '.webp', '.tiff', '.bmp')
    all_files = []
    
    for root, _, files in os.walk(config.source_dir):
        for file in files:
            if file.lower().endswith(valid_extensions):
                full_path = os.path.join(root, file)
                
                # Boyut Filtresi Kontrolü
                file_size_bytes = os.path.getsize(full_path)
                file_size_kb = file_size_bytes / 1024
                file_size_mb = file_size_kb / 1024
                
                if file_size_kb < config.min_file_size_kb:
                    continue # Çok küçük dosyaları atla
                
                if file_size_mb > config.max_file_size_mb:
                    with open("error.log", "a", encoding="utf-8") as f:
                        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - ATLANDI: {full_path} ({file_size_mb:.2f}MB limit üstü)\n")
                    continue

                # 3. Kaldığı yerden devam etme kontrolü
                if not state.is_processed(full_path):
                    all_files.append(full_path)
    
    total_files = len(all_files)
    if total_files == 0:
        safe_print("İşlenecek yeni fotoğraf bulunamadı veya tümü zaten işlenmiş.")
        return

    safe_print(f"{total_files} adet yeni fotoğraf işlenecek ({config.max_workers} çekirdek kullanılıyor).")

    # 4. Multi-processing ile paralel işleme
    log_file = "error.log"
    # tqdm disable if no stdout to avoid 'NoneType' has no attribute 'write'
    disable_tqdm = sys.stdout is None or not sys.stdout.writable()
    
    with ProcessPoolExecutor(max_workers=config.max_workers) as executor:
        futures = {executor.submit(process_image, f_path, config): f_path for f_path in all_files}
        
        with tqdm(total=total_files, desc="Optimize ediliyor", unit="foto", disable=disable_tqdm) as pbar:
            for future in futures:
                f_path = futures[future]
                try:
                    success, message = future.result()
                    if success:
                        state.mark_processed(f_path, "success")
                    else:
                        state.mark_processed(f_path, "error")
                        with open(log_file, "a", encoding="utf-8") as f:
                            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - HATA: {f_path} -> {message}\n")
                except Exception as e:
                    state.mark_processed(f_path, "exception")
                    with open(log_file, "a", encoding="utf-8") as f:
                        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - KRİTİK HATA: {f_path} -> {str(e)}\n")
                finally:
                    if not disable_tqdm:
                        pbar.update(1)

    safe_print("\nİşlem başarıyla tamamlandı!")
