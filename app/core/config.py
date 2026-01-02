class MockDoc:
    def __init__(self, id, data):
        self.id = id
        self._data = data
        self.reference = self

    def to_dict(self):
        return self._data

    async def update(self, data):
        print(f"Mock update doc {self.id}: {data}")
        self._data.update(data)

class MockCollection:
    def __init__(self, name):
        self.name = name

    async def get(self):
        # Return list of MockDoc
        print(f"Mock get collection {self.name}")
        return []

    async def stream(self):
        # Async generator yielding MockDoc
        print(f"Mock stream collection {self.name}")
        if False: yield None

class MockDB:
    def collection(self, name):
        return MockCollection(name)

_db_instance = MockDB()

def get_db():
    return _db_instance

class Settings:
    CAMPAIGN_CONTENT_PATH = "campaign_content.json"
