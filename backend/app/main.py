from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import List, Optional
import logging
from fastapi.middleware.cors import CORSMiddleware

from datetime import datetime
import re

from app.database import get_db, engine, init_db

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Company Schedule API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost", "http://localhost:80", "http://127.0.0.1", "http://127.0.0.1:80"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def validate_dates_array(days_str: str) -> str:
    """
    Валидирует и преобразует строку с датами в формат PostgreSQL DATE[]
    """
    if not days_str:
        return "{}"  # пустой массив
    
    # Разделяем по запятой
    dates = [date.strip() for date in days_str.split(',')]
    validated_dates = []
    
    for date_str in dates:
        if not date_str:
            continue
            
        # Проверяем формат YYYY-MM-DD
        if not re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
            raise ValueError(f"Неверный формат даты: {date_str}. Используйте YYYY-MM-DD")
        
        try:
            # Пытаемся распарсить дату
            datetime.strptime(date_str, '%Y-%m-%d')
            validated_dates.append(date_str)
        except ValueError as e:
            raise ValueError(f"Некорректная дата: {date_str}. {str(e)}")
    
    # Преобразуем в формат PostgreSQL массива
    return "{" + ",".join(validated_dates) + "}"

# Инициализация базы данных при старте приложения
@app.on_event("startup")
async def startup_event():
    logger.info("Инициализация базы данных...")
    init_db()
    logger.info("База данных готова к работе")

@app.get("/")
async def root():
    return {"message": "Company Schedule API", "version": "1.0.0"}

@app.get("/timetable")
async def get_timetable(
    timetable: str = Query(..., description="Название таблицы расписания"),
    db: Session = Depends(get_db)
):
    """
    Получить все записи из указанной таблицы расписания
    """
    try:
        # Проверяем существование таблицы
        check_table_query = text("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = :table_name
            );
        """)
        table_exists = db.execute(check_table_query, {"table_name": timetable}).scalar()
        
        if not table_exists:
            raise HTTPException(status_code=404, detail=f"Таблица {timetable} не найдена")
        
        # Выполняем запрос к таблице
        query = text(f'SELECT * FROM "{timetable}"')
        result = db.execute(query)
        
        # Преобразуем результат в список словарей
        columns = result.keys()
        rows = result.fetchall()
        
        return {
            "table": timetable,
            "data": [dict(zip(columns, row)) for row in rows]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при получении данных из таблицы {timetable}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")

@app.get("/admin/edit")
async def edit_timetable(
    timetable: str = Query(..., description="Название таблицы расписания"),
    username: str = Query(..., description="Имя пользователя"),
    days: str = Query(..., description="Дни в формате массива дат (через запятую)"),
    db: Session = Depends(get_db)
):
    """
    Добавить или обновить запись в таблице расписания
    """
    try:
        # Проверяем существование таблицы
        check_table_query = text("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = :table_name
            );
        """)
        table_exists = db.execute(check_table_query, {"table_name": timetable}).scalar()
        
        if not table_exists:
            return {
                "status": "error",
                "message": f"Таблица {timetable} не найдена"
            }
        
        # Валидируем и преобразуем даты
        try:
            days_array = validate_dates_array(days)
        except ValueError as e:
            return {
                "status": "error",
                "message": f"Ошибка в данных: {str(e)}"
            }
        
        # Проверяем существование пользователя
        check_user_query = text(f'SELECT COUNT(*) FROM "{timetable}" WHERE username = :username')
        user_exists = db.execute(check_user_query, {"username": username}).scalar()
        
        if user_exists > 0:
            # Обновляем существующую запись
            query = text(f'UPDATE "{timetable}" SET days = :days WHERE username = :username')
            result = db.execute(query, {"username": username, "days": days_array})
            action = "updated"
        else:
            # Вставляем новую запись
            query = text(f'INSERT INTO "{timetable}" (username, days) VALUES (:username, :days)')
            result = db.execute(query, {"username": username, "days": days_array})
            action = "inserted"
        
        db.commit()
        
        return {
            "status": "success",
            "action": action,
            "table": timetable,
            "username": username,
            "days": days
        }
        
    except Exception as e:
        db.rollback()
        logger.error(f"Ошибка при редактировании таблицы {timetable}: {str(e)}")
        return {
            "status": "error",
            "message": f"Ошибка сервера: {str(e)}"
        }

@app.get("/admin/create")
async def create_timetable(
    timetable: str = Query(..., description="Название создаваемой таблицы"),
    username: str = Query(None, description="Имя пользователя (опционально)"),
    days: str = Query(None, description="Дни в формате массива дат (опционально)"),
    db: Session = Depends(get_db)
):
    """
    Создать новую таблицу расписания
    """
    try:
        # Проверяем, не существует ли уже таблица
        check_table_query = text("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = :table_name
            );
        """)
        table_exists = db.execute(check_table_query, {"table_name": timetable}).scalar()
        
        if table_exists:
            return {
                "status": "error",
                "message": f"Таблица {timetable} уже существует",
                "table": timetable
            }
        
        # Создаем таблицу с DATE[] для дней
        create_query = text(f"""
            CREATE TABLE "{timetable}" (
                id SERIAL PRIMARY KEY,
                username VARCHAR(50) NOT NULL,
                days DATE[],
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        db.execute(create_query)
        
        # Если переданы username и days, добавляем первую запись
        if username and days:
            try:
                days_array = validate_dates_array(days)
                insert_query = text(f'INSERT INTO "{timetable}" (username, days) VALUES (:username, :days)')
                db.execute(insert_query, {"username": username, "days": days_array})
            except ValueError as e:
                # Откатываем создание таблицы если даты невалидны
                drop_query = text(f'DROP TABLE "{timetable}"')
                db.execute(drop_query)
                db.commit()
                return {
                    "status": "error",
                    "message": f"Ошибка в данных: {str(e)}"
                }
        
        db.commit()
        
        result = {
            "status": "success",
            "message": f"Таблица {timetable} успешно создана",
            "table": timetable
        }
        
        if username and days:
            result["initial_record"] = {
                "username": username,
                "days": days
            }
        
        return result
        
    except Exception as e:
        db.rollback()
        logger.error(f"Ошибка при создании таблицы {timetable}: {str(e)}")
        
        error_msg = str(e)
        if "already exists" in error_msg.lower():
            return {
                "status": "error", 
                "message": f"Таблица {timetable} уже существует"
            }
        else:
            return {
                "status": "error",
                "message": f"Ошибка при создании таблицы: {error_msg}"
            }

# Новый endpoint для работы с secretdb
@app.get("/secretdb")
async def get_secretdb(db: Session = Depends(get_db)):
    """
    Получить все записи из таблицы secretdb
    """
    try:
        query = text('SELECT * FROM secretdb')
        result = db.execute(query)
        
        columns = result.keys()
        rows = result.fetchall()
        
        return {
            "table": "secretdb",
            "data": [dict(zip(columns, row)) for row in rows]
        }
        
    except Exception as e:
        logger.error(f"Ошибка при получении данных из secretdb: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")

# Дополнительный endpoint для получения списка всех таблиц
@app.get("/admin/tables")
async def get_all_tables(db: Session = Depends(get_db)):
    """
    Получить список всех таблиц расписания
    """
    try:
        query = text("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            AND table_type = 'BASE TABLE'
            ORDER BY table_name;
        """)
        result = db.execute(query)
        tables = [row[0] for row in result.fetchall()]
        
        return {"tables": tables}
        
    except Exception as e:
        logger.error(f"Ошибка при получении списка таблиц: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")
