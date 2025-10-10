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
        
def get_list(selected_department, selected_system, search_position, search_description, page=1, per_page=100):
    connection = db_connect.get_connection()
    with connection.cursor() as cursor:
        try:
            # Основной запрос для данных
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
            if search_position:
                count_query += " AND teh_pos.name LIKE %s"
                count_params.append(f"%{search_position}%")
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
            print(e)
            return {
                'positions': [],
                'total': 0,
                'page': page,
                'per_page': per_page,
                'pages': 0
            }

# Остальной код остается без изменений...