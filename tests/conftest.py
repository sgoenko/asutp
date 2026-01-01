import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch
import sys

ROOT_DIR  = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import create_app

@pytest.fixture
def app():
    app = create_app()
    app.config.update({
        'TESTING': True,
        'SECRET_KEY': 'test-secret-key',
        'WTF_CSRF_ENABLED': False,
    })
    yield app

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def runner(app):
    return app.test_cli_runner()

@pytest.fixture(scope='session', autouse=True)
def setup_test_environment():
    """Настройка тестового окружения"""
    # Создаем временный файл .env для тестов
    env_content = """# Test environment variables
DB_HOST=localhost
DB_PORT=3306
DB_USER=test_user
DB_PASSWORD=test_password
DB_NAME=test_asutp
TESTING=True
"""
    
    env_path = ROOT_DIR / '.env.test'
    env_path.write_text(env_content)
    
    yield
    
    # Удаляем временный файл после тестов
    if env_path.exists():
        env_path.unlink()

@pytest.fixture
def mock_db_connection():
    """Мок для соединения с базой данных"""
    with patch('app.models.position.db_connect.get_connection') as mock_get_conn:
        mock_conn = Mock()
        mock_cursor = Mock()
        
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_get_conn.return_value = mock_conn
        
        yield mock_conn, mock_cursor

@pytest.fixture
def test_position_data():
    """Тестовые данные для позиции"""
    return {
        'id': 1,
        'system_id': 1,
        'device_id': 2,
        'channel': 3,
        'qualifier_id': 4,
        'name': 'TEST-001',
        'description': 'Test Position',
        'unit_id': 1,
        'min': 0.0,
        'max': 100.0
    }

@pytest.fixture
def test_position_response():
    """Тестовый ответ для создания объекта Position"""
    return {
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