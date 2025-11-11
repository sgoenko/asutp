from flask import Blueprint, render_template, request, jsonify, send_file
import pandas as pd
import json
import os
import tempfile
from datetime import datetime
from werkzeug.utils import secure_filename
import io
import app.models.grafana as grafana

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

@trend_bp.route('/')
def index():
    # Получаем список существующих наборов данных
    data_sets = []
    try:
        data_sets = grafana.get_data_sets()
    except Exception as e:
        print(f"Ошибка получения наборов данных: {e}")
    
    return render_template('trend/prepare.html', 
                         dbf_support=DBF_SUPPORT,
                         data_sets=data_sets)

@trend_bp.route('/data-sets', methods=['GET'])
def get_data_sets():
    try:
        data_sets = grafana.get_data_sets()
        return jsonify({'success': True, 'data_sets': data_sets})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@trend_bp.route('/create-data-set', methods=['POST'])
def create_data_set():
    try:
        data = request.get_json()
        description = data.get('description', '').strip()
        
        if not description:
            return jsonify({'success': False, 'error': 'Описание не может быть пустым'}), 400
        
        set_id = grafana.create_data_set(description)
        return jsonify({'success': True, 'set_id': set_id, 'description': description})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@trend_bp.route('/delete-data-set', methods=['POST'])
def delete_data_set():
    try:
        data = request.get_json()
        set_id = data.get('set_id')
        
        if not set_id:
            return jsonify({'success': False, 'error': 'ID набора данных не указан'}), 400
        
        grafana.delete_data_set(set_id)
        return jsonify({'success': True, 'message': f'Набор данных {set_id} успешно удален'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    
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
        set_id = request.form.get('set_id', type=int)
        
        if not tags_file or not archive_file:
            return jsonify({'error': 'Необходимо загрузить оба файла'}), 400
        
        if not selected_tags:
            return jsonify({'error': 'Выберите хотя бы один тег'}), 400
        
        # Для записи в БД проверяем set_id
        if action == 'save_to_db' and not set_id:
            return jsonify({'error': 'Не выбран набор данных'}), 400
        
        # Сохраняем и читаем файлы
        tags_path = os.path.join(UPLOAD_FOLDER, secure_filename(tags_file.filename))
        archive_path = os.path.join(UPLOAD_FOLDER, secure_filename(archive_file.filename))
        
        tags_file.save(tags_path)
        archive_file.save(archive_path)
        
        tags_df = read_dbf_file(tags_path)
        archive_df = read_dbf_file(archive_path)
        
        # Подготавливаем данные
        grafana_data = grafana.prepare_data(tags_df, archive_df, selected_tags, output_format)
        
        if not grafana_data:
            return jsonify({'error': 'Нет данных для выбранных тегов'}), 400
        
        if action == 'save_to_db':
            # Записываем в базу данных
            stats = grafana.save(grafana_data, set_id)
            
            # Очищаем временные файлы
            os.unlink(tags_path)
            os.unlink(archive_path)
            
            return jsonify({
                'success': True,
                'stats': stats
            })
        else:
            # Экспорт в файл 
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