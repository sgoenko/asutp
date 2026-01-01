import pytest
from app.filters import strip_trailing_zeros

def test_strip_trailing_zeros_filter(app):
    """Тестирование фильтра удаления незначащих нулей"""
    with app.app_context():
        # Получаем фильтр из контекста приложения
        from app.filters import strip_trailing_zeros
        
        # Тест 1: Одиночные значения
        assert strip_trailing_zeros(74.0000) == "74"
        assert strip_trailing_zeros(77.5) == "77.5"
        assert strip_trailing_zeros(100.00) == "100"
        assert strip_trailing_zeros(3.14159) == "3.14159"
        assert strip_trailing_zeros(0.0) == "0"
        
        # Тест 2: Значения с разделителем '/'
        assert strip_trailing_zeros("74.0000/  77.0000") == "74 / 77"
        assert strip_trailing_zeros("12.34000  /15.5000") == "12.34 / 15.5"
        assert strip_trailing_zeros("12.000 / 13.000") == "12 / 13"
        assert strip_trailing_zeros("10.0/ 20.0") == "10 / 20"
        assert strip_trailing_zeros("5.50 /7.00") == "5.5 / 7"
        assert strip_trailing_zeros("100/200.000") == "100 / 200"
        
        # Тест 3: Крайние случаи
        assert strip_trailing_zeros(None) == ""
        assert strip_trailing_zeros("") == ""
        assert strip_trailing_zeros("текст/123.000") == "текст / 123"
        assert strip_trailing_zeros("не число") == "не число"
        
        # Тест 4: Целые числа
        assert strip_trailing_zeros(100) == "100"
        assert strip_trailing_zeros(0) == "0"
        
        # Тест 5: Использование фильтра в шаблоне (опционально)
        from flask import render_template_string
        
        template = "{{ value|strip_trailing_zeros }}"
        
        # Рендерим шаблон с разными значениями
        result = render_template_string(template, value="74.0000 / 77.0000")
        assert result == "74 / 77"
        
        result = render_template_string(template, value=12.34000)
        assert result == "12.34"

def test_strip_trailing_zeros_with_app_context(client):
    """Тест фильтра через тестовый клиент"""
    # Если у вас есть маршрут, который использует фильтр
    # response = client.get('/some-route')
    # assert b"74/77" in response.data
    pass

def test_hide_no_value_filter(app):
    """Тестирование фильтра для скрытия значений 'Нет'"""
    with app.app_context():
        # Получаем фильтр из контекста приложения
        from app.filters import hide_no_value
        
        assert hide_no_value("Нет") == ""
        assert hide_no_value("") == ""
        assert hide_no_value("точка 0") == "точка 0"
