#!/usr/bin/env python3
"""
Скрипт для подготовки и объединения всех немецких датасетов
для дообучения модели Mistral
"""

import os
import json
import re
from pathlib import Path
from tqdm import tqdm
from collections import defaultdict
import random

# Конфигурация
BASE_DIR = Path(__file__).parent.parent
DATASETS_DIR = BASE_DIR / "datasets"
OUTPUT_DIR = BASE_DIR / "datasets" / "processed"

# Настройки
MAX_WORDS_PER_SAMPLE = 512  # Максимальное количество слов в одном образце
MIN_WORDS_PER_SAMPLE = 20   # Минимальное количество слов


def clean_text(text):
    """Очистка текста от лишних символов и нормализация"""
    if not text or not isinstance(text, str):
        return ""
    
    # Удалить HTML теги
    text = re.sub(r'<[^>]+>', '', text)
    
    # Удалить специальные символы (кроме немецких)
    text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
    
    # Заменить несколько пробелов на один
    text = re.sub(r'\s+', ' ', text)
    
    # Удалить пробелы в начале и конце
    text = text.strip()
    
    return text


def split_into_chunks(text, max_words=MAX_WORDS_PER_SAMPLE, min_words=MIN_WORDS_PER_SAMPLE):
    """Разбить текст на чанки подходящего размера"""
    sentences = re.split(r'(?<=[.!?])\s+', text)
    chunks = []
    current_chunk = []
    current_word_count = 0
    
    for sentence in sentences:
        sentence = clean_text(sentence)
        if not sentence:
            continue
        
        word_count = len(sentence.split())
        
        # Если предложение слишком длинное, разбить его
        if word_count > max_words:
            # Разбить на части
            words = sentence.split()
            for i in range(0, len(words), max_words):
                chunk = ' '.join(words[i:i+max_words])
                if len(chunk.split()) >= min_words:
                    chunks.append(chunk)
            continue
        
        # Добавить к текущему чанку
        if current_word_count + word_count <= max_words:
            current_chunk.append(sentence)
            current_word_count += word_count
        else:
            # Сохранить текущий чанк
            if current_chunk and current_word_count >= min_words:
                chunks.append(' '.join(current_chunk))
            
            # Начать новый чанк
            current_chunk = [sentence]
            current_word_count = word_count
    
    # Сохранить последний чанк
    if current_chunk and current_word_count >= min_words:
        chunks.append(' '.join(current_chunk))
    
    return chunks


def process_gesetze():
    """Обработка законов из bundestag/gesetze"""
    print("\n📚 Обрабатываем законы (bundestag/gesetze)...")
    
    gesetze_dir = BASE_DIR / "gesetze"
    if not gesetze_dir.exists():
        print("   ❌ Директория gesetze не найдена!")
        return []
    
    all_chunks = []
    md_files = list(gesetze_dir.rglob("*.md"))
    
    print(f"   Найдено {len(md_files)} файлов")
    
    for md_file in tqdm(md_files[:100], desc="   Обработка законов"):  # Ограничим для теста
        try:
            with open(md_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Удалить metadata в начале
            content = re.sub(r'^---\s*\n.*?\n---\s*\n', '', content, flags=re.DOTALL)
            
            # Очистить текст
            clean_content = clean_text(content)
            
            # Разбить на чанки
            chunks = split_into_chunks(clean_content)
            
            # Добавить метаданные
            for chunk in chunks:
                all_chunks.append({
                    "source": "bundestag_gesetze",
                    "file": str(md_file.relative_to(gesetze_dir)),
                    "text": chunk,
                    "category": "legal"
                })
                
        except Exception as e:
            print(f"   ❌ Ошибка при обработке {md_file}: {e}")
    
    print(f"   ✅ Получено {len(all_chunks)} чанков из законов")
    return all_chunks


def process_germanquad():
    """Обработка GermanQuAD"""
    print("\n💬 Обрабатываем GermanQuAD...")
    
    germanquad_file = DATASETS_DIR / "qa" / "germanquad" / "GermanQuAD-v1.0.0.json"
    if not germanquad_file.exists():
        germanquad_file = DATASETS_DIR / "qa" / "germanquad" / "GermanQuAD-sample.json"
        if not germanquad_file.exists():
            print("   ❌ GermanQuAD не найден!")
            return []
    
    with open(germanquad_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    all_samples = []
    
    for article in data.get("data", []):
        for paragraph in article.get("paragraphs", []):
            context = clean_text(paragraph.get("context", ""))
            
            for qa in paragraph.get("qas", []):
                question = clean_text(qa.get("question", ""))
                answers = [clean_text(ans.get("text", "")) for ans in qa.get("answers", [])]
                
                if question and answers:
                    # Формат для instruction tuning
                    prompt = f"### Frage: {question}\n\n### Kontext: {context}\n\n### Antwort:"
                    completion = f" {answers[0]}"
                    
                    all_samples.append({
                        "source": "germanquad",
                        "prompt": prompt,
                        "completion": completion,
                        "category": "qa"
                    })
    
    print(f"   ✅ Получено {len(all_samples)} образцов для instruction tuning")
    return all_samples


def process_europarl():
    """Обработка EuroParl"""
    print("\n🏛️  Обрабатываем EuroParl...")
    
    europarl_file = DATASETS_DIR / "corpora" / "europarl" / "europarl-v10.de-en.de"
    if not europarl_file.exists():
        europarl_file = DATASETS_DIR / "corpora" / "europarl" / "europarl-sample.txt"
        if not europarl_file.exists():
            print("   ❌ EuroParl не найден!")
            return []
    
    with open(europarl_file, 'r', encoding='utf-8') as f:
        speeches = [line.strip() for line in f if line.strip()]
    
    all_chunks = []
    
    # Объединить речи в чанки
    current_chunk = []
    current_word_count = 0
    
    for speech in speeches:
        speech = clean_text(speech)
        if not speech:
            continue
        
        word_count = len(speech.split())
        
        if current_word_count + word_count <= MAX_WORDS_PER_SAMPLE:
            current_chunk.append(speech)
            current_word_count += word_count
        else:
            if current_chunk and current_word_count >= MIN_WORDS_PER_SAMPLE:
                all_chunks.append({
                    "source": "europarl",
                    "text": ' '.join(current_chunk),
                    "category": "political"
                })
            current_chunk = [speech]
            current_word_count = word_count
    
    # Сохранить последний чанк
    if current_chunk and current_word_count >= MIN_WORDS_PER_SAMPLE:
        all_chunks.append({
            "source": "europarl",
            "text": ' '.join(current_chunk),
            "category": "political"
        })
    
    print(f"   ✅ Получено {len(all_chunks)} чанков из EuroParl")
    return all_chunks


def process_tiger():
    """Обработка TIGER Corpus"""
    print("\n🐯 Обрабатываем TIGER Corpus...")
    
    tiger_file = DATASETS_DIR / "corpora" / "tiger" / "tiger-corpus.xml"
    if not tiger_file.exists():
        tiger_file = DATASETS_DIR / "corpora" / "tiger" / "tiger-sample.xml"
        if not tiger_file.exists():
            print("   ❌ TIGER Corpus не найден!")
            return []
    
    try:
        import xml.etree.ElementTree as ET
        tree = ET.parse(tiger_file)
        root = tree.getroot()
        
        all_chunks = []
        
        for s in root.findall('s'):
            words = []
            for t in s.findall('.//terminals/t'):
                word = t.get('word', '')
                if word:
                    words.append(word)
            
            if words:
                text = ' '.join(words)
                if len(text.split()) >= MIN_WORDS_PER_SAMPLE:
                    all_chunks.append({
                        "source": "tiger",
                        "text": text,
                        "category": "general"
                    })
        
        print(f"   ✅ Получено {len(all_chunks)} чанков из TIGER")
        return all_chunks
        
    except Exception as e:
        print(f"   ❌ Ошибка при обработке TIGER: {e}")
        return []


def combine_datasets():
    """Объединение всех датасетов"""
    print("\n" + "=" * 70)
    print("🔄 Объединение всех датасетов")
    print("=" * 70)
    
    # Собрать все данные
    all_data = {
        "pretraining": [],  # Для continued pretraining
        "instruction": []  # Для instruction fine-tuning
    }
    
    # Обработать все датасеты
    all_data["pretraining"].extend(process_gesetze())
    all_data["pretraining"].extend(process_europarl())
    all_data["pretraining"].extend(process_tiger())
    all_data["instruction"].extend(process_germanquad())
    
    # Статистика
    print("\n" + "=" * 70)
    print("📊 Статистика по датасетам:")
    print("=" * 70)
    print(f"   Pretraining данные: {len(all_data['pretraining'])} образцов")
    print(f"   Instruction данные: {len(all_data['instruction'])} образцов")
    
    # Сохранить результаты
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Сохранить pretraining данные
    pretraining_file = OUTPUT_DIR / "pretraining_dataset.jsonl"
    with open(pretraining_file, 'w', encoding='utf-8') as f:
        for item in all_data['pretraining']:
            f.write(json.dumps(item, ensure_ascii=False) + '\n')
    print(f"\n✅ Pretraining данные сохранены в: {pretraining_file}")
    
    # Сохранить instruction данные
    instruction_file = OUTPUT_DIR / "instruction_dataset.jsonl"
    with open(instruction_file, 'w', encoding='utf-8') as f:
        for item in all_data['instruction']:
            f.write(json.dumps(item, ensure_ascii=False) + '\n')
    print(f"✅ Instruction данные сохранены в: {instruction_file}")
    
    # Сохранить статистику
    stats = {
        "total_pretraining_samples": len(all_data['pretraining']),
        "total_instruction_samples": len(all_data['instruction']),
        "sources": defaultdict(int)
    }
    
    for item in all_data['pretraining']:
        stats['sources'][item['source']] += 1
    
    for item in all_data['instruction']:
        stats['sources'][item['source']] += 1
    
    stats_file = OUTPUT_DIR / "dataset_stats.json"
    with open(stats_file, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    print(f"✅ Статистика сохранена в: {stats_file}")
    
    return all_data


def create_huggingface_dataset():
    """Создать датасет в формате HuggingFace"""
    print("\n" + "=" * 70)
    print("🤗 Создание датасета в формате HuggingFace")
    print("=" * 70)
    
    try:
        from datasets import Dataset, DatasetDict
        
        # Загрузить данные
        pretraining_file = OUTPUT_DIR / "pretraining_dataset.jsonl"
        instruction_file = OUTPUT_DIR / "instruction_dataset.jsonl"
        
        if pretraining_file.exists():
            pretraining_data = []
            with open(pretraining_file, 'r', encoding='utf-8') as f:
                for line in f:
                    pretraining_data.append(json.loads(line))
            
            pretraining_dataset = Dataset.from_list(pretraining_data)
            print(f"   ✅ Pretraining датасет: {len(pretraining_dataset)} образцов")
        
        if instruction_file.exists():
            instruction_data = []
            with open(instruction_file, 'r', encoding='utf-8') as f:
                for line in f:
                    instruction_data.append(json.loads(line))
            
            instruction_dataset = Dataset.from_list(instruction_data)
            print(f"   ✅ Instruction датасет: {len(instruction_dataset)} образцов")
        
        # Сохранить датасет
        if pretraining_file.exists() or instruction_file.exists():
            dataset_dict = DatasetDict()
            if pretraining_file.exists():
                dataset_dict['pretraining'] = pretraining_dataset
            if instruction_file.exists():
                dataset_dict['instruction'] = instruction_dataset
            
            output_path = OUTPUT_DIR / "german_dataset"
            dataset_dict.save_to_disk(str(output_path))
            print(f"\n✅ Датасет HuggingFace сохранён в: {output_path}")
        
    except ImportError:
        print("   ⚠️  библиотека 'datasets' не установлена")
        print("   Установите: pip install datasets")


def main():
    print("=" * 70)
    print("🇩🇪 Подготовка немецких датасетов для дообучения Mistral")
    print("=" * 70)
    
    # Объединить все датасеты
    all_data = combine_datasets()
    
    # Создать датасет HuggingFace
    create_huggingface_dataset()
    
    print("\n" + "=" * 70)
    print("✅ Все датасеты подготовлены и сохранены в datasets/processed/")
    print("=" * 70)
    print("\nСледующие шаги:")
    print("  1. Проверьте данные в datasets/processed/")
    print("  2. Запустите скрипты для дообучения модели")
    print("  3. Оцените качество подготовленных данных")


if __name__ == "__main__":
    main()
