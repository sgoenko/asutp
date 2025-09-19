import app.utils.db_connect as db_connect
    
def get_departments():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, name FROM department ORDER BY name")
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"

def get_subdeps():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                            SELECT
                                subdep.id,
                                subdep.name,
                                department.name as department
                            FROM
                                subdep
                                INNER JOIN department ON subdep.department_id = department.id
                            ORDER BY department
                           """)
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"

def get_rooms():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                            SELECT
                                building.title,
                                room.id,
                                room.description,
                                room.floor,
                                room.phoneNumber
                            FROM
                                room
                                INNER JOIN building ON room.building_id = building.id
                            ORDER BY
                            building.title, description                           
                        """)
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"

def get_parts():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, manufacturer, model, description  FROM part ORDER BY manufacturer, model")
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"

def get_manuals():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, uid, title FROM user_manual ORDER BY uid")
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"

def get_developers():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, name FROM developer ORDER BY name")
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"

def get_developer_by_id(developer_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT id, name FROM developer WHERE id=%s ORDER BY name
            """, developer_id)
            return cursor.fetchone()
        except Exception as e:
            print(e)
            return None
        finally:
            cursor.close()

def get_systems(selected_department=None):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            if selected_department:
                    cursor.execute("""
                        SELECT
                            system.id,
                            system.title,
                            department.name as department
                        FROM
                            system
                            INNER JOIN subdep ON system.subdep_id = subdep.id
                            INNER JOIN department ON subdep.department_id = department.id
                        WHERE subdep.department_id = %s
                        ORDER BY department, title
                                """, selected_department)
            else:
                cursor.execute("""
                        SELECT
                            system.id,
                            system.title,
                            department.name as department
                        FROM
                            system
                            INNER JOIN subdep ON system.subdep_id = subdep.id
                            INNER JOIN department ON subdep.department_id = department.id
                        ORDER BY department, title
                                """)
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"

def get_units():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, abbreviation, name FROM unit ORDER BY abbreviation")
            return cursor.fetchall()            
        except Exception as e:
            print(e)
            return "[]"

def update_alarm(rows):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("TRUNCATE TABLE alarm")
            
            sql_query = """INSERT INTO 
                    alarm (Date, Time, Militime, TransType, TagName, TagValue, TagType, ThreshVal, ThreshNum, ThreshLabl, Severity,
                            DstFlag, UserId, AlarmType, Dscription, UserStn, LoggingStn) 
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
            cursor.executemany(sql_query, rows)
            connection.commit()
    
            return True
        except Exception as e:
            print(e)
            return False

def get_communications():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, protocol, interface FROM communication ORDER BY protocol")
            return cursor.fetchall()
        except Exception as e:
            print(e)
            return []
        
def get_software_list():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, title, version FROM software ORDER BY title")
            return cursor.fetchall()
        except Exception as e:
            print(e)
            return []

def get_devices():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT d.id, p.manufacturer, p.model, d.serial_number 
                FROM device d
                LEFT JOIN part p ON d.part_id = p.id
                ORDER BY p.manufacturer, p.model
            """)
            return cursor.fetchall()
        except Exception as e:
            print(e)
            return []

def get_purposes():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, description FROM purpose ORDER BY description")
            return cursor.fetchall()
        except Exception as e:
            print(e)
            return []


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
