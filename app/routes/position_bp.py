from flask import flash, jsonify, redirect, render_template, request, url_for, session
from flask import Blueprint
from flask_login import current_user, login_required

from ..forms.position_form import PositionForm
import app.models.position as position
import app.models.system as system
import app.models.user as developer
from ..models.common import get_departments, get_systems, get_systems_filtered, get_units, get_qualifiers

position_bp = Blueprint('position', __name__)


class PositionFilterManager:
    
    SESSION_KEY = 'position_filters'
    PAGE_KEY = 'position_page'
    
    @classmethod
    def save_from_request(cls, request):
        session[cls.SESSION_KEY] = {
            'department': request.args.get('department', type=int),
            'system': request.args.get('system', type=int),
            'qualifier': request.args.get('qualifier', type=int),
            'model': request.args.get('model', '').strip(),
            'position': request.args.get('position', '').strip(),
            'description': request.args.get('description', '').strip(),
            'filters_hidden': request.args.get('filters_hidden', '0') == '1'
        }
        session[cls.PAGE_KEY] = request.args.get('page', 1, type=int)
    
    @classmethod
    def get_filters(cls):
        return session.get(cls.SESSION_KEY, {})
    
    @classmethod
    def get_page(cls):
        return session.get(cls.PAGE_KEY, 1)
    
    @classmethod
    def build_url(cls, endpoint='show', **kwargs):
        # Для маршрута show всегда используем сохраненную страницу
        if endpoint == 'show':
            args = cls.get_filters().copy()
            args['page'] = kwargs.get('page', cls.get_page())
            # Переопределяем только те фильтры, которые явно указаны
            for key in ['department', 'system', 'qualifier', 'model', 'position', 'description', 'filters_hidden']:
                if key in kwargs:
                    args[key] = kwargs[key]
        else:
            # Для других маршрутов (add/edit/delete) передаем фильтры как есть
            args = cls.get_filters().copy()
            args.update(kwargs)
        
        # Очищаем None значения
        args = {k: v for k, v in args.items() if v is not None}
        
        return url_for(f'position.{endpoint}', **args)


@position_bp.context_processor
def inject_position_helpers():
    return {
        'position_url': PositionFilterManager.build_url,
        'position_filters': PositionFilterManager.get_filters,
        'position_page': PositionFilterManager.get_page
    }


@position_bp.route('/show')
@login_required
def show():
    # Сохраняем фильтры из запроса
    PositionFilterManager.save_from_request(request)
    
    # Получаем параметры из менеджера
    filters = PositionFilterManager.get_filters()
    page = PositionFilterManager.get_page()
    
    selected_department = filters.get('department')
    selected_system = filters.get('system')
    selected_qualifier = filters.get('qualifier')
    search_model = filters.get('model', '')
    search_position = filters.get('position', '')
    search_description = filters.get('description', '')
    filters_hidden = filters.get('filters_hidden', False)
    
    departments = get_departments()
    systems = get_systems(selected_department)
    qualifiers = get_qualifiers()
    
    user = developer.get_by_id(current_user.id)
    per_page = user.per_page
    
    result = position.get_list(
        selected_department, 
        selected_system, 
        selected_qualifier,
        search_model, 
        search_position, 
        search_description, 
        page, 
        per_page
    )
    
    return render_template('position/list.html', 
                           list=result['positions'], 
                           departments=departments,
                           systems=systems,
                           qualifiers=qualifiers,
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
    # Получаем фильтры из менеджера
    filters = PositionFilterManager.get_filters()
    selected_system = filters.get('system')
    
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
    
    system_id = None
    if request.method == 'POST':
        system_id = request.form.get('system_id', type=int)
    elif request.method == 'GET':
        system_id = selected_system
    
    if system_id:
        devices = system.get_connected_devices(system_id)
        form.device_id.choices = [(row['id'], f"{row['rack']}, {row['slot']}, {row['device']}") for row in devices]
    
    if request.method == 'GET':
        form.select_system(selected_system)
    
    if form.validate_on_submit():
        if form.channel.data is None:
            form.device_id.data = None
            
        if position.add(form):
            flash('Позиция успешно добавлена', 'success')
            return redirect(PositionFilterManager.build_url('show'))
        else:
            form.channel.errors += ('Канал занят',)
    
    return render_template('position/edit_position.html', 
                           form=form,
                           system_filter=system_filter,
                           edit=False)


@position_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    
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
    
    system_id = None
    if request.method == 'POST':
        system_id = request.form.get('system_id', type=int)
    elif request.method == 'GET':
        record = position.get_by_id(id)
        if record:
            system_id = record['system_id']
    
    if system_id:
        devices = system.get_connected_devices(system_id)
        form.device_id.choices = [(row['id'], f"{row['rack']}, {row['slot']}, {row['device']}") for row in devices]
    
    if request.method == 'GET':
        record = position.get_by_id(id)
        if not record:
            flash('Позиция не найдена', 'danger')
            return redirect(PositionFilterManager.build_url('show'))
        
        form.populate_from_record(record)
    
    if form.validate_on_submit():
        if form.channel.data is None:
            form.device_id.data = None
            
        if position.update(form, id):
            flash('Позиция успешно обновлена', 'success')
            return redirect(PositionFilterManager.build_url('show'))
        else:
            form.channel.errors += ('Канал занят',)
    
    return render_template('position/edit_position.html', 
                           edit=True,
                           form=form, 
                           id=id, 
                           system_filter=system_filter)


@position_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    if request.method == 'POST':
        position.delete(id)
        flash('Позиция успешно удалена', 'success')
    
    return redirect(PositionFilterManager.build_url('show'))