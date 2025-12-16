from flask import flash, jsonify, redirect, render_template, request, url_for
from flask import Blueprint
from flask_login import login_required

import app.models.common

from ..forms.device_form import DeviceActivationForm, DeviceForm
from ..models.common import get_communications, get_parts, get_parts_filtered, get_purposes, get_software_list, get_systems, get_systems_filtered
import app.models.device as device
import app.models.system as system

device_bp = Blueprint('device', __name__)


@device_bp.route('/delete/<int:system_id>/<int:device_id>')
@login_required
def delete(system_id, device_id):
    if system.remove_device(system_id, device_id):
        device.delete(device_id)
        flash('Устройство удалено', 'success')
    else:
        flash('Ошибка при удалении устройства', 'danger')
    
    return redirect(url_for('system.show', id=system_id))


@device_bp.route('/to_storage/<int:system_id>/<int:device_id>')
@login_required
def to_storage(system_id, device_id):
    storage = app.models.common.get_storage_id()
    if device.move_to_system(device_id, storage):
        flash('Устройство переведено на хранение', 'success')
    else:
        flash('Ошибка при переводе устройства на хранение', 'danger')
    
    return redirect(url_for('system.show', id=system_id))


@device_bp.route('/from_storage/<int:system_id>/<int:device_id>', methods=['GET', 'POST'])
@login_required
def from_storage(system_id, device_id):
    form = DeviceActivationForm()
    if request.method == 'GET':
        system_filter = request.args.get('system_filter', '').strip()
        if system_filter and len(system_filter) >= 3:
            systems = get_systems_filtered(system_filter)
        else:
            systems = get_systems()

        form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]
    
        return render_template('device/activate_device.html', 
                         form=form,
                         device_id=device_id,
                         system_id=system_id,
                         system_filter=system_filter)
    elif request.method == 'POST':
        system_id = form.system_id.data
        device.move_to_system(device_id, system_id)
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
    software_list = get_software_list()
    
    if request.method == 'GET':
        # Подготовка входных данных
        get_software_and_communications(form, id)
    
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
                device.update(form, id)
                system.update_device(system_id, id, form.purpose_id.data, form.project.data, form.last_update.data, form.last_backup.data)
            else:
                id = device.create(form)
                system.add_device(system_id, id, form.purpose_id.data, form.project.data, form.last_update.data, form.last_backup.data)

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
        software_field.software_id.choices = [(s['id'], f"{s['title']} {s.get('version', '')}") for s in software_list]

    return render_template('device/edit_device.html', 
                         form=form, 
                         id=id, 
                         system_id=system_id,
                         communications=communications,
                         software_list=software_list)


@device_bp.route('/filter_parts')
@login_required
def filter_parts():
    """API endpoint для фильтрации списка устройств"""
    filter_text = request.args.get('filter', '').strip()
    
    if len(filter_text) >= 3:
        filtered_parts = get_parts_filtered(filter_text)
    else:
        filtered_parts = get_parts()
    
    return jsonify([{
        'id': part['id'],
        'text': f"{part['manufacturer']}, {part['model']}"
    } for part in filtered_parts])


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
        device.delete_software(id, deleted_software)
    
    # Сохранение оставшегося ПО
    if software_data or deleted_software:
        if not device.update_software(id, software_data):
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
        device.delete_communications(id, deleted_comms)
    
    # Сохранение оставшихся интерфейсов
    if comms_data or deleted_comms:
        if not device.update_communications(id, comms_data):
            flash('Ошибка при сохранении интерфейсов связи', 'danger')


def get_software_and_communications(form, id):
    if id is not None:
        record = device.get_by_id(id)
        if record:
            form.populate_from_record(record)
            
            # Загружаем существующие интерфейсы связи
            device_comms = device.get_communications(id)
            for comm in device_comms:
                comm_form = form.communications.append_entry()
                comm_form.communication_id.data = comm['communication_id']
                comm_form.address.data = comm['address']
                comm_form.parameters.data = comm['parameters']
                comm_form.note.data = comm['note']
            
            # Загружаем существующее ПО
            device_software = device.get_software(id)
            for software in device_software:
                software_form = form.software_list.append_entry()
                software_form.software_id.data = software['software_id']
                software_form.note.data = software['note']