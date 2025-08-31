from flask import flash, redirect, render_template, request, url_for
from flask import Blueprint

from flask_login import login_required

from app.forms.device import DeviceForm
from app.models.common import get_parts
from app.models.device import get_device_by_id, update_device

device_bp = Blueprint('device', __name__)

@device_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    form = DeviceForm()
    system_id = request.args.get('system_id', type=int)
    
    parts = get_parts()
    form.part_id.choices = [(row['id'], f"{row['manufacturer']}, {row['model']}") for row in parts]
    
    if request.method == 'GET':
        record = get_device_by_id(id)
        if not record:
            flash('Устройство не найдено', 'danger')
            return redirect(url_for('system.show', id=system_id))
        form.populate_from_record(record)
    elif form.validate_on_submit():
        update_device(form, id)
        flash('Устройство успешно обновлено', 'success')
        return redirect(url_for('system.show', id=system_id))
    
    return render_template('device/edit_device.html', form=form, id=id, system_id = system_id)
