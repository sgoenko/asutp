import pytest
from unittest.mock import MagicMock, patch, call
from app.models import position as position_model


class TestPositionUpdate:
    """Исправленные тесты для функции update"""
    
    @pytest.fixture
    def mock_form(self):
        """Мок для формы"""
        form = MagicMock()
        form.system_id.data = 1
        form.device_id.data = 2
        form.channel.data = 3
        form.qualifier_id.data = 4
        form.name.data = 'TEST-001'
        form.description.data = 'Test Description'
        form.unit_id.data = 1
        
        # Значения для лимитов
        form.min.data = 0.0
        form.bmin.data = 5.0
        form.smin1.data = 10.0
        form.smin2.data = 15.0
        form.rmin.data = 20.0
        form.rmax.data = 80.0
        form.smax1.data = 85.0
        form.smax2.data = 90.0
        form.bmax1.data = 95.0
        form.bmax2.data = 98.0
        form.max.data = 100.0
        
        return form
    
    def test_update_executes_correct_queries(self, mock_form):
        """Тест, что update выполняет правильные SQL запросы"""
        position_id = 1
        
        # Создаем мок курсора
        mock_cursor = MagicMock()
        mock_cursor.execute = MagicMock()
        
        # Создаем мок соединения
        mock_connection = MagicMock()
        mock_connection.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connection.commit = MagicMock()
        mock_connection.rollback = MagicMock()
        
        # Патчим db_connect.get_connection
        with patch('app.models.position.db_connect.get_connection', 
                  return_value=mock_connection):
            
            # Вызываем функцию update
            result = position_model.update(mock_form, position_id)
            
            # Проверяем результат
            assert result is True
            
            # Проверяем, что были выполнены основные запросы
            # 1. UPDATE teh_pos
            update_called = False
            for call_args in mock_cursor.execute.call_args_list:
                if 'UPDATE teh_pos SET' in call_args[0][0]:
                    update_called = True
                    # Проверяем параметры
                    params = call_args[0][1]
                    assert params == (1, 2, 3, 4, 'TEST-001', 'Test Description', 1, 1)
                    break
            
            assert update_called, "UPDATE teh_pos не был вызван"
            
            # 2. DELETE FROM teh_pos_limit
            delete_called = False
            for call_args in mock_cursor.execute.call_args_list:
                if 'DELETE FROM teh_pos_limit' in call_args[0][0]:
                    delete_called = True
                    assert call_args[0][1] == 1  # position_id
                    break
            
            assert delete_called, "DELETE FROM teh_pos_limit не был вызван"
            
            # 3. Проверяем INSERT запросы для лимитов
            insert_calls = []
            for call_args in mock_cursor.execute.call_args_list:
                if 'INSERT teh_pos_limit' in call_args[0][0]:
                    insert_calls.append(call_args[0])
            
            # Должно быть 11 INSERT запросов (по одному для каждого не-None лимита)
            assert len(insert_calls) == 11, f"Должно быть 11 INSERT, но найдено {len(insert_calls)}"
            
            # Собираем все значения по limit_id
            # Для limit_id, которые могут повторяться (3, 6, 7), сохраняем списки
            limit_values = {}
            for insert_call in insert_calls:
                params = insert_call[1]
                limit_id = params[1]  # limit_id - второй параметр
                value = params[2]     # value - третий параметр
                
                if limit_id in [3, 6, 7]:  # Лимиты, которые могут дублироваться
                    if limit_id not in limit_values:
                        limit_values[limit_id] = []
                    limit_values[limit_id].append(value)
                else:
                    limit_values[limit_id] = value
            
            # Проверяем уникальные лимиты
            assert limit_values[1] == 0.0    # min
            assert limit_values[2] == 5.0    # bmin
            assert limit_values[4] == 20.0   # rmin
            assert limit_values[5] == 80.0   # rmax
            assert limit_values[8] == 100.0  # max
            
            # Проверяем дублирующиеся лимиты
            # limit_id=3 (smin1 и smin2)
            assert 3 in limit_values
            assert isinstance(limit_values[3], list)
            assert len(limit_values[3]) == 2
            assert 10.0 in limit_values[3]  # smin1
            assert 15.0 in limit_values[3]  # smin2
            
            # limit_id=6 (smax1 и smax2)
            assert 6 in limit_values
            assert isinstance(limit_values[6], list)
            assert len(limit_values[6]) == 2
            assert 85.0 in limit_values[6]  # smax1
            assert 90.0 in limit_values[6]  # smax2
            
            # limit_id=7 (bmax1 и bmax2)
            assert 7 in limit_values
            assert isinstance(limit_values[7], list)
            assert len(limit_values[7]) == 2
            assert 95.0 in limit_values[7]  # bmax1
            assert 98.0 in limit_values[7]  # bmax2
            
            # Проверяем commit
            mock_connection.commit.assert_called_once()
    
    def test_update_with_none_limits(self):
        """Тест обновления с None значениями лимитов"""
        # Создаем форму с None лимитами
        mock_form = MagicMock()
        mock_form.system_id.data = 1
        mock_form.device_id.data = 2
        mock_form.channel.data = 3
        mock_form.qualifier_id.data = 4
        mock_form.name.data = 'TEST-001'
        mock_form.description.data = 'Test Description'
        mock_form.unit_id.data = 1
        
        # Только некоторые лимиты имеют значения
        mock_form.min.data = 0.0
        mock_form.bmin.data = None  # None
        mock_form.smin1.data = 10.0
        mock_form.smin2.data = None  # None
        mock_form.rmin.data = None   # None
        mock_form.rmax.data = 80.0
        mock_form.smax1.data = None  # None
        mock_form.smax2.data = None  # None
        mock_form.bmax1.data = 95.0
        mock_form.bmax2.data = None  # None
        mock_form.max.data = 100.0
        
        # Моки
        mock_cursor = MagicMock()
        mock_cursor.execute = MagicMock()
        mock_connection = MagicMock()
        mock_connection.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connection.commit = MagicMock()
        
        with patch('app.models.position.db_connect.get_connection', 
                  return_value=mock_connection):
            
            result = position_model.update(mock_form, 1)
            
            assert result is True
            
            # Считаем INSERT запросы
            insert_calls = []
            for call_args in mock_cursor.execute.call_args_list:
                if 'INSERT teh_pos_limit' in call_args[0][0]:
                    insert_calls.append(call_args[0])
            
            # Должно быть только 5 INSERT (для не-None значений):
            # min, smin1, rmax, bmax1, max
            assert len(insert_calls) == 5
            
            # Проверяем какие limit_id были вставлены
            inserted_limit_ids = [call[1][1] for call in insert_calls]
            assert 1 in inserted_limit_ids   # min
            assert 3 in inserted_limit_ids   # smin1
            assert 5 in inserted_limit_ids   # rmax
            assert 7 in inserted_limit_ids   # bmax1
            assert 8 in inserted_limit_ids   # max
            
            # Проверяем, что limit_id=2 (bmin) не был вставлен
            assert 2 not in inserted_limit_ids
    
    def test_update_with_none_channel(self):
        """Тест обновления с channel = None"""
        mock_form = MagicMock()
        mock_form.system_id.data = 1
        mock_form.device_id.data = 2
        mock_form.channel.data = None  # None
        mock_form.qualifier_id.data = 4
        mock_form.name.data = 'TEST-001'
        mock_form.description.data = 'Test Description'
        mock_form.unit_id.data = 1
        mock_form.min.data = 0.0
        mock_form.max.data = 100.0
        
        # Моки
        mock_cursor = MagicMock()
        mock_connection = MagicMock()
        mock_connection.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connection.commit = MagicMock()
        
        with patch('app.models.position.db_connect.get_connection', 
                  return_value=mock_connection):
            
            result = position_model.update(mock_form, 1)
            
            assert result is True
            
            # Проверяем, что channel передается как None
            update_found = False
            for call_args in mock_cursor.execute.call_args_list:
                if 'UPDATE teh_pos SET' in call_args[0][0]:
                    update_found = True
                    params = call_args[0][1]
                    # channel должен быть None (3-й параметр)
                    assert params[2] is None  # channel
                    # device_id должен остаться 2
                    assert params[1] == 2     # device_id
                    break
            
            assert update_found
    
    def test_update_database_error_rollback(self):
        """Тест rollback при ошибке базы данных"""
        mock_form = MagicMock()
        mock_form.system_id.data = 1
        mock_form.device_id.data = 2
        mock_form.channel.data = 3
        mock_form.qualifier_id.data = 4
        mock_form.name.data = 'TEST-001'
        mock_form.description.data = 'Test Description'
        mock_form.unit_id.data = 1
        mock_form.min.data = 0.0
        mock_form.max.data = 100.0
        
        # Моки с ошибкой
        mock_cursor = MagicMock()
        mock_cursor.execute.side_effect = Exception("Database error")
        mock_connection = MagicMock()
        mock_connection.cursor.return_value.__enter__.return_value = mock_cursor
        mock_connection.rollback = MagicMock()
        
        with patch('app.models.position.db_connect.get_connection', 
                  return_value=mock_connection), \
             patch('app.models.position.logger') as mock_logger:
            
            result = position_model.update(mock_form, 1)
            
            # Должен быть rollback и возвращено False
            assert result is False
            mock_connection.rollback.assert_called_once()
            mock_logger.error.assert_called_once()


class TestAddLimitFunction:
    """Тесты для функции add_limit"""
    
    def test_add_limit_with_value(self):
        """Тест add_limit с не-None значением"""
        mock_cursor = MagicMock()
        mock_cursor.execute = MagicMock()
        
        # Создаем мок поля формы
        mock_field = MagicMock()
        mock_field.data = 100.0
        
        with patch('app.models.position.logger') as mock_logger:
            position_model.add_limit(mock_field, 1, mock_cursor, 8)
            
            # Проверяем вызов INSERT
            mock_cursor.execute.assert_called_once()
            
            args = mock_cursor.execute.call_args[0]
            assert 'INSERT teh_pos_limit' in args[0]
            assert args[1] == (1, 8, 100.0)
            
            # Логгер не должен вызываться
            mock_logger.error.assert_not_called()
    
    def test_add_limit_with_none_value(self):
        """Тест add_limit с None значением"""
        mock_cursor = MagicMock()
        mock_cursor.execute = MagicMock()
        
        mock_field = MagicMock()
        mock_field.data = None  # None значение
        
        with patch('app.models.position.logger') as mock_logger:
            position_model.add_limit(mock_field, 1, mock_cursor, 1)
            
            # INSERT не должен вызываться
            mock_cursor.execute.assert_not_called()
    
    def test_add_limit_database_error(self):
        """Тест add_limit с ошибкой базы данных"""
        mock_cursor = MagicMock()
        mock_cursor.execute.side_effect = Exception("Insert error")
        
        mock_field = MagicMock()
        mock_field.data = 100.0
        
        with patch('app.models.position.logger') as mock_logger:
            position_model.add_limit(mock_field, 1, mock_cursor, 8)
            
            # Ошибка должна быть залогирована
            mock_logger.error.assert_called_once()
            error_msg = mock_logger.error.call_args[0][0]
            assert 'position.add_limit:' in error_msg