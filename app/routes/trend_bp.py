from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required
import pandas as pd
import os
import tempfile
from werkzeug.utils import secure_filename
import app.models.grafana as grafana

try:
    import dbfread
    DBF_SUPPORT = True
except ImportError:
    DBF_SUPPORT = False

trend_bp = Blueprint('trend', __name__)

ALLOWED_EXTENSIONS = {'dbf'}
UPLOAD_FOLDER = tempfile.gettempdir()
MAX_FILES = 3  # Максимальное количество файлов каждого типа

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
@login_required
def index():
    # Получаем список существующих наборов данных
    data_sets = []
    try:
        data_sets = grafana.get_data_sets()
    except Exception as e:
        print(f"Ошибка получения наборов данных: {e}")
    
    return render_template('trend/prepare.html', 
                         dbf_support=DBF_SUPPORT,
                         data_sets=data_sets,
                         max_files=MAX_FILES)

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
@login_required
def upload_files():
    try:
        if not DBF_SUPPORT:
            return jsonify({'error': 'Библиотека dbfread не установлена. Установите: pip install dbfread'}), 400
        
        tags_files = request.files.getlist('tags_files[]')
        archive_files = request.files.getlist('archive_files[]')
        
        if not tags_files or not archive_files:
            return jsonify({'error': 'Необходимо загрузить файлы обоих типов'}), 400
        
        # Проверяем количество файлов
        if len(tags_files) > MAX_FILES or len(archive_files) > MAX_FILES:
            return jsonify({'error': f'Максимальное количество файлов каждого типа: {MAX_FILES}'}), 400
        
        # Проверяем расширения файлов
        for file in tags_files + archive_files:
            if not allowed_file(file.filename):
                return jsonify({'error': 'Разрешены только DBF файлы'}), 400
        
        # Обрабатываем все файлы тегов
        all_tags_df = pd.DataFrame()
        for i, tags_file in enumerate(tags_files):
            tags_path = os.path.join(UPLOAD_FOLDER, secure_filename(f"tags_{i}_{tags_file.filename}"))
            tags_file.save(tags_path)
            
            tags_df = read_dbf_file(tags_path)
            
            # Проверяем структуру файла тегов
            required_tags_columns = ['Tagname', 'TTagIndex']
            if not all(col in tags_df.columns for col in required_tags_columns):
                os.unlink(tags_path)
                return jsonify({'error': f'Файл тегов {tags_file.filename} должен содержать поля: {required_tags_columns}'}), 400
            
            # Объединяем данные тегов
            all_tags_df = pd.concat([all_tags_df, tags_df], ignore_index=True)
            os.unlink(tags_path)
        
        # Обрабатываем все архивные файлы
        all_archive_df = pd.DataFrame()
        for i, archive_file in enumerate(archive_files):
            archive_path = os.path.join(UPLOAD_FOLDER, secure_filename(f"archive_{i}_{archive_file.filename}"))
            archive_file.save(archive_path)
            
            archive_df = read_dbf_file(archive_path)
            
            # Проверяем структуру архивного файла
            required_archive_columns = ['Date', 'Time', 'TagIndex', 'Value']
            if not all(col in archive_df.columns for col in required_archive_columns):
                os.unlink(archive_path)
                return jsonify({'error': f'Файл архивных данных {archive_file.filename} должен содержать поля: {required_archive_columns}'}), 400
            
            # Объединяем архивные данные
            all_archive_df = pd.concat([all_archive_df, archive_df], ignore_index=True)
            os.unlink(archive_path)
        
        # Удаляем дубликаты тегов (если они есть в нескольких файлах)
        all_tags_df = all_tags_df.drop_duplicates(subset=['TTagIndex', 'Tagname'])
        
        # Получаем список уникальных тегов
        tags_list = all_tags_df['Tagname'].unique().tolist()
        tags_list.sort()
        
        # Статистика
        stats = {
            'total_tags': len(tags_list),
            'total_records': len(all_archive_df),
            'files_processed': {
                'tags_files': len(tags_files),
                'archive_files': len(archive_files)
            },
            'date_range': {
                'min': all_archive_df['Date'].min() if not all_archive_df.empty else 'N/A',
                'max': all_archive_df['Date'].max() if not all_archive_df.empty else 'N/A'
            }
        }
        
        # Сохраняем объединенные данные во временные файлы для последующей обработки
        temp_tags_path = os.path.join(UPLOAD_FOLDER, 'combined_tags.dbf')
        temp_archive_path = os.path.join(UPLOAD_FOLDER, 'combined_archive.dbf')
        
        # В реальном проекте здесь должна быть запись в DBF, но для упрощения сохраним как CSV
        all_tags_df.to_csv(temp_tags_path.replace('.dbf', '.csv'), index=False)
        all_archive_df.to_csv(temp_archive_path.replace('.dbf', '.csv'), index=False)
        
        return jsonify({
            'success': True,
            'tags': tags_list,
            'stats': stats,
            'temp_files': {
                'tags': temp_tags_path.replace('.dbf', '.csv'),
                'archive': temp_archive_path.replace('.dbf', '.csv')
            }
        })
        
    except Exception as e:
        return jsonify({'error': f'Ошибка обработки файлов: {str(e)}'}), 500

@trend_bp.route('/process', methods=['POST'])
@login_required
def process_data():
    try:
        if not DBF_SUPPORT:
            return jsonify({'error': 'Библиотека dbfread не установлена'}), 400
        
        # Получаем параметры
        selected_tags = request.form.getlist('selected_tags[]')
        action = request.form.get('action', 'save_to_db')
        set_id = request.form.get('set_id', type=int)
        
        if not selected_tags:
            return jsonify({'error': 'Выберите хотя бы один тег'}), 400
        
        # Для записи в БД проверяем set_id
        if action == 'save_to_db' and not set_id:
            return jsonify({'error': 'Не выбран набор данных'}), 400
        
        # Получаем пути к временным файлам
        temp_tags_path = request.form.get('temp_tags_path')
        temp_archive_path = request.form.get('temp_archive_path')
        
        if not temp_tags_path or not temp_archive_path:
            return jsonify({'error': 'Отсутствуют временные файлы данных. Загрузите файлы заново.'}), 400
        
        # Читаем объединенные данные из временных файлов
        try:
            tags_df = pd.read_csv(temp_tags_path)
            archive_df = pd.read_csv(temp_archive_path)
        except Exception as e:
            return jsonify({'error': f'Ошибка чтения временных файлов: {str(e)}'}), 500
        
        # Подготавливаем данные
        grafana_data = grafana.prepare_data(tags_df, archive_df, selected_tags)
        
        if not grafana_data:
            return jsonify({'error': 'Нет данных для выбранных тегов'}), 400
        
        if action == 'save_to_db':
            grafana.save(grafana_data, set_id)
            
            # Очищаем временные файлы
            try:
                os.unlink(temp_tags_path)
                os.unlink(temp_archive_path)
            except:
                pass  # Игнорируем ошибки удаления временных файлов
            
            return jsonify({
                'success': True,
                'message': f'Успешно добавлено {len(grafana_data)} записей в набор данных {set_id}'
            })
        
    except Exception as e:
        return jsonify({'error': f'Ошибка обработки: {str(e)}'}), 500