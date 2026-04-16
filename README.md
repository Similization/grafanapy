# grafanapy

`grafanapy` — Python-библиотека для работы с Grafana API, сфокусированная на **UI-like snapshots**: создании snapshot’ов, которые содержат заранее полученные данные панелей (через `/api/ds/query`) и поэтому открываются максимально “полно”, близко к тому, что делает UI.

## Возможности

- **Sync + Async клиенты**: `GrafanaClient`, `AsyncGrafanaClient`
- **UI-like snapshots**:
  - загрузка дашборда по UID
  - выполнение запросов панелей через backend Grafana
  - встраивание результатов в snapshot payload
  - создание snapshot через `/api/snapshots`
- **Full points (первый уровень)**: выравнивание временной сетки и заполнение пропусков для DataFrame-формата (`frames[].schema.fields` + `frames[].data.values`)

## Требования

- Python **3.9+**
- Доступ к Grafana по HTTP(S)
- Токен или basic auth (логин/пароль) с правами на:
  - чтение дашбордов (`/api/dashboards/uid/{uid}`)
  - выполнение datasource queries (`/api/ds/query`)
  - создание snapshot (`/api/snapshots`)

## Установка

Пока проект разрабатывается — установка из репозитория:

```bash
pip install -e .
```

Для разработки (тесты + coverage):

```bash
pip install -e ".[dev]"
pytest --cov=grafanapy
```

## Настройка доступа (аутентификация)

### Bearer token

```python
from grafanapy import GrafanaClient

client = GrafanaClient(host="localhost", port=3000, token="YOUR_TOKEN")
```

### Login/password (BasicAuth)

```python
from grafanapy import GrafanaClient

client = GrafanaClient(host="localhost", port=3000, login="admin", password="admin")
```

## Быстрый старт: создать UI-like snapshot (sync)

```python
from grafanapy import GrafanaClient
from grafanapy.snapshots import SnapshotBuildOptions

client = GrafanaClient(host="localhost", port=3000, token="YOUR_TOKEN")

ref = client.snapshots.create_ui_like_dashboard_snapshot(
    "dashboard_uid",
    options=SnapshotBuildOptions(
        name="my-snapshot",
        variables={"cluster": "prod"},
    ),
)

print(ref.url)
```

## Быстрый старт: создать UI-like snapshot (async)

```python
import asyncio

from grafanapy import AsyncGrafanaClient
from grafanapy.snapshots import SnapshotBuildOptions


async def main():
    client = AsyncGrafanaClient(host="localhost", port=3000, token="YOUR_TOKEN")
    ref = await client.snapshots.create_ui_like_dashboard_snapshot(
        "dashboard_uid",
        options=SnapshotBuildOptions(
            name="my-snapshot",
            variables={"cluster": "prod"},
        ),
    )
    print(ref.url)
    await client.close()


asyncio.run(main())
```

## Параметры сборки snapshot

Опции задаются через `SnapshotBuildOptions`:
- **name**: базовое имя snapshot (будет дополнено временем)
- **time_range**: диапазон времени, по умолчанию `now-6h … now`
- **variables**: словарь переменных дашборда (`{"var": "value"}`)
- **expires_seconds**: TTL snapshot (по умолчанию 30 дней)
- **external**: внешний snapshot (`external=True`)
- **full_points**: включить выравнивание временной сетки (по умолчанию `True`)
- **fill**: стратегия заполнения пропусков: `null` / `previous` / `zero`
- **query_strategy**: `via_grafana` / `direct` / `hybrid` (MVP сейчас использует `via_grafana` путь для выполнения запросов)

## Как устроен UI-like snapshot (внутренняя схема)

Алгоритм на уровне API вызовов:
- `GET /api/dashboards/uid/{uid}` — получить dashboard model
- `POST /api/ds/query` — выполнить запросы панелей на стороне Grafana
- `panel["snapshotData"] = <results>` — вложить результаты в payload
- `POST /api/snapshots` — создать snapshot

## Ограничения и заметки

- Формат ответа `/api/ds/query` **сильно зависит** от datasource и версии Grafana.
- На данный момент нормализация “full points” поддерживает:
  - DataFrame shape: `results[refId].frames[].schema.fields` + `frames[].data.values`
  - Series shape: `results[refId].series[].points = [[value, ts], ...]`
- Вложенные панели (rows/nested panels) **обходятся рекурсивно**, но часть layout-особенностей Grafana (редкие/старые схемы) может требовать доработок.
- Для “идеальных” snapshot’ов важно, чтобы datasource query выполнялись именно Grafana backend’ом (`/api/ds/query`) — это самый универсальный путь.

## Контракт `snapshotData` (важно)

`grafanapy` встраивает результаты выполнения запросов панели в поле `panel["snapshotData"]`.
Это поле не является строго публичным API Grafana, поэтому:
- мы стараемся сохранять структуру ответа `/api/ds/query` максимально “как есть”
- нормализация меняет только данные временных рядов (выравнивание сетки + fill), не трогая метаданные
- если datasource возвращает неизвестную форму — она будет вложена без изменений

## Тесты и качество

Запуск тестов:

```bash
pytest
```

Покрытие:

```bash
pytest --cov=grafanapy
```

Цель проекта — держать coverage **80%+** (порог настроен в `pyproject.toml`).

## Сборка пакета

```bash
python -m build --no-isolation
```

Примечание: `--no-isolation` полезен, если есть нестабильный доступ к PyPI; для CI можно использовать изолированную сборку с кэшем.

## Публикация в PyPI

Сделать публичной библиотекой и поддержать `pip install grafanapy` — правильный следующий шаг. Для этого потребуется:\n+- CI (тесты + coverage + build)\n+- релизный процесс (теги → публикация)\n+- семантическое версионирование (SemVer)\n+