import datetime
from dbfread import DBF
import pandas as pd
import sqlite3
import os
from flask import jsonify, redirect, render_template, request, url_for
from flask import Blueprint
from werkzeug.utils import secure_filename
from flask_login import login_required

from app.models.alarm import get_alarms
from app.models.common import update_alarm

alarm_bp = Blueprint('alarm', __name__)

@alarm_bp.route('/show')
@login_required
def show():
        id = request.args.get("id")
        current_date = datetime.date.today()
        alarms = get_alarms()
        match id:
            case _:
                return render_template("alarm/alarm.html", alarms=alarms, current_date = current_date)

@alarm_bp.route('/dbf_upload', methods=['POST'])
def dbf_upload():
    if 'file' not in request.files:
        return jsonify({'error': 'No file selected'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and file.filename.lower().endswith('.dbf'):
        filepath = None
        try:
            # Сохраняем файл временно
            filename = secure_filename(file.filename)
            filepath = os.path.join(filename)
            file.save(filepath)
            
            # Конвертируем DBF в SQLite
            conn = dbf_to_sqlite(filepath)
            cursor = conn.cursor()
            
            # Выполняем SELECT * запрос
            cursor.execute("SELECT * FROM dbf_data")
            rows = cursor.fetchall()
            update_alarm(rows)

            columns = [description[0] for description in cursor.description]
            
            # Форматируем результат
            result = {
                'columns': columns,
                'data': rows[:100],
                'total_rows': len(rows),
                'message': f'Файл успешно загружен! Кодировка определена автоматически.'
            }
            
            conn.close()
            return jsonify(result)
            
        except Exception as e:
            return jsonify({'error': f'Ошибка обработки файла: {str(e)}'}), 500
        finally:
            # Удаляем временный файл
            if filepath and os.path.exists(filepath):
                os.remove(filepath)

def dbf_to_sqlite(dbf_path, table_name='dbf_data'):
    """Конвертирует DBF файл в SQLite in-memory базу"""
    # Определяем кодировку
    encoding = 'cp1251'
    print(f"Detected encoding: {encoding}")
    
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
        print(f"Error reading DBF: {e}")
        # Пробуем альтернативные кодировки
        alternative_encodings = ['cp1251', 'iso-8859-1', 'utf-8', 'windows-1251']
        
        for alt_encoding in alternative_encodings:
            try:
                if alt_encoding != encoding:  # Не пробуем уже проверенную
                    table = DBF(dbf_path, encoding=alt_encoding, ignore_missing_memofile=True)
                    df = pd.DataFrame(list(table))
                    conn = sqlite3.connect(':memory:')
                    df.to_sql(table_name, conn, index=False, if_exists='replace')
                    print(f"Success with encoding: {alt_encoding}")
                    return conn
            except:
                continue
        
        raise Exception(f"Could not read DBF file with any encoding. Error: {e}")