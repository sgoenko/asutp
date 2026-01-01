import pytest
from unittest.mock import MagicMock, patch
from app.models import position as position_model


def test_add_limit_closes_cursor_bug():
    """Тест, который обнаруживает баг с закрытием курсора в add_limit"""
    # Создаем мок курсора, который запоминает, был ли он закрыт
    cursor_closed = []
    
    class MockCursor:
        def __init__(self):
            self.execute_call_count = 0
            self.close_call_count = 0
        
        def execute(self, sql, params=None):
            self.execute_call_count += 1
            # Если курсор уже закрыт, это вызовет ошибку
            if self.close_call_count > 0:
                raise Exception("Cannot execute on closed cursor")
            return None
        
        def close(self):
            self.close_call_count += 1
            cursor_closed.append(True)
    
    # Тестируем add_limit напрямую
    mock_cursor = MockCursor()
    mock_field = MagicMock()
    mock_field.data = 100.0
    
    # Вызываем add_limit первый раз
    position_model.add_limit(mock_field, 1, mock_cursor, 1)
    
    # Проверяем, что execute был вызван
    assert mock_cursor.execute_call_count == 1
    assert mock_cursor.close_call_count == 0
    
    # Пробуем вызвать add_limit второй раз с тем же курсором
    # Это должно вызвать ошибку, т.к. курсор уже закрыт
    try:
        position_model.add_limit(mock_field, 1, mock_cursor, 2)
        # Если сюда попали, значит баг не обнаружен
        assert False, "Должна была быть ошибка 'Cannot execute on closed cursor'"
    except Exception as e:
        assert "Cannot execute on closed cursor" in str(e)


def test_update_fails_due_to_cursor_close():
    """Тест, что update не работает из-за закрытия курсора в add_limit"""
    mock_form = MagicMock()
    mock_form.system_id.data = 1
    mock_form.device_id.data = 2
    mock_form.channel.data = 3
    mock_form.qualifier_id.data = 4
    mock_form.name.data = 'TEST-001'
    mock_form.description.data = 'Test Description'
    mock_form.unit_id.data = 1
    
    # Все лимиты имеют значения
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
    
    # Создаем мок курсора, который отслеживает закрытие
    execute_calls = []
    close_calls = []
    
    mock_cursor = MagicMock()
    
    def mock_execute(sql, params=None):
        execute_calls.append((sql, params))
        # Если курсор был закрыт, вызываем ошибку
        if len(close_calls) > 0:
            raise Exception("Cursor was closed after call #" + str(len(close_calls)))
        return None
    
    def mock_close():
        close_calls.append(True)
    
    mock_cursor.execute.side_effect = mock_execute
    mock_cursor.close.side_effect = mock_close
    
    mock_connection = MagicMock()
    mock_connection.cursor.return_value.__enter__.return_value = mock_cursor
    
    with patch('app.models.position.db_connect.get_connection', 
              return_value=mock_connection):
        
        # При текущей реализации с cursor.close() в add_limit
        # update должен упасть после первого лимита
        try:
            result = position_model.update(mock_form, 1)
            # Если мы здесь, значит курсор не закрывается в add_limit
            # или тест не обнаружил проблему
            print(f"Result: {result}")
            print(f"Execute calls: {len(execute_calls)}")
            print(f"Close calls: {len(close_calls)}")
            
            # Если курсор закрывается в add_limit, будет только 1 INSERT
            # UPDATE + DELETE + 1 INSERT = 3 вызова
            if len(execute_calls) <= 3:
                print("ВНИМАНИЕ: Возможно, курсор закрывается слишком рано в add_limit!")
                
        except Exception as e:
            print(f"Ошибка при update (ожидается если cursor.close() в add_limit): {e}")
            # Это ожидаемо при наличии бага
            assert "Cursor was closed" in str(e)


def test_add_limit_proper_behavior():
    """Тест правильного поведения add_limit (без закрытия курсора)"""
    # Этот тест показывает, как ДОЛЖНА работать функция
    mock_cursor = MagicMock()
    mock_cursor.execute = MagicMock()
    mock_cursor.close = MagicMock()  # Но close не должен вызываться внутри add_limit!
    
    mock_field = MagicMock()
    mock_field.data = 100.0
    
    # Вызываем add_limit
    position_model.add_limit(mock_field, 1, mock_cursor, 1)
    
    # Проверяем, что execute был вызван
    mock_cursor.execute.assert_called_once()
    
    # Проверяем, что close НЕ был вызван
    # ВАЖНО: close не должен вызываться внутри add_limit!
    mock_cursor.close.assert_not_called()
    
    # Теперь можем вызвать add_limit еще раз с тем же курсором
    mock_field2 = MagicMock()
    mock_field2.data = 200.0
    position_model.add_limit(mock_field2, 1, mock_cursor, 2)
    
    # Проверяем, что execute был вызван дважды
    assert mock_cursor.execute.call_count == 2
    # И close все еще не вызывался
    mock_cursor.close.assert_not_called()