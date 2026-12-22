import json
def send_message(file, message): file.write(json.dumps(message,separators=(',',':')).encode()+b'\n'); file.flush()
def read_message(file):
    line=file.readline()
    if not line: return None
    value=json.loads(line)
    if not isinstance(value,dict) or 'type' not in value: raise ValueError('message must be object with type')
    return value
