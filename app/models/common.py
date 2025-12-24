import app.utils.db_connect as db_connect
from ..utils.extensions import logger

    
def get_departments():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, name FROM department ORDER BY name")
            return cursor.fetchall()            
        except Exception as e:
            logger.exception(f'❌ common.get_departments: {e}')
            return None
        finally:
            cursor.close()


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
            logger.exception(f'❌ common.get_subdeps: {e}')
            return None
        finally:
            cursor.close()


def get_subdeps_filtered(filter_text):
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
                WHERE department.name LIKE %s
                ORDER BY department
            """, (f"%{filter_text}%",))  
            return cursor.fetchall()
        except Exception as e:
            logger.exception(f'❌ common.get_subdeps_filtered: {e}')
            connection.rollback()
            return None
        finally:
            cursor.close()


def get_rooms_filtered(filter_text):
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
                    WHERE building.title LIKE %s
                    ORDER BY
                    building.title, description                           
            """, (f"%{filter_text}%",))
            return cursor.fetchall()            
        except Exception as e:
            logger.exception(f'❌ common.get_rooms_filtered: {e}')
            return None
        finally:
            cursor.close()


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
            logger.exception(f'❌ common.get_rooms: {e}')
            return None
        finally:
            cursor.close()


def get_parts():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, manufacturer, model, description  FROM part ORDER BY manufacturer, model")
            return cursor.fetchall()            
        except Exception as e:
            logger.exception(f'❌ common.get_parts: {e}')
            return None
        finally:
            cursor.close()


def get_parts_filtered(filter_text):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, manufacturer, model, description FROM part WHERE model LIKE %s ORDER BY manufacturer, model", (f"%{filter_text}%",))
            return cursor.fetchall()            
        except Exception as e:
            logger.exception(f'❌ common.get_parts_filtered: {e}')
            return None
        finally:
            cursor.close()


def get_manuals():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, uid, title FROM user_manual ORDER BY uid")
            return cursor.fetchall()            
        except Exception as e:
            logger.exception(f'❌ common.get_manuals: {e}')
            return None
        finally:
            cursor.close()


def get_manuals_filtered(filter_text):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, uid, title FROM user_manual WHERE uid LIKE %s ORDER BY uid", (f"%{filter_text}%",))
            return cursor.fetchall()            
        except Exception as e:
            logger.exception(f'❌ common.get_manuals_filtered: {e}')
            return None
        finally:
            cursor.close()


def get_developers():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, name FROM developer ORDER BY name")
            return cursor.fetchall()            
        except Exception as e:
            logger.exception(f'❌ common.get_developers: {e}')
            return None
        finally:
            cursor.close()


def get_developer_by_id(developer_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT id, name FROM developer WHERE id=%s ORDER BY name
            """, developer_id)
            return cursor.fetchone()
        except Exception as e:
            logger.exception(f'❌ common.get_developer_by_id: {e}')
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
            logger.exception(f'❌ common.get_systems: {e}')
            return None
        finally:
            cursor.close()


def get_systems_filtered(filter_text):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT s.id, s.title, d.name as department
                FROM system s
                INNER JOIN subdep sd ON s.subdep_id = sd.id
                INNER JOIN department d ON sd.department_id = d.id
                WHERE s.title LIKE %s
                ORDER BY d.name, s.title
            """, (f"%{filter_text}%",))
            return cursor.fetchall()
        except Exception as e:
            logger.exception(f'❌ common.get_systems_filtered: {e}')
            return None
        finally:
            cursor.close()


def get_units():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, abbreviation, name FROM unit ORDER BY abbreviation")
            return cursor.fetchall()            
        except Exception as e:
            logger.exception(f'❌ common.get_units: {e}')
            return None
        finally:
            cursor.close()


def get_qualifiers():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, description FROM teh_pos_qualifier ORDER BY id")
            return cursor.fetchall()            
        except Exception as e:
            logger.exception(f'❌ common.get_qualifiers: {e}')
            return None
        finally:
            cursor.close()


def get_jobs():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, job_type FROM job ORDER BY job_type")
            return cursor.fetchall()            
        except Exception as e:
            logger.exception(f'❌ common.get_jobs: {e}')
            return None
        finally:
            cursor.close()


def get_communications():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, protocol, interface FROM communication ORDER BY protocol")
            return cursor.fetchall()
        except Exception as e:
            logger.exception(f'❌ common.get_communications: {e}')
            return None
        finally:
            cursor.close()


def get_software_list():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, title, version FROM software ORDER BY title")
            return cursor.fetchall()
        except Exception as e:
            logger.exception(f'❌ common.get_software_list: {e}')
            return None
        finally:
            cursor.close()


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
            logger.exception(f'❌ common.get_devices: {e}')
            return None
        finally:
            cursor.close()


def get_purposes():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT id, description FROM purpose ORDER BY description")
            return cursor.fetchall()
        except Exception as e:
            logger.exception(f'❌ common.get_purposes: {e}')
            return None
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
            logger.exception(f'❌ common.get_project_types: {e}')
            return None
        finally:
            cursor.close()


def get_storage_id():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute(f"""
                SELECT id FROM system WHERE title LIKE 'Резерв 021'
            """)
            return cursor.fetchone()['id']
        except Exception as e:
            logger.exception(f'❌ common.get_storage_id: {e}')
            return None
        finally:
            cursor.close()


def add_defect(description):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO defect (description)
                VALUES (%s)
                RETURNING id
            """, (description,))
            new_id = cursor.fetchone()['id']
            connection.commit()
            return new_id
        except Exception as e:
            logger.exception(f'❌ common.add_defect: {e}')
            connection.rollback()
            raise
        finally:
            cursor.close()


def get_defects():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT id, description FROM defect ORDER BY description
            """)
            return cursor.fetchall()
        except Exception as e:
            logger.exception(f'❌ common.get_defects: {e}')
            return None
        finally:
            cursor.close()
