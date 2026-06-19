import uuid


def generate_uuid() -> str:
    return str(uuid.uuid4().hex)
