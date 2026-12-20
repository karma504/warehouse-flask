# Складський застосунок на Flask (варіант 12 — продукти харчування)

Той самий застосунок, що й у ДЗ №2.4 (Django), переписаний на Flask 3 + SQLAlchemy 2.0.

## Запуск

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

flask --app warehouse db upgrade               # міграції вже в репозиторії (migrations/)
flask --app warehouse seed                     # 30 товарів (--reset — створити заново)
flask --app warehouse run --debug              # http://127.0.0.1:5000/products

pytest                                         # 46 тестів
```

Нову міграцію після зміни моделі створює `flask --app warehouse db migrate -m "..."`
(обов'язково прочитайте згенерований файл у `migrations/versions/`).

Конфіг: клас `Config`, значення перекриваються змінними `FLASK_SECRET_KEY` і
`FLASK_SQLALCHEMY_DATABASE_URI`.

## Сторінки

| Метод і шлях | Що робить |
|---|---|
| `GET /products` | таблиця, лічильник, `?q=` пошук, `?sort=` (білий список), `?page=` (по 20) |
| `POST /replenish/<count>` | додає рівно `count` товарів (1–100), flash + редирект на `/products` |
| `GET /api/products/` | JSON-список, фільтри, сортування, пагінація (див. «API») |
| `GET /api/products/<id>` | один товар; неіснуючий → JSON 404 |

## API (частина 2: flask-smorest)

Swagger UI: `http://127.0.0.1:5000/docs`, специфікація: `/openapi.json`
(збережена в `openapi.json` у репозиторії).

```bash
pip install -r requirements.txt
flask --app warehouse openapi write openapi.json   # оновити специфікацію
```

| Метод і шлях | Що робить | Відповідь |
|---|---|---|
| `GET /api/products/` | список; `?q=`, `?category=`, `?max_price=`, `?sort=`, `?page=`, `?page_size=` (за замовчуванням 10, максимум 100) | 200 + `X-Pagination` |
| `POST /api/products/` | створити товар | 201 / 422 |
| `GET /api/products/<id>` | один товар | 200 / 404 |
| `PATCH /api/products/<id>` | змінити лише надіслані поля | 200 / 404 / 422 |
| `DELETE /api/products/<id>` | видалити | 204 / 404 |
| `POST /api/products/replenish` | `{"count": 1..100}` — створити `count` випадкових товарів | 201 / 422 |

Приклад: `?max_price=500&sort=-price&page=2&page_size=5`.

Усі помилки під `/api/` — JSON у форматі smorest (`code`, `status`, `message` або
`errors` по полях); помилки сторінок (400, 405) лишаються HTML.

Структура: `schemas.py` (схеми marshmallow), `products.py` (blueprint і `MethodView`),
`sorting.py` (білий список сортувань, спільний із HTML-сторінкою), `errors.py`.

![422 у Swagger UI](docs/swagger-422.png)

### Три способи написати той самий API

| | Ручний API (частина 1) | flask-smorest | DRF + drf-spectacular |
|---|---|---|---|
| рядків коду API (без тестів) | 35 (`api.py`) — лише читання, 2 ендпоінти | 167 (`products.py` 96 + `schemas.py` 71) — повний CRUD, фільтри, пагінація, документація | — |
| де описано вхідні дані | ніде: тіла ще не приймали | схема marshmallow | серіалізатор |
| хто перевіряє тіло і формує помилки | довелося б писати самому | `@blp.arguments` (webargs + marshmallow), помилки по полях у `errors` | серіалізатор (`is_valid`) і обробник винятків DRF |
| код відповіді на невалідне тіло | — | 422 | 400 |
| пагінація: що написали самі | усе (offset, limit, total) | `item_count`, `offset`, `limit`; параметри, заголовок і стелю `page_size` дає `@blp.paginate()` | майже нічого: `PageNumberPagination` у налаштуваннях |
| звідки береться документація | її довелося б писати окремо | з тих самих схем і docstring | з серіалізаторів і view (drf-spectacular) |
| чого немає «з коробки» | валідації, пагінації, документації | автентифікації й прав, throttling, фільтр-бекендів, роутерів/viewsets, адмінки, browsable API | майже нічого з переліченого (є, або це один пакет) |

### Відповіді

**POST з `application/x-www-form-urlencoded`.** Smorest читає тіло лише як JSON, тому
форму він не розбирає і відповідає 422 (тест `test_post_form_encoded_body_is_not_accepted`).
Фактична відповідь на `curl -X POST /api/products/ -d "name=Сир&category=Молочні&weight_grams=200&expiry_date=2027-06-30&price=49.90"`:

```json
{"code": 422, "status": "Unprocessable Entity",
 "errors": {"json": {"name": ["Missing data for required field."],
                     "category": ["Missing data for required field."],
                     "weight_grams": ["Missing data for required field."],
                     "expiry_date": ["Missing data for required field."],
                     "price": ["Missing data for required field."]}}}
```

Те саме відбувається й з `text/plain`: тіло просто не прочитане як JSON. DRF за
замовчуванням прийняв би форму: у ньому є `FormParser`. 415 DRF повертає, коли в
`parser_classes` залишено лише `JSONParser`. Для клієнта 415 корисніший: він прямо каже,
що проблема в `Content-Type`. Відповідь smorest вводить в оману: клієнт надіслав усі п'ять
полів, а йому кажуть, що їх немає, і він шукатиме помилку не там.

**Змінили поле в схемі й забули документацію.** У smorest такого стану немає: специфікація
будується з тих самих схем, які валідують запити, тож `/openapi.json` завжди збігається з
кодом. У ручному API документація була б окремим файлом чи docstring, і вона мовчки
розійшлася б із кодом: клієнти слідували б застарілому опису, а помилку знайшли б лише в
роботі.

**Чого smorest не дає порівняно з DRF.** (1) Автентифікації й прав доступу: питання «хто має
право видалити товар» у smorest не розв'язане взагалі, у DRF це `authentication_classes` і
`permission_classes`. (2) Throttling (обмеження частоти запитів). (3) Фільтр-бекенди
(`django-filter`, `SearchFilter`, `OrderingFilter`): тут `where()` і білий список сортувань
пишемо руками. (4) Серіалізатор з моделі: `ModelSerializer` бере поля й обмеження з моделі,
а схему marshmallow ми дублюємо вручну, тому і `Length(max=150)` довелося узгоджувати з
`String(150)`. (5) Роутери й viewsets, browsable API, адмінка. Для невеликого внутрішнього
сервісу чи мікросервісу з однією-двома таблицями й довіреними клієнтами цього досить. Для
проєкту з ролями (комірник, менеджер, адміністратор), аудитом і десятками пов'язаних
моделей краще DRF, де все це вже є.

## Django проти Flask на одному завданні

| | Django (ДЗ №2.4) | Flask |
|---|---|---|
| рядків коду (без тестів, міграцій і шаблонів) | 232 в застосунку `catalog` (models 81, views 103, urls 14, admin 8, templatetags 20, apps 6) + 22 у project `urls.py`; `settings.py` (128) здебільшого згенерований | 403 у пакеті `warehouse` (з них 167 — JSON API на smorest: `products.py` 96 + `schemas.py` 71; ще 16 — `sorting.py`, 16 — `errors.py`; у Django-версії цього не було) |
| модель: що Django додав сам, що у Flask довелося писати | сам: `id` (BigAutoField), ім'я таблиці `catalog_product`, `NOT NULL` за замовчуванням, `__str__` для адмінки, форми й адмінку з моделі | довелося: `id` через `mapped_column(primary_key=True)`, `__tablename__`, `Numeric(10, 2)` і `String(n)` явно, `CheckConstraint`, `__repr__`. Натомість модель одна: `Product` без `Category`/`Warehouse`/`InventoryRecord` |
| міграції | `makemigrations` читає `models.py` сам, застосунок підключений через `INSTALLED_APPS` | `flask db migrate` (Alembic). Модель мала бути імпортована в `create_app()`, інакше «No changes detected». У файлі перевірити: `Numeric(10, 2)`, `Date`, `NOT NULL` на всіх полях, обидва `CheckConstraint`, `downgrade()` |
| початкові дані | фікстури (`initial_products.json`, ~100+ рядків JSON) | `flask seed` (24 рядки Python), ідемпотентна, `--reset` |
| вивід таблиці | шаблон Django, фільтр `uah` у `templatetags` | Jinja2, `{{ "%.2f"|format(p.price) }}` |
| захист форми від CSRF | `{% csrf_token %}` + `CsrfViewMiddleware`, без токена → 403 | немає: кнопки «+1/+5/+10» — звичайні `<form method="post">` без токена |
| що є «з коробки» і чого у Flask немає зовсім | адмінка, ORM з міграціями, форми й валідація, CSRF, auth, `messages`, `get_or_create` | Flask дає лише маршрутизацію, Jinja2, сесію, flash. ORM, міграції, JSON-схеми — окремі пакети. Адмінки й CSRF «з коробки» немає зовсім |
| скільки часу пішло | — | 5 годин |

## Відповіді на питання

**Чому `/replenish` через GET — помилка?** GET за специфікацією HTTP «безпечний»: його
можуть викликати без відома користувача. Пошуковий робот проходить по всіх посиланнях
сторінки; браузер може попередньо завантажити посилання (prefetch); антивірус або
менеджер закладок перевіряє URL; чужа сторінка може вставити `<img src="…/replenish/100">`,
і браузер сам виконає запит від імені користувача. У Django-версії будь-що з цього
додало б записи в базу. Тепер GET дає 405, а зміну стану робить лише POST.

**Кнопки «+5» без CSRF-токена.** Зловмисник робить власну сторінку з прихованою формою
`<form method="post" action="https://склад/replenish/100">` і автосабмітом. Коли
користувач (чи співробітник складу) відкриває її, браузер надсилає POST разом із куками
сесії, і сервер не відрізнить його від справжнього натискання. Це CSRF-атака. Захист:
Flask-WTF `CSRFProtect(app)` у `extensions.py` та `<input type="hidden" name="csrf_token"
value="{{ csrf_token() }}">` у кожній формі; без токена сервер відповідав би 400.
У поточній версії `/replenish` лише додає випадкові записи, тож шкода невелика, але для
видалення чи зміни цін це було б критично.

**Flask чи Django для наступного завдання?** Flask: невеликий JSON-сервіс без UI, що
веде одну-дві таблиці (наприклад, мікросервіс, який віддає залишки на складі іншій системі):
потрібні лише маршрути й `jsonify`, адмінка і форми зайві, а `create_app()` легко
тестувати. Django: застосунок із користувачами, ролями, формами додавання/редагування й
адмінкою для менеджера складу (як мій ДЗ №2.4 з `Category`, `Warehouse` і
`InventoryRecord`). Там auth, CSRF, міграції зв'язків і адмінка вже готові, а у Flask
довелося б збирати й узгоджувати Flask-Login, Flask-WTF, Flask-Admin окремо.

## Нотатки

* `unique_together (name, category)` із Django тут немає: завдання вимагає рівно `count`
  нових записів на кожен `/replenish`. У Django-версії дублікати відкидались, і додавалось
  менше, ніж просили.
* `/replenish/-1` повертає **404**: конвертер `<int:count>` не пропускає мінус, тож маршрут
  не знаходиться ще на рівні Werkzeug, і до view запит не доходить. 400 для 0 і 101 віддає
  вже сам view через `abort(400)`.
* Пошук за кирилицею в SQLite чутливий до регістру («рис» не знайде «Рис»); у Postgres це
  не так.
* SQLite не має нативного Decimal, тому SQLAlchemy може показати попередження
  про це; для навчального застосунку це нормально.
