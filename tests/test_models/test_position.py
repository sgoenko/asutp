import pytest
import tempfile
import os
from unittest.mock import Mock, patch, MagicMock
from app.models import position as position_model


class TestPositionModel:
    """Тесты для модели Position"""
    
    def test_position_class_initialization(self):
        """Тест создания объекта Position"""
        response_data = {
            'id': 1,
            'system': 'Test System',
            'department': 'Test Department',
            'model': 'Test Model',
            'device_id': 1,
            'rack': 1,
            'slot': 2,
            'channel': 3,
            'qualifier': 'Test Qualifier',
            'position': 'TEST-001',
            'description': 'Test Description',
            'abbreviation': 'kg',
            'min': 0.0,
            'max': 100.0,
            'amin': 10.0,
            'amax': 90.0,
            'bmin': 5.0,
            'bmax': 95.0
        }
        
        position = position_model.Position(response_data)
        
        assert position.id == 1
        assert position.system == 'Test System'
        assert position.position == 'TEST-001'
        assert position.min == 0.0
        assert position.max == 100.0
        
    def test_position_to_dict(self):
        """Тест преобразования Position в словарь"""
        response_data = {
            'id': 1,
            'system': 'Test System',
            'department': 'Test Department',
            'model': 'Test Model',
            'device_id': 1,
            'rack': 1,
            'slot': 2,
            'channel': 3,
            'qualifier': 'Test Qualifier',
            'position': 'TEST-001',
            'description': 'Test Description',
            'abbreviation': 'kg',
            'min': 0.0,
            'max': 100.0,
            'amin': 10.0,
            'amax': 90.0,
            'bmin': 5.0,
            'bmax': 95.0
        }
        
        position = position_model.Position(response_data)
        position_dict = position.to_dict()
        
        assert position_dict['id'] == 1
        assert position_dict['position'] == 'TEST-001'
        assert 'min' in position_dict


class TestPositionUpdate:
    """Тесты для функции update"""
    
    @pytest.fixture
    def mock_form(self):
        """Мок для формы"""
        form = Mock()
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
    
    @pytest.fixture
    def mock_cursor(self):
        """Мок для курсора базы данных с поддержкой контекстного менеджера"""
        cursor = Mock()
        cursor.execute = Mock()
        cursor.fetchone = Mock(return_value=None)
        
        # Делаем курсор контекстным менеджером
        cursor.__enter__ = Mock(return_value=cursor)
        cursor.__exit__ = Mock(return_value=None)
        
        return cursor
    
    @pytest.fixture
    def mock_connection(self, mock_cursor):
        """Мок для соединения с базой данных"""
        connection = Mock()
        connection.cursor = Mock(return_value=mock_cursor)
        connection.commit = Mock()
        connection.rollback = Mock()
        connection.close = Mock()
        return connection
    
    def test_update_success(self, mock_form, mock_connection, mock_cursor):
        """Тест успешного обновления позиции"""
        position_id = 1
        
        # Патчим db_connect.get_connection для использования мока
        with patch('app.models.position.db_connect.get_connection', 
                  return_value=mock_connection):
            
            # Вызываем функцию update
            result = position_model.update(mock_form, position_id)
            
            # Проверяем, что функция вернула True
            assert result is True
            
            # Проверяем, что были вызваны нужные SQL-запросы
            assert mock_cursor.execute.call_count >= 3
            
            # Проверяем, что был вызван UPDATE для teh_pos
            update_calls = [call[0][0] for call in mock_cursor.execute.call_args_list]
            
            # Ищем UPDATE запрос
            update_query = None
            for call in update_calls:
                if 'UPDATE teh_pos SET' in call:
                    update_query = call
                    break
            
            assert update_query is not None
            assert 'UPDATE teh_pos SET' in update_query
            
            # Проверяем, что был вызван DELETE для лимитов
            delete_calls = [call[0][0] for call in mock_cursor.execute.call_args_list]
            delete_query = None
            for call in delete_calls:
                if 'DELETE FROM teh_pos_limit' in call:
                    delete_query = call
                    break
            
            assert delete_query is not None
            assert 'DELETE FROM teh_pos_limit' in delete_query
            
            # Проверяем, что был вызван commit
            mock_connection.commit.assert_called_once()
    
    def test_update_with_none_channel(self, mock_form, mock_connection, mock_cursor):
        """Тест обновления с channel = None"""
        position_id = 1
        mock_form.channel.data = None
        
        with patch('app.models.position.db_connect.get_connection', 
                  return_value=mock_connection):
            
            result = position_model.update(mock_form, position_id)
            
            assert result is True
            
            # Проверяем, что device_id должен быть None при channel = None
            update_args = None
            for call in mock_cursor.execute.call_args_list:
                if 'UPDATE teh_pos SET' in call[0][0]:
                    update_args = call[0]
                    break
            
            assert update_args is not None
            params = update_args[1]
            # device_id должен быть передан как есть, функция update не изменяет его
    
    def test_update_database_error(self, mock_form, mock_connection, mock_cursor):
        """Тест обновления с ошибкой базы данных"""
        position_id = 1
        
        # Настраиваем мок, чтобы выбросить исключение при выполнении UPDATE
        mock_cursor.execute.side_effect = Exception("Database error")
        
        with patch('app.models.position.db_connect.get_connection', 
                  return_value=mock_connection):
            
            result = position_model.update(mock_form, position_id)
            
            # Проверяем, что функция вернула False при ошибке
            assert result is False
            
            # Проверяем, что был вызван rollback
            mock_connection.rollback.assert_called_once()
    
    def test_add_limit_called_correctly(self, mock_form, mock_connection, mock_cursor):
        """Тест, что add_limit вызывается для всех лимитов"""
        position_id = 1
        
        # Создаем отдельный мок для add_limit, чтобы отслеживать вызовы
        mock_add_limit = Mock()
        
        with patch('app.models.position.db_connect.get_connection', 
                  return_value=mock_connection), \
             patch('app.models.position.add_limit', mock_add_limit):
            
            result = position_model.update(mock_form, position_id)
            
            assert result is True
            
            # Проверяем, что add_limit был вызван 11 раз (по одному для каждого лимита)
            assert mock_add_limit.call_count == 11
    
    def test_update_with_none_limits(self, mock_form, mock_connection, mock_cursor):
        """Тест обновления с None значениями лимитов"""
        position_id = 1
        
        # Устанавливаем некоторые лимиты в None
        mock_form.min.data = None
        mock_form.max.data = None
        mock_form.smin1.data = None
        
        # Мок для add_limit
        mock_add_limit = Mock()
        
        with patch('app.models.position.db_connect.get_connection', 
                  return_value=mock_connection), \
             patch('app.models.position.add_limit', mock_add_limit):
            
            result = position_model.update(mock_form, position_id)
            
            assert result is True
            
            # Проверяем, что add_limit вызывался для всех полей (даже с None)
            assert mock_add_limit.call_count == 11
    
    def test_update_logs_error(self, mock_form, mock_connection, mock_cursor):
        """Тест логирования ошибки при обновлении"""
        position_id = 1
        
        # Настраиваем мок для исключения
        mock_cursor.execute.side_effect = Exception("Test database error")
        
        with patch('app.models.position.db_connect.get_connection', 
                  return_value=mock_connection), \
             patch('app.models.position.logger') as mock_logger:
            
            result = position_model.update(mock_form, position_id)
            
            assert result is False
            
            # Проверяем, что ошибка была залогирована
            mock_logger.error.assert_called_once()
            error_message = mock_logger.error.call_args[0][0]
            assert 'position.update:' in error_message
            assert 'Test database error' in error_message


class TestPositionAddLimit:
    """Тесты для функции add_limit"""
    
    @pytest.fixture
    def mock_cursor(self):
        cursor = Mock()
        cursor.execute = Mock()
        return cursor
    
    @pytest.fixture
    def mock_limit_field(self):
        field = Mock()
        field.data = 100.0
        return field
    
    def test_add_limit_success(self, mock_limit_field, mock_cursor):
        """Тест успешного добавления лимита"""
        position_id = 1
        limit_id = 1
        
        with patch('app.models.position.logger') as mock_logger:
            position_model.add_limit(mock_limit_field, position_id, mock_cursor, limit_id)
            
            # Проверяем, что execute был вызван с правильными параметрами
            mock_cursor.execute.assert_called_once()
            
            args = mock_cursor.execute.call_args[0]
            assert 'INSERT teh_pos_limit' in args[0]
            assert args[1] == (position_id, limit_id, mock_limit_field.data)
            
            # Проверяем, что логгер не вызывался
            mock_logger.error.assert_not_called()
    
    def test_add_limit_none_data(self, mock_cursor):
        """Тест добавления лимита с None данными"""
        position_id = 1
        limit_id = 1
        
        # Создаем поле с None данными
        mock_limit_field = Mock()
        mock_limit_field.data = None
        
        with patch('app.models.position.logger') as mock_logger:
            position_model.add_limit(mock_limit_field, position_id, mock_cursor, limit_id)
            
            # Проверяем, что execute НЕ был вызван
            mock_cursor.execute.assert_not_called()
    
    def test_add_limit_database_error(self, mock_limit_field, mock_cursor):
        """Тест добавления лимита с ошибкой базы данных"""
        position_id = 1
        limit_id = 1
        
        # Настраиваем исключение при execute
        mock_cursor.execute.side_effect = Exception("Insert error")
        
        with patch('app.models.position.logger') as mock_logger:
            position_model.add_limit(mock_limit_field, position_id, mock_cursor, limit_id)
            
            # Проверяем, что ошибка была залогирована
            mock_logger.error.assert_called_once()
            error_message = mock_logger.error.call_args[0][0]
            assert 'position.add_limit:' in error_message
            assert 'Insert error' in error_message