from flask import render_template, request
from flask import Blueprint
import json

from app.models.common import get_departments
import app.models.summary as summary
from ..utils.encoder import CustomEncoder

summary_bp = Blueprint('summary', __name__)

@summary_bp.route('/')
@summary_bp.route('/show')
def show():
    # Получаем параметр скрытия фильтров
    filters_hidden = request.args.get('filters_hidden', '0') == '1'

    # Получаем параметры фильтрации
    selected_department = request.args.get('department', type=int)
    search_query = request.args.get('search', '').strip()

    departments = get_departments()

    data = summary.get_summary(selected_department, search_query)
    return render_template('system/summary.html', 
                           summary=data, 
                           flags={'isMain':False},
                           departments=departments,
                           selected_department=selected_department,
                           search_query=search_query,
                           filters_hidden=filters_hidden)

@summary_bp.route("/get")
def get():
    return json.dumps(summary.get_summary(), cls=CustomEncoder, ensure_ascii=False)


