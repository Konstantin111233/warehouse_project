# Муравьи

Сервис складского учёта на Django REST Framework. API хранит товары и склады, принимает партии, списывает товар по FIFO или LIFO и рассчитывает остатки. Отдельное приложение обрабатывает события о движении товара и ведёт журнал обработки в PostgreSQL.

## Развёртывание в Windows

Понадобятся Python 3.11, PostgreSQL и [Flyway Open Source CLI](https://documentation.red-gate.com/flyway/reference/usage/flyway-open-source). Добавь каталоги с `createdb`, `psql` и `flyway` в PATH. Команды ниже запускаются в PowerShell из корня проекта.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Укажи в `.env` параметры своего PostgreSQL. Следующая команда создаёт новую базу для значений из `.env.example`. При необходимости подставь свои имя базы, роль, адрес и порт.

```powershell
createdb -h localhost -p 5432 -U postgres warehouse_db
```

Настрой подключение Flyway к той же базе. Переменные Flyway действуют в текущем окне PowerShell.

```powershell
$env:FLYWAY_URL = .\.venv\Scripts\python.exe -c "from config.database import POSTGRES as db; print('jdbc:postgresql://{host}:{port}/{dbname}'.format(**db))"
$env:FLYWAY_USER = .\.venv\Scripts\python.exe -c "from config.database import POSTGRES; print(POSTGRES['user'])"
$env:FLYWAY_PASSWORD = .\.venv\Scripts\python.exe -c "from config.database import POSTGRES; print(POSTGRES['password'])"
```

Для новой базы выполни команды по порядку.

```powershell
flyway -configFiles=flyway.toml migrate
flyway -configFiles=flyway.toml validate
.\.venv\Scripts\python.exe manage.py migrate --fake-initial
.\.venv\Scripts\python.exe manage.py createsuperuser
```

Flyway создаёт четыре таблицы склада в миграции `V1`, а в `V2` добавляет очередь событий и триггер. Django создаёт свои служебные таблицы и регистрирует складскую миграцию `warehouse.0001_initial` по уже существующим таблицам. Историю Flyway можно посмотреть командой `flyway -configFiles=flyway.toml info`. Новые SQL-миграции склада добавляются в `db/migrations` с очередным номером версии.

### Подключение существующей базы

Если база уже была развёрнута через Django, укажи её параметры в `.env` и выполни шаг настройки переменных Flyway. Сделай резервную копию. Сверь четыре таблицы склада с миграцией `V1` и проверь, что `warehouse.0001_initial` отмечена как применённая в выводе `manage.py showmigrations warehouse`. Для такой базы отметь версию 1 в Flyway и примени версию 2.

```powershell
flyway -configFiles=flyway.toml -baselineVersion=1 baseline
flyway -configFiles=flyway.toml migrate
flyway -configFiles=flyway.toml validate
```

Существующие товары, склады, партии и движения сохраняются. Очередь пополняется движениями, созданными после применения `V2`.

### Запуск приложений

В первом окне PowerShell запусти API. Админка доступна по адресу `http://127.0.0.1:8000/admin/`.

```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Во втором окне из того же каталога запусти обработчик. Он использует тот же `.env` и может запускаться независимо от API.

```powershell
.\.venv\Scripts\python.exe -m movement_worker
```

## Проверка складской операции

Создай товар и склад в админке, затем подставь их идентификаторы. Получи JWT и проведи приход.

```powershell
$api = 'http://127.0.0.1:8000/api'
$account = Get-Credential -Message 'Учётная запись Django'
$login = @{ username = $account.UserName; password = $account.GetNetworkCredential().Password } | ConvertTo-Json
$token = Invoke-RestMethod "$api/auth/token/" -Method Post -ContentType 'application/json' -Body $login
$headers = @{ Authorization = "Bearer $($token.access)" }
$productId = 1
$warehouseId = 1
$receipt = @{ product_id = $productId; warehouse_id = $warehouseId; quantity = '2.000'; unit_cost = '100.00' } | ConvertTo-Json
Invoke-RestMethod "$api/operations/receive/" -Method Post -Headers $headers -ContentType 'application/json' -Body $receipt
Invoke-RestMethod "$api/balance/?product=$productId&warehouse=$warehouseId" -Headers $headers
```

API вернёт созданную партию и рассчитанный остаток. Обработчик выведет строку `Обработано движение …: IN`. Для списания отправь `POST /api/operations/consume/` с полями `product_id`, `warehouse_id`, `quantity` и `method` (`FIFO` или `LIFO`). Список движений доступен по `GET /api/movements/`.

В PostgreSQL результат обработки можно увидеть таким запросом.

```sql
SELECT m.id, m.movement_type, m.quantity, e.processed_at
FROM public.warehouse_movement_event AS e
JOIN public.warehouse_stockmovement AS m ON m.id = e.movement_id
ORDER BY m.id DESC
LIMIT 10;
```

`processed_at` заполняет только обработчик. Если он выключен, API продолжает работать, а новые строки остаются с `processed_at = NULL` до следующего запуска. PostgreSQL доставляет уведомление после фиксации транзакции. После подключения обработчик сперва подписывается на канал, затем читает накопившиеся строки. Он также проверяет очередь после ожидания уведомления до пяти секунд.

## Схема базы данных склада

```mermaid
erDiagram
    warehouse_product ||--o{ warehouse_stocklayer : "входит в партию"
    warehouse_warehouse ||--o{ warehouse_stocklayer : "хранит партию"
    warehouse_product ||--o{ warehouse_stockmovement : "участвует в движении"
    warehouse_warehouse ||--o{ warehouse_stockmovement : "фиксирует движение"
    warehouse_stockmovement ||--o| warehouse_movement_event : "порождает событие"

    warehouse_product {
        bigint id PK
        varchar sku UK
        varchar name
        varchar unit
        timestamptz created_at
    }
    warehouse_warehouse {
        bigint id PK
        varchar name
        varchar location
    }
    warehouse_stocklayer {
        bigint id PK
        bigint product_id FK
        bigint warehouse_id FK
        numeric quantity
        numeric unit_cost
        timestamptz received_at
        date expiry_date
        varchar document_ref
    }
    warehouse_stockmovement {
        bigint id PK
        bigint product_id FK
        bigint warehouse_id FK
        varchar movement_type
        numeric quantity
        numeric unit_cost
        text comment
        timestamptz created_at
    }
    warehouse_movement_event {
        bigint movement_id PK, FK
        timestamptz processed_at
    }
```

## Последовательность асинхронного обмена

```mermaid
sequenceDiagram
    actor Client as Клиент
    participant API as Складское API
    participant PG as PostgreSQL
    participant Worker as Обработчик событий

    Worker->>PG: LISTEN warehouse_stock_movement
    Worker->>PG: Обработка накопившихся событий
    Client->>API: Приход или списание
    API->>PG: Изменение партий и INSERT движения
    PG->>PG: Триггер сохраняет событие и вызывает pg_notify
    API->>PG: COMMIT
    par Ответ API
        API-->>Client: Результат складской операции
    and Асинхронная обработка
        PG--)Worker: NOTIFY с идентификатором движения
        Worker->>PG: Обновление processed_at для ожидающих событий
        PG-->>Worker: Данные обработанных движений
    end
```

## Тесты API

Django запускает тесты в отдельной базе. Роли PostgreSQL нужны права на создание тестовой базы.

```powershell
.\.venv\Scripts\python.exe manage.py test warehouse
```
