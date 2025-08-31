class Software:
    def __init__(self, response):
        self.id = response['id']
        self.title = response['title']
        self.version = response['version']
        self.description = response['description']
        self.license = response['license']
        self.checksum = response['checksum']
        self.storage_label = response['storage_label']
    def to_dict(self):
        return self.__dict__

