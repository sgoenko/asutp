import datetime
from flask import render_template, request, flash, redirect, url_for
from flask import Blueprint
from flask_login import current_user, login_required

from ..forms.changelog_form import ChangelogForm
from ..models.changelog import add_to_log, delete_record_by_id, get_dates, get_developers_for_log, get_project_types, get_record_by_id, get_systems_for_log, update_record
from ..models.fault import get_all
from ..models.common import get_departments, get_developers, get_systems

fault_bp = Blueprint('fault', __name__)

@fault_bp.route('/show')
def show():
    # Получаем параметр скрытия фильтров
    filters_hidden = request.args.get('filters_hidden', '0') == '1'

    # Получаем параметры фильтрации
    start_time = request.args.get("start_time")
    end_time = request.args.get("end_time")
    selected_department = request.args.get('department', type=int)
    selected_system = request.args.get('system', type=int)
    selected_developer = request.args.get('developer', type=int)
    search_query = request.args.get('search', '').strip()

    # Получаем данные для фильтров
    departments = get_departments()
    systems = get_systems(selected_department)
    developers = get_developers()

    data = get_all(start_time, end_time, selected_department, selected_system, selected_developer, search_query)
    return render_template('fault/fault.html', 
                           log=data, 
                           flags={'isMain':False},
                           start_time = start_time,
                           end_time = end_time,
                           departments = departments,
                           selected_department = selected_department,
                           systems=systems,
                           selected_system=selected_system,
                           developers = developers,
                           selected_developer=selected_developer,
                           search_query=search_query,
                           filters_hidden=filters_hidden)

@fault_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = ChangelogForm()
    
    if request.method == "GET":
        form.date.data = datetime.date.today()
        form.time.data = datetime.datetime.now().time()

    systems = get_systems_for_log()
    form.system_id.choices = [(row['id'], f"{row['name']}, {row['title']}") for row in systems]

    project_types = get_project_types()
    form.project_type_id.choices = [(row['id'], row['type']) for row in project_types]

    developers = get_developers_for_log(current_user.id)
    form.developer_id.choices = [(row['id'], row['name']) for row in developers]
    
    if form.validate_on_submit():
        try:
            add_to_log(form)
            flash('Данные успешно сохранены!', 'success')
            return redirect(url_for('changelog.show'))
        except Exception as e:
            flash(f'Ошибка при сохранении данных: {str(e)}', 'danger')
    
    return render_template('changelog/add_log.html', form=form)

@fault_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    form = ChangelogForm()

    systems = get_systems_for_log()
    form.system_id.choices = [(row['id'], f"{row['name']}, {row['title']}") for row in systems]

    project_types = get_project_types()
    form.project_type_id.choices = [(row['id'], row['type']) for row in project_types]

    developers = get_developers_for_log(current_user.id)
    form.developer_id.choices = [(row['id'], row['name']) for row in developers]
    
    if request.method == 'GET':
        record = get_record_by_id(id)
        if not record:
            flash('Запись не найдена', 'danger')
            return redirect(url_for('changelog.show'))
        form.populate_from_record(record)
    elif form.validate_on_submit():
        update_record(form, id)
        flash('Запись успешно обновлена', 'success')
        return redirect(url_for('changelog.show'))
    
    return render_template('changelog/edit_log.html', form=form, id=id)

@fault_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    if request.method == 'POST':
        delete_record_by_id(id)
    return redirect(url_for('changelog.show'))



