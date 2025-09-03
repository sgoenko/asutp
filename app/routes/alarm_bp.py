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
        start_time = request.args.get("start_time")
        end_time = request.args.get("end_time")
        position = request.args.get("position",'').strip()
        description = request.args.get("description",'').strip()
        
        alarms = get_alarms(start_time, end_time, position, description)
        
        return render_template("alarm/alarm.html", 
                               alarms=alarms, 
                               start_time=start_time, 
                               end_time=end_time, 
                               position=position, 
                               description=description)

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

            start_date = rows[0][0] 
            start_time_part = rows[0][1] 
            start_time = f"{start_date}T{start_time_part}"

            end_date = rows[-1][0]
            end_time_part = rows[-1][1]
            end_time = f"{end_date}T{end_time_part}"

            update_alarm(rows)
            conn.close()
            return redirect(url_for('alarm.show', start_time=start_time, end_time=end_time))
            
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