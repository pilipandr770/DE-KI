#!/usr/bin/env python3
"""
Улучшенный скрипт для подготовки всех немецких датасетов
Игнорирует README файлы, лучше обрабатывает законы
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
GESETZE_DIR = BASE_DIR / "gesetze"

# Настройки
MAX_WORDS_PER_SAMPLE = 512
MIN_WORDS_PER_SAMPLE = 50  # Увеличим минимальный размер
MAX_SAMPLES_PER_SOURCE = None  # None = без ограничений

# Файлы для игнорирования
IGNORE_FILES = ['README.md', 'LICENSE', '.gitignore']


def clean_text(text):
    """Очистка текста от лишних символов и нормализация"""
    if not text or not isinstance(text, str):
        return ""
    
    # Удалить metadata в начале (--- ... ---)
    text = re.sub(r'^---\s*\n.*?\n---\s*\n', '', text, flags=re.DOTALL)
    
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
    # Разбить по предложениям (точка, восклицательный, вопросительный знаки)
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
    
    if not GESETZE_DIR.exists():
        print("   ❌ Директория gesetze не найдена!")
        return []
    
    all_chunks = []
    md_files = [f for f in GESETZE_DIR.rglob("*.md") 
                if f.name not in IGNORE_FILES and 'README' not in f.name]
    
    print(f"   Найдено {len(md_files)} файлов законов")
    
    # Ограничить количество файлов для теста (убрать для полной обработки)
    files_to_process = md_files  # Для полной обработки
    # files_to_process = md_files[:100]  # Для теста
    
    for md_file in tqdm(files_to_process, desc="   Обработка законов"):
        try:
            with open(md_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Очистить текст
            clean_content = clean_text(content)
            
            # Проверить, что это действительно закон (а не README)
            if len(clean_content.split()) < 100:  # Слишком короткий - вероятно не закон
                continue
            
            # Разбить на чанки
            chunks = split_into_chunks(clean_content)
            
            # Добавить метаданные
            for chunk in chunks:
                all_chunks.append({
                    "source": "bundestag_gesetze",
                    "file": str(md_file.relative_to(GESETZE_DIR)),
                    "text": chunk,
                    "category": "legal",
                    "language": "de"
                })
                
                # Ограничить количество образцов от одного источника
                if MAX_SAMPLES_PER_SOURCE and len(all_chunks) >= MAX_SAMPLES_PER_SOURCE:
                    break
            
            if MAX_SAMPLES_PER_SOURCE and len(all_chunks) >= MAX_SAMPLES_PER_SOURCE:
                break
                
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
                        "category": "qa",
                        "language": "de"
                    })
                    
                    if MAX_SAMPLES_PER_SOURCE and len(all_samples) >= MAX_SAMPLES_PER_SOURCE:
                        break
            
            if MAX_SAMPLES_PER_SOURCE and len(all_samples) >= MAX_SAMPLES_PER_SOURCE:
                break
        
        if MAX_SAMPLES_PER_SOURCE and len(all_samples) >= MAX_SAMPLES_PER_SOURCE:
            break
    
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
                    "category": "political",
                    "language": "de"
                })
            current_chunk = [speech]
            current_word_count = word_count
        
        if MAX_SAMPLES_PER_SOURCE and len(all_chunks) >= MAX_SAMPLES_PER_SOURCE:
            break
    
    # Сохранить последний чанк
    if current_chunk and current_word_count >= MIN_WORDS_PER_SAMPLE:
        all_chunks.append({
            "source": "europarl",
            "text": ' '.join(current_chunk),
            "category": "political",
            "language": "de"
        })
    
    print(f"   ✅ Получено {len(all_chunks)} чанков из EuroParl")
    return all_chunks


def process_tiger():
    """Обработка TIGER Corpus"""
    print("\n🐯 Обрабатываем TIGER Corpus...")
    
    tiger_file = DATASETS_DIR / "corpora" / "tiger" / "tiger-release-2.2.xml"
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
                        "category": "general",
                        "language": "de"
                    })
                    
                    if MAX_SAMPLES_PER_SOURCE and len(all_chunks) >= MAX_SAMPLES_PER_SOURCE:
                        break
        
        print(f"   ✅ Получено {len(all_chunks)} чанков из TIGER")
        return all_chunks
        
    except Exception as e:
        print(f"   ❌ Ошибка при обработке TIGER: {e}")
        return []


def combine_and_save(all_data):
    """Объединение и сохранение всех данных"""
    print("\n" + "=" * 70)
    print("🔄 Объединение и сохранение данных")
    print("=" * 70)
    
    # Создать выходную директорию
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Разделить на обучающий и валидационный наборы
    random.seed(42)
    
    # Для pretraining
    pretraining_data = all_data.get("pretraining", [])
    random.shuffle(pretraining_data)
    
    train_size = int(0.9 * len(pretraining_data))
    train_data = pretraining_data[:train_size]
    val_data = pretraining_data[train_size:]
    
    # Для instruction tuning
    instruction_data = all_data.get("instruction", [])
    random.shuffle(instruction_data)
    
    instr_train_size = int(0.9 * len(instruction_data))
    instr_train = instruction_data[:instr_train_size]
    instr_val = instruction_data[instr_train_size:]
    
    # Сохранить данные
    datasets_to_save = {
        "pretraining_train": train_data,
        "pretraining_val": val_data,
        "instruction_train": instr_train,
        "instruction_val": instr_val,
        "pretraining_all": pretraining_data,
        "instruction_all": instruction_data
    }
    
    for name, data in datasets_to_save.items():
        if data:  # Только если есть данные
            file_path = OUTPUT_DIR / f"{name}.jsonl"
            with open(file_path, 'w', encoding='utf-8') as f:
                for item in data:
                    f.write(json.dumps(item, ensure_ascii=False) + '\n')
            print(f"   ✅ {name}: {len(data)} образцов -> {file_path}")
    
    # Сохранить статистику
    stats = {
        "total_pretraining": len(pretraining_data),
        "total_instruction": len(instruction_data),
        "train_pretraining": len(train_data),
        "val_pretraining": len(val_data),
        "train_instruction": len(instr_train),
        "val_instruction": len(instr_val),
        "sources": defaultdict(int)
    }
    
    for item in pretraining_data:
        stats['sources'][item['source']] += 1
    
    for item in instruction_data:
        stats['sources'][item['source']] += 1
    
    stats_file = OUTPUT_DIR / "dataset_stats.json"
    with open(stats_file, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    print(f"   ✅ Статистика сохранена в: {stats_file}")
    
    return stats


def create_huggingface_dataset():
    """Создать датасет в формате HuggingFace"""
    print("\n" + "=" * 70)
    print("🤗 Создание датасета в формате HuggingFace")
    print("=" * 70)
    
    try:
        from datasets import Dataset, DatasetDict
        
        # Загрузить данные
        output_files = {
            'pretraining_train': OUTPUT_DIR / 'pretraining_train.jsonl',
            'pretraining_val': OUTPUT_DIR / 'pretraining_val.jsonl',
            'instruction_train': OUTPUT_DIR / 'instruction_train.jsonl',
            'instruction_val': OUTPUT_DIR / 'instruction_val.jsonl'
        }
        
        dataset_dict = DatasetDict()
        
        for split_name, file_path in output_files.items():
            if file_path.exists():
                data = []
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        data.append(json.loads(line))
                
                dataset_dict[split_name] = Dataset.from_list(data)
                print(f"   ✅ {split_name}: {len(data)} образцов")
        
        # Сохранить датасет
        if dataset_dict:
            output_path = OUTPUT_DIR / "german_dataset"
            dataset_dict.save_to_disk(str(output_path))
            print(f"\n✅ Датасет HuggingFace сохранён в: {output_path}")
            
            # Также сохранить в формате CSV для удобства
            for split_name in dataset_dict.keys():
                csv_path = OUTPUT_DIR / f"{split_name}.csv"
                dataset_dict[split_name].to_csv(csv_path, index=False)
                print(f"   ✅ {split_name}.csv сохранён")
        
    except ImportError:
        print("   ⚠️  библиотека 'datasets' не установлена")
        print("   Установите: pip install datasets")


def main():
    print("=" * 70)
    print("🇩🇪 Подготовка немецких датасетов для дообучения Mistral")
    print("=" * 70)
    
    # Обработать все датасеты
    all_data = {
        "pretraining": [],
        "instruction": []
    }
    
    all_data["pretraining"].extend(process_gesetze())
    all_data["pretraining"].extend(process_europarl())
    all_data["pretraining"].extend(process_tiger())
    all_data["instruction"].extend(process_germanquad())
    
    # Объединить и сохранить
    stats = combine_and_save(all_data)
    
    # Создать датасет HuggingFace
    create_huggingface_dataset()
    
    # Вывести статистику
    print("\n" + "=" * 70)
    print("📊 Итоговая статистика:")
    print("=" * 70)
    print(f"   Всего pretraining образцов: {stats['total_pretraining']}")
    print(f"   Всего instruction образцов: {stats['total_instruction']}")
    print(f"   Обучающий pretraining: {stats['train_pretraining']}")
    print(f"   Валидационный pretraining: {stats['val_pretraining']}")
    print(f"   Обучающий instruction: {stats['train_instruction']}")
    print(f"   Валидационный instruction: {stats['val_instruction']}")
    print("\n   Источники:")
    for source, count in stats['sources'].items():
        print(f"      {source}: {count}")
    
    print("\n" + "=" * 70)
    print("✅ Все данные подготовлены и сохранены в datasets/processed/")
    print("=" * 70)
    print("\nСледующие шаги:")
    print("  1. Проверьте данные в datasets/processed/")
    print("  2. Запустите скрипты для дообучения модели")
    print("  3. Оцените качество подготовленных данных")


if __name__ == "__main__":
    main()
