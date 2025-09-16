import datetime
from flask import flash, redirect, render_template, request, url_for
from flask import Blueprint
import json

from flask_login import login_required

from app.forms.system_form import SystemForm
from app.models.common import get_manuals, get_rooms, get_subdeps
from app.models.system import get_reserving_system_id
from app.models.system import System, delete_system_by_id, get_system_by_id, insert_system, update_system
from app.utils.encoder import CustomEncoder

system_bp = Blueprint('system', __name__)

@system_bp.route('/show')
@login_required
def show():
        id = request.args.get("id")
        current_date = datetime.date.today()
        reserve = get_reserving_system_id()
        match id:
            case _:
                return render_template("system/system.html", system = System(id), current_date = current_date, reserve=reserve)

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
                print("System ID expected")
                return "{Null}"
            case _:
                return json.dumps(System(id), cls=CustomEncoder, ensure_ascii=False)             
             
@system_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    form = SystemForm()

    subdeps = get_subdeps()
    form.subdep_id.choices = [(row['id'], f"{row['department']}, {row['name']}") for row in subdeps]

    rooms = get_rooms()
    form.room_id.choices = [(row['id'], f"Корпус {row['title']}, этаж {row['floor']}, {row['description']}") for row in rooms]

    manuals = get_manuals()
    form.user_manual_id.choices = [(row['id'], f"{row['uid']}, {row['title']}") for row in manuals]
    
    if request.method == 'GET':
        record = get_system_by_id(id)
        if not record:
            flash('Запись не найдена', 'danger')
            return redirect(url_for('system.show', id=id))
        form.populate_from_record(record)
    elif form.validate_on_submit():
        update_system(form, id)
        flash('Система обновлена', 'success')
        return redirect(url_for('system.show', id=id))
    
    return render_template('system/edit_system.html', form=form, id=id)

@system_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = SystemForm()

    subdeps = get_subdeps()
    form.subdep_id.choices = [(row['id'], f"{row['department']}, {row['name']}") for row in subdeps]

    rooms = get_rooms()
    form.room_id.choices = [(row['id'], f"Корпус {row['title']}, этаж {row['floor']}, {row['description']}") for row in rooms]

    manuals = get_manuals()
    form.user_manual_id.choices = [(row['id'], f"{row['uid']}, {row['title']}") for row in manuals]
    
    if form.validate_on_submit():
        id = insert_system(form)
        flash('Система добавлена', 'success')
        return redirect(url_for('system.show', id=id))
    
    return render_template('system/add_system.html', form=form)

@system_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    if request.method == 'POST':
        delete_system_by_id(id)
    return redirect(url_for('summary.show'))