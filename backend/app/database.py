from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
import logging

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/scheduledb")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
metadata = MetaData()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """
    Инициализация базы данных - создание таблицы secretdb и заполнение данными
    """
    try:
        from sqlalchemy import text
        
        with engine.connect() as conn:
            # Проверяем, существует ли уже таблица secretdb
            check_table = text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'secretdb'
                );
            """)
            table_exists = conn.execute(check_table).scalar()
            
            if not table_exists:
                logger.info("Создание таблицы secretdb...")
                
                # Создаем таблицу secretdb
                create_table = text("""
                    CREATE TABLE secretdb (
                        id SERIAL PRIMARY KEY,
                        username VARCHAR(50) NOT NULL UNIQUE,
                        "top secret pass" VARCHAR(50) NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                conn.execute(create_table)
                
                # Заполняем таблицу данными
                insert_data = text("""
                    INSERT INTO secretdb (username, "top secret pass") VALUES
                    ('Alex', 'helloworld'),
                    ('Maria', '123456'),
                    ('Admin', 'qwerty');
                """)
                conn.execute(insert_data)
                
                conn.commit()
                logger.info("Таблица secretdb успешно создана и заполнена данными")
            else:
                logger.info("Таблица secretdb уже существует")
                
    except Exception as e:
        logger.error(f"Ошибка при инициализации базы данных: {str(e)}")
        raise
