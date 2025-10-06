from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, EqualTo, ValidationError

from ..models.user import get_by_login

class LoginForm(FlaskForm):
    login = StringField('Логин', validators=[DataRequired(), Length(min=6, max=16)], render_kw={
        'class':'form-control',
        'placeholder':'Имя входа'
    })
    password = PasswordField('Пароль', validators=[DataRequired()], render_kw={
        'class':'form-control',
        'placeholder':'Пароль'
    })
    remember = BooleanField('Запомнить меня', render_kw={
        'class':'form-check-input',
        'type':'checkbox',
        'checked':''
    })
    submit = SubmitField('Войти', render_kw={
        'class':'btn btn-outline-warning'
    })

class RegistrationForm(FlaskForm):
    login = StringField('Логин', validators=[DataRequired(), Length(min=6, max=12)], render_kw={
        'class':'form-control',
        'placeholder':'Имя входа'
    })
    password = PasswordField('Пароль', validators=[DataRequired(), Length(min=6, max=12)], render_kw={
        'class':'form-control',
        'placeholder':'Пароль'
    })
    confirm_password = PasswordField('Подтвердите пароль', validators=[DataRequired(), EqualTo('password')], render_kw={
        'class':'form-control',
        'placeholder':'Подтверждение пароля'
    })
    submit = SubmitField('Зарегистрировать', render_kw={
        'class':'btn btn-outline-warning'
    })

    def validate_login(self, login):
        user = get_by_login(login.data)
        if user:
            if user.password:
                raise ValidationError('Пользователь уже зарегистрирован в системе. Выберте другое имя входа.')   
        else:
            raise ValidationError('Пользователь не имеет прав на регистрацию. Выберте другое имя входа.')   
