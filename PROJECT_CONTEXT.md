# Навигация по проекту

- `config/settings.py`, `config/database.py` — настройки Django и общее подключение приложений к PostgreSQL через `.env`.
- `warehouse/urls.py`, `warehouse/views.py`, `warehouse/serializers.py` — маршруты API, обработка запросов и проверка входных данных.
- `warehouse/services.py`, `warehouse/models.py` — приход, списание, остатки и модели склада.
- `flyway.toml`, `db/migrations/` — миграции PostgreSQL для склада и очереди. `warehouse/migrations/0001_initial.py` хранит начальное состояние моделей Django и создаёт таблицы при обычном запуске тестов Django.
- `movement_worker.py` — отдельное приложение. Слушает `warehouse_stock_movement` и заполняет `warehouse_movement_event.processed_at`.
- `warehouse/tests.py` — тесты API. Команда `python manage.py test warehouse`.
- `README.md` — развёртывание, запуск двух приложений, проверка операции и схемы.
