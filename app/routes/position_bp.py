from flask import flash, jsonify, redirect, render_template, request, url_for
from flask import Blueprint
from flask_login import current_user, login_required

from ..forms.position_form import PositionForm
import app.models.position as position
import app.models.system as system
import app.models.user as developer
from ..models.common import get_departments, get_systems, get_systems_filtered, get_units, get_qualifiers

position_bp = Blueprint('position', __name__)

@position_bp.route('/show')
@login_required
def show():
    # Получаем параметр скрытия фильтров
    filters_hidden = request.args.get('filters_hidden', '0') == '1'

    # Получаем параметры фильтрации и пагинации
    selected_department = request.args.get('department', type=int)
    selected_system = request.args.get('system', type=int)
    selected_device = request.args.get('device', type=int)
    search_model = request.args.get('model', '').strip()
    search_position = request.args.get('position', '').strip()
    search_description = request.args.get('description', '').strip()
    page = request.args.get('page', 1, type=int)

    user = developer.get_by_id(current_user.id)
    per_page = user.per_page  

    departments = get_departments()
    systems = get_systems(selected_department)
    
    # Получаем данные с пагинацией
    result = position.get_list(selected_department, selected_system, search_model, search_position, search_description, page, per_page)
    
    return render_template('position/list.html', 
                           list=result['positions'], 
                           departments=departments,
                           selected_department=selected_department,
                           systems=systems,
                           selected_system=selected_system,
                           selected_device=selected_device,
                           search_model=search_model,
                           search_position=search_position,
                           search_description=search_description,
                           filters_hidden=filters_hidden,
                           pagination=result)

@position_bp.route('/get_systems')
def get_systems_ajax():
    department_id = request.args.get('department_id', type=int)
    systems = get_systems(department_id)
    
    system_list = []
    for system in systems:
        system_list.append({
            'id': system['id'],
            'title': system['title']
        })
    
    return jsonify(system_list)

@position_bp.route('/get_devices')
def get_devices_ajax():
    system_id = request.args.get('system_id', type=int)
    
    if system_id:
        devices = system.get_connected_devices(system_id)
    else:
        devices = []
    
    device_list = []
    for device in devices:
        device_list.append({
            'id': device['id'],
            'text': f"{device['rack']}, {device['slot']}, {device['device']}"
        })
    
    return jsonify(device_list)

@position_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    search_model = request.args.get('model', '').strip()
    search_position = request.args.get('position', '').strip()
    search_description = request.args.get('description', '').strip()

    if request.method == 'POST':
        selected_system = request.form.get('system', type=int)
        selected_department = request.form.get('department', type=int)
    else:
        selected_system = request.args.get('system', type=int)
        selected_department = request.args.get('department', type=int)

    form = PositionForm()

    system_filter = request.args.get('system_filter', '').strip()
    if system_filter and len(system_filter) >= 3:
        systems = get_systems_filtered(system_filter)
    else:
        systems = get_systems()					

    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    form.device_id.choices = []

    units = get_units()
    form.unit_id.choices = [(row['id'], f"{row['abbreviation']}, {row['name']}") for row in units]

    qualifiers = get_qualifiers()
    form.qualifier_id.choices = [(row['id'], f"{row['description']}") for row in qualifiers]

    if request.method == 'GET':
        form.select_system(selected_system)
        
        if selected_system:
            devices = system.get_connected_devices(selected_system)
            form.device_id.choices = [(row['id'], f"{row['rack']}, {row['slot']}, {row['device']}") for row in devices]
    else:
        if form.channel.data is None:
            form.device_id.data = None
        if position.add(form):
            flash('Позиция успешно добавлена', 'success')
            return redirect(url_for('position.show', 
                                    system=selected_system,
                                    department=selected_department,
                                    search_model=search_model,
                                    search_position=search_position,
                                    search_description=search_description
                                    ))
        else:
            form.channel.errors += ('Канал занят',)
            devices = system.get_connected_devices(form.system_id.data)
            form.device_id.choices = [(row['id'], f"{row['rack']}, {row['slot']}, {row['device']}") for row in devices]
    
    return render_template('position/edit_position.html', 
                           form=form,
                           selected_system=selected_system,  
                           selected_department=selected_department,
                           search_model=search_model,
                           search_position=search_position,
                           search_description=search_description,
                           system_filter=system_filter)

@position_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    search_model = request.args.get('model', '').strip()
    search_position = request.args.get('position', '').strip()
    search_description = request.args.get('description', '').strip()

    if request.method == 'POST':
        current_page = request.form.get('current_page', 1, type=int)
        selected_system = request.form.get('system', type=int)
        selected_department = request.form.get('department', type=int)
    else:
        selected_system = request.args.get('system', type=int)
        selected_department = request.args.get('department', type=int)

    form = PositionForm()

    system_filter = request.args.get('system_filter', '').strip()
    if system_filter and len(system_filter) >= 3:
        systems = get_systems_filtered(system_filter)
    else:
        systems = get_systems()					

    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    form.device_id.choices = []

    units = get_units()
    form.unit_id.choices = [(row['id'], f"{row['abbreviation']}, {row['name']}") for row in units]

    qualifiers = get_qualifiers()
    form.qualifier_id.choices = [(row['id'], f"{row['description']}") for row in qualifiers]
   
    if request.method == 'GET':
        record = position.get_by_id(id)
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
        if position.update(form, id):
            flash('Позиция успешно обновлена', 'success')
            return redirect(url_for('position.show', 
                                    page=current_page,
                                    system=selected_system,
                                    department=selected_department,
                                    search_model=search_model,
                                    search_position=search_position,
                                    search_description=search_description
                                    ))
        else:
            form.channel.errors += ('Канал занят',)
            devices = system.get_connected_devices(form.system_id.data)
            form.device_id.choices = [(row['id'], f"{row['rack']}, {row['slot']}, {row['device']}") for row in devices]
    
    return render_template('position/edit_position.html', 
                           edit=True,
                           form=form, 
                           id=id, 
                           selected_system=selected_system,  
                           selected_department=selected_department,
                           search_model=search_model,
                           search_position=search_position,
                           search_description=search_description,
                           system_filter=system_filter,
                           current_page=request.args.get('page', 1))  

@position_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    selected_system = request.args.get('system', type=int)
    selected_department = request.args.get('department', type=int)

    if request.method == 'POST':
        position.delete(id)
    return redirect(url_for('position.show', system=selected_system, department=selected_department))