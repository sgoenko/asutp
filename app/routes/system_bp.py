import datetime
from flask import flash, jsonify, redirect, render_template, request, url_for
from flask import Blueprint
import json

from flask_login import login_required

import app.models.common

from ..forms.system_form import SystemForm
from ..models.common import get_manuals, get_manuals_filtered, get_rooms, get_rooms_filtered, get_subdeps, get_subdeps_filtered
import app.models.system as system
from ..models.system import System
from ..utils.encoder import CustomEncoder
from ..utils.extensions import logger


system_bp = Blueprint('system', __name__)


@system_bp.route('/show')
@login_required
def show():
        id = request.args.get("id")
        current_date = datetime.date.today()
        storage = app.models.common.get_storage_id()
        match id:
            case _:
                return render_template("system/system.html", system = System(id), current_date = current_date, storage=storage)


@system_bp.route('/show_simple')
@login_required
def show_simple():
        id = request.args.get("id")
        match id:
            case _:
                return render_template("system/system_simple.html", system = System(id))
             

@system_bp.route("/get")
@login_required
def get():
        id = request.args.get("id")
        match id:
            case None:
                logger.error(f'system_bp.get: System ID expected')

                return "{Null}"
            case _:
                return json.dumps(System(id), cls=CustomEncoder, ensure_ascii=False)             


@system_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    form = SystemForm()

    subdep_filter = request.args.get('subdep_filter', '').strip()
    if subdep_filter and len(subdep_filter) >= 3:
        subdeps = get_subdeps_filtered(subdep_filter)
    else:
        subdeps = get_subdeps()
    form.subdep_id.choices = [(row['id'], f"{row['department']}, {row['name']}") for row in subdeps]

    room_filter = request.args.get('room_filter', '').strip()
    if room_filter and len(room_filter) >= 3:
        rooms = get_rooms_filtered(room_filter)
    else:
        rooms = get_rooms()
    form.room_id.choices = [(row['id'], f"Корпус {row['title']}, этаж {row['floor']}, {row['description']}") for row in rooms]

    manual_filter = request.args.get('manual_filter', '').strip()
    if manual_filter and len(manual_filter) >= 3:
        manuals = get_manuals_filtered(manual_filter)
    else:
        manuals = get_manuals()
    form.user_manual_id.choices = [(row['id'], f"{row['uid']}, {row['title']}") for row in manuals]
    
    if request.method == 'GET':
        record = system.get_by_id(id)
        if not record:
            flash('Запись не найдена', 'danger')
            return redirect(url_for('system.show', id=id))
        form.populate_from_record(record)
    elif form.validate_on_submit():
        system.update(form, id)
        flash('Система обновлена', 'success')
        return redirect(url_for('system.show', id=id))
    
    return render_template('system/edit_system.html', form=form, id=id, subdep_filter=subdep_filter, room_filter=room_filter, manual_filter=manual_filter)


@system_bp.route('/set_phone/<int:system_id>', methods=['POST'])
@login_required
def set_phone(system_id):
    try:
        data = request.get_json()
        phone_number = data.get('phone_number')
        
        system.set_phone(system_id, phone_number)

        logger.info(f"✅ Updating phone for system {system_id} to: {phone_number}")
        
        return jsonify({
            'success': True,
            'message': 'Номер телефона успешно обновлен'
        })
    except Exception as e:
        logger.exception(f"❌ system_bp.set_phone: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500
    

@system_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = SystemForm()

    subdep_filter = request.args.get('subdep_filter', '').strip()
    if subdep_filter and len(subdep_filter) >= 3:
        subdeps = get_subdeps_filtered(subdep_filter)
    else:
        subdeps = get_subdeps()
    form.subdep_id.choices = [(row['id'], f"{row['department']}, {row['name']}") for row in subdeps]

    room_filter = request.args.get('room_filter', '').strip()
    if room_filter and len(room_filter) >= 3:
        rooms = get_rooms_filtered(room_filter)
    else:
        rooms = get_rooms()
    form.room_id.choices = [(row['id'], f"Корпус {row['title']}, этаж {row['floor']}, {row['description']}") for row in rooms]

    manual_filter = request.args.get('manual_filter', '').strip()
    if manual_filter and len(manual_filter) >= 3:
        manuals = get_manuals_filtered(manual_filter)
    else:
        manuals = get_manuals()
    form.user_manual_id.choices = [(row['id'], f"{row['uid']}, {row['title']}") for row in manuals]
    
    if form.validate_on_submit():
        id = system.insert(form)
        flash('Система добавлена', 'success')
        return redirect(url_for('system.show', id=id))
    
    return render_template('system/add_system.html', form=form, subdep_filter=subdep_filter, room_filter=room_filter, manual_filter=manual_filter)


@system_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    if request.method == 'POST':
        system.delete(id)
    return redirect(url_for('summary.show'))


@system_bp.route('/<int:system_id>/set-manual', methods=['POST'])
@login_required
def set_manual(system_id):
    """API endpoint для установки инструкции системе"""
    try:
        data = request.get_json()
        manual_id = data.get('manual_id')
        
        if not manual_id:
            return jsonify({'success': False, 'message': 'Manual ID is required'}), 400
        
        system.set_manual(system_id, manual_id)
        
        return jsonify({
            'success': True,
            'message': 'Инструкция успешно назначена системе'
        })
    except Exception as e:
        logger.exception(f"❌ system_bp.set_manual: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500