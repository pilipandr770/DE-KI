#!/bin/bash

# Скрипт для скачивания всех немецких датасетов
# Запускать: bash scripts/download_full_datasets.sh

set -e

echo "=========================================="
echo "🇩🇪 Скачивание немецких датасетов"
echo "=========================================="

# Директории
BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATASETS_DIR="$BASE_DIR/datasets"

echo ""
echo "📁 Базовая директория: $BASE_DIR"
echo "📁 Директория датасетов: $DATASETS_DIR"

# Создать директории
mkdir -p "$DATASETS_DIR/qa/germanquad"
mkdir -p "$DATASETS_DIR/corpora/europarl"
mkdir -p "$DATASETS_DIR/corpora/tiger"
mkdir -p "$DATASETS_DIR/legal/gesetze_im_internet"

# 1. GermanQuAD
echo ""
echo "📥 Скачиваем GermanQuAD..."
if [ ! -f "$DATASETS_DIR/qa/germanquad/GermanQuAD-v1.0.0.json" ]; then
    echo "   Скачиваем с GitHub..."
    wget -q --show-progress -O "$DATASETS_DIR/qa/germanquad/GermanQuAD-v1.0.0.json" \
        "https://github.com/neulab/GermanQuAD/raw/master/GermanQuAD-v1.0.0.json" || \
    wget -q --show-progress -O "$DATASETS_DIR/qa/germanquad/GermanQuAD-v1.0.0.json" \
        "https://huggingface.co/datasets/deepset/germanquad/resolve/main/germanquad-v1.0.0.json" || \
    echo "   ❌ Не удалось скачать GermanQuAD"
else
    echo "   ✅ GermanQuAD уже скачан"
fi

# 2. EuroParl
echo ""
echo "📥 Скачиваем EuroParl..."
if [ ! -f "$DATASETS_DIR/corpora/europarl/europarl-v10.de-en.de" ]; then
    echo "   Скачиваем немецко-английскую часть..."
    wget -q --show-progress -O "$DATASETS_DIR/corpora/europarl/europarl-v10.de-en.de" \
        "http://www.statmt.org/europarl/v10/training/europarl-v10.de-en.de" || \
    echo "   ❌ Не удалось скачать EuroParl"
else
    echo "   ✅ EuroParl уже скачан"
fi

# 3. TIGER Corpus
echo ""
echo "📥 Скачиваем TIGER Corpus..."
if [ ! -f "$DATASETS_DIR/corpora/tiger/tiger-release-2.2.xml.gz" ]; then
    echo "   Скачиваем с официального сайта..."
    echo "   ⚠️  TIGER требует регистрации на сайте IMS Stuttgart"
    echo "   Пожалуйста, скачайте вручную:"
    echo "   1. Перейдите на https://www.ims.uni-stuttgart.de/forschung/ressourcen/korpora/tiger.html"
    echo "   2. Заполните форму запроса"
    echo "   3. Скачайте tiger-release-2.2.xml.gz"
    echo "   4. Разместите в $DATASETS_DIR/corpora/tiger/"
else
    echo "   ✅ TIGER Corpus уже скачан"
fi

# 4. Gesetze im Internet XML
echo ""
echo "📥 Скачиваем XML архив законов..."
if [ ! -d "$DATASETS_DIR/legal/gesetze_im_internet/Data" ]; then
    echo "   Клонируем репозиторий QuantLaw/gesetze-im-internet..."
    git clone --depth 1 --branch Data \
        https://github.com/QuantLaw/gesetze-im-internet.git \
        "$DATASETS_DIR/legal/gesetze_im_internet" || \
    echo "   ❌ Не удалось клонировать репозиторий"
else
    echo "   ✅ XML архив законов уже скачан"
fi

# 5. Дополнительные датасеты
echo ""
echo "📥 Дополнительные датасеты..."

# German Wikipedia
if [ ! -f "$DATASETS_DIR/corpora/wikipedia/dewiki-latest-pages-articles.xml.bz2" ]; then
    echo "   Скачиваем German Wikipedia (опционально)..."
    echo "   ⚠️  Файл очень большой (~20GB)"
    echo "   Чтобы скачать, выполните:"
    echo "   wget https://dumps.wikimedia.org/dewiki/latest/dewiki-latest-pages-articles.xml.bz2"
fi

# German News Articles (опционально)
echo ""
echo "   Для новостных статей:"
echo "   - Taz: https://taz.de/Archiv-Suche/"
echo "   - Spiegel: https://www.spiegel.de/"
echo "   - Zeit: https://www.zeit.de/"

# 6. Проверка скачанных файлов
echo ""
echo "=========================================="
echo "✅ Проверка скачанных файлов"
echo "=========================================="

echo ""
echo "Скачанные файлы:"
find "$DATASETS_DIR" -type f -name "*.json" -o -name "*.txt" -o -name "*.xml*" | while read file; do
    size=$(du -h "$file" | cut -f1)
    echo "   📄 $file ($size)"
done

echo ""
echo "Скачанные директории:"
find "$DATASETS_DIR" -mindepth 1 -maxdepth 2 -type d | while read dir; do
    count=$(find "$dir" -type f | wc -l)
    echo "   📁 $dir ($count файлов)"
done

echo ""
echo "=========================================="
echo "✅ Скачивание завершено!"
echo "=========================================="
echo ""
echo "Следующий шаг:"
echo "  bash scripts/prepare_datasets.sh"
