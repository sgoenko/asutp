import app.utils.db_connect as db_connect
from datetime import datetime
import pymysql
import pandas as pd
from ..utils.extensions import logger


def get_data_sets():
    connection = db_connect.get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id, description, time FROM grafana_asutp_data_set ORDER BY time DESC"
            )
            result = cursor.fetchall()
            return [{'id': row['id'], 'description': row['description'], 'time': row['time']} for row in result]
    except pymysql.MySQLError as e:
        raise Exception(f"Ошибка базы данных: {str(e)}")
    finally:
        connection.close()


def create_data_set(description):
    connection = db_connect.get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO grafana_asutp_data_set (description, time) VALUES (%s, NOW())",
                (description,)
            )
            connection.commit()
            return cursor.lastrowid
    except pymysql.MySQLError as e:
        connection.rollback()
        raise Exception(f"Ошибка базы данных: {str(e)}")
    finally:
        connection.close()


def delete_data_set(set_id):
    connection = db_connect.get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM grafana_asutp_data_set WHERE id = %s",
                (set_id,)
            )
            if not cursor.fetchone():
                raise Exception(f"Набор данных с ID {set_id} не существует")
            
            cursor.execute(
                "DELETE FROM grafana_asutp_data WHERE set_id = %s",
                (set_id,)
            )
            
            cursor.execute(
                "DELETE FROM grafana_asutp_data_name WHERE set_id = %s",
                (set_id,)
            )
            
            cursor.execute(
                "DELETE FROM grafana_asutp_data_set WHERE id = %s",
                (set_id,)
            )
            
            connection.commit()
            return True
            
    except pymysql.MySQLError as e:
        connection.rollback()
        raise Exception(f"Ошибка базы данных: {str(e)}")
    finally:
        connection.close()


def save(grafana_data, set_id):
    if not grafana_data:
        return 
    
    connection = db_connect.get_connection()
    try:
        with connection.cursor() as cursor:
            # Проверяем существование set_id
            cursor.execute(
                "SELECT id FROM grafana_asutp_data_set WHERE id = %s",
                (set_id,)
            )
            if not cursor.fetchone():
                raise Exception(f"Набор данных с ID {set_id} не существует")
            
            cursor.execute("SELECT MAX(tag_index) as max_index FROM grafana_asutp_data_name WHERE set_id = %s", set_id)
            max_index = cursor.fetchone()['max_index']
            if max_index is None:
                max_index = 0
            max_index = max_index + 1 # чтобы избежать ошибки для тега с индексом 0

            # Собираем уникальные теги
            unique_tags = set()
            for record in grafana_data:
                unique_tags.add((record['tag_index'], record['tag_name']))

            # Записываем теги в grafana_asutp_data_name, формируем словарь соответствия индексов
            index_dict = dict()            
            for tag_index, tag_name in unique_tags:
                index_dict[tag_index] = tag_index
                
                cursor.execute(
                    "SELECT tag_index, name FROM grafana_asutp_data_name WHERE set_id = %s AND tag_index = %s",
                    (set_id, tag_index)
                )
                tag = cursor.fetchone()
                if not tag: # тега с таким индексом в наборе нет, просто добавляем его
                    # Вставляем новый тег
                    cursor.execute(
                        "INSERT INTO grafana_asutp_data_name (set_id, tag_index, name) VALUES (%s, %s, %s)",
                        (set_id, tag_index, tag_name)
                    )
                else: 
                    if tag['name'] != tag_name:
                        index_dict[tag_index] = tag_index + max_index
                        cursor.execute(
                            "INSERT INTO grafana_asutp_data_name (set_id, tag_index, name) VALUES (%s, %s, %s)",
                            (set_id, index_dict[tag_index], tag_name)
                        )
            
            # Записываем данные в grafana_asutp_data
            for record in grafana_data:
                # Преобразуем timestamp в datetime
                record_datetime = datetime.fromtimestamp(record['timestamp'] / 1000)
                
                # Вставляем запись данных
                cursor.execute(
                    """INSERT INTO grafana_asutp_data 
                       (set_id, tag_index, date_and_time, value) 
                       VALUES (%s, %s, %s, %s)""",
                    (set_id, index_dict[record['tag_index']], record_datetime, record['value'])
                )
            
            connection.commit()
            return 
            
    except pymysql.MySQLError as e:
        connection.rollback()
        raise Exception(f"Ошибка базы данных: {str(e)}")
    finally:
        connection.close()


def prepare_data(tags_df, archive_df, selected_tags=None):
    # Создаем mapping тегов
    tag_mapping = dict(zip(tags_df['TTagIndex'], tags_df['Tagname']))
    
    # Фильтруем по выбранным тегам
    if selected_tags:
        selected_indices = tags_df[tags_df['Tagname'].isin(selected_tags)]['TTagIndex'].tolist()
        archive_df = archive_df[archive_df['TagIndex'].isin(selected_indices)]
    
    # Подготавливаем данные
    grafana_data = []
    
    for _, row in archive_df.iterrows():
        try:
            # Создаем timestamp
            date_str = str(row['Date']).split()[0]  # Берем только дату
            time_str = str(row['Time'])
            
            # Парсим дату и время
            dt = datetime.strptime(f"{date_str} {time_str}", '%Y-%m-%d %H:%M:%S')
            timestamp = int(dt.timestamp() * 1000) + int(row.get('Millitm', 0))
            
            tag_name = tag_mapping.get(row['TagIndex'], f"Unknown_{row['TagIndex']}")
            
            grafana_data.append({
                'timestamp': timestamp,
                'datetime': f"{date_str} {time_str}",
                'tag_name': tag_name,
                'tag_index': int(row['TagIndex']),
                'value': float(row['Value']) if pd.notna(row['Value']) else 0.0,
                'status': str(row.get('Status', '')),
                'marker': str(row.get('Marker', ''))
            })
        except Exception as e:
            logger.exception(f"❌ grafana_mgr.prepare_data, Ошибка обработки строки: {e}")
            continue
    
    return grafana_data