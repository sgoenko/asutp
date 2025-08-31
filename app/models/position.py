import app.utils.db_connect as db_connect

class Position:
    def __init__(self, response):
        self.id = response['id']
        self.system = response['system']
        self.department = response['department']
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
        
def get_positions_for_list(selected_department, selected_system, search_position, search_description):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = (f"""
            SELECT
                teh_pos.id,
                system.title as system,
                department.name as department,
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
            if search_position:
                query += " AND teh_pos.name LIKE %s"
                params.append(f"%{search_position}%")
            if search_description:
                query += " AND teh_pos.description LIKE %s"
                params.append(f"%{search_description}%")

            query += " ORDER BY department ASC, system ASC, position ASC "
            
            cursor.execute(query, params)
            response = cursor.fetchall()
            connection.close()
            log = []
            for resp in response:
                log.append(Position(resp))

            return log
            
        except Exception as e:
            print(e)
            return "[]"        
        
def get_position_by_id(id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            query = (f"""
            SELECT id, system_id, name, description, unit_id
            FROM
				teh_pos
            WHERE id = %s
            """)
            params = []
            params.append(id)
            
            cursor.execute(query, params)
            position = cursor.fetchone()
            connection.close()

            limits = get_limits_for_position(id)
            set_limits(position, limits)
            return position
        except Exception as e:
            print(e)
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

def get_limits_for_position(id):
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
            print(e)
            return []                

def update_position(form, id):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                UPDATE teh_pos SET
                    system_id = %s,
                    name = %s,
                    description = %s,
                    unit_id = %s
                WHERE id = %s
            """, (
                form.system_id.data,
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
        except Exception as e:
            print(e)
            connection.rollback()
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
        cursor.execute("""
                    INSERT teh_pos_limit (teh_pos_id, limit_id, value)
                    VALUES(%s, %s, %s)
                """, (
                    id, limit_id, limit_type.data
                ))

def add_position(form):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT teh_pos (system_id, name, description, unit_id)
                VALUES(%s, %s, %s, %s)
            """, (
                form.system_id.data,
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
        except Exception as e:
            print(e)
            connection.rollback()
        finally:
            cursor.close()

def delete_position(id):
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
            print(e)
            connection.rollback()
            return 0
        finally:
            cursor.close()
            connection.close()
            return 0
            
