#!/usr/bin/env python3
"""
Скрипт для анализа и очистки немецких законов из bundestag/gesetze
"""

import os
import re
from pathlib import Path
from collections import Counter
import json
from tqdm import tqdm

# Конфигурация
GESETZE_DIR = Path("../gesetze")
OUTPUT_DIR = Path("../datasets/legal/processed")

# Статистика
stats = {
    "total_files": 0,
    "total_paragraphs": 0,
    "total_words": 0,
    "total_chars": 0,
    "laws_by_category": Counter(),
    "avg_paragraph_length": 0,
    "paragraph_lengths": []
}

def clean_text(text):
    """Очистка текста от лишних символов"""
    # Удалить metadata в начале (--- ... ---)
    text = re.sub(r'^---\s*\n.*?\n---\s*\n', '', text, flags=re.DOTALL)
    
    # Удалить HTML теги (если есть)
    text = re.sub(r'<[^>]+>', '', text)
    
    # Удалить специальные символы
    text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
    
    # Нормализовать пробелы
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()

def extract_paragraphs(text):
    """Извлечение параграфов из текста закона"""
    # Разбить по маркерам параграфов
    # Формат: § 1, § 2, Artikel 1, Absatz 1, и т.д.
    paragraph_pattern = r'(§\s*\d+[a-z]*(?:\s*\([^)]+\))?|Artikel\s+\d+|Abs\.\s*\d+|[A-ZÄÖÜ][^\n]*?(?=\n\n|\n§|\nArtikel|\Z))'
    
    # Простой вариант: разбить по двойным переносам строк
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    
    return paragraphs

def analyze_law_file(file_path):
    """Анализ одного файла закона"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Очистка
    clean_content = clean_text(content)
    
    # Извлечение параграфов
    paragraphs = extract_paragraphs(clean_content)
    
    # Статистика
    word_count = len(clean_content.split())
    char_count = len(clean_content)
    
    # Длина параграфов
    paragraph_lengths = [len(p.split()) for p in paragraphs]
    
    return {
        "file_path": str(file_path),
        "clean_content": clean_content,
        "paragraphs": paragraphs,
        "word_count": word_count,
        "char_count": char_count,
        "paragraph_count": len(paragraphs),
        "avg_paragraph_length": sum(paragraph_lengths) / len(paragraph_lengths) if paragraph_lengths else 0,
        "paragraph_lengths": paragraph_lengths
    }

def process_law(law_data, output_dir):
    """Обработка и сохранение закона в структурированном виде"""
    # Определить категорию из пути
    relative_path = Path(law_data["file_path"]).relative_to(GESETZE_DIR)
    category = relative_path.parts[0] if len(relative_path.parts) > 1 else "other"
    
    # Создать директорию для категории
    category_dir = output_dir / category
    category_dir.mkdir(parents=True, exist_ok=True)
    
    # Сохранить в JSON
    output_file = category_dir / f"{Path(law_data['file_path']).stem}.json"
    
    output_data = {
        "source": str(law_data["file_path"]),
        "category": category,
        "statistics": {
            "word_count": law_data["word_count"],
            "char_count": law_data["char_count"],
            "paragraph_count": law_data["paragraph_count"],
            "avg_paragraph_length": round(law_data["avg_paragraph_length"], 2)
        },
        "content": law_data["clean_content"],
        "paragraphs": law_data["paragraphs"]
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    return output_file

def main():
    print("=" * 60)
    print("📊 Анализ немецких законов")
    print("=" * 60)
    
    # Создать выходную директорию
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Найти все Markdown файлы
    md_files = list(GESETZE_DIR.rglob("*.md"))
    print(f"\n📁 Найдено файлов: {len(md_files)}")
    
    # Обработать файлы
    processed_count = 0
    for file_path in tqdm(md_files[:100], desc="Обработка файлов"):  # Ограничим 100 для теста
        try:
            law_data = analyze_law_file(file_path)
            
            # Обновить статистику
            stats["total_files"] += 1
            stats["total_paragraphs"] += law_data["paragraph_count"]
            stats["total_words"] += law_data["word_count"]
            stats["total_chars"] += law_data["char_count"]
            stats["laws_by_category"][Path(file_path).parent.name] += 1
            stats["paragraph_lengths"].extend(law_data["paragraph_lengths"])
            
            # Сохранить обработанный файл
            output_file = process_law(law_data, OUTPUT_DIR)
            processed_count += 1
            
        except Exception as e:
            print(f"\n❌ Ошибка при обработке {file_path}: {e}")
    
    # Вывести статистику
    print("\n" + "=" * 60)
    print("📈 Статистика:")
    print("=" * 60)
    print(f"Обработано файлов: {processed_count}")
    print(f"Всего параграфов: {stats['total_paragraphs']}")
    print(f"Всего слов: {stats['total_words']:,}")
    print(f"Всего символов: {stats['total_chars']:,}")
    
    if stats["paragraph_lengths"]:
        avg_length = sum(stats["paragraph_lengths"]) / len(stats["paragraph_lengths"])
        print(f"Средняя длина параграфа: {avg_length:.1f} слов")
    
    print("\n📁 Категории законов:")
    for category, count in stats["laws_by_category"].most_common(10):
        print(f"   {category}: {count} файлов")
    
    print("\n✅ Обработанные файлы сохранены в:", OUTPUT_DIR)

if __name__ == "__main__":
    main()
