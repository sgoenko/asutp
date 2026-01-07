from flask import jsonify, render_template, request, flash, redirect, url_for, session
from flask import Blueprint
from flask_login import login_required
from datetime import datetime
from ..utils.extensions import logger
from ..forms.work_plan_form import WorkPlanQueryForm
import app.models.work_plan as work_plan_model
from ..utils.decorators import admin_required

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


@work_plan_bp.route('/delete_single_assignment', methods=['POST'])
@login_required
@admin_required
def delete_single_assignment():
    """Удалить одно назначение"""
    try:
        from flask_wtf.csrf import validate_csrf
        validate_csrf(request.headers.get('X-CSRFToken'))
        
        data = request.get_json()
        assignment_id = data.get('assignment_id')
        
        if not assignment_id:
            return jsonify({'success': False, 'message': 'Не указан ID назначения'})
        
        if work_plan_model.delete_assignment(assignment_id):
            return jsonify({'success': True, 'message': 'Назначение удалено'})
        else:
            return jsonify({'success': False, 'message': 'Ошибка при удалении'})
        
    except Exception as e:
        logger.error(f'❌ Ошибка при удалении назначения: {str(e)}')
        return jsonify({'success': False, 'message': str(e)}), 500


@work_plan_bp.route('/add_single_assignment', methods=['POST'])
@login_required
@admin_required
def add_single_assignment():
    """Добавить одно назначение"""
    try:
        from flask_wtf.csrf import validate_csrf
        validate_csrf(request.headers.get('X-CSRFToken'))
        
        data = request.get_json()
        developer_id = data.get('developer_id')
        task_id = data.get('task_id')
        begin = data.get('begin')
        end = data.get('end')
        
        if not all([developer_id, task_id, begin, end]):
            return jsonify({'success': False, 'message': 'Не все поля заполнены'})
        
        # Конвертируем даты
        try:
            begin_dt = datetime.fromisoformat(begin.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(end.replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'success': False, 'message': 'Неверный формат даты'})
        
        # Сохраняем через модель
        connection = db_connect.get_connection()
        with connection.cursor() as cursor:
            try:
                cursor.execute("""
                    INSERT INTO work_plan (begin, end, task_id, developer_id, status)
                    VALUES (%s, %s, %s, %s, 'planned')
                """, (begin_dt, end_dt, task_id, developer_id))
                connection.commit()
                assignment_id = cursor.lastrowid
                
                return jsonify({
                    'success': True, 
                    'message': 'Назначение добавлено',
                    'assignment_id': assignment_id
                })
            except Exception as e:
                connection.rollback()
                raise
            finally:
                cursor.close()
                
    except Exception as e:
        logger.error(f'❌ Ошибка при добавлении назначения: {str(e)}')
        return jsonify({'success': False, 'message': str(e)}), 500


# Остальные маршруты остаются без изменений...
@work_plan_bp.route('/planned', methods=['GET'])
@login_required
def planned():
    # Получаем параметры фильтрации
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    page = request.args.get('page', 1, type=int)
    
    # Конвертируем даты
    start_date = None
    end_date = None
    
    if start_date_str:
        try:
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