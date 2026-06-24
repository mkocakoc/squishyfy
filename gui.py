import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw
import json
import os
import threading
import time
from optimizer.config_loader import Config
from optimizer.bulk_worker import run_bulk_optimization

# Renk Paleti Sabitleri
BACKGROUND_COLOR = "#1A1B1E"
CARD_COLOR = "#25262B"
SUBTEXT_COLOR = "#909296"
ACCENT_BLUE = "#3b82f6"
ACCENT_GREEN = "#10b981"
ACCENT_RED = "#ef4444"

class PhotoptimizerGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Pencere Ayarları
        self.title("Squishify Pro")
        self.geometry("800x700")
        self.configure(fg_color=BACKGROUND_COLOR)
        
        # UI Değişkenleri
        self.source_path = ctk.StringVar(value=os.getcwd())
        self.dest_path = ctk.StringVar(value=os.path.join(os.getcwd(), "output"))
        self.target_format = ctk.StringVar(value="webp")
        self.resize_mode = ctk.StringVar(value="px")
        self.quality_val = ctk.IntVar(value=80)
        self.is_running = False

        self._load_resources()
        self._create_widgets()
        self._on_resize_mode_change() 

    def _load_resources(self):
        # Programatik Logo Oluşturma (Squishify temalı)
        try:
            size = (100, 100)
            img = Image.new('RGBA', size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            
            # Arka plan: Modern mavi yuvarlak
            draw.ellipse([5, 5, 95, 95], fill=ACCENT_BLUE)
            
            # Squish/Sıkıştırma efekti: İki yandan bastıran beyaz kavisler
            # Üst yay
            draw.arc([20, 25, 80, 55], start=0, end=180, fill="white", width=6)
            # Alt yay
            draw.arc([20, 45, 80, 75], start=180, end=360, fill="white", width=6)
            
            self.logo_image = ctk.CTkImage(light_image=img, dark_image=img, size=(48, 48))
        except Exception:
            self.logo_image = None

    def _create_widgets(self):
        # 1. Header Area
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.pack(fill="x", padx=30, pady=(30, 20))
        
        # Başlık ve Logo Konteynırı
        self.title_container = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.title_container.pack(side="top", anchor="w")

        if self.logo_image:
            self.logo_icon = ctk.CTkLabel(self.title_container, image=self.logo_image, text="")
            self.logo_icon.pack(side="left", padx=(0, 15))

        self.logo_label = ctk.CTkLabel(
            self.title_container, 
            text="Squishify", 
            font=ctk.CTkFont(family=("Segoe UI", "SF Pro Display", "Helvetica", "Arial"), size=32, weight="bold"),
            text_color="#FFFFFF"
        )
        self.logo_label.pack(side="left")
        
        self.subtitle_label = ctk.CTkLabel(
            self.header_frame, 
            text="Görsellerinizi oyun hamuru gibi esnetin, kaliteden ödün vermeden sıkıştırın.", 
            font=ctk.CTkFont(family=("Segoe UI", "SF Pro Display", "Helvetica", "Arial"), size=14),
            text_color=SUBTEXT_COLOR
        )
        self.subtitle_label.pack(side="top", anchor="w", pady=(5, 0))

        # 2. Path Selection Card
        self.path_card = ctk.CTkFrame(self, fg_color=CARD_COLOR, corner_radius=12)
        self.path_card.pack(fill="x", padx=30, pady=10)
        
        self._create_path_row(self.path_card, "📂 Kaynak Klasör", self.source_path, self._select_source, 0)
        self._create_path_row(self.path_card, "📤 Dışa Aktarılacak Klasör", self.dest_path, self._select_dest, 1)

        # 3. Settings Card
        self.settings_card = ctk.CTkFrame(self, fg_color=CARD_COLOR, corner_radius=12)
        self.settings_card.pack(fill="x", padx=30, pady=10)
        self.settings_card.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self._create_label(self.settings_card, "✨ Yeni Biçim (Format)", 0, 0)
        self.format_menu = ctk.CTkOptionMenu(
            self.settings_card, 
            values=["webp", "avif", "jpg", "png"], 
            variable=self.target_format,
            fg_color="#34353a", button_color=ACCENT_BLUE, corner_radius=8
        )
        self.format_menu.grid(row=0, column=1, padx=15, pady=20, sticky="ew")

        self.quality_label = ctk.CTkLabel(self.settings_card, text=f"Kalite: %{self.quality_val.get()}", text_color="#FFFFFF")
        self.quality_label.grid(row=0, column=2, padx=15, pady=20)
        self.quality_slider = ctk.CTkSlider(
            self.settings_card, 
            from_=10, to=100, 
            variable=self.quality_val,
            command=self._update_quality_label,
            button_color=ACCENT_BLUE, progress_color=ACCENT_BLUE
        )
        self.quality_slider.grid(row=0, column=3, padx=15, pady=20, sticky="ew")

        self._create_label(self.settings_card, "📐 Boyut Kalıbı", 1, 0)
        self.mode_menu = ctk.CTkOptionMenu(
            self.settings_card, 
            values=["px", "ratio"], 
            variable=self.resize_mode,
            command=self._on_resize_mode_change,
            fg_color="#34353a", button_color=ACCENT_BLUE, corner_radius=8
        )
        self.mode_menu.grid(row=1, column=1, padx=15, pady=20, sticky="ew")

        self.width_entry = ctk.CTkEntry(self.settings_card, placeholder_text="Genişlik (Oto)", height=35, corner_radius=8, border_color="#34353a")
        self.width_entry.grid(row=1, column=2, padx=15, pady=20, sticky="ew")
        self.height_entry = ctk.CTkEntry(self.settings_card, placeholder_text="Yükseklik (Oto)", height=35, corner_radius=8, border_color="#34353a")
        self.height_entry.grid(row=1, column=3, padx=15, pady=20, sticky="ew")

        # 4. Status and Progress
        self.status_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.status_frame.pack(fill="x", padx=30, pady=(20, 0))
        
        self.progress_label = ctk.CTkLabel(self.status_frame, text="⏳ Sistem hazır, hamurlar tahtada.", font=ctk.CTkFont(size=13), text_color=SUBTEXT_COLOR)
        self.progress_label.pack(side="top", anchor="w")
        
        self.progress_bar = ctk.CTkProgressBar(
            self, 
            width=740, 
            height=12, 
            corner_radius=10, 
            progress_color=ACCENT_GREEN,
            fg_color="#34353a"
        )
        self.progress_bar.set(0)
        self.progress_bar.pack(padx=30, pady=10)

        # 5. Action Button
        self.action_btn = ctk.CTkButton(
            self, 
            text="🗜️ SIKIŞTIRMAYI BAŞLAT", 
            font=ctk.CTkFont(size=16, weight="bold"),
            height=50,
            width=260,
            corner_radius=25,
            fg_color=ACCENT_GREEN,
            hover_color="#059669",
            command=self._handle_action
        )
        self.action_btn.pack(pady=30)

    def _create_path_row(self, parent, label_text, variable, command, row):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=15, pady=12)
        lbl = ctk.CTkLabel(frame, text=label_text, width=120, anchor="w", font=ctk.CTkFont(size=14), text_color="#FFFFFF")
        lbl.pack(side="left", padx=5)
        entry = ctk.CTkEntry(frame, textvariable=variable, height=40, corner_radius=8, border_color="#34353a", fg_color="#1A1B1E", font=ctk.CTkFont(size=13))
        entry.pack(side="left", fill="x", expand=True, padx=5)
        btn = ctk.CTkButton(frame, text="📁", width=55, height=40, font=ctk.CTkFont(size=18), fg_color="#34353a", hover_color=ACCENT_BLUE, command=command)
        btn.pack(side="left", padx=5)

    def _create_label(self, parent, text, row, col):
        lbl = ctk.CTkLabel(parent, text=text, text_color="#FFFFFF", anchor="w")
        lbl.grid(row=row, column=col, padx=15, pady=20, sticky="w")

    def _update_quality_label(self, value):
        self.quality_label.configure(text=f"Kalite: %{int(value)}")

    def _on_resize_mode_change(self, mode=None):
        mode = self.resize_mode.get()
        state = "disabled" if mode == "ratio" else "normal"
        self.width_entry.configure(state=state, fg_color="#1A1B1E")
        self.height_entry.configure(placeholder_text="Örn: 16:9" if mode == "ratio" else "Yükseklik")

    def _select_source(self):
        path = filedialog.askdirectory()
        if path: self.source_path.set(path)

    def _select_dest(self):
        path = filedialog.askdirectory()
        if path: self.dest_path.set(path)

    def _handle_action(self):
        if not self.is_running:
            self._start_optimization()
        else:
            self.is_running = False
            self.action_btn.configure(text="DURDURULUYOR...", state="disabled")

    def _start_optimization(self):
        config_data = {
            "source_dir": self.source_path.get(),
            "destination_dir": self.dest_path.get(),
            "target_format": self.target_format.get(),
            "quality": self.quality_val.get(),
            "resize": {
                "mode": self.resize_mode.get(),
                "width": int(self.width_entry.get() or 1920) if self.resize_mode.get() == "px" else 1920,
                "height": int(self.height_entry.get() or 1080) if self.resize_mode.get() == "px" else 1080,
                "ratio": self.height_entry.get() if self.resize_mode.get() == "ratio" else "16:9"
            },
            "max_workers": os.cpu_count(),
            "min_file_size_kb": 50,
            "max_file_size_mb": 500
        }

        with open("config.json", "w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=4)

        self.is_running = True
        self.action_btn.configure(text="⏹ DURDUR", fg_color=ACCENT_RED, hover_color="#dc2626")
        self.progress_label.configure(text="İşlem başlatıldı, dosyalar taranıyor...")
        self.progress_bar.configure(mode="indeterminate")
        self.progress_bar.start()
        threading.Thread(target=self._run_process, daemon=True).start()

    def _run_process(self):
        try:
            # İşlem öncesi boyut
            src_path = self.source_path.get()
            dest_path = self.dest_path.get()
            
            def get_size(p):
                total = 0
                if not os.path.exists(p): return 0
                for root, _, files in os.walk(p):
                    for f in files:
                        fp = os.path.join(root, f)
                        if not os.path.islink(fp): total += os.path.getsize(fp)
                return total

            initial_size = get_size(src_path)
            
            config = Config()
            run_bulk_optimization(config)
            
            # İşlem sonrası boyut ve tasarruf
            final_size = get_size(dest_path)
            saved_bytes = initial_size - final_size
            saved_gb = saved_bytes / (1024**3)
            
            msg = f"🎉 Squishify İşlemi Tamamlandı! {saved_gb:.2f} GB alan kazanıldı!"
            self.after(0, self._process_finished, msg)
        except Exception as e:
            self.after(0, self._process_finished, f"Hata oluştu: {str(e)}")
        finally:
            self.is_running = False

    def _process_finished(self, msg):
        self.progress_bar.stop()
        self.progress_bar.configure(mode="determinate")
        self.progress_bar.set(1)
        self.progress_label.configure(text=msg)
        self.action_btn.configure(text="▶ BAŞLAT", fg_color=ACCENT_GREEN, hover_color="#059669", state="normal")
        messagebox.showinfo("Bitti", msg)

if __name__ == "__main__":
    import multiprocessing
    import sys
    
    # GUI (windowed) mode fix for stdout/stderr
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
        
    multiprocessing.freeze_support()
    app = PhotoptimizerGUI()
    app.mainloop()
