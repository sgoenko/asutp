from flask import flash, jsonify, redirect, render_template, request, url_for
from flask import Blueprint
from flask_login import current_user, login_required

from ..forms.position_form import PositionForm
from ..models.position import add_position, delete_position, get_position_by_id, get_positions_list, update_position
from ..models.common import get_departments, get_systems, get_units

position_bp = Blueprint('position', __name__)

@position_bp.route('/show')
def show():
    # Получаем параметр скрытия фильтров
    filters_hidden = request.args.get('filters_hidden', '0') == '1'

    # Получаем параметры фильтрации
    selected_department = request.args.get('department', type=int)
    selected_system = request.args.get('system', type=int)
    search_position = request.args.get('position', '').strip()
    search_description = request.args.get('description', '').strip()

    departments = get_departments()
    systems = get_systems(selected_department)
    positions = get_positions_list(selected_department, selected_system, search_position, search_description)
    
    return render_template('position/list.html', 
                           list=positions, 
                           departments = departments,
                           selected_department = selected_department,
                           systems=systems,
                           selected_system=selected_system,
                           search_position=search_position,
                           search_description=search_description,
                           filters_hidden=filters_hidden)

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

@position_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        selected_system = request.form.get('system', type=int)
        selected_department = request.form.get('department', type=int)
    else:
        selected_system = request.args.get('system', type=int)
        selected_department = request.args.get('department', type=int)

    form = PositionForm()

    systems = get_systems()
    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    units = get_units()
    form.unit_id.choices = [(row['id'], f"{row['abbreviation']}, {row['name']}") for row in units]
   
    if request.method == 'GET':
        form.select_system(selected_system)
    elif form.validate_on_submit():
        add_position(form)
        flash('Позиция успешно добавлена', 'success')
        return redirect(url_for('position.show', 
                                system=selected_system,
                                department=selected_department))
    
    return render_template('position/add_position.html', 
                           form=form,
                           selected_system=selected_system,  
                           selected_department=selected_department)  

@position_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    if request.method == 'POST':
        selected_system = request.form.get('system', type=int)
        selected_department = request.form.get('department', type=int)
    else:
        selected_system = request.args.get('system', type=int)
        selected_department = request.args.get('department', type=int)

    form = PositionForm()

    systems = get_systems()
    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    units = get_units()
    form.unit_id.choices = [(row['id'], f"{row['abbreviation']}, {row['name']}") for row in units]
   
    if request.method == 'GET':
        record = get_position_by_id(id)
        if not record:
            flash('Позиция не найдена', 'danger')
            return redirect(url_for('position.show', 
                                    system=selected_system,
                                    department=selected_department))
        form.populate_from_record(record)
    elif form.validate_on_submit():
        update_position(form, id)
        flash('Позиция успешно обновлена', 'success')
        return redirect(url_for('position.show', 
                                system=selected_system,
                                department=selected_department))
    
    return render_template('position/edit_position.html', 
                           form=form, 
                           id=id, 
                           selected_system=selected_system,  
                           selected_department=selected_department)  

@position_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    selected_system = request.args.get('system', type=int)
    selected_department = request.args.get('department', type=int)

    if request.method == 'POST':
        delete_position(id)
    return redirect(url_for('position.show', system=selected_system, department=selected_department))