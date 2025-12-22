import os
import sqlalchemy
import sqlparse
from ..utils.db_connect import get_engine, get_connection
from ..utils.extensions import logger

# Заполняет базу данных из скрипта если в таблице changelog нет записей, или таблица не существует
def check_db(app):

    cur = get_connection().cursor()
    neeed_to_create = False
    try:    
        cur.execute("SELECT count(*) as count FROM changelog")
        count = cur.fetchone()['count']
        if count == 0:
            neeed_to_create = True
    except Exception as e:
        neeed_to_create = True
    
    if neeed_to_create:
        dumpFile = os.getenv('DUMP_PATH')
        try:
            with open(dumpFile, 'r', encoding='utf-8') as file:
                sql_script = file.read()

            # Разбор SQL-скрипта с учетом триггеров и многострочных запросов
            statements = sqlparse.split(sql_script)

            # Выполнение каждого запроса
            with get_engine().connect() as connection:
                for stmt in statements:
                    stmt = stmt.strip()
                    if not stmt:
                        continue
                    try:
                        connection.execute(sqlalchemy.text(stmt))
                        connection.commit()
                    except Exception as e:
                        logger.exception(f"❌ Ошибка в запросе: {stmt[:50]}...")
                        logger.exception(f"❌ Тип ошибки: {type(e).__name__}, Сообщение: {str(e)}")

        except Exception as e:
            logger.exception(f'❌ Ошибка при чтении файла с дампом базы данных: {e}')
                    
    