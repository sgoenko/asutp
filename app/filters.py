def strip_trailing_zeros(value):
    """Функция фильтра для удаления незначащих нулей"""
    if value is None:
        return ''
    
    def process_single_value(val):
        try:
            num = float(val)
            s = str(num)
            return s.rstrip('0').rstrip('.') if '.' in s else s
        except (ValueError, TypeError):
            return str(val) if val is not None else ''
    
    if isinstance(value, str) and '/' in value:
        parts = [process_single_value(part.strip()) for part in value.split('/')]
        return ' / '.join(parts)
    
    return process_single_value(value)

def hide_no_value(value):
    """Функция фильтра для скрытия значений 'Нет'"""
    if value is None:
        return ''
    if value == "Нет":
        return ''
    return value
