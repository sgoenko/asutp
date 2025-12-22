import app.utils.db_connect as db_connect
from ..utils.extensions import logger


class LogPosition:
    def __init__(self, response):
        self.id = response['id']
        self.system = response['system']
        self.department = response['department']
        self.tag_name = response['tag_name']
        self.name = response['name']
        self.description = response['description']

    def to_dict(self):
        return self.__dict__


class EditLogPosition:
    def __init__(self, response):
        self.id = response['id']
        self.system_id = response['system_id']
        self.tag_name = response['tag_name']
        self.name = response['name']
        self.description = response['description']

    def to_dict(self):
        return self.__dict__


def get_list(selected_department, selected_system, search_tag_name, search_name, search_description, page=1, per_page=100):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Основной запрос для данных
            query = (f"""
                SELECT
                    department.name as department,
                    system.title as system,
                    ldp.id,
                    ldp.tag_name,
                    ldp.name,
                    ldp.description
                FROM
                    local_datalog_pos ldp
                    INNER JOIN system ON ldp.system_id = system.id
                    INNER JOIN subdep ON system.subdep_id = subdep.id
                    INNER JOIN department ON subdep.department_id = department.id            
                WHERE 1=1
            """)
            params = []
            # Добавляем условия фильтрации
            if selected_department:
                query += " AND department.id = %s"
                params.append(selected_department)
            if selected_system:
                query += " AND system.id = %s"
                params.append(selected_system)
            if search_tag_name:
                query += " AND ldp.tag_name LIKE %s"
                params.append(f"%{search_tag_name}%")
            if search_name:
                query += " AND ldp.name LIKE %s"
                params.append(f"%{search_name}%")
            if search_description:
                query += " AND ldp.description LIKE %s"
                params.append(f"%{search_description}%")

            query += " ORDER BY department, system, name "
            
            # Добавляем пагинацию
            query += " LIMIT %s OFFSET %s"
            offset = (page - 1) * per_page
            params.extend([per_page, offset])
            
            cursor.execute(query, params)
            response = cursor.fetchall()
            
            # Получаем общее количество записей
            count_query = """
            SELECT COUNT(*) as total
            FROM
                local_datalog_pos ldp
                INNER JOIN system ON ldp.system_id = system.id
                INNER JOIN subdep ON system.subdep_id = subdep.id
                INNER JOIN department ON subdep.department_id = department.id            
            WHERE 1=1
            """
            count_params = []
            
            if selected_department:
                query += " AND department.id = %s"
                params.append(selected_department)
            if selected_system:
                query += " AND system.id = %s"
                params.append(selected_system)
            if search_tag_name:
                query += " AND ldp.tag_name LIKE %s"
                params.append(f"%{search_tag_name}%")
            if search_name:
                query += " AND ldp.name LIKE %s"
                params.append(f"%{search_name}%")
            if search_description:
                query += " AND ldp.description LIKE %s"
                params.append(f"%{search_description}%")
                
            cursor.execute(count_query, count_params)
            total_count = cursor.fetchone()['total']
            
            connection.close()
            
            positions = []
            for resp in response:
                positions.append(LogPosition(resp))

            return {
                'positions': positions,
                'total': total_count,
                'page': page,
                'per_page': per_page,
                'pages': (total_count + per_page - 1) // per_page  # Округление вверх
            }
        except Exception as e:
            logger.exception(f'❌ log_position.get_list: {e}')
            return {
                'positions': [],
                'total': 0,
                'page': page,
                'per_page': per_page,
                'pages': 0
            }
        finally:
            cursor.close()


def get_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = (f"""
            SELECT id, system_id, tag_name, name, description
            FROM
				local_datalog_pos
            WHERE id = %s
            """)
            params = []
            params.append(id)
            
            cursor.execute(query, params)
            position = cursor.fetchone()
            connection.close()

            return position
        except Exception as e:
            logger.exception(f'❌ log_position.get_by_id: {e}')
            return None 
        finally:
            cursor.close()


def update(form, id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE local_datalog_pos SET
                    system_id = %s,
                    tag_name = %s,
                    name = %s,
                    description = %s
                WHERE id = %s
            """, (
                form.system_id.data,
                form.tag_name.data,
                form.name.data,
                form.description.data,
                id
            ))

            connection.commit()
            return True
        except Exception as e:
            logger.exception(f'❌ log_position.update: {e}')
            connection.rollback()
            return False
        finally:
            cursor.close()


def add(form):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT local_datalog_pos (system_id, tag_name, name, description)
                VALUES(%s, %s, %s, %s)
            """, (
                form.system_id.data,
                form.tag_name.data,
                form.name.data,
                form.description.data
            ))
            cursor.execute("SELECT LAST_INSERT_ID() AS id")
            id = cursor.fetchone()['id']

            connection.commit()
            return id
        except Exception as e:
            logger.exception(f'❌ log_position.add: {e}')
            connection.rollback()
            return None
        finally:
            cursor.close()


def delete(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            params = []
            params.append(id)
            query = (f"DELETE FROM local_datalog_pos WHERE id = %s")
            cursor.execute(query, params)
            connection.commit()
            return 1
        except Exception as e:
            logger.exception(f'❌ log_position.dalete: {e}')
            connection.rollback()
            return 0
        finally:
            cursor.close()
            
