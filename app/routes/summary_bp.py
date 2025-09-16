from flask import render_template, request
from flask import Blueprint
import json

from app.models.common import get_departments
from app.models.device import get_reserving_system_id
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
    description = request.args.get('description', '').strip()
    phone_number = request.args.get('phone_number', '').strip()
    building = request.args.get('building', '').strip()
    inv_number = request.args.get('inv_number', '').strip()
    comm_address = request.args.get('comm_address', '').strip()

    departments = get_departments()
    reserve = get_reserving_system_id()
    
    data = summary.get_summary(selected_department, description, phone_number, building, inv_number, comm_address)
    return render_template('system/summary.html', 
                           summary=data, 
                           reserve=reserve,
                           flags={'isMain':False},
                           departments=departments,
                           selected_department=selected_department,
                           description=description,
                           phone_number=phone_number,
                           building=building,
                           inv_number=inv_number,
                           comm_address=comm_address,
                           filters_hidden=filters_hidden)

@summary_bp.route("/get")
def get():
    return json.dumps(summary.get_summary(), cls=CustomEncoder, ensure_ascii=False)


