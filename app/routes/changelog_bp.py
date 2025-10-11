import datetime
from flask import render_template, request, flash, redirect, url_for
from flask import Blueprint
from flask_login import current_user, login_required

from ..forms.changelog_form import ChangelogForm
import app.models.changelog as changelog
import app.models.user as developer
from ..models.common import get_departments, get_developers, get_developer_by_id, get_project_types, get_systems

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
    
    if request.method == "GET":
        now = datetime.datetime.now()
        form.date_time.data = now

    systems = get_systems()
    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    project_types = get_project_types()
    form.project_type_id.choices = [(row['id'], row['type']) for row in project_types]

    developer = get_developer_by_id(current_user.id)
    form.developer_id.choices = [(developer['id'], developer['name'])]
    
    if form.validate_on_submit():
        try:
            changelog.add(form)
            flash('Данные успешно сохранены!', 'success')
            return redirect(url_for('changelog.show'))
        except Exception as e:
            flash(f'Ошибка при сохранении данных: {str(e)}', 'danger')
    
    return render_template('changelog/add_log.html', form=form)

@changelog_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    form = ChangelogForm()

    systems = get_systems()
    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    project_types = get_project_types()
    form.project_type_id.choices = [(row['id'], row['type']) for row in project_types]

    developer = get_developer_by_id(current_user.id)
    form.developer_id.choices = [(developer['id'], developer['name'])]
    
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
    
    return render_template('changelog/edit_log.html', form=form, id=id)

@changelog_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    if request.method == 'POST':
        changelog.delete(id)
    return redirect(url_for('changelog.show'))



