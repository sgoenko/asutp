import datetime
from flask import jsonify, render_template, request, flash, redirect, url_for, send_file
from flask import Blueprint
from flask_login import current_user, login_required
import os

from app.models.minio_mgr import download_file_by_uid, upload_file
from ..forms.changelog_form import ChangelogForm
import app.models.changelog as changelog
import app.models.user as developer
import app.models.system as system
from ..models.common import get_departments, get_developers, get_developer_by_id, get_project_types, get_systems, get_systems_filtered

changelog_bp = Blueprint('changelog', __name__)

@changelog_bp.route('/show')
@login_required
def show():
    # Получаем параметр скрытия фильтров
    filters_hidden = request.args.get('filters_hidden', '0') == '1'

    # Получаем параметры фильтрации
    start_time = request.args.get("start_time")
    end_time = request.args.get("end_time")
    selected_department = request.args.get('department', type=int)
    selected_system = request.args.get('system', type=int)
    selected_developer = request.args.get('developer', type=int)
    search_description = request.args.get('search_description', '').strip()
    page = request.args.get('page', 1, type=int)

    user = developer.get_by_id(current_user.id)
    per_page = user.per_page  

    # Получаем данные для фильтров
    departments = get_departments()
    systems = get_systems(selected_department)
    developers = get_developers()

    data = changelog.get_all(start_time, end_time, selected_department, selected_system, selected_developer, search_description, page, per_page)
    return render_template('changelog/changelog.html', 
                           log=data['items'],
                           pagination=data,
                           start_time=start_time,
                           end_time=end_time,
                           departments=departments,
                           selected_department=selected_department,
                           systems=systems,
                           selected_system=selected_system,
                           developers=developers,
                           selected_developer=selected_developer,
                           search_description=search_description,
                           filters_hidden=filters_hidden)

@changelog_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = ChangelogForm()
    system_id = request.args.get('system_id')

    system_filter = request.args.get('system_filter', '').strip()
    
    if system_filter and len(system_filter) >= 3:
        systems = get_systems_filtered(system_filter)
    else:
        systems = get_systems()

    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    project_types = get_project_types()
    form.project_type_id.choices = [(row['id'], row['type']) for row in project_types]

    if request.method == 'GET':
        now = datetime.datetime.now()
        form.date_time.data = now

        if system_id:
            form.system_id.data = int(system_id)
    elif form.validate_on_submit():
        try:
            file = request.files.get('file')
            if file.filename:
                folder_path = system.get_title_by_id(form.system_id.data)
                
                file_uid = upload_file(
                    file=file,
                    bucket_name="changelog",
                    folder_path=folder_path,
                    time=form.date_time.data
                )
                if file_uid:
                    changelog.add(form, file.filename, file_uid)
                else:
                    changelog.add(form)
            else:
                changelog.add(form)

            flash('Данные успешно сохранены!', 'success')
            if system_id:
                return redirect(url_for('system.show', id=system_id))
            else:
                return redirect(url_for('changelog.show'))
        except Exception as e:
            flash(f'Ошибка при сохранении данных: {str(e)}', 'danger')
    
    return render_template('changelog/add_log.html', form=form, system_id=system_id, system_filter=system_filter)

@changelog_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    form = ChangelogForm()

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

@changelog_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    if request.method == 'POST':
        # Проверяем флаг удаления файла
        delete_file = request.form.get('delete_file') == '1'
        
        record = changelog.get_by_id(id)
        
        if delete_file and record and record.get('file_uid'):
            from app.models.minio_mgr import delete_file_by_uid
            delete_file_by_uid(record['file_uid'])
        
        changelog.delete(id)
        
        flash('Запись успешно удалена', 'success')
    return redirect(url_for('changelog.show'))

@changelog_bp.route('/download/<int:id>')
@login_required
def download_file(id):
    record = changelog.get_by_id(id)
    if not record or not record['file_uid']:
        flash('Файл не найден', 'danger')
        return redirect(url_for('changelog.show'))
    
    file_data, original_filename, content_type = download_file_by_uid(record['file_uid'])
    
    if file_data is None:
        flash('Файл не найден в хранилище', 'danger')
        return redirect(url_for('changelog.show'))
    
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

@changelog_bp.route('/get_developers_by_system')
def get_developers_by_system():
    system_id = request.args.get('system_id', type=int)
    if system_id:
        developers = changelog.get_developers_by_system(system_id)
    else:
        developers = get_developers()
    
    developer_list = []
    for developer in developers:
        developer_list.append({
            'id': developer['id'],
            'name': developer['name']
        })
    
    return jsonify(developer_list)