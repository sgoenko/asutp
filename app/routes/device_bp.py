from flask import flash, redirect, render_template, request, url_for
from flask import Blueprint

from flask_login import login_required

from app.forms.device_form import DeviceActivationForm, DeviceForm
from app.models.common import get_communications, get_parts, get_purposes, get_software_list, get_systems
from app.models.device import (
    create_device,
    delete_communications,
    delete_device,
    delete_software,
    get_device_by_id,
    get_reserving_system_id,
    insert_into_system_to_device,
    move_device_to_system, 
    update_device, 
    update_device_communications,
    update_system_to_device,
    update_device_software,
    get_device_communications,
    get_device_software
)
from app.models.system import remove_device_from_system

device_bp = Blueprint('device', __name__)

@device_bp.route('/delete/<int:system_id>/<int:device_id>')
@login_required
def delete(system_id, device_id):
    if remove_device_from_system(system_id, device_id):
        delete_device(device_id)
        flash('Устройство удалено', 'success')
    else:
        flash('Ошибка при удалении устройства', 'danger')
    
    return redirect(url_for('system.show', id=system_id))

@device_bp.route('/reserve/<int:system_id>/<int:device_id>')
@login_required
def reserve(system_id, device_id):
    reserve = get_reserving_system_id()
    if move_device_to_system(device_id, reserve):
        flash('Устройство переведено в резерв', 'success')
    else:
        flash('Ошибка при переводе устройства в резерв', 'danger')
    
    return redirect(url_for('system.show', id=system_id))

@device_bp.route('/activate/<int:system_id>/<int:device_id>', methods=['GET', 'POST'])
@login_required
def activate(system_id, device_id):
    form = DeviceActivationForm()
    if request.method == 'GET':
        systems = get_systems(None)
        form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]
    
        return render_template('device/activate_device.html', 
                         form=form,
                         device_id=device_id,
                         system_id=system_id)
    elif request.method == 'POST':
        system_id = form.system_id.data
        move_device_to_system(device_id, system_id)
        return redirect(url_for('system.show', id=system_id))

@device_bp.route('/edit/<int:system_id>', methods=['GET', 'POST'])
@login_required
def edit(system_id):
    form = DeviceForm()
    id = request.args.get('id', type=int)
    
    parts = get_parts()
    form.part_id.choices = [(row['id'], f"{row['manufacturer']}, {row['model']}") for row in parts]

    purposes = get_purposes()
    form.purpose_id.choices = [(p['id'], p['description']) for p in purposes]
    
    # Получаем списки для выпадающих меню
    communications = get_communications()
    software_options = get_software_list()
    
    if request.method == 'GET':
        # Подготовка входных данных
        prepare_software_and_communications(form, id, communications, software_options)
    
    elif request.method == 'POST':
        # Обработка кнопок добавления
        if 'add_communication' in request.form:
            form.communications.append_entry()
        elif 'add_software' in request.form:
            form.software_list.append_entry()
        
        # Обработка удаления через скрытые поля
        elif any(key.startswith('delete_comm_') for key in request.form):
            # Найдем индекс удаляемого интерфейса
            for key in request.form:
                if key.startswith('delete_comm_'):
                    index = int(key.split('_')[2])
                    if index < len(form.communications):
                        form.communications[index].delete.data = '1'
                    break
        
        elif any(key.startswith('delete_soft_') for key in request.form):
            # Найдем индекс удаляемого ПО
            for key in request.form:
                if key.startswith('delete_soft_'):
                    index = int(key.split('_')[2])
                    if index < len(form.software_list):
                        form.software_list[index].delete.data = '1'
                    break
        
        # Обработка основной отправки формы (с валидацией)
        elif form.validate_on_submit():
            # Сохранение основных данных устройства
            if id is not None:
                update_device(form, id)
                update_system_to_device(system_id, id, form.purpose_id.data, form.project.data, form.last_update.data, form.last_backup.data)
            else:
                id = create_device(form)
                insert_into_system_to_device(system_id, id, form.purpose_id.data, form.project.data, form.last_update.data, form.last_backup.data)

            # Обновление интерфейсов 
            update_communications(form, id)
            # Обновление ПО
            update_software(form, id)

            flash('Устройство успешно обновлено', 'success')
            return redirect(url_for('system.show', id=system_id))
    
    # Заполняем choices для всех полей
    for comm_field in form.communications:
        comm_field.communication_id.choices = [(c['id'], f"{c['protocol']} - {c['interface']}") for c in communications]
    for software_field in form.software_list:
        software_field.software_id.choices = [(s['id'], f"{s['title']} {s.get('version', '')}") for s in software_options]

    return render_template('device/edit_device.html', 
                         form=form, 
                         id=id, 
                         system_id=system_id,
                         communications=communications,
                         software_options=software_options)

def update_software(form, id):
    # Обрабатываем удаленное ПО
    deleted_software = []
    software_data = []
    
    for i, software_field in enumerate(form.software_list):
        if software_field.delete.data == '1':
            # Получаем software_id для удаления
            if software_field.software_id.data:
                deleted_software.append(software_field.software_id.data)
        elif software_field.software_id.data is not None:
            software_data.append({
                'software_id': software_field.software_id.data,
                'note': software_field.note.data
            })
    
    # Удаляем отмеченное ПО из базы
    if deleted_software:
        delete_software(id, deleted_software)
    
    # Сохранение оставшегося ПО
    if software_data or deleted_software:
        if not update_device_software(id, software_data):
            flash('Ошибка при сохранении программного обеспечения', 'danger')

def update_communications(form, id):
    # Обрабатываем удаленные интерфейсы 
    deleted_comms = []
    comms_data = []
    
    for i, comm_field in enumerate(form.communications):
        if comm_field.delete.data == '1':
            # Получаем communication_id для удаления
            if comm_field.communication_id.data:
                deleted_comms.append(comm_field.communication_id.data)
        elif comm_field.communication_id.data is not None:
            comms_data.append({
                'communication_id': comm_field.communication_id.data,
                'address': comm_field.address.data,
                'parameters': comm_field.parameters.data,
                'note': comm_field.note.data
            })
    
    # Удаляем отмеченные интерфейсы из базы
    if deleted_comms:
        delete_communications(id, deleted_comms)
    
    # Сохранение оставшихся интерфейсов
    if comms_data or deleted_comms:
        if not update_device_communications(id, comms_data):
            flash('Ошибка при сохранении интерфейсов связи', 'danger')

def prepare_software_and_communications(form, id, communications, software_options):
    if id is not None:
        record = get_device_by_id(id)
        if record:
            form.populate_from_record(record)
            
            # Загружаем существующие интерфейсы связи
            device_comms = get_device_communications(id)
            for comm in device_comms:
                comm_form = form.communications.append_entry()
                comm_form.communication_id.data = comm['communication_id']
                comm_form.address.data = comm['address']
                comm_form.parameters.data = comm['parameters']
                comm_form.note.data = comm['note']
            
            # Загружаем существующее ПО
            device_software = get_device_software(id)
            for software in device_software:
                software_form = form.software_list.append_entry()
                software_form.software_id.data = software['software_id']
                software_form.note.data = software['note']