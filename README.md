# Spotify Recommender

Content-based music recommender: по названию трека и артисту возвращает топ-N похожих треков из каталога (~90k) по cosine similarity.

Вектор трека: **11 аудио-признаков** (после RobustScaler) + **one-hot жанров** (MultiLabelBinarizer). Популярность и имя в similarity не входят.

> **Важно:** API и Docker **не работают на «сыром» CSV** с Kaggle/Hugging Face. Нужны готовые артефакты в `artifacts/` (матрица признаков + meta + scaler + MLB), которые собираются в `notebooks/01_recommender.ipynb`. Либо клонируйте этот репозиторий с уже выложенными `*.joblib`, либо прогоните ноутбук сами.

## Датасет (откуда скачать)

Использовался публичный **Spotify Tracks Dataset** (~114 000 строк, ~125 жанров). Колонки: `track_id`, `artists`, `track_name`, audio features (`danceability`, `energy`, …), `track_genre` и др.

**Скачать CSV:**

- Kaggle: [Spotify Tracks Dataset (maharshipandya)](https://www.kaggle.com/datasets/maharshipandya/-spotify-tracks-dataset) — нужен аккаунт Kaggle  
- Hugging Face (тот же датасет): [maharshipandya/spotify-tracks-dataset](https://huggingface.co/datasets/maharshipandya/spotify-tracks-dataset)  
- Альтернатива с тем же порядком величины: [vancenceho/spotify-tracks](https://huggingface.co/datasets/vancenceho/spotify-tracks) (~114k rows)

Положите файл, например, как `dataset.csv` и укажите путь в ноутбуке. **Подставление другого CSV без пересборки артефактов сломает рекомендации** (другие `track_id`, жанры, шкалы).

## Структура проекта

```
spotify-recommender/
├── app/
│   ├── main.py           # FastAPI
│   └── recommender.py    # загрузка артефактов + recommend
├── notebooks/
│   └── 01_recommender.ipynb
├── artifacts/
│   ├── scaler.joblib
│   ├── features_matrix.joblib   # X_combined (~86 MB), в коде также ищется X_scaled.joblib
│   ├── mlb.joblib
│   └── tracks_meta.csv
├── requirements.txt
├── Dockerfile
└── README.md
```

## Требования

- Python 3.11+
- Docker Desktop (опционально)

## Быстрый старт (Docker)

```bash
docker build -t spotify-recommender .
docker run -p 8000:8000 spotify-recommender
```

Проверка:

- Health: http://localhost:8000/health
- Swagger: http://localhost:8000/docs

## Локальный запуск (без Docker)

```bash
pip install -r requirements.txt
```

Windows PowerShell:

```powershell
cd spotify-recommender
$env:ARTIFACTS_DIR = "$PWD\artifacts"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API

### `GET /health`

Ответ: `{"status": "ok"}`

### `POST /recommend`

Тело запроса:

```json
{
  "track_name": "Closer",
  "artist_name": "Chainsmokers",
  "n": 5
}
```

Пример ответа (фрагмент):

```json
{
  "query": {
    "track_name": "Closer",
    "artist_name": "Chainsmokers",
    "n": 5
  },
  "recommendations": [
    {
      "track_name": "Happier",
      "artists": "Marshmello;Bastille",
      "similarity": 0.838
    }
  ]
}
```

`artist_name` ищется как подстрока в поле `artists` (без учёта регистра). Название трека — точное совпадение.

## Как получены артефакты

1. Скачать датасет (см. раздел выше) → `dataset.csv`.
2. Открыть `notebooks/01_recommender.ipynb`, прогнать ячейки: дедуп по `track_id` → ~89.7k треков, `groupby` + list жанров, MLB, `RobustScaler`, `X_combined`.
3. Сохранить в `artifacts/`:
   - `scaler.joblib`
   - `features_matrix.joblib` (или `X_scaled.joblib`)
   - `mlb.joblib`
   - `tracks_meta.csv`

**Только после этого** запускайте `uvicorn` или `docker run`. API читает готовую матрицу, **не** пересчитывает векторы из CSV при запросе.

| Хочу… | Действие |
|--------|----------|
| Просто запустить API | Клонировать репо + `docker run` (артефакты уже в `artifacts/`) |
| Свой CSV / другая выборка | Заново ноутбук → новые `artifacts/` → пересобрать Docker |
| Только сырой CSV без ноутбука | **Не поддерживается** |

## Ограничения

- Нет collaborative filtering и пользовательских логов.
- Рекомендации = близость в пространстве **звук + жанр**, не «чарт» и не «тот же исполнитель».
- Опечатка в названии → 404.
- Часть поп-хитов даёт спорный топ при высокой similarity (см. санити в ноутбуке).

## Оценка качества

Offline: санити-чек на нескольких треках + сравнение аудио-признаков (original vs mean в топ-10). Без A/B и без precision@k без ручной разметки.

## GitHub

Перед push проверьте размер `artifacts/features_matrix.joblib` (~86 MB; GitHub предупреждает после 50 MB). При росте >100 MB используйте [Git LFS](https://git-lfs.github.com/):

```bash
git lfs install
git lfs track "artifacts/*.joblib"
git add .gitattributes
```

## Автор

Учебный / портфолио-проект.
