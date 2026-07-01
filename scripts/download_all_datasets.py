#!/usr/bin/env python3
"""
Скрипт для скачивания всех немецких датасетов
Можно запускать по частям при наличии интернета
"""

import os
import requests
import subprocess
from pathlib import Path
from tqdm import tqdm
import json

# Конфигурация
BASE_DIR = Path(__file__).parent.parent
DATASETS_DIR = BASE_DIR / "datasets"

# Список датасетов для скачивания
DATASETS = {
    "GermanQuAD": {
        "type": "github_repo",
        "url": "https://github.com/neulab/GermanQuAD.git",
        "target": DATASETS_DIR / "qa" / "germanquad",
        "description": "Немецкий вопрос-ответ датасет (14,000 вопросов)",
        "files": ["GermanQuAD-v1.0.0.json"]
    },
    "Gesetze-im-Internet XML": {
        "type": "github_repo",
        "url": "https://github.com/QuantLaw/gesetze-im-internet.git",
        "target": DATASETS_DIR / "legal" / "gesetze_im_internet",
        "description": "XML архив немецких законов",
        "branch": "Data"
    },
    "EuroParl DE": {
        "type": "direct_download",
        "url": "http://www.statmt.org/europarl/v10/training/europarl-v10.de-en.de",
        "target": DATASETS_DIR / "corpora" / "europarl" / "europarl-v10.de-en.de",
        "description": "Немецкая часть EuroParl корпуса (~50M слов)"
    },
    "TIGER Corpus": {
        "type": "manual",
        "url": "https://www.ims.uni-stuttgart.de/forschung/ressourcen/korpora/tiger.html",
        "target": DATASETS_DIR / "corpora" / "tiger",
        "description": "ТIGER Corpus - аннотированный немецкий корпус"
    }
}

def download_with_retry(url, target_path, max_retries=3):
    """Скачать файл с повторными попытками"""
    for attempt in range(max_retries):
        try:
            print(f"  Попытка {attempt + 1}/{max_retries}: Скачиваем {url}")
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            target_path.parent.mkdir(parents=True, exist_ok=True)
            
            total_size = int(response.headers.get('content-length', 0))
            with open(target_path, 'wb') as f:
                for data in tqdm(response.iter_content(chunk_size=8192),
                               total=total_size//8192,
                               unit='KB',
                               unit_scale=True):
                    f.write(data)
            
            print(f"  ✅ Успешно скачан: {target_path}")
            return True
            
        except Exception as e:
            print(f"  ❌ Ошибка: {e}")
            if attempt == max_retries - 1:
                return False
    
    return False

def clone_repository(repo_url, target_dir, branch=None, depth=1):
    """Клонировать GitHub репозиторий"""
    try:
        target_dir.parent.mkdir(parents=True, exist_ok=True)
        
        cmd = ["git", "clone", "--depth", str(depth)]
        if branch:
            cmd.extend(["--branch", branch])
        cmd.extend([repo_url, str(target_dir)])
        
        print(f"  Выполняем: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            print(f"  ✅ Успешно клонирован: {target_dir}")
            return True
        else:
            print(f"  ❌ Ошибка: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"  ❌ Ошибка: {e}")
        return False

def download_dataset(dataset_name, dataset_config):
    """Скачать один датасет"""
    print(f"\n📥 Скачиваем: {dataset_name}")
    print(f"   Описание: {dataset_config['description']}")
    
    if dataset_config["type"] == "github_repo":
        success = clone_repository(
            dataset_config["url"],
            dataset_config["target"],
            branch=dataset_config.get("branch")
        )
        
        # Если клонирование не удалось, попробуем скачать конкретные файлы
        if not success and "files" in dataset_config:
            print(f"   Пробуем скачать файлы напрямую...")
            for file_name in dataset_config["files"]:
                file_url = f"{dataset_config['url'].replace('.git', '/raw/main')}/{file_name}"
                file_path = dataset_config["target"] / file_name
                download_with_retry(file_url, file_path)
    
    elif dataset_config["type"] == "direct_download":
        success = download_with_retry(
            dataset_config["url"],
            dataset_config["target"]
        )
    
    else:
        print(f"   ⚠️  Для {dataset_name} требуется ручное скачивание")
        print(f"   URL: {dataset_config['url']}")
        print(f"   Сохраните в: {dataset_config['target']}")

def main():
    print("=" * 70)
    print("🇩🇪 Скачивание немецких датасетов для DE-KI")
    print("=" * 70)
    
    # Создать директории
    (DATASETS_DIR / "qa").mkdir(parents=True, exist_ok=True)
    (DATASETS_DIR / "legal").mkdir(parents=True, exist_ok=True)
    (DATASETS_DIR / "corpora").mkdir(parents=True, exist_ok=True)
    
    # Скачать датасеты
    for name, config in DATASETS.items():
        download_dataset(name, config)
    
    print("\n" + "=" * 70)
    print("✅ Процесс скачивания завершён")
    print("=" * 70)
    print("\n📁 Датасеты сохранены в:", DATASETS_DIR)
    print("\nДля ручного скачивания:")
    for name, config in DATASETS.items():
        if config["type"] == "manual":
            print(f"  - {name}: {config['url']}")

if __name__ == "__main__":
    main()
