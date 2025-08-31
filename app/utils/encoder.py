from json import JSONEncoder
from datetime import date

class CustomEncoder(JSONEncoder):
    def default(self, obj):
        if isinstance(obj, date):
            return obj.isoformat()
        return obj.__dict__