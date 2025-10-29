Запуск проекта:
```bash
cd company_schedule
docker-compose up --build
```
Фронтенд: http://localhost
Бэкенд API: http://localhost:8000
Документация API: http://localhost:8000/docs

Структура проекта

    backend/ - FastAPI бэкенд

    frontend/ - HTML/CSS/JS фронтенд

    docker-compose.yml - конфигурация Docker

Остановка приложения

```bash
docker-compose down
```

Остановка приложения с очисткой данных

```bash
docker-compose down -v
```

