import json
from flask import jsonify, render_template, request, flash, redirect, url_for, session
from flask import Blueprint
from flask_login import current_user, login_required
from datetime import datetime
from ..utils.extensions import logger
from ..forms.work_plan_form import WorkPlanQueryForm, DeveloperTaskForm
import app.models.work_plan as work_plan_model

work_plan_bp = Blueprint('work_plan', __name__)


@work_plan_bp.route('/schedule', methods=['GET', 'POST'])
@login_required
def schedule():
    """Основная страница планирования заданий"""
    form = WorkPlanQueryForm()
    developers = []
    tasks = []
    
    if form.validate_on_submit():
        start_date = form.start_date.data
        end_date = form.end_date.data
        
        # Получаем разработчиков с рабочими сменами
        developers = work_plan_model.get_developers_with_shifts(start_date, end_date)
        # Получаем доступные задания
        tasks = work_plan_model.get_available_tasks(start_date)
        
        # Сохраняем даты в сессии Flask для использования при сохранении
        session['schedule_start_date'] = start_date.isoformat()
        session['schedule_end_date'] = end_date.isoformat()
        
        flash(f'Найдено {len(developers)} разработчиков и {len(tasks)} доступных заданий', 'info')
    
    return render_template('work_plan/schedule.html', 
                         form=form,
                         developers=developers,
                         tasks=tasks)


@work_plan_bp.route('/save_assignments', methods=['POST'])
@login_required
def save_assignments():
    """Сохранение распределения заданий"""
    try:
        # Проверяем CSRF токен
        from flask_wtf.csrf import validate_csrf
        validate_csrf(request.headers.get('X-CSRFToken'))
        
        data = request.get_json()
        assignments = data.get('assignments', [])
        
        if not assignments:
            return jsonify({'success': False, 'message': 'Нет заданий для сохранения'})
        
        # Получаем даты из сессии Flask
        start_date_str = session.get('schedule_start_date')
        end_date_str = session.get('schedule_end_date')
        
        if not start_date_str or not end_date_str:
            return jsonify({'success': False, 'message': 'Сроки планирования не установлены. Пожалуйста, выберите период заново.'})
        
        # Валидация данных
        for assignment in assignments:
            if not all(key in assignment for key in ['developer_id', 'task_id', 'begin', 'end']):
                return jsonify({'success': False, 'message': 'Неверный формат данных'})
        
        # Сохраняем назначения
        created_count = work_plan_model.save_assignments(assignments)
        
        # Очищаем даты из сессии
        session.pop('schedule_start_date', None)
        session.pop('schedule_end_date', None)
        
        return jsonify({
            'success': True, 
            'message': f'Успешно сохранено {created_count} назначений',
            'count': created_count
        })
        
    except Exception as e:
        logger.error(f'❌ Ошибка при сохранении назначений: {str(e)}')
        return jsonify({'success': False, 'message': str(e)}), 500


@work_plan_bp.route('/planned', methods=['GET'])
@login_required
def planned():
    """Просмотр запланированных заданий"""
    # Получаем параметры фильтрации
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    page = request.args.get('page', 1, type=int)
    
    # Конвертируем даты
    start_date = None
    end_date = None
    
    if start_date_str:
        try:
            # Пробуем разные форматы
            start_date = datetime.fromisoformat(start_date_str.replace('Z', '+00:00'))
        except ValueError:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%dT%H:%M')
            except ValueError:
                try:
                    start_date = datetime.strptime(start_date_str, '%Y-%m-%d %H:%M:%S')
                except ValueError:
                    flash('Неверный формат даты начала', 'warning')
    
    if end_date_str:
        try:
            end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
        except ValueError:
            try:
                end_date = datetime.strptime(end_date_str, '%Y-%m-%dT%H:%M')
            except ValueError:
                try:
                    end_date = datetime.strptime(end_date_str, '%Y-%m-%d %H:%M:%S')
                except ValueError:
                    flash('Неверный формат даты окончания', 'warning')
    
    # Получаем данные
    data = work_plan_model.get_planned_assignments(start_date, end_date, page)
    
    return render_template('work_plan/planned.html', 
                         assignments=data['items'],
                         pagination=data,
                         start_date=start_date_str,
                         end_date=end_date_str)


@work_plan_bp.route('/delete_assignment/<int:assignment_id>', methods=['POST'])
@login_required
def delete_assignment(assignment_id):
    """Удаление назначения"""
    if work_plan_model.delete_assignment(assignment_id):
        flash('Назначение успешно удалено', 'success')
    else:
        flash('Ошибка при удалении назначения', 'danger')
    
    return redirect(url_for('work_plan.planned'))


@work_plan_bp.route('/update_status/<int:assignment_id>', methods=['POST'])
@login_required
def update_status(assignment_id):
    """Обновление статуса назначения"""
    from flask_wtf.csrf import validate_csrf
    try:
        validate_csrf(request.form.get('csrf_token'))
    except:
        flash('Ошибка CSRF токена', 'danger')
        return redirect(url_for('work_plan.planned'))
    
    status = request.form.get('status')
    
    if status not in ['planned', 'in_progress', 'completed', 'cancelled']:
        flash('Некорректный статус', 'danger')
    elif work_plan_model.update_assignment_status(assignment_id, status):
        flash('Статус успешно обновлен', 'success')
    else:
        flash('Ошибка при обновлении статуса', 'danger')
    
    return redirect(url_for('work_plan.planned'))


@work_plan_bp.route('/api/developers_with_shifts')
@login_required
def api_developers_with_shifts():
    """API для получения разработчиков с рабочими сменами"""
    try:
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        
        if not start_date_str or not end_date_str:
            return jsonify({'success': False, 'message': 'Не указаны даты'})
        
        # Конвертируем даты
        try:
            start_date = datetime.fromisoformat(start_date_str.replace('Z', '+00:00'))
        except ValueError:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%dT%H:%M')
        
        try:
            end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
        except ValueError:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%dT%H:%M')
        
        developers = work_plan_model.get_developers_with_shifts(start_date, end_date)
        tasks = work_plan_model.get_available_tasks(start_date)
        
        return jsonify({
            'success': True,
            'developers': developers,
            'tasks': tasks
        })
        
    except Exception as e:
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