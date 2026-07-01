#!/usr/bin/env python3
"""
Скрипт для скачивания немецких датасетов
"""

import os
import requests
import json
from pathlib import Path
from tqdm import tqdm
import subprocess

# Конфигурация
DATASETS_DIR = Path("../datasets")

# Список датасетов для скачивания
DATASETS = {
    "germanquad": {
        "url": "https://github.com/neulab/GermanQuAD/raw/master/GermanQuAD-v1.0.0.json",
        "path": DATASETS_DIR / "qa" / "germanquad" / "GermanQuAD.json",
        "description": "Немецкий вопрос-ответ датасет (аналог SQuAD)"
    },
    "tiger_corpus": {
        "url": "https://www.ims.uni-stuttgart.de/forschung/ressourcen/korpora/tiger.html",
        "path": DATASETS_DIR / "corpora" / "tiger",
        "description": "ТIGER Corpus (аннотированный немецкий корпус)",
        "manual": True  # Нужно скачивать вручную
    },
    "europarl": {
        "url": "http://www.statmt.org/europarl/v10/training/europarl-v10.de-en.de",
        "path": DATASETS_DIR / "corpora" / "europarl" / "europarl-de.txt",
        "description": "Европарламентский корпус (немецкий)"
    }
}

def download_file(url, save_path, description=""):
    """Скачать файл с прогресс-баром"""
    print(f"\n📥 Скачиваем: {description}")
    print(f"   URL: {url}")
    print(f"   Сохранение в: {save_path}")
    
    try:
        # Создать директорию
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Скачать с прогресс-баром
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        block_size = 1024  # 1 KB
        
        with open(save_path, 'wb') as f:
            for data in tqdm(response.iter_content(block_size),
                           total=total_size//block_size,
                           unit='KB',
                           unit_scale=True):
                f.write(data)
        
        print(f"✅ Успешно скачан: {save_path}")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при скачивании {url}: {e}")
        return False

def clone_repository(repo_url, target_dir, description=""):
    """Клонировать GitHub репозиторий"""
    print(f"\n📥 Клонируем репозиторий: {description}")
    print(f"   URL: {repo_url}")
    print(f"   Целевая директория: {target_dir}")
    
    try:
        Path(target_dir).mkdir(parents=True, exist_ok=True)
        result = subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, target_dir],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print(f"✅ Успешно клонирован: {target_dir}")
            return True
        else:
            print(f"❌ Ошибка при клонировании: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def main():
    print("=" * 60)
    print("🇩🇪 Скачивание немецких датасетов")
    print("=" * 60)
    
    # Скачать GermanQuAD
    download_file(
        DATASETS["germanquad"]["url"],
        DATASETS["germanquad"]["path"],
        DATASETS["germanquad"]["description"]
    )
    
    # Клонировать другие репозитории
    clone_repository(
        "https://github.com/QuantLaw/gesetze-im-internet.git",
        DATASETS_DIR / "legal" / "gesetze_im_internet",
        "XML архив законов"
    )
    
    clone_repository(
        "https://github.com/maxsagt/de_laws_to_json.git",
        DATASETS_DIR / "legal" / "de_laws_to_json",
        "Скрипты для конвертации законов в JSON"
    )
    
    print("\n" + "=" * 60)
    print("✅ Готово! Датасеты скачаны в директорию datasets/")
    print("=" * 60)

if __name__ == "__main__":
    main()
