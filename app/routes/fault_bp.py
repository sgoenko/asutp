import datetime
from flask import render_template, request, flash, redirect, url_for, jsonify  
from flask import Blueprint
from flask_login import current_user, login_required

from app.forms.fault_form import FaultForm
from ..models.system import get_system_devices

from ..models.fault import add_defect, add_fault, delete_fault, get_all, get_defects, get_fault_by_id, update_fault
from ..models.common import get_departments, get_developers, get_systems, get_developer_by_id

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
    search_defect = request.args.get('search_defect', '').strip()

    # Получаем данные для фильтров
    departments = get_departments()
    systems = get_systems(selected_department)
    developers = get_developers()

    data = get_all(start_time, end_time, selected_department, selected_system, selected_developer, search_defect)
    return render_template('fault/fault.html', 
                           log=data, 
                           start_time = start_time,
                           end_time = end_time,
                           departments = departments,
                           selected_department = selected_department,
                           systems=systems,
                           selected_system=selected_system,
                           developers = developers,
                           selected_developer=selected_developer,
                           search_defect=search_defect,
                           filters_hidden=filters_hidden)

@fault_bp.route('/edit', methods=['GET', 'POST'])
@login_required
def edit():
    form = FaultForm()
    id = request.args.get('id', type=int)

    systems = get_systems()
    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    if form.system_id.data is not None:
        devices = get_system_devices(form.system_id.data)
    elif id is not None:
        record = get_fault_by_id(id)
        devices = get_system_devices(record['system_id'])
    else:
        devices = get_system_devices(systems[0]['id']) if systems else []
    form.device_id.choices = [(row['id'], 
                               f"{row['device']}{', ' + row['description']}{', ' + row['inv_number'] if row['inv_number'] else ''}{', ' + row['serial_number'] if row['serial_number'] else ''}") 
                               for row in devices]

    defects = get_defects()
    form.defect_id.choices = [(row['id'], f"{row['description']}") for row in defects]

    developer = get_developer_by_id(current_user.id)
    form.developer_id.choices = [(developer['id'], developer['name'])]
    if request.method == "GET":
        if id is not None:
            record = get_fault_by_id(id)
            if record:
                form.populate_from_record(record)
        else:
            now = datetime.datetime.now()
            form.time_of_complaint.data = now
            form.time_of_fixing.data = now + datetime.timedelta(hours=1)

    if form.validate_on_submit():
        try:
            # Проверяем, добавлена ли новая причина
            defect_id = form.defect_id.data
            if form.new_defect.data and form.new_defect.data.strip():
                # Добавляем новую причину и используем ее ID
                new_defect_id = add_defect(form.new_defect.data.strip())
                defect_id = new_defect_id
                flash(f'Добавлена новая причина: {form.new_defect.data.strip()}', 'info')
            
            # Создаем словарь с данными для добавления
            fault_data = {
                'system_id': form.system_id.data,
                'device_id': form.device_id.data,
                'defect_id': defect_id,
                'time_of_complaint': form.time_of_complaint.data,
                'time_of_fixing': form.time_of_fixing.data,
                'developer_id': form.developer_id.data,
                'work_description': form.work_description.data
            }
            if id is not None:
                update_fault(fault_data, id)
            else:
                add_fault(fault_data)
            flash('Данные успешно сохранены!', 'success')
            return redirect(url_for('fault.show'))
        except Exception as e:
            flash(f'Ошибка при сохранении данных: {str(e)}', 'danger')
    
    return render_template('fault/edit_fault.html', form=form, id=id)

@fault_bp.route('/get_devices/<int:system_id>')
@login_required
def get_devices(system_id):
    try:
        devices = get_system_devices(system_id)
        # Форматируем данные для JSON
        devices_data = [{
            'id': row['id'],
            'text': f"{row['device']}{', ' + row['description']}{', ' + row['inv_number'] if row['inv_number'] else ''}{', ' + row['serial_number'] if row['serial_number'] else ''}"
        } for row in devices]
        
        return jsonify({'devices': devices_data})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@fault_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    if request.method == 'POST':
        delete_fault(id)
    return redirect(url_for('fault.show'))



