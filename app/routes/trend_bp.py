from flask import Blueprint, Flask, render_template, request, jsonify, send_file, flash
import pandas as pd
import json
import os
import tempfile
from datetime import datetime
from werkzeug.utils import secure_filename
import io
import app.utils.db_connect as db_connect
import pymysql

try:
    import dbfread
    DBF_SUPPORT = True
except ImportError:
    DBF_SUPPORT = False

trend_bp = Blueprint('trend', __name__)

ALLOWED_EXTENSIONS = {'dbf'}
UPLOAD_FOLDER = tempfile.gettempdir()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_to_database(grafana_data):
    if not grafana_data:
        return {'tags_count': 0, 'records_count': 0, 'time_range': 'нет данных'}
    
    connection = db_connect.get_connection()
    try:
        with connection.cursor() as cursor:
            # Собираем уникальные теги
            unique_tags = set()
            min_time = None
            max_time = None
            
            for record in grafana_data:
                unique_tags.add((record['tag_index'], record['tag_name']))
                
                # Преобразуем timestamp обратно в datetime
                record_time = datetime.fromtimestamp(record['timestamp'] / 1000)
                
                if min_time is None or record_time < min_time:
                    min_time = record_time
                if max_time is None or record_time > max_time:
                    max_time = record_time
            
            # 1. Записываем теги в grafana_asutp_data_name
            tags_count = 0
            for tag_index, tag_name in unique_tags:
                # Проверяем, существует ли уже тег
                cursor.execute(
                    "SELECT tag_index FROM grafana_asutp_data_name WHERE tag_index = %s",
                    (tag_index,)
                )
                if not cursor.fetchone():
                    # Вставляем новый тег
                    cursor.execute(
                        "INSERT INTO grafana_asutp_data_name (tag_index, name) VALUES (%s, %s)",
                        (tag_index, tag_name)
                    )
                    tags_count += 1
            
            # 2. Записываем данные в grafana_asutp_data
            records_count = 0
            for record in grafana_data:
                # Преобразуем timestamp обратно в datetime для базы данных
                record_datetime = datetime.fromtimestamp(record['timestamp'] / 1000)
                
                # Вставляем запись данных
                cursor.execute(
                    """INSERT INTO grafana_asutp_data 
                       (tag_index, date_and_time, value) 
                       VALUES (%s, %s, %s)""",
                    (record['tag_index'], record_datetime, record['value'])
                )
                records_count += 1
            
            connection.commit()
            
            return {
                'tags_count': tags_count,
                'records_count': records_count,
                'time_range': f"{min_time.strftime('%Y-%m-%d %H:%M:%S')} - {max_time.strftime('%Y-%m-%d %H:%M:%S')}" if min_time and max_time else 'нет данных'
            }
            
    except pymysql.MySQLError as e:
        connection.rollback()
        raise Exception(f"Ошибка базы данных: {str(e)}")
    finally:
        connection.close()

def read_dbf_file(file_path):
    if not DBF_SUPPORT:
        raise ImportError("Библиотека dbfread не установлена. Установите: pip install dbfread")
    
    # Пробуем разные кодировки
    encodings = ['cp866', 'cp1251', 'utf-8', 'iso-8859-1']
    
    for encoding in encodings:
        try:
            table = dbfread.DBF(file_path, encoding=encoding)
            df = pd.DataFrame(iter(table))
            print(f"Файл прочитан с кодировкой: {encoding}")
            return df
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"Ошибка с кодировкой {encoding}: {e}")
            continue
    
    raise ValueError("Не удалось прочитать DBF файл с доступными кодировками")

def prepare_grafana_data(tags_df, archive_df, selected_tags=None, output_format='csv'):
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
            print(f"Ошибка обработки строки: {e}")
            continue
    
    return grafana_data

@trend_bp.route('/')
def index():
    return render_template('trend/prepare.html', dbf_support=DBF_SUPPORT)

@trend_bp.route('/upload', methods=['POST'])
def upload_files():
    try:
        if not DBF_SUPPORT:
            return jsonify({'error': 'Библиотека dbfread не установлена. Установите: pip install dbfread'}), 400
        
        tags_file = request.files.get('tags_file')
        archive_file = request.files.get('archive_file')
        
        if not tags_file or not archive_file:
            return jsonify({'error': 'Необходимо загрузить оба файла'}), 400
        
        if not allowed_file(tags_file.filename) or not allowed_file(archive_file.filename):
            return jsonify({'error': 'Разрешены только DBF файлы'}), 400
        
        # Сохраняем файлы временно
        tags_path = os.path.join(UPLOAD_FOLDER, secure_filename(tags_file.filename))
        archive_path = os.path.join(UPLOAD_FOLDER, secure_filename(archive_file.filename))
        
        tags_file.save(tags_path)
        archive_file.save(archive_path)
        
        # Читаем DBF файлы
        tags_df = read_dbf_file(tags_path)
        archive_df = read_dbf_file(archive_path)
        
        # Проверяем структуру
        required_tags_columns = ['Tagname', 'TTagIndex']
        required_archive_columns = ['Date', 'Time', 'TagIndex', 'Value']
        
        if not all(col in tags_df.columns for col in required_tags_columns):
            return jsonify({'error': f'Файл тегов должен содержать поля: {required_tags_columns}'}), 400
        
        if not all(col in archive_df.columns for col in required_archive_columns):
            return jsonify({'error': f'Файл архивных данных должен содержать поля: {required_archive_columns}'}), 400
        
        # Получаем список тегов
        tags_list = tags_df['Tagname'].unique().tolist()
        tags_list.sort()
        
        # Статистика
        stats = {
            'total_tags': len(tags_list),
            'total_records': len(archive_df),
            'date_range': {
                'min': archive_df['Date'].min(),
                'max': archive_df['Date'].max()
            }
        }
        
        # Очищаем временные файлы
        os.unlink(tags_path)
        os.unlink(archive_path)
        
        return jsonify({
            'success': True,
            'tags': tags_list,
            'stats': stats
        })
        
    except Exception as e:
        return jsonify({'error': f'Ошибка обработки файлов: {str(e)}'}), 500

@trend_bp.route('/process', methods=['POST'])
def process_data():
    try:
        if not DBF_SUPPORT:
            return jsonify({'error': 'Библиотека dbfread не установлена'}), 400
        
        # Получаем файлы и параметры
        tags_file = request.files.get('tags_file')
        archive_file = request.files.get('archive_file')
        selected_tags = request.form.getlist('selected_tags[]')
        output_format = request.form.get('format', 'csv')
        action = request.form.get('action', 'export') 
        
        if not tags_file or not archive_file:
            return jsonify({'error': 'Необходимо загрузить оба файла'}), 400
        
        if not selected_tags:
            return jsonify({'error': 'Выберите хотя бы один тег'}), 400
        
        # Сохраняем и читаем файлы
        tags_path = os.path.join(UPLOAD_FOLDER, secure_filename(tags_file.filename))
        archive_path = os.path.join(UPLOAD_FOLDER, secure_filename(archive_file.filename))
        
        tags_file.save(tags_path)
        archive_file.save(archive_path)
        
        tags_df = read_dbf_file(tags_path)
        archive_df = read_dbf_file(archive_path)
        
        # Подготавливаем данные
        grafana_data = prepare_grafana_data(tags_df, archive_df, selected_tags, output_format)
        
        if not grafana_data:
            return jsonify({'error': 'Нет данных для выбранных тегов'}), 400
        
        # Обрабатываем действие
        if action == 'save_to_db':
            # Записываем в базу данных
            stats = save_to_database(grafana_data)
            
            # Очищаем временные файлы
            os.unlink(tags_path)
            os.unlink(archive_path)
            
            return jsonify({
                'success': True,
                'stats': stats
            })
        else:
            # Экспорт в файл (оригинальная логика)
            if output_format == 'csv':
                output_df = pd.DataFrame(grafana_data)
                output = output_df.to_csv(index=False, encoding='utf-8')
                mimetype = 'text/csv'
                filename = f'grafana_data_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
            else:  # json
                output = json.dumps(grafana_data, indent=2, ensure_ascii=False)
                mimetype = 'application/json'
                filename = f'grafana_data_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
            
            # Очищаем временные файлы
            os.unlink(tags_path)
            os.unlink(archive_path)
            
            # Отправляем файл
            return send_file(
                io.BytesIO(output.encode('utf-8')),
                mimetype=mimetype,
                as_attachment=True,
                download_name=filename
            )
        
    except Exception as e:
        return jsonify({'error': f'Ошибка обработки: {str(e)}'}), 500
