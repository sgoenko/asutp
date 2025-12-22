from flask_login import current_user
import app.utils.db_connect as db_connect
from ..utils.extensions import logger

class ChangeLog:
    def __init__(self, response):
        self.id = response['id']
        self.date_time = response['date_time']
        self.reason = response['reason']
        self.department = response['department']
        self.system = response['system']
        self.project_type = response['project_type']
        self.developer = response['developer']
        self.developer_id = response['developer_id']
        self.description = response['description']
        self.file_name = response.get('file_name', None)  
        self.file_path = response.get('file_path', None)  

    def to_dict(self):
        return self.__dict__

# Добавляем конфигурацию для загрузки файлов
UPLOAD_FOLDER = 'uploads/changelog'
ALLOWED_EXTENSIONS = {'zip', 'rar', 'rss', 'acd', 'rsp', 'apa', 'mer', 'pva'}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_all(start_time, end_time, selected_department, selected_system, selected_developer, search_description, page=1, per_page=50):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Запрос для получения данных
            query = (f"""
                        SELECT
                            changelog.id,
                            changelog.date_time,
                            changelog.reason,
                            system.title as system,
                            project_type.type as project_type,
                            developer.`id` as developer_id,
                            developer.`name` as developer,
                            changelog.description,
                            department.`name` as department,
                            changelog.file_name
                        FROM
                            changelog
                            INNER JOIN system ON changelog.system_id = system.id
                            INNER JOIN project_type ON changelog.project_type_id = project_type.id
                            INNER JOIN developer ON changelog.developer_id = developer.id
                            INNER JOIN subdep ON system.subdep_id = subdep.id
                            INNER JOIN department ON subdep.department_id = department.id
                        WHERE 1=1
                    """)
            params = []
            # Добавляем условия фильтрации
            if start_time:
                query += " AND changelog.date_time > %s"
                params.append(start_time)
            if end_time:
                query += " AND changelog.date_time < %s"
                params.append(end_time)
            if selected_department:
                query += " AND department.id = %s"
                params.append(selected_department)
            if selected_system:
                query += " AND changelog.system_id = %s"
                params.append(selected_system)
            if selected_developer:
                query += " AND changelog.developer_id = %s"
                params.append(selected_developer)
            if search_description:
                query += " AND changelog.description LIKE %s"
                params.append(f"%{search_description}%")

            query += " ORDER BY changelog.date_time DESC "
            
            # Добавляем пагинацию
            offset = (page - 1) * per_page
            query += " LIMIT %s OFFSET %s"
            params.extend([per_page, offset])
            
            cursor.execute(query, params)
            response = cursor.fetchall()
            
            # Получаем общее количество записей для пагинации
            count_query = """
                SELECT COUNT(*) as total
                FROM changelog
                INNER JOIN system ON changelog.system_id = system.id
                INNER JOIN project_type ON changelog.project_type_id = project_type.id
                INNER JOIN developer ON changelog.developer_id = developer.id
                INNER JOIN subdep ON system.subdep_id = subdep.id
                INNER JOIN department ON subdep.department_id = department.id
                WHERE 1=1
            """
            count_params = []
            
            if start_time:
                count_query += " AND changelog.date_time > %s"
                count_params.append(start_time)
            if end_time:
                count_query += " AND changelog.date_time < %s"
                count_params.append(end_time)
            if selected_department:
                count_query += " AND department.id = %s"
                count_params.append(selected_department)
            if selected_system:
                count_query += " AND changelog.system_id = %s"
                count_params.append(selected_system)
            if selected_developer:
                count_query += " AND changelog.developer_id = %s"
                count_params.append(selected_developer)
            if search_description:
                count_query += " AND changelog.description LIKE %s"
                count_params.append(f"%{search_description}%")
                
            cursor.execute(count_query, count_params)
            total_count = cursor.fetchone()['total']
            
            connection.close()
            
            log = []
            for resp in response:
                log.append(ChangeLog(resp))
                
            return {
                'items': log,
                'total': total_count,
                'page': page,
                'per_page': per_page,
                'pages': (total_count + per_page - 1) // per_page  # Округление вверх
            }
        except Exception as e:
            logger.exception(f'❌ changelog.get_all: {e}')
            return {
                'items': [],
                'total': 0,
                'page': page,
                'per_page': per_page,
                'pages': 0
            }
        finally:
            cursor.close()

def get_developers_by_system(system_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT UNIQUE
                    developer.id,
                    developer.name
                FROM
                    changelog
                INNER JOIN developer ON changelog.developer_id = developer.id
                WHERE changelog.system_id = %s
                ORDER BY developer.name
            """, (system_id,))
            return cursor.fetchall()            
        except Exception as e:
            logger.exception(f'❌ changelog.get_developers_by_system: {e}')
            return "[]"
                    
def get_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT date_time, reason, system_id, project_type_id, developer_id, description, file_name, file_uid
                FROM changelog WHERE id = %s
            """, (id,))
            return cursor.fetchone()
        except Exception as e:
            logger.exception(f'❌ changelog.get_by_id: {e}')
            return None      
        finally:
            cursor.close()

def delete(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("DELETE FROM changelog WHERE id = %s", (id,))
            connection.commit()
        except Exception as e:
            connection.rollback()
        finally:
            cursor.close()
        
def update(form, id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE changelog SET
                    date_time = %s,
                    reason = %s,
                    system_id = %s,
                    project_type_id = %s,
                    developer_id = %s,
                    description = %s
                WHERE id = %s
            """, (
                form.date_time.data,
                form.reason.data,
                form.system_id.data,
                form.project_type_id.data,
                current_user.id,
                form.description.data,
                id
            ))
            connection.commit()
        except Exception as e:
            logger.exception(f'❌ changelog.update: {e}')
            connection.rollback()
        finally:
            cursor.close()

def add(form, file_name=None, file_uid=None):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            validate(
                form.system_id.data,
                form.project_type_id.data,
                current_user.id
            )
            cursor.execute("""
                INSERT INTO changelog (date_time, reason, system_id, project_type_id, developer_id, description, file_name, file_uid)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (form.date_time.data, form.reason.data, form.system_id.data, 
                    form.project_type_id.data, current_user.id, form.description.data,
                    file_name, file_uid))
            connection.commit()
        except Exception as e:
            logger.exception(f'❌ changelog.add: {e}')
            connection.rollback()
        finally:
            cursor.close()

def validate(system_id, project_type_id, developer_id):
    connection = db_connect.get_connection()
    cur = connection.cursor()
  
    # Проверяем существование system_id
    cur.execute("SELECT id FROM system WHERE id = %s", (system_id,))
    if not cur.fetchone():
        raise ValueError("Указанная система не существует")
    
    # Проверяем существование project_type_id
    cur.execute("SELECT id FROM project_type WHERE id = %s", (project_type_id,))
    if not cur.fetchone():
        raise ValueError("Указанный тип проекта не существует")

    # Проверяем существование developer_id
    cur.execute("SELECT id FROM developer WHERE id = %s", (developer_id,))
    if not cur.fetchone():
        raise ValueError("Указанный разработчик не существует")
    
    cur.close()