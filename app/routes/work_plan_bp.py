from flask import jsonify, render_template, request, flash, redirect, url_for, session
from flask import Blueprint
from flask_login import login_required, current_user
from datetime import datetime, date
from ..utils.extensions import logger
from ..forms.work_plan_form import WorkPlanQueryForm
import app.models.work_plan as work_plan_model
from ..utils.decorators import admin_required, dev_required

work_plan_bp = Blueprint('work_plan', __name__)


@work_plan_bp.route('/schedule', methods=['GET', 'POST'])
@login_required
@admin_required
def schedule():
    form = WorkPlanQueryForm()
    developers = []
    tasks = []
    
    if form.validate_on_submit():
        start_date = form.start_date.data
        end_date = form.end_date.data
        
        # Получаем разработчиков с заданиями
        developers = work_plan_model.get_developers_with_shifts_and_assignments(start_date, end_date)
        # Получаем доступные задания (исключая уже назначенные в этот период)
        tasks = work_plan_model.get_available_tasks_for_period(start_date, end_date)
        
        # Сохраняем даты в сессии
        session['schedule_start_date'] = start_date.isoformat()
        session['schedule_end_date'] = end_date.isoformat()
        
        flash(f'Разработчиков: {len(developers)}, актуальных заданий: {len(tasks)}', 'info')
    else:
        # Проверяем, есть ли сохраненные даты в сессии
        start_date_str = session.get('schedule_start_date')
        end_date_str = session.get('schedule_end_date')
        
        if start_date_str and end_date_str:
            try:
                start_date = datetime.fromisoformat(start_date_str)
                end_date = datetime.fromisoformat(end_date_str)
                
                # Устанавливаем значения в форму
                form.start_date.data = start_date
                form.end_date.data = end_date
                
                # Загружаем данные
                developers = work_plan_model.get_developers_with_shifts_and_assignments(start_date, end_date)
                tasks = work_plan_model.get_available_tasks_for_period(start_date, end_date)
                
                flash(f'Загружено {len(developers)} разработчиков и {len(tasks)} заданий из сохраненного периода', 'info')
            except Exception as e:
                logger.error(f'Ошибка загрузки данных из сессии: {e}')
                session.pop('schedule_start_date', None)
                session.pop('schedule_end_date', None)
    
    return render_template('work_plan/schedule.html', 
                         form=form,
                         developers=developers,
                         tasks=tasks)


@work_plan_bp.route('/generate_plan', methods=['GET'])
@login_required
@admin_required
def generate_plan():
    """Генерация печатной версии плана работ"""
    # Получаем даты из параметров запроса
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    
    if not start_date_str or not end_date_str:
        flash('Не указаны даты периода', 'warning')
        return redirect(url_for('work_plan.schedule'))
    
    try:
        start_date = datetime.fromisoformat(start_date_str)
        end_date = datetime.fromisoformat(end_date_str)
    except ValueError:
        flash('Неверный формат даты', 'danger')
        return redirect(url_for('work_plan.schedule'))
    
    # Получаем разработчиков с заданиями для отчета
    developers = work_plan_model.get_developers_with_shifts_and_assignments(start_date, end_date)
    
    # Форматируем даты для заголовка
    start_date_formatted = start_date.strftime('%d.%m.%Y')
    end_date_formatted = end_date.strftime('%d.%m.%Y')
    
    # Текущая дата для отображения в отчете
    now = datetime.now()

    return render_template('work_plan/plan_print.html',
                         developers=developers,
                         start_date=start_date_formatted,
                         end_date=end_date_formatted,
                         raw_start_date=start_date_str,
                         raw_end_date=end_date_str,
                         now=now)


@work_plan_bp.route('/planned', methods=['GET'])
@login_required
@dev_required
def planned():
    # Получаем параметры фильтрации
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    
    # Конвертируем даты
    start_date = None
    end_date = None
    
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Неверный формат даты начала', 'warning')
    
    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Неверный формат даты окончания', 'warning')
    
    data = work_plan_model.get_assignments_for_developer(
        current_user.id, 
        start_date, 
        end_date
    )
    
    # Сегодняшняя дата для ссылки "задания на сегодня"
    today = date.today().isoformat()
    
    return render_template('work_plan/planned.html', 
                         assignments=data['items'],
                         start_date=start_date_str,
                         end_date=end_date_str,
                         today=today)


@work_plan_bp.route('/update_assignment/<int:assignment_id>', methods=['POST'])
@login_required
@dev_required
def update_assignment(assignment_id):
    try:
        # Проверяем CSRF токен
        from flask_wtf.csrf import validate_csrf
        validate_csrf(request.headers.get('X-CSRFToken'))
        
        data = request.get_json()
        status = data.get('status')
        note = data.get('note', '')
        
        if not status:
            return jsonify({'success': False, 'message': 'Статус не указан'}), 400
        
        # Проверяем существование задания
        if current_user.role == 'admin':
            assignment = work_plan_model.get_assignment_by_id(assignment_id)
        else:
            assignment = work_plan_model.get_assignment_by_id(assignment_id, current_user.id)
        
        if not assignment:
            return jsonify({'success': False, 'message': 'Задание не найдено'}), 404
        
        # Обновляем задание
        result = work_plan_model.update_assignment_note_and_status(assignment_id, status, note)
        
        if result['success']:
            return jsonify({
                'success': True,
                'message': 'Задание обновлено',
                'status': result['status'],
                'note': result['note']
            })
        else:
            return jsonify({'success': False, 'message': result.get('error', 'Ошибка при обновлении')}), 500
            
    except Exception as e:
        logger.error(f'❌ Ошибка при обновлении задания: {str(e)}')
        return jsonify({'success': False, 'message': str(e)}), 500


@work_plan_bp.route('/delete_assignment/<int:assignment_id>', methods=['POST'])
@login_required
@admin_required
def delete_assignment(assignment_id):
    try:
        from flask_wtf.csrf import validate_csrf
        validate_csrf(request.form.get('csrf_token'))
        
        # Проверяем права
        if current_user.role != 'admin':
            flash('Недостаточно прав для удаления заданий', 'danger')
            return redirect(url_for('work_plan.planned'))
        
        # Удаляем задание
        if work_plan_model.delete_assignment(assignment_id):
            flash('Задание успешно удалено', 'success')
        else:
            flash('Ошибка при удалении задания', 'danger')
        
        return redirect(url_for('work_plan.planned'))
        
    except Exception as e:
        logger.error(f'❌ Ошибка при удалении задания: {str(e)}')
        flash('Ошибка при удалении задания', 'danger')
        return redirect(url_for('work_plan.planned'))


@work_plan_bp.route('/save_operations', methods=['POST'])
@login_required
@admin_required
def save_operations():
    try:
        # Проверяем CSRF токен
        from flask_wtf.csrf import validate_csrf
        validate_csrf(request.headers.get('X-CSRFToken'))
        
        data = request.get_json()
        
        if not data or ('additions' not in data and 'deletions' not in data):
            return jsonify({'success': False, 'message': 'Нет данных для сохранения'})
        
        # Проверяем, что есть даты в сессии
        start_date_str = session.get('schedule_start_date')
        end_date_str = session.get('schedule_end_date')
        
        if not start_date_str or not end_date_str:
            return jsonify({'success': False, 'message': 'Период не установлен. Обновите страницу.'})
        
        # Сохраняем операции
        result = work_plan_model.save_operations(data)
        
        return jsonify({
            'success': True, 
            'message': f'Успешно сохранено: {result["added"]} добавлений, {result["deleted"]} удалений',
            'count': result['total']
        })
        
    except Exception as e:
        logger.error(f'❌ Ошибка при сохранении операций: {str(e)}')
        return jsonify({'success': False, 'message': str(e)}), 500


@work_plan_bp.route('/clear_session_dates', methods=['POST'])
@login_required
def clear_session_dates():
    """Очистка дат из сессии"""
    from flask_wtf.csrf import validate_csrf
    try:
        validate_csrf(request.headers.get('X-CSRFToken'))
    except:
        return jsonify({'success': False, 'message': 'CSRF token error'}), 400
    
    session.pop('schedule_start_date', None)
    session.pop('schedule_end_date', None)
    return jsonify({'success': True})