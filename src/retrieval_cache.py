"""Bounded process-local reuse of immutable retrieval work."""

from collections import OrderedDict
from copy import deepcopy
from threading import Lock


class RetrievalCache:
    def __init__(self, limit):
        self.limit = limit
        self.entries = OrderedDict()
        self.lock = Lock()

    def get(self, key, compute):
        with self.lock:
            if key in self.entries:
                self.entries.move_to_end(key)
                return deepcopy(self.entries[key])
        value = compute()
        with self.lock:
            self.entries[key] = deepcopy(value)
            self.entries.move_to_end(key)
            while len(self.entries) > self.limit:
                self.entries.popitem(last=False)
        return deepcopy(value)
