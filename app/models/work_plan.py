from flask_login import current_user
import app.utils.db_connect as db_connect
from ..utils.extensions import logger
from datetime import datetime

class WorkPlan:
    def __init__(self, response):
        self.id = response.get('id')
        self.begin = response.get('begin')
        self.end = response.get('end')
        self.task_id = response.get('task_id')
        self.developer_id = response.get('developer_id')
        self.status = response.get('status')
        self.note = response.get('note')
        self.created_at = response.get('created_at')
        self.updated_at = response.get('updated_at')
        self.developer_name = response.get('developer_name')
        self.task_description = response.get('task_description')
        self.task_text = response.get('task_text')

    def to_dict(self):
        return self.__dict__


def get_assignments_for_developer(developer_id, start_date=None, end_date=None, page=1, per_page=50):
    """Получить задания конкретного разработчика"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Базовый запрос
            query = """
                SELECT 
                    wp.id,
                    wp.begin,
                    wp.end,
                    wp.task_id,
                    wp.developer_id,
                    wp.status,
                    wp.note,
                    wp.created_at,
                    wp.updated_at,
                    d.name as developer_name,
                    t.description as task_description,
                    t.text as task_text
                FROM work_plan wp
                JOIN developer d ON wp.developer_id = d.id
                JOIN task t ON wp.task_id = t.id
                WHERE wp.developer_id = %s
            """
            
            count_query = """
                SELECT COUNT(*) as total
                FROM work_plan wp
                WHERE wp.developer_id = %s
            """
            
            params = [developer_id]
            count_params = [developer_id]
            
            # Добавляем фильтрацию по дате
            if start_date:
                query += " AND DATE(wp.begin) >= %s"
                count_query += " AND DATE(wp.begin) >= %s"
                params.append(start_date)
                count_params.append(start_date)
                
            if end_date:
                query += " AND DATE(wp.end) <= %s"
                count_query += " AND DATE(wp.end) <= %s"
                params.append(end_date)
                count_params.append(end_date)
            
            # Добавляем сортировку и пагинацию
            query += " ORDER BY wp.begin DESC, wp.status"
            offset = (page - 1) * per_page
            query += " LIMIT %s OFFSET %s"
            params.extend([per_page, offset])
            
            # Выполняем запрос для данных
            cursor.execute(query, params)
            items = cursor.fetchall()
            
            # Выполняем запрос для подсчета
            cursor.execute(count_query, count_params)
            total = cursor.fetchone()['total']
            
            work_plans = []
            for item in items:
                work_plans.append(WorkPlan(item))
            
            return {
                'items': work_plans,
                'total': total,
                'page': page,
                'per_page': per_page,
                'pages': (total + per_page - 1) // per_page
            }
            
        except Exception as e:
            logger.error(f'❌ work_plan.get_assignments_for_developer: {e}')
            return {
                'items': [],
                'total': 0,
                'page': page,
                'per_page': per_page,
                'pages': 0
            }
        finally:
            cursor.close()


def get_all_assignments(start_date=None, end_date=None, page=1, per_page=50):
    """Получить все задания (для администратора)"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = """
                SELECT 
                    wp.id,
                    wp.begin,
                    wp.end,
                    wp.task_id,
                    wp.developer_id,
                    wp.status,
                    wp.note,
                    wp.created_at,
                    wp.updated_at,
                    d.name as developer_name,
                    t.description as task_description,
                    t.text as task_text
                FROM work_plan wp
                JOIN developer d ON wp.developer_id = d.id
                JOIN task t ON wp.task_id = t.id
                WHERE 1=1
            """
            
            count_query = """
                SELECT COUNT(*) as total
                FROM work_plan wp
                WHERE 1=1
            """
            
            params = []
            count_params = []
            
            if start_date:
                query += " AND DATE(wp.begin) >= %s"
                count_query += " AND DATE(wp.begin) >= %s"
                params.append(start_date)
                count_params.append(start_date)
                
            if end_date:
                query += " AND DATE(wp.end) <= %s"
                count_query += " AND DATE(wp.end) <= %s"
                params.append(end_date)
                count_params.append(end_date)
            
            query += " ORDER BY wp.begin DESC, d.name"
            offset = (page - 1) * per_page
            query += " LIMIT %s OFFSET %s"
            params.extend([per_page, offset])
            
            cursor.execute(query, params)
            items = cursor.fetchall()
            
            cursor.execute(count_query, count_params)
            total = cursor.fetchone()['total']
            
            work_plans = []
            for item in items:
                work_plans.append(WorkPlan(item))
            
            return {
                'items': work_plans,
                'total': total,
                'page': page,
                'per_page': per_page,
                'pages': (total + per_page - 1) // per_page
            }
            
        except Exception as e:
            logger.error(f'❌ work_plan.get_all_assignments: {e}')
            return {
                'items': [],
                'total': 0,
                'page': page,
                'per_page': per_page,
                'pages': 0
            }
        finally:
            cursor.close()


def update_assignment_note_and_status(assignment_id, status, note):
    """Обновить статус и примечание задания"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE work_plan 
                SET status = %s, note = %s, updated_at = NOW()
                WHERE id = %s
            """, (status, note, assignment_id))
            connection.commit()
            
            # Получаем обновленную запись
            cursor.execute("""
                SELECT status, note FROM work_plan 
                WHERE id = %s
            """, (assignment_id,))
            updated = cursor.fetchone()
            
            return {
                'success': cursor.rowcount > 0,
                'status': updated['status'] if updated else status,
                'note': updated['note'] if updated else note
            }
            
        except Exception as e:
            connection.rollback()
            logger.error(f'❌ work_plan.update_assignment_note_and_status: {e}')
            return {'success': False, 'error': str(e)}
        finally:
            cursor.close()


def get_assignment_by_id(assignment_id, developer_id=None):
    """Получить задание по ID с проверкой принадлежности разработчику"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = """
                SELECT 
                    wp.id,
                    wp.begin,
                    wp.end,
                    wp.task_id,
                    wp.developer_id,
                    wp.status,
                    wp.note,
                    wp.created_at,
                    wp.updated_at,
                    d.name as developer_name,
                    t.description as task_description,
                    t.text as task_text
                FROM work_plan wp
                JOIN developer d ON wp.developer_id = d.id
                JOIN task t ON wp.task_id = t.id
                WHERE wp.id = %s
            """
            
            params = [assignment_id]
            
            if developer_id:
                query += " AND wp.developer_id = %s"
                params.append(developer_id)
            
            cursor.execute(query, params)
            result = cursor.fetchone()
            
            if result:
                return WorkPlan(result)
            return None
            
        except Exception as e:
            logger.error(f'❌ work_plan.get_assignment_by_id: {e}')
            return None
        finally:
            cursor.close()


def delete_assignment(assignment_id, developer_id=None):
    """Удалить задание с проверкой прав"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = "DELETE FROM work_plan WHERE id = %s"
            params = [assignment_id]
            
            if developer_id:
                query += " AND developer_id = %s"
                params.append(developer_id)
            
            cursor.execute(query, params)
            connection.commit()
            
            return cursor.rowcount > 0
            
        except Exception as e:
            connection.rollback()
            logger.error(f'❌ work_plan.delete_assignment: {e}')
            return False
        finally:
            cursor.close()


def get_developers_with_shifts_and_assignments(start_date, end_date):
    """Получить разработчиков с рабочими сменами и назначенными заданиями"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Основной запрос для разработчиков
            query = """
                SELECT DISTINCT 
                    d.id, 
                    d.name, 
                    d.login, 
                    s.work_time_start, 
                    s.work_time_end,
                    s.shift_id
                FROM developer d
                JOIN schedule s ON d.schedule_id = s.id AND d.shift_id = s.shift_id
                WHERE (
                    (s.work_time_start >= %s AND s.work_time_start < %s) OR
                    (s.work_time_end > %s AND s.work_time_end <= %s)
                )
                ORDER BY d.name
            """
            
            cursor.execute(query, (start_date, end_date, start_date, end_date))
            developers = cursor.fetchall()
            
            if not developers:
                return []
            
            # Получаем назначенные задания для этих разработчиков в период
            developer_ids = [str(dev['id']) for dev in developers]
            placeholders = ', '.join(['%s'] * len(developer_ids))
            
            assignments_query = f"""
                SELECT 
                    wp.id,
                    wp.begin,
                    wp.end,
                    wp.task_id,
                    wp.developer_id,
                    wp.status,
                    wp.note,
                    t.description as task_description,
                    t.text as task_text
                FROM work_plan wp
                JOIN task t ON wp.task_id = t.id
                WHERE wp.developer_id IN ({placeholders})
                AND wp.begin >= %s 
                AND wp.end <= %s
                ORDER BY wp.begin
            """
            
            cursor.execute(assignments_query, tuple(developer_ids) + (start_date, end_date))
            assignments = cursor.fetchall()
            
            # Группируем задания по разработчикам
            assignments_by_developer = {}
            assigned_task_ids_by_developer = {}
            
            for assignment in assignments:
                dev_id = assignment['developer_id']
                if dev_id not in assignments_by_developer:
                    assignments_by_developer[dev_id] = []
                    assigned_task_ids_by_developer[dev_id] = []
                
                assignments_by_developer[dev_id].append({
                    'id': assignment['id'],
                    'task_id': assignment['task_id'],
                    'begin': assignment['begin'].isoformat() if assignment['begin'] else None,
                    'end': assignment['end'].isoformat() if assignment['end'] else None,
                    'status': assignment['status'],
                    'note': assignment['note'],
                    'task_description': assignment['task_description'],
                    'task_text': assignment['task_text']
                })
                assigned_task_ids_by_developer[dev_id].append(assignment['task_id'])
            
            # Объединяем данные
            result = []
            for dev in developers:
                dev_dict = dict(dev)
                dev_id = dev_dict['id']
                
                # Преобразуем даты в строки
                if dev_dict.get('work_time_start'):
                    dev_dict['work_time_start'] = dev_dict['work_time_start'].isoformat()
                if dev_dict.get('work_time_end'):
                    dev_dict['work_time_end'] = dev_dict['work_time_end'].isoformat()
                
                # Добавляем назначения
                dev_dict['assignments'] = assignments_by_developer.get(dev_id, [])
                dev_dict['assigned_task_ids'] = assigned_task_ids_by_developer.get(dev_id, [])
                
                result.append(dev_dict)
            
            return result
            
        except Exception as e:
            logger.error(f'❌ work_plan.get_developers_with_shifts_and_assignments: {e}')
            return []
        finally:
            cursor.close()


def get_available_tasks_for_period(start_date, end_date):
    """Получить доступные задания для периода (исключая уже назначенные в этот период)"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Задания, срок выполнения которых после начала периода
            query = """
                SELECT DISTINCT 
                    t.id,
                    t.description,
                    t.text,
                    t.due_date,
                    t.formation_date
                FROM task t
                WHERE t.due_date > %s
                AND NOT EXISTS (
                    SELECT 1 FROM work_plan wp 
                    WHERE wp.task_id = t.id 
                    AND wp.begin >= %s 
                    AND wp.end <= %s
                    AND wp.status != 'cancelled'
                )
                ORDER BY t.due_date
            """
            
            cursor.execute(query, (start_date, start_date, end_date))
            tasks = cursor.fetchall()
            
            result = []
            for task in tasks:
                task_dict = dict(task)
                if task_dict.get('due_date'):
                    task_dict['due_date'] = task_dict['due_date'].isoformat()
                if task_dict.get('formation_date'):
                    task_dict['formation_date'] = task_dict['formation_date'].isoformat()
                result.append(task_dict)
            
            return result
            
        except Exception as e:
            logger.error(f'❌ work_plan.get_available_tasks_for_period: {e}')
            return []
        finally:
            cursor.close()


def save_operations(operations):
    """Сохранить все операции (добавления и удаления)"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            added_count = 0
            deleted_count = 0
            
            # Обрабатываем удаления
            for deletion in operations.get('deletions', []):
                assignment_id = deletion.get('assignment_id')
                if assignment_id and assignment_id != 'pending':
                    cursor.execute("DELETE FROM work_plan WHERE id = %s", (assignment_id,))
                    deleted_count += 1
            
            # Обрабатываем добавления
            for addition in operations.get('additions', []):
                developer_id = addition.get('developer_id')
                task_id = addition.get('task_id')
                begin = addition.get('begin')
                end = addition.get('end')
                
                # Проверяем существование разработчика и задания
                cursor.execute("SELECT id FROM developer WHERE id = %s", (developer_id,))
                if not cursor.fetchone():
                    raise ValueError(f"Разработчик с id {developer_id} не найден")
                
                cursor.execute("SELECT id FROM task WHERE id = %s", (task_id,))
                if not cursor.fetchone():
                    raise ValueError(f"Задание с id {task_id} не найден")
                
                # Проверяем пересечение
                cursor.execute("""
                    SELECT id FROM work_plan 
                    WHERE developer_id = %s 
                    AND (
                        (begin < %s AND end > %s) OR
                        (begin BETWEEN %s AND %s) OR
                        (end BETWEEN %s AND %s)
                    )
                    AND status != 'cancelled'
                """, (
                    developer_id,
                    end, begin,
                    begin, end,
                    begin, end
                ))
                
                if cursor.fetchone():
                    logger.warning(f"Пересечение заданий для разработчика {developer_id}")
                
                # Вставляем запись
                cursor.execute("""
                    INSERT INTO work_plan (begin, end, task_id, developer_id, status)
                    VALUES (%s, %s, %s, %s, 'planned')
                """, (begin, end, task_id, developer_id))
                added_count += 1
            
            connection.commit()
            logger.info(f'✅ Сохранено операций: +{added_count}, -{deleted_count}')
            return {
                'added': added_count,
                'deleted': deleted_count,
                'total': added_count + deleted_count
            }
            
        except Exception as e:
            connection.rollback()
            logger.error(f'❌ work_plan.save_operations: {e}')
            raise
        finally:
            cursor.close()


def get_planned_assignments(start_date=None, end_date=None, page=1, per_page=50):
    """Получить запланированные задания с фильтрацией по дате"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Базовый запрос
            query = """
                SELECT 
                    wp.id,
                    wp.begin,
                    wp.end,
                    wp.status,
                    d.id as developer_id,
                    d.name as developer_name,
                    t.id as task_id,
                    t.description as task_description,
                    t.text as task_text
                FROM work_plan wp
                JOIN developer d ON wp.developer_id = d.id
                JOIN task t ON wp.task_id = t.id
                WHERE 1=1
            """
            
            count_query = """
                SELECT COUNT(*) as total
                FROM work_plan wp
                WHERE 1=1
            """
            
            params = []
            count_params = []
            
            # Добавляем фильтрацию по дате
            if start_date:
                query += " AND wp.begin >= %s"
                count_query += " AND wp.begin >= %s"
                params.append(start_date)
                count_params.append(start_date)
                
            if end_date:
                query += " AND wp.end <= %s"
                count_query += " AND wp.end <= %s"
                params.append(end_date)
                count_params.append(end_date)
            
            # Добавляем сортировку и пагинацию
            query += " ORDER BY wp.begin, d.name"
            offset = (page - 1) * per_page
            query += " LIMIT %s OFFSET %s"
            params.extend([per_page, offset])
            
            # Выполняем запрос для данных
            cursor.execute(query, params)
            items = cursor.fetchall()
            
            # Выполняем запрос для подсчета
            cursor.execute(count_query, count_params)
            total = cursor.fetchone()['total']
            
            work_plans = []
            for item in items:
                work_plans.append(WorkPlan(item))
            
            return {
                'items': work_plans,
                'total': total,
                'page': page,
                'per_page': per_page,
                'pages': (total + per_page - 1) // per_page
            }
            
        except Exception as e:
            logger.error(f'❌ work_plan.get_planned_assignments: {e}')
            return {
                'items': [],
                'total': 0,
                'page': page,
                'per_page': per_page,
                'pages': 0
            }
        finally:
            cursor.close()


def delete_assignment(assignment_id):
    """Удалить назначение"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("DELETE FROM work_plan WHERE id = %s", (assignment_id,))
            connection.commit()
            return cursor.rowcount > 0
        except Exception as e:
            connection.rollback()
            logger.error(f'❌ work_plan.delete_assignment: {e}')
            return False
        finally:
            cursor.close()


def update_assignment_status(assignment_id, status):
    """Обновить статус назначения"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE work_plan 
                SET status = %s, updated_at = NOW()
                WHERE id = %s
            """, (status, assignment_id))
            connection.commit()
            return cursor.rowcount > 0
        except Exception as e:
            connection.rollback()
            logger.error(f'❌ work_plan.update_assignment_status: {e}')
            return False
        finally:
            cursor.close()
