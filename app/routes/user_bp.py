from flask import render_template, request, flash, redirect, url_for
from flask import Blueprint
from flask_login import current_user, login_user, login_required, logout_user
import requests
from django.http import HttpResponseRedirect
from django.conf import settings

from ..forms.user_forms import LoginForm, ProfileForm, RegistrationForm
import app.models.user as developer
from ..utils.extensions import bcrypt

user_bp = Blueprint('user', __name__)

@user_bp.route('/profile', methods=['POST', 'GET'])
def profile():
    form = ProfileForm()
    if request.method == 'GET':
        user = developer.get_by_id(current_user.id)
        form.populate_from_record(user)
    if form.validate_on_submit():
        if developer.update_profile(current_user.id, form) == 1:
            flash('Изменение профиля выполнено успешно', 'success')
            return redirect(url_for('summary.show'))
        else:
            flash('Ошибка.', 'danger')
    return render_template('user/profile.html', form=form)

@user_bp.route('/register', methods=['POST', 'GET'])
def register():
    form = RegistrationForm()
    next_page = request.args.get('next')
    if form.validate_on_submit():
        hashed_password = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
        user = developer.get_by_login(form.login.data)
        if developer.set_password(user.id, hashed_password) == 1:
            flash('Регистрация успешна', 'success')
            login_user(user)
            flash('Вы успешно вошли в систему!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('summary.show'))
        else:
            flash('Ошибка регистрации.', 'danger')
    
    return render_template('user/register.html', form=form)

@user_bp.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        login = request.form.get('login')
        password = request.form.get('password')
        next_page = request.args.get('next')

        # Попытка залогиниться в Redmine. Пока не работает, поэтому следующая строка закомментирована
        # authenticate_via_redmine_api(login, password)

        user = developer.get_by_login(login)
        try:
            if user and bcrypt.check_password_hash(user.password, password):  
                login_user(user)
                flash('Вы успешно вошли в систему!', 'success')
                return redirect(next_page) if next_page else redirect(url_for('summary.show'))
            else:
                flash('Неверный логин или пароль', 'danger')
        except Exception as e:
            flash('Неверный логин или пароль', 'danger')
            return redirect(url_for('user.register', next=next_page))
        
    return render_template('user/login.html', form = form)

def authenticate_via_redmine_api(username, password):
    try:
        # Получаем API key для пользователя
        response = requests.get(
            'http://172.17.134.58:3000/users/current.json',
            auth=(username, password),
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 200:
            user_data = response.json()
            api_key = user_data['user'].get('api_key')
            print(f'Redmine API key: {api_key}')

            create_redmine_session(api_key)
            
            return True
            
    except Exception as e:
        print(f'Redmine API auth failed: {e}')
    
    return False

def create_redmine_session(api_key):
    try:
        # Используем API для создания сессии
        session = requests.Session()
       
        # Авторизуемся через API
        auth_response = session.get(
            'http://172.17.134.58:3000/users/current.json',
            headers={'X-Redmine-API-Key': api_key}
        )
        
        if auth_response.status_code == 200:
            session.get('http://172.17.134.58:3000/login')
            if not settings.configured:
                settings.configure(DEFAULT_CHARSET='utf-8') 
            redmine_response = HttpResponseRedirect('http://172.17.134.58:3000/')
            
            # Копируем куки из сессии requests в Django response
            for cookie in session.cookies:
                        redmine_response.set_cookie(
                            cookie.name,
                            cookie.value,
                            domain=cookie.domain,
                            secure=cookie.secure,
                            httponly=True,
                            expires=cookie.expires
                        )
            
            # Устанавливаем специальный флаг сессии
            redmine_response.set_cookie(
                'redmine_authenticated',
                'true',
                max_age=36000  # 10 час
            )
            return redmine_response
                        
    except Exception as e:
        print(f'Redmine session creation failed: {e}')
    
    return None

@user_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('summary.show'))