#!/usr/bin/env python3
"""
Скрипт для конвертации XML законов из gesetze-im-internet в JSON
"""

import os
import xml.etree.ElementTree as ET
import json
from pathlib import Path
from tqdm import tqdm
import re

# Конфигурация
XML_DIR = Path("../datasets/legal/gesetze_im_internet/Data")
OUTPUT_DIR = Path("../datasets/legal/gesetze_json")

# Настройки парсинга
NAMESPACES = {
    'gii': 'http://www.gesetze-im-internet.de/normenschema-2-0'
}

def parse_xml_file(xml_file):
    """Парсинг XML файла закона"""
    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()
    except Exception as e:
        print(f"❌ Ошибка парсинга {xml_file}: {e}")
        return None
    
    # Извлечение метаданных
    meta = {}
    
    # Название закона
    title_elem = root.find('.//gii:kurzbezeichnung', NAMESPACES)
    if title_elem is not None:
        meta['title'] = title_elem.text
    
    # Полное название
    langtitle_elem = root.find('.//gii:langbezeichnung', NAMESPACES)
    if langtitle_elem is not None:
        meta['long_title'] = langtitle_elem.text
    
    # Дата
    datum_elem = root.find('.//gii:ausfertigungsdatum', NAMESPACES)
    if datum_elem is not None:
        meta['date'] = datum_elem.text
    
    # Извлечение норм (статей, параграфов)
    norms = []
    for norm_elem in root.findall('.//gii:norm', NAMESPACES):
        norm_data = parse_norm(norm_elem)
        if norm_data:
            norms.append(norm_data)
    
    return {
        "meta": meta,
        "norms": norms,
        "source": str(xml_file)
    }

def parse_norm(norm_elem):
    """Парсинг отдельной нормы (статьи, параграфа)"""
    norm_data = {}
    
    # ID нормы
    norm_id_elem = norm_elem.find('.//gii:normid', NAMESPACES)
    if norm_id_elem is not None:
        norm_data['id'] = norm_id_elem.text
    
    # Заголовок нормы
    norm_titel_elem = norm_elem.find('.//gii:normtitel', NAMESPACES)
    if norm_titel_elem is not None:
        norm_data['title'] = norm_titel_elem.text
    
    # Содержимое нормы
    content_elems = norm_elem.findall('.//gii:normtext//gii:content', NAMESPACES)
    content = ' '.join([elem.text or '' for elem in content_elems])
    
    # Очистка HTML-подобных тегов
    content = re.sub(r'<[^>]+>', '', content)
    content = re.sub(r'\s+', ' ', content).strip()
    
    if content:
        norm_data['content'] = content
    
    # Подразделы (Absatz)
    absatz_elems = norm_elem.findall('.//gii:absatz', NAMESPACES)
    if absatz_elems:
        norm_data['absatz'] = []
        for absatz in absatz_elems:
            absatz_text = ' '.join([elem.text or '' for elem in absatz.findall('.//gii:content', NAMESPACES)])
            absatz_text = re.sub(r'<[^>]+>', '', absatz_text)
            absatz_text = re.sub(r'\s+', ' ', absatz_text).strip()
            if absatz_text:
                norm_data['absatz'].append(absatz_text)
    
    return norm_data if norm_data.get('content') or norm_data.get('absatz') else None

def convert_xml_to_json(xml_file, output_file):
    """Конвертация XML файла в JSON"""
    data = parse_xml_file(xml_file)
    if data is None:
        return False
    
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"❌ Ошибка сохранения {output_file}: {e}")
        return False

def main():
    print("=" * 60)
    print("🔄 Конвертация XML законов в JSON")
    print("=" * 60)
    
    # Создать выходную директорию
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Найти все XML файлы
    if not XML_DIR.exists():
        print(f"❌ Директория {XML_DIR} не существует!")
        print("   Сначала скачайте XML файлы из QuantLaw/gesetze-im-internet")
        return
    
    xml_files = list(XML_DIR.rglob("*.xml"))
    print(f"\n📁 Найдено XML файлов: {len(xml_files)}")
    
    # Обработать файлы
    success_count = 0
    for xml_file in tqdm(xml_files[:100], desc="Конвертация файлов"):  # Ограничим 100 для теста
        try:
            relative_path = xml_file.relative_to(XML_DIR)
            output_file = OUTPUT_DIR / relative_path.with_suffix('.json')
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            if convert_xml_to_json(xml_file, output_file):
                success_count += 1
                
        except Exception as e:
            print(f"\n❌ Ошибка при обработке {xml_file}: {e}")
    
    print(f"\n✅ Успешно сконвертировано: {success_count} файлов")
    print(f"📁 Результаты сохранены в: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
