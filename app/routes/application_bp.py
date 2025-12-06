from flask import flash, redirect, render_template, request, url_for
from flask import Blueprint
from flask_login import current_user, login_required

from ..forms.application_form import ApplicationForm
import app.models.application as application
import app.models.system as system
import app.models.user as developer
from ..models.common import get_systems, get_jobs, get_departments, get_systems_filtered, get_units
application_bp = Blueprint('application', __name__)

@application_bp.route('/show')
@login_required
def show():
    # Получаем параметр скрытия фильтров
    filters_hidden = request.args.get('filters_hidden', '0') == '1'

    # Получаем параметры фильтрации и пагинации
    selected_department = request.args.get('department', type=int)
    selected_system = request.args.get('system', type=int)
    search_description = request.args.get('description', '').strip()
    page = request.args.get('page', 1, type=int)
    
    user = developer.get_by_id(current_user.id)
    per_page = user.per_page  

    departments = get_departments()
    systems = get_systems(selected_department)

    # Получаем данные с пагинацией
    result = application.get_list(selected_department, selected_system, search_description, page, per_page)
    
    return render_template('application/list.html', 
                           list=result['applications'], 
                           departments=departments,
                           selected_department=selected_department,
                           systems=systems,
                           selected_system=selected_system,
                           search_description=search_description,
                           filters_hidden=filters_hidden,
                           pagination=result)

@application_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        selected_system = request.form.get('system', type=int)
        selected_department = request.form.get('department', type=int)
    else:
        selected_system = request.args.get('system', type=int)
        selected_department = request.args.get('department', type=int)

    form = ApplicationForm()

    system_filter = request.args.get('system_filter', '').strip()
    if system_filter and len(system_filter) >= 3:
        systems = get_systems_filtered(system_filter)
    else:
        systems = get_systems()	
        		
    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    jobs = get_jobs()
    form.job_id.choices = [(row['id'], f"{row['job_type']}") for row in jobs]
   
    if request.method == 'GET':
        form.select_system(selected_system)
    else:
        if application.add(form):
            flash('Заявка успешно добавлена', 'success')
            return redirect(url_for('application.show', 
                                    system=selected_system,
                                    department=selected_department))
    
    return render_template('application/add_application.html', 
                           form=form,
                           selected_system=selected_system,  
                           selected_department=selected_department,
                           system_filter=system_filter)

@application_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    if request.method == 'POST':
        selected_system = request.form.get('system', type=int)
        selected_department = request.form.get('department', type=int)
        
        # Проверяем, какая кнопка была нажата
        submit_action = request.form.get('submit')
        
        if submit_action == 'create_new':
            # Перенаправляем на создание новой заявки
            return create_from_form()
    else:
        selected_system = request.args.get('system', type=int)
        selected_department = request.args.get('department', type=int)

    form = ApplicationForm()

    system_filter = request.args.get('system_filter', '').strip()
    if system_filter and len(system_filter) >= 3:
        systems = get_systems_filtered(system_filter)
    else:
        systems = get_systems()	

    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    jobs = get_jobs()
    form.job_id.choices = [(row['id'], f"{row['job_type']}") for row in jobs]
   
    if request.method == 'GET':
        record = application.get_by_id(id)
        if not record:
            flash('Заявка не найдена', 'danger')
            return redirect(url_for('application.show', 
                                    system=selected_system,
                                    department=selected_department))
        form.populate_from_record(record)
    else:
        if application.update(form, id):
            flash('Заявка успешно обновлена', 'success')
            return redirect(url_for('application.show', 
                                    system=selected_system,
                                    department=selected_department))
    
    return render_template('application/edit_application.html', 
                           form=form, 
                           id=id, 
                           selected_system=selected_system,  
                           selected_department=selected_department,
                           system_filter=system_filter)

@application_bp.route('/create_from_form', methods=['POST'])
@login_required
def create_from_form():
    selected_system = request.form.get('system', type=int)
    selected_department = request.form.get('department', type=int)

    form = ApplicationForm()

    system_filter = request.args.get('system_filter', '').strip()
    if system_filter and len(system_filter) >= 3:
        systems = get_systems_filtered(system_filter)
    else:
        systems = get_systems()

    form.system_id.choices = [(row['id'], f"{row['department']}, {row['title']}") for row in systems]

    jobs = get_jobs()
    form.job_id.choices = [(row['id'], f"{row['job_type']}") for row in jobs]

    if form.validate_on_submit():
        new_id = application.add(form)
        if new_id:
            flash('Новая заявка успешно создана', 'success')
            return redirect(url_for('application.show', 
                                    system=selected_system,
                                    department=selected_department))
        else:
            flash('Ошибка при создании заявки', 'danger')
    
    # Если форма не валидна, показываем ошибки
    return render_template('application/edit_application.html', 
                           form=form, 
                           id=None, 
                           selected_system=selected_system,  
                           selected_department=selected_department,
                           system_filter=system_filter)

@application_bp.route('/print/<int:id>')
@login_required
def print(id):
    record = application.get_for_print(id)
    if not record:
        flash('Заявка не найдена', 'danger')
        return redirect(url_for('application.show'))
    
    return render_template('application/print_application.html', entity=record)

@application_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    if request.method == 'POST':
        application.delete(id)
    return redirect(url_for('application.show'))