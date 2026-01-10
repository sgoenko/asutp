from flask import render_template, request, flash, redirect, url_for
from flask import Blueprint
from flask_login import current_user, login_user, login_required, logout_user

from ..forms.user_forms import LoginForm, ProfileForm, RegistrationForm, UserManagementForm
import app.models.user as developer
from ..utils.extensions import bcrypt
from ..utils.decorators import admin_required

user_bp = Blueprint('user', __name__)


@user_bp.route('/profile', methods=['POST', 'GET'])
@login_required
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

        user = developer.get_by_login(login)
        try:
            if user and bcrypt.check_password_hash(user.password, password):  
                login_user(user)
                flash('Вы успешно вошли в систему!', 'success')
                
                if user.is_admin():
                    flash(f'Вы вошли как администратор', 'info')
                else:
                    flash(f'Вы вошли как разработчик', 'info')
                    
                return redirect(next_page) if next_page else redirect(url_for('summary.show'))
            else:
                flash('Неверный логин или пароль', 'danger')
        except Exception as e:
            flash('Неверный логин или пароль', 'danger')
            return redirect(url_for('user.register', next=next_page))
        
    return render_template('user/login.html', form = form)


@user_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('summary.show'))


@user_bp.route('/admin/users', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_users():
    form = UserManagementForm()
    
    all_users = developer.get_all()
    form.user_id.choices = [(user['id'], f"{user['name']} ({user['login']})") for user in all_users]
    
    if request.method == 'GET' and all_users:
        form.populate_from_user(all_users[0])

    if form.validate_on_submit():
        user_id = form.user_id.data
        role = form.role.data
        schedule_id = form.schedule_id.data
        shift_id = form.shift_id.data
        
        if developer.update(user_id, role, schedule_id, shift_id):
            flash(f'Данные  пользователя успешно изменены', 'success')
        else:
            flash('Ошибка при изменении данных', 'danger')
        
        return redirect(url_for('user.manage_users'))
    
    return render_template('user/manage_users.html', 
                         form=form, 
                         users=all_users, 
                         current_user_id=current_user.id)


@user_bp.context_processor
def inject_user_role():
    return dict(
        is_admin=current_user.is_admin() if current_user.is_authenticated else False,
        is_dev=current_user.is_dev() if current_user.is_authenticated else False,
        user_role=current_user.role if current_user.is_authenticated else None
    )