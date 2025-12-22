import datetime
from flask import jsonify, render_template, request, flash, redirect, url_for
from flask import Blueprint
from flask import Response
from io import BytesIO
from flask_login import current_user, login_required

from ..forms.manual_form import ManualForm
from ..utils.extensions import logger
from app.models.minio_mgr import download_file_by_uid, upload_file, delete_file_by_uid
import app.models.manual as manual
import app.models.system as system
import app.models.user as developer

manual_bp = Blueprint('manual', __name__)


@manual_bp.route('/show')
@login_required
def show():
    # Получаем параметр скрытия фильтров
    filters_hidden = request.args.get('filters_hidden', '0') == '1'

    # Получаем параметры фильтрации
    end_time = request.args.get("end_time")
    search_uid = request.args.get('search_uid', '').strip()
    search_title = request.args.get('search_title', '').strip()
    page = request.args.get('page', 1, type=int)

    user = developer.get_by_id(current_user.id)
    per_page = user.per_page  

    data = manual.get_all(end_time, search_uid, search_title, page, per_page)

    current_date = datetime.datetime.now().date()
    
    return render_template('manual/list.html', 
                           items=data['items'],
                           pagination=data,
                           end_time=end_time,
                           search_uid=search_uid,
                           search_title=search_title,
                           filters_hidden=filters_hidden,
                           current_date=current_date)

def upload_file_with_info(folder_path, time, key):
    file = request.files.get(key)
    if file and file.filename:
        file_uid = upload_file(
            file=file,
            bucket_name="manuals",
            folder_path=folder_path,
            time=time
        )
        return file.filename, file_uid
    return None, None


@manual_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = ManualForm()
    system_id = request.args.get('system_id', type=int)
    if form.validate_on_submit():
        folder_path = form.uid.data
        time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        file_name, file_uid = upload_file_with_info(folder_path, time, 'file')
        pdf_name, pdf_uid = upload_file_with_info(folder_path, time, 'pdf')

        manual_id = manual.add(form, file_name, file_uid, pdf_name, pdf_uid)
        if system_id and manual_id:
            system.set_manual(system_id, manual_id)

        flash('Данные успешно сохранены!', 'success')
        if system_id:
            return redirect(url_for('system.show', id=system_id))
        else:
            return redirect(url_for('manual.show'))
    
    return render_template('manual/add_manual.html', form=form, system_id=system_id)


@manual_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    form = ManualForm()
    system_id = request.args.get('system_id', type=int)

    if request.method == 'GET':
        record = manual.get_by_id(id)
        if not record:
            flash('Запись не найдена', 'danger')
            return redirect(url_for('manual.show'))
        form.populate_from_record(record)
    elif form.validate_on_submit():
        folder_path = form.uid.data
        time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        file_name, file_uid = upload_file_with_info(folder_path, time, 'file')
        pdf_name, pdf_uid = upload_file_with_info(folder_path, time, 'pdf')

        manual.update(form, id, file_name, file_uid, pdf_name, pdf_uid)
        flash('Запись успешно обновлена', 'success')
        
        if system_id:
            return redirect(url_for('system.show', id=system_id))
        else:
            return redirect(url_for('manual.show'))
    
    return render_template('manual/add_manual.html', form=form, edit=True, id=id, system_id=system_id)


@manual_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    if request.method == 'POST':
        # Проверяем флаг удаления файла
        delete_file = request.form.get('delete_file') == '1'
        
        record = manual.get_by_id(id)
        
        if delete_file: 
            if record and record.get('file_uid'):
                delete_file_by_uid(
                    target_uid=record['file_uid'], 
                    original_bucket_name="manuals"
                )
            if record and record.get('pdf_uid'):
                delete_file_by_uid(
                    target_uid=record['pdf_uid'],
                    original_bucket_name="manuals"
                )
        
        manual.delete(id)
        
        flash('Запись успешно удалена', 'success')
    
    # Проверяем источник для редиректа
    source = request.args.get('source', '')
    if source == 'system':
        # Здесь нужно получить ID системы для возврата
        # Временно перенаправляем на список систем
        return redirect(url_for('system.list'))
    return redirect(url_for('manual.show'))


@manual_bp.route('/download/<int:id>')
@login_required
def download_file(id):
    record = manual.get_by_id(id)
    if not record or not record['file_uid']:
        flash('Файл не найден', 'danger')
        return redirect(url_for('changelog.show'))
    
    file_data, original_filename, content_type = download_file_by_uid(
        target_uid=record['file_uid'], 
        original_bucket_name="manuals"
    )
    
    if file_data is None:
        flash('Файл не найден в хранилище', 'danger')
        return redirect(url_for('manual.show'))
    
    return Response(
        BytesIO(file_data),
        mimetype=content_type,
        headers={
            'Content-Disposition': f'attachment; filename="{original_filename}"',
            'Content-Length': str(len(file_data))
        }
    )


@manual_bp.route('/download_pdf/<int:id>')
@login_required
def download_pdf(id):
    record = manual.get_by_id(id)
    if not record or not record['pdf_uid']:
        flash('PDF файл не найден', 'danger')
        return redirect(url_for('manual.show'))
    
    file_data, original_filename, content_type = download_file_by_uid(
        target_uid=record['pdf_uid'], 
        original_bucket_name="manuals"
    )
    
    if file_data is None:
        flash('PDF файл не найден в хранилище', 'danger')
        return redirect(url_for('manual.show'))
    
    return Response(
        BytesIO(file_data),
        mimetype=content_type,
        headers={
            'Content-Disposition': f'attachment; filename="{original_filename}"',
            'Content-Length': str(len(file_data))
        }
    )


@manual_bp.route('/api/list')
@login_required
def api_list():
    """API endpoint для получения списка инструкций"""
    try:
        # Получаем параметры фильтрации
        search_uid = request.args.get('search_uid', '').strip()
        search_title = request.args.get('search_title', '').strip()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Получаем данные через существующую функцию
        data = manual.get_all(None, search_uid, search_title, page, per_page)
        
        # Преобразуем Manual объекты в словари
        items = []
        for item in data['items']:
            manual_dict = item.to_dict()
            items.append(manual_dict)
        
        return jsonify({
            'success': True,
            'items': items,
            'total': data['total'],
            'page': data['page'],
            'per_page': data['per_page'],
            'pages': data['pages']
        })
    except Exception as e:
        logger.exception(f"❌ manual_bp.api_list: {e}")
        return jsonify({
            'success': False,
            'message': str(e),
            'items': [],
            'total': 0,
            'page': 1,
            'per_page': 10,
            'pages': 0
        }), 500