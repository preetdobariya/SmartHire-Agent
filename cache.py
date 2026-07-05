import hashlib
import json
import os

CACHE_FILE = "JSON/ocr_cache.json"


def load_cache():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(cache):
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)


def get_file_hash(file_path):
    hasher = hashlib.sha256()
    with open(file_path, 'rb') as f:
        while chunk := f.read(8192):
            hasher.update(chunk)
    return hasher.hexdigest()


def extract_text_with_cache(file_path, ocr_function):
    cache = load_cache()
    file_hash = get_file_hash(file_path)

    if file_hash in cache:
        print("Loaded from cache")
        return cache[file_hash]
    else:
        print("Running OCR...")
        text = ocr_function(file_path)
        cache[file_hash] = text
        save_cache(cache)
        return text


def clear_ocr_cache():
    """Clear all cached OCR data"""
    if os.path.exists(CACHE_FILE):
        os.remove(CACHE_FILE)
        print(f"Cleared {CACHE_FILE}")
        return "Cache cleared successfully!"
    else:
        return "Cache file not found."
