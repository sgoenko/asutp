import app.utils.db_connect as db_connect
from app.models.software import Software
from app.models.communication import Communication

class Device:
    def __init__(self, source):
        self.id = source['id']
        self.project = source['project']
        self.last_update = source['last_update']
        self.last_backup = source['last_backup']
        self.purpose = source['purpose']
        self.serial_number = source['serial_number']
        self.inv_number = source['inv_number']
        self.nom_number = source['nom_number']
        self.manufactured = source['manufactured']
        self.updated = source['updated']
        self.manufacturer = source['manufacturer']
        self.model = source['model']
        self.description = source['description']
        self.order_code = source['order_code']
        self.document_id = source['document_id']
        self.get_software_list()
        self.get_communication_list()
    def to_dict(self):
        return self.__dict__
    
    def get_software_list(self):
        connection = db_connect.get_connection()
        with connection.cursor() as cursor:
            try:
                cursor.execute(f"""
                                SELECT
                                    software.id,
                                    software.title,
                                    software.version,
                                    software.description,
                                    software.license,
                                    software.checksum,
                                    software.storage_label
                                FROM
                                    device
                                    LEFT JOIN device_to_software ON device_to_software.device_id = device.id
                                    LEFT JOIN software ON device_to_software.software_id = software.id
                                WHERE
                                    device.id = {self.id}
                                    """)
                response = cursor.fetchall()
                connection.close()
                if response[0]['id'] != None:
                    self.software_list = []
                    for resp in response:
                        self.software_list.append(Software(resp))
            except Exception as e:
                print (e)

    def get_communication_list(self):
        connection = db_connect.get_connection()
        with connection.cursor() as cursor:
            try:
                cursor.execute(f"""
                                SELECT
                                    device_to_communication.address,
                                    device_to_communication.parameters,
                                    device_to_communication.note,
                                    communication.id,
                                    communication.protocol,
                                    communication.interface 
                                FROM
                                    device
                                    LEFT JOIN device_to_communication ON device_to_communication.device_id = device.id
                                    LEFT JOIN communication ON device_to_communication.communication_id = communication.id 
                                WHERE
                                    device.id = {self.id}
                                    """)
                response = cursor.fetchall()
                connection.close()
                if response[0]['id'] != None:
                    self.communication_list = []
                    for resp in response:
                        self.communication_list.append(Communication(resp))
            except Exception as e:
                print (e)

def get_device_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT d.part_id, d.serial_number, d.inv_number, d.nom_number, d.manufactured, d.last_update,
                           s.purpose_id, s.last_backup, s.title as project
                FROM
                device d
                LEFT JOIN system_to_device s ON s.device_id = d.id                           
                WHERE d.id = %s
            """, id)
            return cursor.fetchone()            
        except Exception as e:
            print(e)
            return None

def update_device(form, id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE device SET
                    part_id = %s,
                    serial_number = %s,
                    inv_number = %s,
                    nom_number = %s,
                    manufactured = %s,
                    last_update = %s
                WHERE id = %s
            """, (
                form.part_id.data,
                form.serial_number.data,
                form.inv_number.data,
                form.nom_number.data,
                form.manufactured.data,
                form.last_update.data,
                id
            ))
            connection.commit()
        except Exception as e:
            print(e)
            connection.rollback()
        finally:
            cursor.close()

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
            print(e)
            connection.rollback()
            return None
        finally:
            cursor.close()

def update_system_to_device(system_id, device_id, purpose_id, title, last_update, last_backup):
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
            print(e)
            connection.rollback()
            return False

def delete_device(device_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute(f"""
                DELETE FROM device_to_communication 
                WHERE device_id = %s
            """, device_id)
            cursor.execute(f"""
                DELETE FROM device_to_software 
                WHERE device_id = %s
            """, device_id)
            cursor.execute(f"""
                DELETE FROM device 
                WHERE id = %s
            """, device_id)
            connection.commit()
            return True
        except Exception as e:
            print(e)
            connection.rollback()
            return False

def get_reserving_system_id():
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute(f"""
                SELECT id FROM system WHERE title LIKE 'Резерв 021'
            """)
            return cursor.fetchone()['id']
        except Exception as e:
            print(e)
            return None
        
def move_device_to_reserve(device_id):
    system_id = get_reserving_system_id()
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE system_to_device SET
                    system_id = %s
                WHERE device_id = %s
            """, (system_id, device_id))
            connection.commit()
            return True
        except Exception as e:
            print(e)
            connection.rollback()
            return False

def move_device_to_system(device_id, system_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE system_to_device SET
                    system_id = %s
                WHERE device_id = %s
            """, (system_id, device_id))
            connection.commit()
            return True
        except Exception as e:
            print(e)
            connection.rollback()
            return False

def insert_into_system_to_device(system_id, device_id, purpose_id, title, last_update, last_backup):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO system_to_device
                    (system_id, device_id, purpose_id, title, last_update, last_backup)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (system_id, device_id, purpose_id, title, last_update, last_backup))
            
            connection.commit()
            return True
        except Exception as e:
            print(e)
            connection.rollback()
            return False

def get_device_communications(device_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT communication_id, address, parameters, note
                FROM device_to_communication 
                WHERE device_id = %s
            """, (device_id,))
            return cursor.fetchall()
        except Exception as e:
            print(e)
            return []

def get_device_software(device_id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT software_id, note
                FROM device_to_software 
                WHERE device_id = %s
            """, (device_id,))
            return cursor.fetchall()
        except Exception as e:
            print(e)
            return []
        
def update_device_communications(device_id, communications_data):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Удаляем старые записи
            cursor.execute("DELETE FROM device_to_communication WHERE device_id = %s", (device_id,))
            
            # Добавляем новые
            for comm in communications_data:
                cursor.execute("""
                    INSERT INTO device_to_communication 
                    (device_id, communication_id, address, parameters, note)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    device_id, 
                    comm['communication_id'], 
                    comm.get('address', ''), 
                    comm.get('parameters', ''), 
                    comm.get('note', '')
                ))
            
            connection.commit()
            return True
        except Exception as e:
            print(e)
            connection.rollback()
            return False

def update_device_software(device_id, software_data):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Удаляем старые записи
            cursor.execute("DELETE FROM device_to_software WHERE device_id = %s", (device_id,))
            
            # Добавляем новые
            for software in software_data:
                cursor.execute("""
                    INSERT INTO device_to_software 
                    (device_id, software_id, note)
                    VALUES (%s, %s, %s)
                """, (
                    device_id, 
                    software['software_id'], 
                    software.get('note', '')
                ))
            
            connection.commit()
            return True
        except Exception as e:
            print(e)
            connection.rollback()
            return False            
        
def delete_communications(device_id, communication_ids):
    if not communication_ids:
        return True
    
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            placeholders = ', '.join(['%s'] * len(communication_ids))
            cursor.execute(f"""
                DELETE FROM device_to_communication 
                WHERE device_id = %s AND communication_id IN ({placeholders})
            """, [device_id] + communication_ids)
            connection.commit()
            return True
        except Exception as e:
            print(e)
            connection.rollback()
            return False

def delete_software(device_id, software_ids):
    if not software_ids:
        return True
    
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            placeholders = ', '.join(['%s'] * len(software_ids))
            cursor.execute(f"""
                DELETE FROM device_to_software 
                WHERE device_id = %s AND software_id IN ({placeholders})
            """, [device_id] + software_ids)
            connection.commit()
            return True
        except Exception as e:
            print(e)
            connection.rollback()
            return False        