from flask import flash, redirect, render_template, request, url_for
from flask import Blueprint

from flask_login import login_required

from app.forms.device_form import DeviceForm, AddDeviceForm
from app.models.common import get_devices, get_parts, get_purposes
from app.models.device import (
    delete_communications,
    delete_software,
    get_device_by_id, 
    update_device, 
    get_communications_list, 
    get_software_options,
    update_device_communications,
    update_system_to_device,
    update_device_software,
    get_device_communications,
    get_device_software
)
from app.models.system import add_device_to_system, remove_device_from_system
device_bp = Blueprint('device', __name__)

@device_bp.route('/delete/<int:system_id>/<int:device_id>')
@login_required
def delete(system_id, device_id):
    if remove_device_from_system(system_id, device_id):
        flash('Устройство успешно удалено из системы', 'success')
    else:
        flash('Ошибка при удалении устройства из системы', 'danger')
    
    return redirect(url_for('system.show', id=system_id))

@device_bp.route('/add/<int:system_id>', methods=['GET', 'POST'])
@login_required
def add(system_id):
    form = AddDeviceForm()
    
    # Заполняем выпадающие списки
    devices = get_devices()
    form.device_id.choices = [(d['id'], f"{d.get('manufacturer', '')} {d.get('model', '')} - {d.get('serial_number', '')}") for d in devices]
    
    purposes = get_purposes()
    form.purpose_id.choices = [(p['id'], p['description']) for p in purposes]
    
    if form.validate_on_submit():
        if add_device_to_system(system_id, form.device_id.data, form.purpose_id.data, 
                              form.title.data, form.last_update.data, form.last_backup.data):
            flash('Устройство успешно добавлено в систему', 'success')
        else:
            flash('Ошибка при добавлении устройства', 'danger')
        
        return redirect(url_for('system.show', id=system_id))
    
    return render_template('device/add_device.html', form=form, system_id=system_id)

@device_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    form = DeviceForm()
    system_id = request.args.get('system_id', type=int)
    
    parts = get_parts()
    form.part_id.choices = [(row['id'], f"{row['manufacturer']}, {row['model']}") for row in parts]

    purposes = get_purposes()
    form.purpose_id.choices = [(p['id'], p['description']) for p in purposes]
    
    # Получаем списки для выпадающих меню
    communications = get_communications_list()
    software_options = get_software_options()
    
    if request.method == 'GET':
        record = get_device_by_id(id)
        if not record:
            flash('Устройство не найдено', 'danger')
            return redirect(url_for('system.show', id=system_id))
        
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
    
    elif request.method == 'POST':
        # Обработка кнопки добавления интерфейса (без валидации)
        if 'add_communication' in request.form:
            form.communications.append_entry()
            # Заполняем choices для новых полей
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
        
        # Обработка кнопки добавления ПО (без валидации)
        elif 'add_software' in request.form:
            form.software_list.append_entry()
            # Заполняем choices для новых полей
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
        
        # Обработка основной отправки формы (с валидацией)
        elif form.validate_on_submit():
            # Сохранение основных данных устройства
            update_device(form, id)
            update_system_to_device(system_id, id, form.purpose_id.data, form.project.data, form.last_backup.data)

            # Обрабатываем удаленные интерфейсы 
            deleted_comms = []
            for i in range(len(form.communications)):
                delete_flag = request.form.get(f'communications-{i}-delete')
                if delete_flag == '1':
                    # Получаем communication_id из скрытого поля или из данных формы
                    comm_id = request.form.get(f'communications-{i}-communication_id')
                    if comm_id:
                        deleted_comms.append(int(comm_id))
            
            # Обрабатываем удаленное ПО
            deleted_software = []
            for i in range(len(form.software_list)):
                delete_flag = request.form.get(f'software_list-{i}-delete')
                if delete_flag == '1':
                    # Получаем software_id из скрытого поля или из данных формы
                    software_id = request.form.get(f'software_list-{i}-software_id')
                    if software_id:
                        deleted_software.append(int(software_id))
            
            # Удаляем отмеченные интерфейсы из базы
            if deleted_comms:
                delete_communications(id, deleted_comms)
            
            # Удаляем отмеченное ПО из базы
            if deleted_software:
                delete_software(id, deleted_software)
            
            # Сохранение оставшихся интерфейсов
            comms_data = []
            for i, comm_field in enumerate(form.communications):
                delete_flag = request.form.get(f'communications-{i}-delete')
                if delete_flag != '1' and comm_field.communication_id.data is not None:
                    comms_data.append({
                        'communication_id': comm_field.communication_id.data,
                        'address': comm_field.address.data,
                        'parameters': comm_field.parameters.data,
                        'note': comm_field.note.data
                    })
            
            if comms_data or deleted_comms:
                if not update_device_communications(id, comms_data):
                    flash('Ошибка при сохранении интерфейсов связи', 'danger')
            
            # Сохранение оставшегося ПО
            software_data = []
            for i, software_field in enumerate(form.software_list):
                delete_flag = request.form.get(f'software_list-{i}-delete')
                if delete_flag != '1' and software_field.software_id.data is not None:
                    software_data.append({
                        'software_id': software_field.software_id.data,
                        'note': software_field.note.data
                    })
            
            if software_data or deleted_software:
                if not update_device_software(id, software_data):
                    flash('Ошибка при сохранении программного обеспечения', 'danger')
            
            flash('Устройство успешно обновлено', 'success')
            return redirect(url_for('system.show', id=system_id))
    
    # Заполняем choices для всех полей при рендеринге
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