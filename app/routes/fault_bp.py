import datetime
from flask import render_template, request, flash, redirect, url_for, jsonify  
from flask import Blueprint
from flask_login import current_user, login_required

from app.forms.fault_form import FaultForm

from ..models.changelog import get_developers_for_log, get_systems_for_log
from ..models.fault import add_fault, delete_fault, get_all, get_defects, get_system_devices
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
    form = FaultForm()
    
    if request.method == "GET":
        now = datetime.datetime.now()
        form.time_of_complaint.data = now
        form.time_of_fixing.data = now + datetime.timedelta(hours=1)

    systems = get_systems_for_log()
    form.system_id.choices = [(row['id'], f"{row['name']}, {row['title']}") for row in systems]

    if systems:
        devices = get_system_devices(systems[0]['id'])
        form.device_id.choices = [(row['id'], f"{row['description']}, {row['inv_number']}, {row['serial_number']}") for row in devices]
    else:
        form.device_id.choices = []

    defects = get_defects()
    form.defect_id.choices = [(row['id'], f"{row['description']}") for row in defects]

    developers = get_developers_for_log(current_user.id)
    form.developer_id.choices = [(row['id'], row['name']) for row in developers]
    
    if form.validate_on_submit():
        try:
            add_fault(form)
            flash('Данные успешно сохранены!', 'success')
            return redirect(url_for('fault.show'))
        except Exception as e:
            flash(f'Ошибка при сохранении данных: {str(e)}', 'danger')
    
    return render_template('fault/add_fault.html', form=form)

@fault_bp.route('/get_devices/<int:system_id>')
@login_required
def get_devices(system_id):
    try:
        devices = get_system_devices(system_id)
        # Форматируем данные для JSON
        devices_data = [{
            'id': device['id'],
            'text': f"{device['description']}, {device['inv_number']}, {device['serial_number']}"
        } for device in devices]
        
        return jsonify({'devices': devices_data})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@fault_bp.route('/edit', methods=['GET', 'POST'])
@login_required
def edit():
    form = FaultForm()

@fault_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    if request.method == 'POST':
        delete_fault(id)
    return redirect(url_for('fault.show'))



