from flask import flash, redirect, render_template, request, url_for
from flask import Blueprint

from flask_login import login_required

from app.forms.device_form import DeviceForm
from app.models.common import get_parts
from app.models.device import (
    get_device_by_id, 
    update_device, 
    get_communications_list, 
    get_software_options,
    update_device_communications,
    update_device_software,
    get_device_communications,
    get_device_software
)
device_bp = Blueprint('device', __name__)

@device_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    form = DeviceForm()
    system_id = request.args.get('system_id', type=int)
    
    parts = get_parts()
    form.part_id.choices = [(row['id'], f"{row['manufacturer']}, {row['model']}") for row in parts]
    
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
            
            # Сохранение интерфейсов связи
            comms_data = []
            for comm_field in form.communications:
                if comm_field.communication_id.data is not None:
                    comms_data.append({
                        'communication_id': comm_field.communication_id.data,
                        'address': comm_field.address.data,
                        'parameters': comm_field.parameters.data,
                        'note': comm_field.note.data
                    })
            
            if not update_device_communications(id, comms_data):
                flash('Ошибка при сохранении интерфейсов связи', 'danger')
            
            # Сохранение ПО
            software_data = []
            for software_field in form.software_list:
                if software_field.software_id.data is not None:
                    software_data.append({
                        'software_id': software_field.software_id.data,
                        'note': software_field.note.data
                    })
            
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

