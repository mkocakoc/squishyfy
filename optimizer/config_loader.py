import json
import os

class Config:
    def __init__(self, config_path="config.json"):
        with open(config_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        self.source_dir = data.get("source_dir", "input")
        self.destination_dir = data.get("destination_dir", "output")
        self.target_format = data.get("target_format", "webp").lower()
        self.quality = data.get("quality", 80)
        self.resize_config = data.get("resize", {})
        self.max_workers = data.get("max_workers", os.cpu_count())
        self.min_file_size_kb = data.get("min_file_size_kb", 0)
        self.max_file_size_mb = data.get("max_file_size_mb", 500) # 500MB varsayılan limit

    def get_resize_dimensions(self, current_width, current_height):
        mode = self.resize_config.get("mode", "px")
        
        if mode == "ratio":
            ratio_str = self.resize_config.get("ratio", "16:9")
            r_w, r_h = map(int, ratio_str.split(":"))
            
            # Oran koruyarak sığdır (Fit within ratio)
            target_ratio = r_w / r_h
            current_ratio = current_width / current_height
            
            if current_ratio > target_ratio:
                # Genişliğe göre ayarla
                new_width = current_width
                new_height = int(current_width / target_ratio)
            else:
                # Yüksekliğe göre ayarla
                new_height = current_height
                new_width = int(current_height * target_ratio)
            return (new_width, new_height)
            
        elif mode == "px":
            new_width = self.resize_config.get("width", current_width)
            new_height = self.resize_config.get("height", current_height)
            return (new_width, new_height)
            
        return (current_width, current_height)
