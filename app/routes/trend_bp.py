from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
import pandas as pd
import os
import tempfile
from werkzeug.utils import secure_filename
import app.models.grafana as grafana

GRAFANA_CONFIG = {
    "url": os.getenv('GRAFANA_URL'),
    "group": os.getenv('GRAFANA_GROUP_DASH'),
    "single": os.getenv('GRAFANA_SINGLE_DASH'), 
    "multi": os.getenv('GRAFANA_MULTI_DASH')
}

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
    grafana_dashboards = dict()
    grafana_dashboards[GRAFANA_CONFIG["group"]] = "Групповой тренд"
    grafana_dashboards[GRAFANA_CONFIG["single"]] = "Индивидуальный тренд"
    grafana_dashboards[GRAFANA_CONFIG["multi"]] = "Индивидуальные тренды для группы параметров"

    try:
        data_sets = grafana.get_data_sets()
    except Exception as e:
        print(f"Ошибка получения наборов данных: {e}")
    
    return render_template('trend/prepare.html', 
                         dbf_support=DBF_SUPPORT,
                         data_sets=data_sets,
                         grafana_dashboards = grafana_dashboards,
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

@trend_bp.route('/export-data', methods=['POST'])
@login_required
def export_data():
    try:
        data = request.get_json()
        set_id = data.get('set_id')
        dashboard_code = data.get('dashboard_code')

        if not set_id:
            return jsonify({'error': 'ID набора данных не указан'}), 400
        
        if not dashboard_code:
            return jsonify({'error': 'Код дашборда не указан'}), 400
        
        trend_url = GRAFANA_CONFIG["url"] + "/d/" + dashboard_code + "?kiosk&orgId=1&timezone=browser&var-set_select=" + set_id

        return jsonify({
            'success': True,
            'trend_url': trend_url,
            'set_id': set_id,
            'dashboard_code': dashboard_code
        })
        
    except Exception as e:
        return jsonify({'error': f'Ошибка экспорта данных: {str(e)}'}), 500

@trend_bp.route('/show')
@login_required
def show_dashboard():
    trend_url = "http://" + request.args.get('trend_url', '')
    return render_template('trend/show.html', trend_url=trend_url)

@trend_bp.route('/save-dashboard-state', methods=['POST'])
@login_required
def save_dashboard_state():
    try:
        data = request.get_json()
        dashboard_url = data.get('url')
        set_id = data.get('set_id')
        
        # Сохраняем в базе данных или файле
        print(f"Сохранено состояние дашборда для набора {set_id}: {dashboard_url}")
        
        return jsonify({
            'success': True,
            'message': 'Состояние дашборда сохранено'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trend_bp.route('/upload', methods=['POST'])
@login_required
def upload_files():
    try:
        if not DBF_SUPPORT:
            return jsonify({'error': 'Библиотека dbfread не установлена. Установите: pip install dbfread'}), 400
        
        # Очищаем предыдущие временные файлы ТОЛЬКО этого пользователя
        cleanup_previous_temp_files(current_user.id)
        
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
            # Добавляем user_id к имени файла
            user_prefix = f"user_{current_user.id}_"
            tags_path = os.path.join(UPLOAD_FOLDER, secure_filename(f"{user_prefix}tags_{i}_{tags_file.filename}"))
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
            # Добавляем user_id к имени файла
            user_prefix = f"user_{current_user.id}_"
            archive_path = os.path.join(UPLOAD_FOLDER, secure_filename(f"{user_prefix}archive_{i}_{archive_file.filename}"))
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
        
        # Сохраняем объединенные данные во временные файлы с user_id
        user_prefix = f"user_{current_user.id}_"
        temp_tags_path = os.path.join(UPLOAD_FOLDER, f'{user_prefix}combined_tags.csv')
        temp_archive_path = os.path.join(UPLOAD_FOLDER, f'{user_prefix}combined_archive.csv')
        
        # сохраним как CSV
        all_tags_df.to_csv(temp_tags_path, index=False)
        all_archive_df.to_csv(temp_archive_path, index=False)
        
        return jsonify({
            'success': True,
            'tags': tags_list,
            'stats': stats,
            'temp_files': {
                'tags': temp_tags_path,
                'archive': temp_archive_path
            }
        })
        
    except Exception as e:
        return jsonify({'error': f'Ошибка обработки файлов: {str(e)}'}), 500

def cleanup_previous_temp_files(user_id=None):
    try:
        temp_dir = tempfile.gettempdir()
        
        # Определяем префикс для поиска файлов
        if user_id:
            prefix = f"user_{user_id}_"
        else:
            prefix = "user_"
        
        # Удаляем файлы, созданные для этого пользователя
        for filename in os.listdir(temp_dir):
            if filename.startswith(prefix) and (filename.endswith('.csv') or filename.endswith('.dbf')):
                file_path = os.path.join(temp_dir, filename)
                try:
                    os.unlink(file_path)
                    print(f"Удален временный файл пользователя {user_id}: {file_path}")
                except Exception as e:
                    print(f"Ошибка удаления файла {file_path}: {e}")
                    
    except Exception as e:
        print(f"Ошибка при очистке временных файлов пользователя {user_id}: {e}")

@trend_bp.route('/cleanup-temp-files', methods=['POST'])
@login_required
def cleanup_temp_files():
    try:
        temp_tags_path = request.form.get('temp_tags_path')
        temp_archive_path = request.form.get('temp_archive_path')
        
        files_removed = 0
        
        # Удаляем конкретные файлы, если указаны
        if temp_tags_path and os.path.exists(temp_tags_path):
            os.unlink(temp_tags_path)
            files_removed += 1
            
        if temp_archive_path and os.path.exists(temp_archive_path):
            os.unlink(temp_archive_path)
            files_removed += 1
            
        # Также очищаем все временные файлы этого пользователя (на всякий случай)
        cleanup_previous_temp_files(current_user.id)
            
        return jsonify({
            'success': True,
            'message': f'Удалено {files_removed} временных файлов'
        })
        
    except Exception as e:
        return jsonify({'error': f'Ошибка очистки временных файлов: {str(e)}'}), 500
    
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
            return jsonify({
                'success': True,
                'message': f'Успешно добавлено {len(grafana_data)} записей в набор данных {set_id}'
            })
        
    except Exception as e:
        return jsonify({'error': f'Ошибка обработки: {str(e)}'}), 500