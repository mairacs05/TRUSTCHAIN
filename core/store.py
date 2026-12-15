"""Keep recent results in memory so reports use the server's own data.

Reports are built from this store, never from JSON sent by the browser,
so nobody can download an official report with edited results. Uploaded
file contents are not kept. Everything is gone when the server stops.
"""
from collections import OrderedDict
from threading import Lock


class ResultStore:
    def __init__(self, limit=1000):
        self._items = OrderedDict()
        self._limit = limit
        self._lock = Lock()

    def add(self, result):
        with self._lock:
            self._items[result["file_id"]] = result
            while len(self._items) > self._limit:
                self._items.popitem(last=False)

    def get(self, file_id):
        with self._lock:
            return self._items.get(file_id)


results = ResultStore()
