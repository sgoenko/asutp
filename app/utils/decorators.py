from functools import wraps
from flask import flash, redirect, request, url_for
from flask_login import current_user


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Для доступа к этой странице необходимо войти в систему.', 'warning')
            return redirect(url_for('user.login', next=request.url))
        
        if not current_user.is_admin():
            flash('У вас недостаточно прав для доступа к этой странице.', 'danger')
            return redirect(url_for('summary.show'))
        
        return f(*args, **kwargs)
    return decorated_function


def dev_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Для доступа к этой странице необходимо войти в систему.', 'warning')
            return redirect(url_for('user.login', next=request.url))
        
        if not (current_user.is_admin() or current_user.is_dev()):
            flash('У вас недостаточно прав для доступа к этой странице.', 'danger')
            return redirect(url_for('summary.show'))
        
        return f(*args, **kwargs)
    return decorated_function