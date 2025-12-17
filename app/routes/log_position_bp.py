from flask import flash, jsonify, redirect, render_template, request, url_for
from flask import Blueprint
from flask_login import current_user, login_required

from ..forms.log_position_form import LogPositionForm
import app.models.log_position as log_position
import app.models.system as system
import app.models.user as developer
from ..models.common import get_departments, get_systems, get_systems_filtered, get_units

log_position_bp = Blueprint('log_position', __name__)

@log_position_bp.route('/show')
@login_required
def show():
    # Получаем параметр скрытия фильтров
    filters_hidden = request.args.get('filters_hidden', '0') == '1'

    # Получаем параметры фильтрации и пагинации
    selected_department = request.args.get('department', type=int)
    selected_system = request.args.get('system', type=int)
    search_tag_name = request.args.get('tag_name', '').strip()
    search_name = request.args.get('name', '').strip()
    search_description = request.args.get('description', '').strip()
    page = request.args.get('page', 1, type=int)

    user = developer.get_by_id(current_user.id)
    per_page = user.per_page  

    departments = get_departments()
    systems = get_systems(selected_department)
    
    # Получаем данные с пагинацией
    result = log_position.get_list(selected_department, selected_system, search_tag_name, search_name, search_description, page, per_page)
    
    return render_template('log_position/list.html', 
                           list=result['positions'], 
                           departments=departments,
                           selected_department=selected_department,
                           systems=systems,
                           selected_system=selected_system,
                           search_tag_name=search_tag_name,
                           search_name=search_name,
                           search_description=search_description,
                           filters_hidden=filters_hidden,
                           pagination=result)


@log_position_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        selected_system = request.form.get('system', type=int)
        selected_department = request.form.get('department', type=int)
    else:
        selected_system = request.args.get('system', type=int)
        selected_department = request.args.get('department', type=int)

    form = LogPositionForm()

    system_filter = request.args.get('system_filter', '').strip()
    if system_filter and len(system_filter) >= 3:
        systems = get_systems_filtered(system_filter)
    else:
        systems = get_systems()					

    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    form.device_id.choices = []

    units = get_units()
    form.unit_id.choices = [(row['id'], f"{row['abbreviation']}, {row['name']}") for row in units]
   
    if request.method == 'GET':
        form.select_system(selected_system)
        
        if selected_system:
            devices = system.get_connected_devices(selected_system)
            form.device_id.choices = [(row['id'], f"{row['rack']}, {row['slot']}, {row['device']}") for row in devices]
    else:
        if form.channel.data is None:
            form.device_id.data = None
        if log_position.add(form):
            flash('Позиция успешно добавлена', 'success')
            return redirect(url_for('position.show', 
                                    system=selected_system,
                                    department=selected_department))
        else:
            form.channel.errors += ('Канал занят',)
            devices = system.get_connected_devices(form.system_id.data)
            form.device_id.choices = [(row['id'], f"{row['rack']}, {row['slot']}, {row['device']}") for row in devices]
    
    return render_template('position/add_position.html', 
                           form=form,
                           selected_system=selected_system,  
                           selected_department=selected_department,
                           system_filter=system_filter)

@log_position_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    if request.method == 'POST':
        selected_system = request.form.get('system', type=int)
        selected_department = request.form.get('department', type=int)
    else:
        selected_system = request.args.get('system', type=int)
        selected_department = request.args.get('department', type=int)

    form = LogPositionForm()

    system_filter = request.args.get('system_filter', '').strip()
    if system_filter and len(system_filter) >= 3:
        systems = get_systems_filtered(system_filter)
    else:
        systems = get_systems()					

    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    form.device_id.choices = []

    units = get_units()
    form.unit_id.choices = [(row['id'], f"{row['abbreviation']}, {row['name']}") for row in units]
   
    if request.method == 'GET':
        record = log_position.get_by_id(id)
        if not record:
            flash('Позиция не найдена', 'danger')
            return redirect(url_for('position.show', 
                                    system=selected_system,
                                    department=selected_department))
        form.populate_from_record(record)
        devices = system.get_connected_devices(form.system_id.data)
        form.device_id.choices = [(row['id'], f"{row['rack']}, {row['slot']}, {row['device']}") for row in devices]
    else:
        if form.channel.data is None:
            form.device_id.data = None
        if log_position.update(form, id):
            flash('Позиция успешно обновлена', 'success')
            return redirect(url_for('position.show', 
                                    system=selected_system,
                                    department=selected_department))
        else:
            form.channel.errors += ('Канал занят',)
            devices = system.get_connected_devices(form.system_id.data)
            form.device_id.choices = [(row['id'], f"{row['rack']}, {row['slot']}, {row['device']}") for row in devices]
    
    return render_template('position/edit_position.html', 
                           form=form, 
                           id=id, 
                           selected_system=selected_system,  
                           selected_department=selected_department,
                           system_filter=system_filter)  

@log_position_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    selected_system = request.args.get('system', type=int)
    selected_department = request.args.get('department', type=int)

    if request.method == 'POST':
        log_position.delete(id)
    return redirect(url_for('position.show', system=selected_system, department=selected_department))