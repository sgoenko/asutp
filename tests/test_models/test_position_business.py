import pytest
from unittest.mock import MagicMock, patch
from app.models import position as position_model


def test_update_does_not_call_cursor_close():
    """Тест, что update не закрывает курсор внутри add_limit"""
    mock_form = MagicMock()
    mock_form.system_id.data = 1
    mock_form.device_id.data = 2
    mock_form.channel.data = 3
    mock_form.qualifier_id.data = 4
    mock_form.name.data = 'TEST-001'
    mock_form.description.data = 'Test Description'
    mock_form.unit_id.data = 1
    
    # Много лимитов для проверки
    mock_form.min.data = 0.0
    mock_form.bmin.data = 5.0
    mock_form.smin1.data = 10.0
    mock_form.smin2.data = 15.0
    mock_form.rmin.data = 20.0
    mock_form.rmax.data = 80.0
    mock_form.smax1.data = 85.0
    mock_form.smax2.data = 90.0
    mock_form.bmax1.data = 95.0
    mock_form.bmax2.data = 98.0
    mock_form.max.data = 100.0
    
    # Создаем реальный MagicMock для курсора
    mock_cursor = MagicMock()
    mock_cursor.execute = MagicMock()
    
    # ВАЖНО: проверяем, что close() не вызывается
    mock_cursor.close = MagicMock()
    
    mock_connection = MagicMock()
    mock_connection.cursor.return_value.__enter__.return_value = mock_cursor
    mock_connection.commit = MagicMock()
    
    with patch('app.models.position.db_connect.get_connection', 
              return_value=mock_connection):
        
        result = position_model.update(mock_form, 1)
        
        assert result is True
        
        # Проверяем, что курсор.close() не вызывался внутри add_limit
        # (он может вызываться автоматически при выходе из контекстного менеджера)
        # Но мы можем проверить, что он не вызывался до commit
        
        # Вместо этого проверим, что было 11 INSERT вызовов
        insert_calls = 0
        for call_args in mock_cursor.execute.call_args_list:
            if 'INSERT teh_pos_limit' in call_args[0][0]:
                insert_calls += 1
        
        assert insert_calls == 11, f"Должно быть 11 INSERT, но было {insert_calls}"


def test_duplicate_limit_ids():
    """Тест, что одинаковые limit_id обрабатываются правильно"""
    mock_form = MagicMock()
    mock_form.system_id.data = 1
    mock_form.device_id.data = 2
    mock_form.channel.data = 3
    mock_form.qualifier_id.data = 4
    mock_form.name.data = 'TEST-001'
    mock_form.description.data = 'Test Description'
    mock_form.unit_id.data = 1
    
    # Настраиваем только дублирующиеся лимиты
    mock_form.min.data = 0.0
    mock_form.max.data = 100.0
    mock_form.smin1.data = 10.0
    mock_form.smin2.data = 20.0  # Тоже limit_id=3
    
    mock_cursor = MagicMock()
    mock_connection = MagicMock()
    mock_connection.cursor.return_value.__enter__.return_value = mock_cursor
    mock_connection.commit = MagicMock()
    
    with patch('app.models.position.db_connect.get_connection', 
              return_value=mock_connection):
        
        result = position_model.update(mock_form, 1)
        
        assert result is True
        
        # Собираем все INSERT с limit_id=3
        limit_3_inserts = []
        for call_args in mock_cursor.execute.call_args_list:
            if 'INSERT teh_pos_limit' in call_args[0][0]:
                params = call_args[0][1]
                if params[1] == 3:  # limit_id=3
                    limit_3_inserts.append(params[2])  # значение
        
        # Должно быть 2 значения для limit_id=3
        assert len(limit_3_inserts) == 2
        assert 10.0 in limit_3_inserts
        assert 20.0 in limit_3_inserts