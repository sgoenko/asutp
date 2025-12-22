import datetime
from dbfread import DBF
import pandas as pd
import sqlite3
import os
from flask import jsonify, redirect, render_template, request, url_for
from flask import Blueprint
from werkzeug.utils import secure_filename
from flask_login import login_required

import app.models.alarm as alarm
from ..utils.extensions import logger


alarm_bp = Blueprint('alarm', __name__)


@alarm_bp.route('/show')
@login_required
def show():
        start_time = request.args.get("start_time")
        end_time = request.args.get("end_time")
        position = request.args.get("position",'').strip()
        description = request.args.get("description",'').strip()
        alarm_type = request.args.get('alarm_type', type=str)
        
        alarm_types = [{'code':'A', 'description':'Аналоговый'},
                       {'code':'D', 'description':'Дискретный'}]
        
        alarms = alarm.get_all(start_time, end_time, position, description, alarm_type)
        
        return render_template("alarm/alarm.html", 
                               alarms=alarms, 
                               start_time=start_time, 
                               end_time=end_time, 
                               position=position, 
                               description=description,
                               alarm_type=alarm_type,
                               alarm_types=alarm_types)


@alarm_bp.route('/dbf_upload', methods=['POST'])
def dbf_upload():
    if 'files' not in request.files:
        return jsonify({'error': 'No files selected'}), 400
    
    files = request.files.getlist('files')
    if not files or all(file.filename == '' for file in files):
        return jsonify({'error': 'No files selected'}), 400
    
    all_rows = []
    filepaths = []

    start_times = []
    end_times = []
    
    try:
        for file in files:
            if file and file.filename.lower().endswith('.dbf'):
                # Сохраняем файл временно
                filename = secure_filename(file.filename)
                filepath = os.path.join(filename)
                file.save(filepath)
                filepaths.append(filepath)
                
                # Конвертируем DBF в SQLite
                conn = dbf_to_sqlite(filepath)
                cursor = conn.cursor()
                
                # Выполняем SELECT * запрос
                cursor.execute("SELECT * FROM dbf_data")
                rows = cursor.fetchall()
                all_rows.extend(rows)
                
                conn.close()

                start_date = rows[0][0]  # дата
                start_time_str = rows[0][1]  # время
                end_date = rows[-1][0]
                end_time_str = rows[-1][1]
                
                # Преобразуем в datetime объекты
                start_dt = datetime.datetime.strptime(f"{start_date} {start_time_str}", "%Y-%m-%d %H:%M:%S")
                end_dt = datetime.datetime.strptime(f"{end_date} {end_time_str}", "%Y-%m-%d %H:%M:%S")
                
                start_times.append(start_dt)
                end_times.append(end_dt)

        if not all_rows:
            return jsonify({'error': 'No valid data found in files'}), 400
        
        if start_times and end_times:
            min_start_time = min(start_times)
            max_end_time = max(end_times)
            
            # Форматируем для datetime-local
            start_time = min_start_time.strftime('%Y-%m-%dT%H:%M')
            end_time = max_end_time.strftime('%Y-%m-%dT%H:%M')
        else:
            start_time = None
            end_time = None
        
        # Обновляем базу данных всеми данными
        alarm.update_all(all_rows)
        
        return redirect(url_for('alarm.show', start_time=start_time, end_time=end_time))
            
    except Exception as e:
        return jsonify({'error': f'Ошибка обработки файлов: {str(e)}'}), 500
    finally:
        # Удаляем все временные файлы
        for filepath in filepaths:
            if filepath and os.path.exists(filepath):
                os.remove(filepath)


def dbf_to_sqlite(dbf_path, table_name='dbf_data'):
    """Конвертирует DBF файл в SQLite in-memory базу"""
    # Определяем кодировку
    encoding = 'cp1251'
    try:
        # Загружаем DBF файл с правильной кодировкой
        table = DBF(dbf_path, encoding=encoding, ignore_missing_memofile=True)
        df = pd.DataFrame(list(table))
        
        # Создаем in-memory SQLite базу
        conn = sqlite3.connect(':memory:')
        
        # Сохраняем данные в SQLite
        df.to_sql(table_name, conn, index=False, if_exists='replace')
        
        return conn
        
    except Exception as e:
        logger.exception(f"❌ alarm_bp.dbf_to_sqlite, Error reading DBF: {e}")
        # Пробуем альтернативные кодировки
        alternative_encodings = ['cp1251', 'iso-8859-1', 'utf-8', 'windows-1251']
        
        for alt_encoding in alternative_encodings:
            try:
                if alt_encoding != encoding:  # Не пробуем уже проверенную
                    table = DBF(dbf_path, encoding=alt_encoding, ignore_missing_memofile=True)
                    df = pd.DataFrame(list(table))
                    conn = sqlite3.connect(':memory:')
                    df.to_sql(table_name, conn, index=False, if_exists='replace')
                    logger.info(f"✅ Success with encoding: {alt_encoding}")
                    return conn
            except:
                continue
        
        raise Exception(f"Could not read DBF file with any encoding. Error: {e}")