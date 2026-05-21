# ИСТ — Информационная система театра

Веб-приложение для автоматизации работы театра: учёт сотрудников, репертуар, назначение ролей, продажа билетов и абонементов, PDF-отчёты.

**Репозиторий:** [github.com/ZuganCode/IST](https://github.com/ZuganCode/IST)

## Возможности

- **Администратор** — сотрудники и учётные записи, справочники (жанры, залы, звания и др.), репертуар, сеансы, настройка схемы мест в залах
- **Режиссёр** — назначение исполнителей на роли, проверка конфликтов расписания, отчёты
- **Кассир** — продажа билетов (интерактивная схема зала), абонементы, PDF-билеты
- **Сотрудник** — личный кабинет, свои роли, расписание, гастроли

## Технологии

- Python 3.11+
- Django 5.0
- SQLite (разработка) / PostgreSQL 15 (production)
- ReportLab — PDF-билеты и отчёты
- Docker, Gunicorn

## Быстрый старт

### 1. Клонирование и окружение

```bash
git clone https://github.com/ZuganCode/IST.git
cd IST
python -m venv .venv
```

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux / macOS:**

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Настройка

```bash
copy .env.example .env
```

Отредактируйте `.env` при необходимости (по умолчанию используется SQLite).

### 3. База данных и демо-данные

```bash
python manage.py migrate
python manage.py seed_demo
```

### 4. Запуск

```bash
python manage.py runserver
```

Откройте в браузере: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)

## Демо-учётные записи

| Логин     | Пароль       | Роль            |
|-----------|--------------|-----------------|
| admin     | admin123     | Администратор   |
| director  | director123  | Режиссёр        |
| cashier   | cashier123   | Кассир          |
| actor     | actor123     | Сотрудник       |

## Docker

```bash
docker compose up --build
```

Приложение: [http://localhost:8000/](http://localhost:8000/)  
База данных: PostgreSQL 15 (сервис `db` в `docker-compose.yml`).

Перед первым запуском в контейнере выполните миграции и загрузку демо-данных:

```bash
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_demo
```

## Структура проекта

```
IST/
├── accounts/          # пользователи, роли, вход
├── theater/           # модели, views, PDF, бизнес-логика
├── theater_system/    # настройки Django
├── templates/         # HTML-шаблоны
├── static/            # CSS, JS, шрифты
├── TZ/                # проектная документация
├── manage.py
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

## Полезные команды

```bash
python manage.py check              # проверка проекта
python manage.py createsuperuser    # суперпользователь Django Admin
python manage.py update_reference_data   # обновление справочников
```

## Администрирование Django

Панель администратора: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)  
(нужен суперпользователь, создаётся через `createsuperuser`).

## Лицензия

Учебный / проектный репозиторий. Использование по согласованию с автором.
