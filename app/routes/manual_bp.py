import datetime
from flask import render_template, request, flash, redirect, url_for
from flask import Blueprint
from flask_login import current_user, login_required

from ..forms.manual_form import ManualForm
from app.models.minio_mgr import download_file_by_uid, upload_file
from ..forms.changelog_form import ChangelogForm
import app.models.changelog as changelog
import app.models.manual as manual
import app.models.user as developer
import app.models.system as system
from ..models.common import get_project_types, get_systems, get_systems_filtered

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
    return render_template('manual/list.html', 
                           items=data['items'],
                           pagination=data,
                           end_time=end_time,
                           search_uid=search_uid,
                           search_title=search_title,
                           filters_hidden=filters_hidden)

@manual_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = ManualForm()

    if request.method == 'GET':
        now = datetime.datetime.now()
    elif form.validate_on_submit():
        try:
            folder_path = form.uid.data
            add_time=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            file = request.files.get('file')
            file_uid = None
            if file.filename:
                file_uid = upload_file(
                    file=file,
                    bucket_name="manuals",
                    folder_path=folder_path,
                    time=add_time
                )
            file_name = None
            if file_uid:
                file_name = file.filename

            pdf = request.files.get('pdf')
            pdf_uid = None
            if pdf.filename:
                pdf_uid = upload_file(
                    file=pdf,
                    bucket_name="manuals",
                    folder_path=folder_path,
                    time=add_time
                )
            pdf_name = None
            if pdf_uid:
                pdf_name = pdf.filename

            manual.add(form, file_name, file_uid, pdf_name, pdf_uid)

            flash('Данные успешно сохранены!', 'success')
            return redirect(url_for('manual.show'))
        except Exception as e:
            print(f'Ошибка при сохранении данных: {str(e)}', 'danger')
    
    return render_template('manual/add_manual.html', form=form)

@manual_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    form = ManualForm()

    system_filter = request.args.get('system_filter', '').strip()
    
    if system_filter and len(system_filter) >= 3:
        systems = get_systems_filtered(system_filter)
    else:
        systems = get_systems()
    
    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    project_types = get_project_types()
    form.project_type_id.choices = [(row['id'], row['type']) for row in project_types]

    if request.method == 'GET':
        record = changelog.get_by_id(id)
        if not record:
            flash('Запись не найдена', 'danger')
            return redirect(url_for('changelog.show'))
        form.populate_from_record(record)
    elif form.validate_on_submit():
        changelog.update(form, id)
        flash('Запись успешно обновлена', 'success')
        return redirect(url_for('changelog.show'))
    
    return render_template('changelog/edit_log.html', form=form, id=id, system_filter=system_filter)

@manual_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    if request.method == 'POST':
        # Проверяем флаг удаления файла
        delete_file = request.form.get('delete_file') == '1'
        
        record = manual.get_by_id(id)
        
        if delete_file and record and record.get('file_uid'):
            from app.models.minio_mgr import delete_file_by_uid
            delete_file_by_uid(record['file_uid'])
        
        manual.delete(id)
        
        flash('Запись успешно удалена', 'success')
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
    
    # Создаем response с файлом для скачивания
    from flask import Response
    from io import BytesIO
    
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
    
    # Создаем response с файлом для скачивания
    from flask import Response
    from io import BytesIO
    
    return Response(
        BytesIO(file_data),
        mimetype=content_type,
        headers={
            'Content-Disposition': f'attachment; filename="{original_filename}"',
            'Content-Length': str(len(file_data))
        }
    )