# Spotify Recommender

Content-based music recommender: по названию трека и артисту возвращает топ-N похожих треков из каталога (~90k) по cosine similarity.

Вектор трека: **11 аудио-признаков** (после RobustScaler) + **one-hot жанров** (MultiLabelBinarizer). Популярность и имя в similarity не входят.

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
│   ├── X_scaled.joblib   # матрица признаков (X_combined)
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

1. Датасет Spotify-like CSV (~114k строк).
2. Дедупликация по `track_id`, жанры агрегируются в список для MLB.
3. `RobustScaler` на аудио, жанры one-hot, `X_combined`.
4. Сохранение: `scaler`, `X_scaled`, `mlb`, `tracks_meta.csv` (см. ноутбук).

API использует готовую матрицу `X_scaled.joblib`, без пересчёта из CSV при каждом запросе.

## Ограничения

- Нет collaborative filtering и пользовательских логов.
- Рекомендации = близость в пространстве **звук + жанр**, не «чарт» и не «тот же исполнитель».
- Опечатка в названии → 404.
- Часть поп-хитов даёт спорный топ при высокой similarity (см. санити в ноутбуке).

## Оценка качества

Offline: санити-чек на нескольких треках + сравнение аудио-признаков (original vs mean в топ-10). Без A/B и без precision@k без ручной разметки.

## GitHub

Перед push проверьте размер `artifacts/X_scaled.joblib`. Если файл > 100 MB, используйте [Git LFS](https://git-lfs.github.com/):

```bash
git lfs install
git lfs track "artifacts/*.joblib"
git add .gitattributes
```

## Автор

Учебный / портфолио-проект.
