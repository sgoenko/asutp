import datetime
from flask import render_template, request
from flask import Blueprint

from flask_login import login_required

from app.models.alarm import get_alarms

alarm_bp = Blueprint('alarm', __name__)

@alarm_bp.route('/show')
@login_required
def show():
        id = request.args.get("id")
        current_date = datetime.date.today()
        alarms = get_alarms()
        match id:
            case _:
                return render_template("alarm/alarm.html", alarms=alarms, current_date = current_date)

