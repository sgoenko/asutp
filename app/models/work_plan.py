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
        self.created_at = response.get('created_at')
        self.updated_at = response.get('updated_at')
        self.developer_name = response.get('developer_name')
        self.task_description = response.get('task_description')
        self.task_text = response.get('task_text')

    def to_dict(self):
        return self.__dict__


def get_developers_with_shifts(start_date, end_date):
    """Получить разработчиков с рабочими сменами в указанный период"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = """

                SELECT DISTINCT d.id, d.name, d.login, 
                       s.work_time_start, s.work_time_end,
                       s.shift_id
                FROM developer d
                JOIN schedule s ON d.schedule_id = s.id and d.shift_id = s.shift_id
                WHERE (
                    (s.work_time_start >= %s AND s.work_time_start < %s) OR
                    (s.work_time_end > %s AND s.work_time_end <= %s) 
                )
                ORDER BY d.name            
            """
            
            cursor.execute(query, (start_date, end_date, start_date, end_date))
            developers = cursor.fetchall()
            
            result = []
            for dev in developers:
                # Преобразуем даты в строки для JSON сериализации
                dev_dict = dict(dev)
                if dev_dict.get('work_time_start'):
                    dev_dict['work_time_start'] = dev_dict['work_time_start'].isoformat()
                if dev_dict.get('work_time_end'):
                    dev_dict['work_time_end'] = dev_dict['work_time_end'].isoformat()
                result.append(dev_dict)
            
            return result
            
        except Exception as e:
            logger.error(f'❌ work_plan.get_developers_with_shifts: {e}')
            return []
        finally:
            cursor.close()


def get_available_tasks(start_date):
    """Получить доступные задания (due_date > start_date)"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = """
                SELECT id, description, text, due_date, formation_date
                FROM task
                WHERE due_date > %s
                ORDER BY due_date
            """
            
            cursor.execute(query, (start_date,))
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
            logger.error(f'❌ work_plan.get_available_tasks: {e}')
            return []
        finally:
            cursor.close()


def save_assignments(assignments):
    """Сохранить распределение заданий разработчикам"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            created_count = 0
            
            for assignment in assignments:
                # Проверяем существование разработчика
                cursor.execute("SELECT id FROM developer WHERE id = %s", (assignment['developer_id'],))
                if not cursor.fetchone():
                    raise ValueError(f"Разработчик с id {assignment['developer_id']} не найден")
                
                # Проверяем существование задания
                cursor.execute("SELECT id FROM task WHERE id = %s", (assignment['task_id'],))
                if not cursor.fetchone():
                    raise ValueError(f"Задание с id {assignment['task_id']} не найден")
                
                # Проверяем пересечение заданий
                cursor.execute("""
                    SELECT id FROM work_plan 
                    WHERE developer_id = %s 
                    AND (
                        (begin < %s AND end > %s) OR
                        (begin BETWEEN %s AND %s) OR
                        (end BETWEEN %s AND %s)
                    )
                """, (
                    assignment['developer_id'],
                    assignment['begin'], assignment['end'],
                    assignment['begin'], assignment['end'],
                    assignment['begin'], assignment['end']
                ))
                
                if cursor.fetchone():
                    logger.warning(f"Пересечение заданий для разработчика {assignment['developer_id']}")
                
                # Вставляем запись
                cursor.execute("""
                    INSERT INTO work_plan (begin, end, task_id, developer_id, status)
                    VALUES (%s, %s, %s, %s, 'planned')
                """, (
                    assignment['begin'],
                    assignment['end'],
                    assignment['task_id'],
                    assignment['developer_id']
                ))
                created_count += 1
            
            connection.commit()
            logger.info(f'✅ Сохранено {created_count} назначений')
            return created_count
            
        except Exception as e:
            connection.rollback()
            logger.error(f'❌ work_plan.save_assignments: {e}')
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


def get_assignment_by_id(assignment_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT wp.*, d.name as developer_name
                FROM work_plan wp
                JOIN developer d ON wp.developer_id = d.id
                WHERE wp.id = %s
            """, (assignment_id,))
            result = cursor.fetchone()
            if result:
                return WorkPlan(result)
            return None
        except Exception as e:
            logger.error(f'❌ work_plan.get_assignment_by_id: {e}')
            return None
        finally:
            cursor.close()