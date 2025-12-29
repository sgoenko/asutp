import app.utils.db_connect as db_connect
from ..utils.extensions import logger


class Position:
    def __init__(self, response):
        self.id = response['id']
        self.system = response['system']
        self.department = response['department']
        self.model = response['model']
        self.device_id = response['device_id']
        self.rack = response['rack']
        self.slot = response['slot']
        self.channel = response['channel']
        self.qualifier = response['qualifier']
        self.position = response['position']
        self.description = response['description']
        self.abbreviation = response['abbreviation']
        self.min = response['min']
        self.max = response['max']
        self.amin = response['amin']
        self.amax = response['amax']
        self.bmin = response['bmin']
        self.bmax = response['bmax']

    def to_dict(self):
        return self.__dict__


class EditPosition:
    def __init__(self, response):
        self.id = response['id']
        self.system_id = response['system_id']
        self.name = response['name']
        self.description = response['description']
        self.unit_id = response['unit_id']

    def to_dict(self):
        return self.__dict__


def get_list(selected_department, selected_system, selected_qualifier, search_model, search_position, search_description, page=1, per_page=100):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Основной запрос для данных
            query = (f"""
            SELECT
                teh_pos.id,
                system.title as system,
                department.name as department,
                part.model,
                device.id as device_id,
                device.rack,
                device.slot,
                teh_pos.channel,
                teh_pos_qualifier.description as qualifier,      
                teh_pos.name as position,
                teh_pos.description,
                unit.abbreviation,
                scales.scl_min AS min,
                scales.scl_max AS max,
                scales.sign_min AS amin,
                scales.sign_max AS amax,
                scales.blck_min AS bmin,
                scales.blck_max AS bmax 
            FROM
				teh_pos
				LEFT JOIN (
                    SELECT
                        teh_pos_limit.teh_pos_id AS teh_pos_id,
                        max( CASE WHEN `teh_pos_limit`.`limit_id` = 1 THEN `teh_pos_limit`.`value` END ) AS `scl_min`,
                        max( CASE WHEN `teh_pos_limit`.`limit_id` = 8 THEN `teh_pos_limit`.`value` END ) AS `scl_max`,
                        max( CASE WHEN `teh_pos_limit`.`limit_id` = 2 THEN `teh_pos_limit`.`value` END ) AS `blck_min`,
                        IF (
                            count( CASE WHEN `teh_pos_limit`.`limit_id` = 3 THEN `teh_pos_limit`.`value` END ) > 1,
                            concat(
                                min( CASE WHEN `teh_pos_limit`.`limit_id` = 3 THEN `teh_pos_limit`.`value` END ), ' / ',
                                max( CASE WHEN `teh_pos_limit`.`limit_id` = 3 THEN `teh_pos_limit`.`value` END )),
                            max( CASE WHEN `teh_pos_limit`.`limit_id` = 3 THEN `teh_pos_limit`.`value` END )
                        ) AS sign_min,
                        IF (
                            count( CASE WHEN `teh_pos_limit`.`limit_id` = 6 THEN `teh_pos_limit`.`value` END ) > 1,
                            concat(
                                min( CASE WHEN `teh_pos_limit`.`limit_id` = 6 THEN `teh_pos_limit`.`value` END ), ' / ',
                                max( CASE WHEN `teh_pos_limit`.`limit_id` = 6 THEN `teh_pos_limit`.`value` END )),
                            max( CASE WHEN `teh_pos_limit`.`limit_id` = 6 THEN `teh_pos_limit`.`value` END )
                        ) AS sign_max,
                        IF (
                            count( CASE WHEN `teh_pos_limit`.`limit_id` = 7 THEN `teh_pos_limit`.`value` END ) > 1,
                            concat(
                                min( CASE WHEN `teh_pos_limit`.`limit_id` = 7 THEN `teh_pos_limit`.`value` END ), ' / ',
                                max( CASE WHEN `teh_pos_limit`.`limit_id` = 7 THEN `teh_pos_limit`.`value` END )),
                            max( CASE WHEN `teh_pos_limit`.`limit_id` = 7 THEN `teh_pos_limit`.`value` END )
                        ) AS blck_max
                    FROM
                        teh_pos_limit 
                    GROUP BY
                        teh_pos_limit.teh_pos_id 
                    ) scales ON scales.teh_pos_id = teh_pos.id 
                LEFT JOIN unit ON teh_pos.unit_id = unit.id 
                LEFT JOIN system ON teh_pos.system_id = system.id 
                LEFT JOIN device ON teh_pos.device_id = device.id   
                LEFT JOIN teh_pos_qualifier ON teh_pos.qualifier_id = teh_pos_qualifier.id   
                LEFT JOIN part ON device.part_id = part.id   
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
            if selected_qualifier:
                query += " AND teh_pos_qualifier.id = %s"
                params.append(selected_qualifier)
            if search_model:
                query += " AND part.model LIKE %s"
                params.append(f"%{search_model}%")
            if search_position:
                query += " AND teh_pos.name LIKE %s"
                params.append(f"%{search_position}%")
            if search_description:
                query += " AND teh_pos.description LIKE %s"
                params.append(f"%{search_description}%")

            query += " ORDER BY department, system, position, model, rack, slot, channel "
            
            # Добавляем пагинацию
            query += " LIMIT %s OFFSET %s"
            offset = (page - 1) * per_page
            params.extend([per_page, offset])
            
            cursor.execute(query, params)
            response = cursor.fetchall()
            
            # Получаем общее количество записей
            count_query = """
            SELECT COUNT(*) as total
            FROM teh_pos
            LEFT JOIN unit ON teh_pos.unit_id = unit.id 
            LEFT JOIN system ON teh_pos.system_id = system.id 
            LEFT JOIN device ON teh_pos.device_id = device.id   
            LEFT JOIN teh_pos_qualifier ON teh_pos.qualifier_id = teh_pos_qualifier.id   
            LEFT JOIN part ON device.part_id = part.id   
            INNER JOIN subdep ON system.subdep_id = subdep.id
            INNER JOIN department ON subdep.department_id = department.id
            WHERE 1=1
            """
            count_params = []
            
            if selected_department:
                count_query += " AND department.id = %s"
                count_params.append(selected_department)
            if selected_system:
                count_query += " AND system.id = %s"
                count_params.append(selected_system)
            if selected_qualifier:
                count_query += " AND teh_pos_qualifier.id = %s"
                count_params.append(selected_qualifier)
            if search_position:
                count_query += " AND teh_pos.name LIKE %s"
                count_params.append(f"%{search_position}%")
            if search_model:
                count_query += " AND part.model LIKE %s"
                count_params.append(f"%{search_model}%")
            if search_description:
                count_query += " AND teh_pos.description LIKE %s"
                count_params.append(f"%{search_description}%")
                
            cursor.execute(count_query, count_params)
            total_count = cursor.fetchone()['total']
            
            connection.close()
            
            positions = []
            for resp in response:
                positions.append(Position(resp))

            return {
                'positions': positions,
                'total': total_count,
                'page': page,
                'per_page': per_page,
                'pages': (total_count + per_page - 1) // per_page  # Округление вверх
            }
            
        except Exception as e:
            logger.error(f'❌ position.get_list: {e}')
            return {
                'positions': [],
                'total': 0,
                'page': page,
                'per_page': per_page,
                'pages': 0
            }


def get_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = (f"""
            SELECT id, device_id, channel, qualifier_id, system_id, name, description, unit_id
            FROM
				teh_pos
            WHERE id = %s
            """)
            params = []
            params.append(id)
            
            cursor.execute(query, params)
            position = cursor.fetchone()
            connection.close()

            limits = get_limits(id)
            set_limits(position, limits)
            return position
        except Exception as e:
            logger.error(f'❌ position.get_by_id: {e}')
            return None 


def set_limits(response, limits):
    smin_count = 0
    smax_count = 0
    bmax_count = 0
    for limit in limits:
        if limit['limit_id'] == 1:
            response['min'] = limit['value']
        elif limit['limit_id'] == 2:
            response['bmin'] = limit['value']
        elif limit['limit_id'] == 3:
            if smin_count == 0:
                response['smin1'] = limit['value']
                smin_count = smin_count+1
            else:
                response['smin2'] = limit['value']
        elif limit['limit_id'] == 4:
            response['rmin'] = limit['value']
        elif limit['limit_id'] == 5:
            response['rmax'] = limit['value']
        elif limit['limit_id'] == 6:
            if smax_count == 0:
                response['smax1'] = limit['value']
                smax_count = smax_count+1
            else:
                response['smax2'] = limit['value']
        elif limit['limit_id'] == 7:
            if bmax_count == 0:
                response['bmax1'] = limit['value']
                bmax_count = bmax_count+1
            else:
                response['bmax2'] = limit['value']
        elif limit['limit_id'] == 8:
            response['max'] = limit['value']               


def get_limits(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = (f"""
            SELECT limit_id, value
            FROM
				teh_pos_limit
            WHERE teh_pos_id = %s
            ORDER BY limit_id ASC
            """)
            params = []
            params.append(id)
            
            cursor.execute(query, params)
            scales = cursor.fetchall()
            connection.close()
            return scales
        except Exception as e:
            logger.error(f'❌ position.get_limits: {e}')
            return []                


def update(form, id):
    if form.qualifier_id.data == 0:
        qualifier_id = None
    else:
        qualifier_id = form.qualifier_id.data

    connection = db_connect.get_connection()
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE teh_pos SET
                    system_id = %s,
                    device_id = %s,
                    channel = %s,
                    qualifier_id = %s,
                    name = %s,
                    description = %s,
                    unit_id = %s
                WHERE id = %s
            """, (
                form.system_id.data,
                form.device_id.data,
                form.channel.data,
                qualifier_id,
                form.name.data, 
                form.description.data,
                form.unit_id.data,
                id
            ))

            cursor.execute("""
                DELETE FROM teh_pos_limit WHERE teh_pos_id = %s
            """, id)

            add_limits(form, cursor, id)
            connection.commit()
            return True
        except Exception as e:
            logger.error(f'❌ position.update: {e}')
            connection.rollback()
            return False
        finally:
            cursor.close()


def add_limits(form, cursor, id):
    add_limit(form.min, id, cursor, 1)
    add_limit(form.bmin, id, cursor, 2)
    add_limit(form.smin1, id, cursor, 3)
    add_limit(form.smin2, id, cursor, 3)
    add_limit(form.rmin, id, cursor, 4)
    add_limit(form.rmax, id, cursor, 5)
    add_limit(form.smax1, id, cursor, 6)
    add_limit(form.smax2, id, cursor, 6)
    add_limit(form.bmax1, id, cursor, 7)
    add_limit(form.bmax2, id, cursor, 7)
    add_limit(form.max, id, cursor, 8)


def add_limit(limit_type, id, cursor, limit_id):
    if limit_type.data is not None:
        try:
            cursor.execute("""
                        INSERT teh_pos_limit (teh_pos_id, limit_id, value)
                        VALUES(%s, %s, %s)
                    """, (
                        id, limit_id, limit_type.data
                    ))
        except Exception as e:
            logger.error(f'❌ position.add_limit: {e}')


def add(form):
    if form.qualifier_id.data == 0:
        qualifier_id = None
    else:
        qualifier_id = form.qualifier_id.data
        
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT teh_pos (system_id, device_id, channel, qualifier_id, name, description, unit_id)
                VALUES(%s, %s, %s, %s, %s, %s, %s)
            """, (
                form.system_id.data,
                form.device_id.data,
                form.channel.data,
                qualifier_id,
                form.name.data,
                form.description.data,
                form.unit_id.data
            ))
            cursor.execute("SELECT LAST_INSERT_ID() AS id")
            id = cursor.fetchone()['id']

            cursor.execute("""
                DELETE FROM teh_pos_limit WHERE teh_pos_id = %s
            """, id)

            add_limits(form, cursor, id)
            connection.commit()
            return True
        except Exception as e:
            logger.error(f'❌ position.add: {e}')
            connection.rollback()
            return False
        finally:
            cursor.close()


def delete(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            params = []
            params.append(id)
            query = (f"DELETE FROM teh_pos WHERE id = %s")
            cursor.execute(query, params)
            query = (f"DELETE FROM teh_pos_limit WHERE teh_pos_id = %s")
            cursor.execute(query, params)
            connection.commit()
            return 1
        except Exception as e:
            logger.error(f'❌ position.delete: {e}')
            connection.rollback()
            return 0
        finally:
            cursor.close()
            connection.close()
            return 0
            
