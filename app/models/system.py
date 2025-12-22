from flask_login import current_user

import app.utils.db_connect as db_connect
from ..models.device import Device
from ..utils.extensions import logger

class System:
    def __init__(self, id):
        self.get_from_db(id)
        self.get_device_list()

    def get_from_db(self, id):
        connection = db_connect.get_connection()
        with connection.cursor() as cursor:
            try:
                cursor.execute(f"""
                                    SELECT
                                        system.id,
                                        system.uid,
                                        system.title,
                                        system.type_tag as type,
                                        system.emp,
                                        system.foundation,
                                        system.start_of_oper as start_of_oper,
                                        system.add_info as add_info,
                                        subdep.`name` AS subdep_name,
                                        subdep.title AS subdep_title,
                                        department.`name` AS dep_name,
                                        department.title AS dep_title,
                                        room.floor,
                                        room.phoneNumber as phone_number,
                                        room.description as room,
                                        building.title AS building_name,
                                        user_manual.title AS instruction_name,
                                        user_manual.uid AS instruction_code,
                                        user_manual.id AS instruction_id,
                                        user_manual.file_name AS doc_file_name,
                                        user_manual.pdf_name AS pdf_file_name,
                                        user_manual.revision,
                                        user_manual.expire
                                    FROM
                                        system
                                        LEFT JOIN subdep ON system.subdep_id = subdep.id
                                        LEFT JOIN department ON subdep.department_id = department.id
                                        LEFT JOIN room ON system.room_id = room.id
                                        LEFT JOIN building ON room.building_id = building.id
                                        LEFT JOIN user_manual ON system.user_manual_id = user_manual.id
                                    WHERE
                                        system.id = {id}
                                    """)
                response = cursor.fetchone()

                self.id = response['id']
                self.uid = response['uid']
                self.title = response['title']
                self.type = response['type']
                self.emp = response['emp']
                self.foundation = response['foundation']
                self.start_of_oper = response['start_of_oper']
                self.add_info = response['add_info']
                self.subdep_title = response['subdep_title']
                self.subdep_name = response['subdep_name']
                self.dep_name = response['dep_name']
                self.dep_title = response['dep_title']
                self.floor = response['floor']
                self.phone_number = response['phone_number']
                self.room = response['room']
                self.building_name = response['building_name']
                self.instruction_code = response['instruction_code']
                self.instruction_id = response['instruction_id']
                self.instruction_name = response['instruction_name']
                self.doc_file_name = response['doc_file_name']
                self.pdf_file_name = response['pdf_file_name']
                self.revision = response['revision']
                self.expire = response['expire']

                cursor.execute(f"""
                                    SELECT
                                        changelog.date_time,
                                        changelog.reason,
                                        changelog.description,
                                        developer.login,
                                        developer.name
                                    FROM
                                        changelog
                                    INNER JOIN developer ON changelog.developer_id = developer.id
                                    WHERE
                                        changelog.date_time = (SELECT MAX(date_time) FROM changelog WHERE changelog.system_id = {id} and project_type_id = 1)
                                    ORDER BY date_time DESC
                                """)
                response = cursor.fetchone()
                if response:
                    self.contr_date = response['date_time']
                    self.contr_reason = response['reason']
                    self.contr_description = response['description']
                    self.contr_developer = response['name']

                cursor.execute(f"""
                                    SELECT
                                        changelog.date_time,
                                        changelog.reason,
                                        changelog.description,
                                        developer.login,
                                        developer.name
                                    FROM
                                        changelog
                                    INNER JOIN developer ON changelog.developer_id = developer.id
                                    WHERE
                                        changelog.date_time = (SELECT MAX(date_time) FROM changelog WHERE changelog.system_id = {id} and project_type_id = 2)
                                    ORDER BY date_time DESC
                                """)
                response = cursor.fetchone()
                if response:
                    self.scada_date = response['date_time']
                    self.scada_reason = response['reason']
                    self.scada_description = response['description']
                    self.scada_developer = response['name']

                connection.close()
            except Exception as e:
                logger.exception(f'❌ System.constructor: {e}')
   
    def to_dict(self):
        return self.__dict__
    
    def get_device_list(self):
        connection = db_connect.get_connection()
        with connection.cursor() as cursor:
            try:
                cursor.execute(f"""
                                SELECT
                                    system_to_device.device_id as id,
                                    system_to_device.title as project,
                                    system_to_device.last_update,
                                    system_to_device.last_backup,
                                    purpose.description as purpose,
                                    device.serial_number,
                                    device.inv_number,
                                    device.nom_number,
                                    device.manufactured,
                                    device.last_update as updated,
                                    device.rack,
                                    device.slot,
                                    part.manufacturer,
                                    part.model,
                                    part.description,
                                    part.order_code,
                                    part.document_id,
                                    (SELECT COUNT(*) FROM teh_pos WHERE teh_pos.device_id = system_to_device.device_id) as positions_count
                                FROM
                                    system
                                    LEFT JOIN system_to_device ON system_to_device.system_id = system.id
                                    LEFT JOIN purpose ON system_to_device.purpose_id = purpose.id
                                    LEFT JOIN device ON system_to_device.device_id = device.id
                                    LEFT JOIN part ON device.part_id = part.id
                                WHERE
                                    system.id = {self.id}
                                ORDER BY device.rack, device.slot, part.model
                                    """)
                response = cursor.fetchall()
                connection.close()
                self.device_list = []
                for resp in response:
                    if resp['id'] != None:
                        self.device_list.append(Device(resp))

            except Exception as e:
                logger.exception(f'❌ System.get_device_list: {e}')


def get_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT uid, title, subdep_id, room_id, 
                type_tag, emp, foundation, start_of_oper, user_manual_id, add_info, note
                FROM
                system
                WHERE id = %s
            """, id)
            return cursor.fetchone()            
        except Exception as e:
            logger.exception(f'❌ System.get_by_id: {e}')
            return None


def get_title_by_id(id)->str:
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("SELECT title FROM system WHERE id = %s", id)
            return cursor.fetchone()['title']            
        except Exception as e:
            logger.exception(f'❌ System.get_title_by_id: {e}')
            return None


def create_device(form):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO device 
                    (part_id, serial_number, inv_number, nom_number, manufactured, last_update)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                form.part_id.data,
                form.serial_number.data,
                form.inv_number.data,
                form.nom_number.data,
                form.manufactured.data,
                form.last_update.data
            ))
            device_id = cursor.lastrowid
            connection.commit()
            return device_id
        except Exception as e:
            logger.exception(f'❌ System.create_device: {e}')
            connection.rollback()
            return None
        finally:
            cursor.close()


def insert(form):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO system 
                    (uid, title, subdep_id, room_id, type_tag, emp, foundation, start_of_oper,
                    user_manual_id, add_info, note)                           
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                form.uid.data,
                form.title.data,
                form.subdep_id.data,
                form.room_id.data,
                form.type_tag.data,
                form.emp.data,
                form.foundation.data,
                form.start_of_oper.data,
                form.user_manual_id.data,
                form.add_info.data,
                form.note.data
            ))
            system_id = cursor.lastrowid
            connection.commit()
            return system_id
        except Exception as e:
            logger.exception(f'❌ System.insert: {e}')
            connection.rollback()
            return None
        finally:
            cursor.close()


def update(form, id):
    if form.user_manual_id.data == 100:
        manual_id = None
    else:
        manual_id = form.user_manual_id.data

    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE system SET
                    uid = %s,
                    title = %s,
                    subdep_id = %s,
                    room_id = %s,
                    type_tag = %s,
                    emp = %s,
                    foundation = %s,
                    start_of_oper = %s,
                    user_manual_id = %s,
                    add_info = %s,
                    note = %s                           
                WHERE id = %s
            """, (
                form.uid.data,
                form.title.data,
                form.subdep_id.data,
                form.room_id.data,
                form.type_tag.data,
                form.emp.data,
                form.foundation.data,
                form.start_of_oper.data,
                manual_id,
                form.add_info.data,
                form.note.data,
                id
            ))
            connection.commit()
        except Exception as e:
            logger.exception(f'❌ System.update: {e}')
            connection.rollback()
        finally:
            cursor.close()


def set_manual(id, manual_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE system SET
                    user_manual_id = %s
                WHERE id = %s
            """, (
                manual_id,
                id
            ))
            logger.info(f'✅ Пользователь {current_user.id} выбрал для системы {id} инструкцию: {manual_id}')
            connection.commit()
        except Exception as e:
            logger.exception(f'❌ System.set_manual: {e}')
            connection.rollback()
        finally:
            cursor.close()


def set_phone(id, phone_number):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE room 
                INNER JOIN system ON system.room_id = room.id
                SET phoneNumber = %s
                WHERE system.id = %s
            """, (
                phone_number,
                id
            ))
            logger.info(f'✅ Пользователь {current_user.id} изменил телефон системы {id} на: {phone_number}')
            connection.commit()
        except Exception as e:
            logger.exception(f'❌ System.set_phone: {e}')
            connection.rollback()
        finally:
            cursor.close()


def add_device(system_id, device_id, purpose_id, title, last_update, last_backup):
    # Проверяем, не добавлено ли уже это устройство
    if contains_device(system_id, device_id):
        return False
    
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO system_to_device 
                (system_id, device_id, purpose_id, title, last_update, last_backup)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (system_id, device_id, purpose_id, title, last_update, last_backup))
            
            logger.info(f'➕ Пользователь {current_user.id} добавил устройство {device_id} в систему {system_id}')
            connection.commit()
            return True
        except Exception as e:
            logger.exception(f'❌ System.add_device: {e}')
            connection.rollback()
            return False
        

def update_device(system_id, device_id, purpose_id, title, last_update, last_backup):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE system_to_device SET
                    purpose_id = %s,
                    title = %s,
                    last_update = %s,
                    last_backup = %s
                WHERE system_id = %s AND device_id = %s
            """, (purpose_id, title, last_update, last_backup, system_id, device_id))

            connection.commit()
            return True
        except Exception as e:
            logger.exception(f'❌ System.update_device: {e}')
            connection.rollback()
            return False


def contains_device(system_id, device_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT COUNT(*) as count 
                FROM system_to_device 
                WHERE system_id = %s AND device_id = %s
            """, (system_id, device_id))
            
            result = cursor.fetchone()
            return result['count'] > 0
        except Exception as e:
            logger.exception(f'❌ System.contains_device: {e}')
            return False        


def remove_device(system_id, device_id):
    """Удаляет устройство из системы"""
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                DELETE FROM system_to_device 
                WHERE system_id = %s AND device_id = %s
            """, (system_id, device_id))
            logger.info(f'❎ Пользователь {current_user.id} удалил устройство {device_id} из системы {system_id}')
            connection.commit()
            return True
        except Exception as e:
            logger.exception(f'❌ System.remove_device: {e}')
            connection.rollback()
            return False        


def delete(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("DELETE FROM system WHERE id = %s", id)
            connection.commit()
        except Exception as e:
            connection.rollback()
        finally:
            cursor.close()        


def get_devices(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT
                    device.id,
                    part.model as device,
                    part.description,
                    device.inv_number,
                    device.serial_number
                FROM
                    system_to_device
                    INNER JOIN system ON system_to_device.system_id = system.id
                    INNER JOIN device ON system_to_device.device_id = device.id
                    INNER JOIN part ON device.part_id = part.id
                WHERE
                    system.id = %s
                ORDER BY
                    part.description ASC
            """, id)
            return cursor.fetchall()
        except Exception as e:
            logger.exception(f'❌ System.get_devices: {e}')
            return "[]"
        finally:
            cursor.close()


def get_connected_devices(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT
                    device.id,
                    device.rack,
                    device.slot,
                    part.model as device,
                    part.description,
                    device.inv_number,
                    device.serial_number
                FROM
                    system_to_device
                    INNER JOIN system ON system_to_device.system_id = system.id
                    INNER JOIN device ON system_to_device.device_id = device.id
                    INNER JOIN part ON device.part_id = part.id
                WHERE
                    system.id = %s AND device.rack IS NOT NULL AND device.slot IS NOT NULL
                ORDER BY
                    device.rack, device.slot, part.description ASC
            """, id)
            return cursor.fetchall()
        except Exception as e:
            logger.exception(f'❌ System.get_connected_devices: {e}')
            return "[]"
        finally:
            cursor.close()

