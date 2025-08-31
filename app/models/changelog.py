import app.utils.db_connect as db_connect

class ChangeLog:
    def __init__(self, response):
        self.id = response['id']
        self.date = response['date']
        self.time = response['time']
        self.reason = response['reason']
        self.department = response['department']
        self.system = response['system']
        self.project_type = response['project_type']
        self.developer = response['developer']
        self.developer_id = response['developer_id']
        self.description = response['description']

    def to_dict(self):
        return self.__dict__
    
def get_all(selected_date, selected_department, selected_system, selected_developer, search_query):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = (f"""
                        SELECT
                            changelog.id,
                            changelog.date,
                            changelog.time,
                            SUBSTRING(changelog.reason, 1, 40) as reason,
                            system.title as system,
                            project_type.type as project_type,
                            developer.`id` as developer_id,
                            developer.`name` as developer,
                            changelog.description,
                            department.`name` as department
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
            if selected_date:
                query += " AND changelog.date = %s"
                params.append(selected_date)
            if selected_department:
                query += " AND department.id = %s"
                params.append(selected_department)
            if selected_system:
                query += " AND changelog.system_id = %s"
                params.append(selected_system)
            if selected_developer:
                query += " AND changelog.developer_id = %s"
                params.append(selected_developer)
            if search_query:
                query += " AND changelog.description LIKE %s"
                params.append(f"%{search_query}%")

            query += " ORDER BY changelog.date DESC, changelog.time DESC "
            
            cursor.execute(query, params)
            response = cursor.fetchall()
            connection.close()
            log = []
            for resp in response:
                log.append(ChangeLog(resp))
            return log
        except Exception as e:
            print(e)
            return "[]"
        finally:
            cursor.close()

def get_systems_for_log():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT system.id, department.`name`, system.title
                FROM
                    system
                    INNER JOIN subdep ON system.subdep_id = subdep.id
                    INNER JOIN department ON subdep.department_id = department.id
                ORDER BY department.`name` ASC, system.title ASC
            """)
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"       
        finally:
            cursor.close()

def get_project_types():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT id, type FROM project_type ORDER BY type
            """)
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"       
        finally:
            cursor.close()

def get_dates():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT UNIQUE date FROM changelog ORDER BY date DESC")
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"
        
def get_developers_for_log(developer_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT id, name FROM developer WHERE id=%s ORDER BY name
            """, developer_id)
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"       
        finally:
            cursor.close()

def get_record_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT date, time, reason, system_id, project_type_id, developer_id, description 
                FROM changelog WHERE id = %s
            """, (id,))
            return cursor.fetchone()
        except Exception as e:
            print(e)
            return None      
        finally:
            cursor.close()

def delete_record_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("DELETE FROM changelog WHERE id = %s", (id,))
            connection.commit()
        except Exception as e:
            connection.rollback()
        finally:
            cursor.close()
        
def update_record(form, id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE changelog SET
                    date = %s,
                    time = %s,
                    reason = %s,
                    system_id = %s,
                    project_type_id = %s,
                    developer_id = %s,
                    description = %s
                WHERE id = %s
            """, (
                form.date.data,
                form.time.data,
                form.reason.data,
                form.system_id.data,
                form.project_type_id.data,
                form.developer_id.data,
                form.description.data,
                id
            ))
            connection.commit()
        except Exception as e:
            print(e)
            connection.rollback()
        finally:
            cursor.close()

def add_to_log(form):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            validate_log_data(
                form.system_id.data,
                form.project_type_id.data,
                form.developer_id.data
            )
            cursor.execute("""
                INSERT INTO changelog (date, time, reason, system_id, project_type_id, developer_id, description)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (form.date.data, form.time.data, form.reason.data, form.system_id.data, 
                    form.project_type_id.data, form.developer_id.data, form.description.data))
            connection.commit()
        except Exception as e:
            print(e)
            connection.rollback()
        finally:
            cursor.close()

def validate_log_data(system_id, project_type_id, developer_id):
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