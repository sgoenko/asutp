from flask_wtf import FlaskForm
from wtforms import DateField, StringField, SubmitField
from wtforms.validators import DataRequired, Optional
from flask_wtf.file import FileField, FileAllowed

class ManualForm(FlaskForm):
    uid = StringField('UID', validators=[DataRequired()])
    title = StringField('Название', validators=[DataRequired()])
    revision = DateField('Дата утверждения', format='%Y-%m-%d', validators=[Optional()])
    expire = DateField('Срок действия', format='%Y-%m-%d', validators=[Optional()])
    order_id = StringField('Приказ', validators=[Optional()])
    checksum = StringField('Контрольная сумма', validators=[Optional()])
    file = FileField('Прикрепить DOC', validators=[
        FileAllowed(['doc', 'docx'], 'Разрешены только файлы: doc, docx')
    ])
    pdf = FileField('Прикрепить PDF', validators=[
        FileAllowed(['pdf'], 'Разрешены только файлы: pdf')
    ])
    submit = SubmitField('Сохранить')
    
    def populate_from_record(self, record):
        self.uid.data = record['uid']
        self.title.data = record['title']
        self.revision.data = record['revision']
        self.expire.data = record['expire']
        self.order_id.data = record['order_id']
        self.checksum.data = record['checksum']
