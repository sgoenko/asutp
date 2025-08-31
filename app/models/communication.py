class Communication:
    def __init__(self, response):
        self.id = response['id']
        self.address = response['address']
        self.parameters = response['parameters']
        self.note = response['note']
        self.protocol = response['protocol']
        self.interface = response['interface']
    def to_dict(self):
        return self.__dict__
   
