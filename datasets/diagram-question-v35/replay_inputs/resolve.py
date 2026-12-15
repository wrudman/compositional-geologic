"""Resolve archived JSON inputs for one selected record in a relocated dataset."""
from pathlib import Path
from copy import deepcopy
import hashlib
import json


class ReplayInputs:
    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.index = json.loads((self.folder / 'index.json').read_text())

    def resolve(self, item):
        result = deepcopy(item)
        for field, relative_path in self.index.get(item['item_id'], {}).items():
            path = self.folder / relative_path
            if hashlib.sha256(path.read_bytes()).hexdigest() != path.stem:
                raise ValueError(f'Incorrect replay input hash for {field}')
            parent = result
            for key in field.split('/')[:-1]:
                parent = parent[int(key)] if isinstance(parent, list) else parent[key]
            last = field.split('/')[-1]
            parent[int(last) if isinstance(parent, list) else last] = str(path)
        return result
