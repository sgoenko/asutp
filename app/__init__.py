import os
from flask import Flask
from flask_wtf.csrf import CSRFProtect

from .routes.fault_bp import fault_bp
from .routes.alarm_bp import alarm_bp
from .routes.device_bp import device_bp
from .routes.user_bp import user_bp
from .routes.position_bp import position_bp
from .routes.log_position_bp import log_position_bp
from .routes.application_bp import application_bp
from .routes.changelog_bp import changelog_bp
from .routes.summary_bp import summary_bp
from .routes.system_bp import system_bp
from .routes.trend_bp import trend_bp
from .routes.manual_bp import manual_bp

from .utils.extensions import login_manager
from .init.checkdb import check_db

def create_app():
        
    app = Flask(__name__)

    check_db(app)
    
    app.register_blueprint(summary_bp, url_prefix='/')
    app.register_blueprint(alarm_bp, url_prefix='/alarm')
    app.register_blueprint(system_bp, url_prefix='/system')
    app.register_blueprint(device_bp, url_prefix='/device')
    app.register_blueprint(fault_bp, url_prefix='/fault')
    app.register_blueprint(changelog_bp, url_prefix='/changelog')
    app.register_blueprint(position_bp, url_prefix='/position')
    app.register_blueprint(log_position_bp, url_prefix='/log_position')
    app.register_blueprint(trend_bp, url_prefix='/trend')
    app.register_blueprint(application_bp, url_prefix='/application')
    app.register_blueprint(user_bp, url_prefix='/user')
    app.register_blueprint(manual_bp, url_prefix='/manual')
    
    app.secret_key = '4kJ1nHICNk20fbdjDl1Z21XQBRk8WU1WsfOYUHPjsFQ'
    # Инициализация CSRF защиты
    CSRFProtect(app)

    # Настройка Flask-Login
    login_manager.init_app(app)
    login_manager.login_view = 'user.login'    
    
    @app.context_processor
    def inject_version():
        return dict(app_version=os.getenv('APP_VERSION'))

    @app.template_filter('strip_trailing_zeros')
    def strip_trailing_zeros(value):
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

    return app