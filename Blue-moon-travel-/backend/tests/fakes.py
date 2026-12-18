from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from postgrest.exceptions import APIError


class FakeQuery:
    def __init__(self, collection, operation="select", payload=None):
        self.collection = collection
        self.operation = operation
        self.payload = payload
        self.filters = []
        self.return_single = False
        self.columns = "*"
        self.sort_column = None
        self.sort_descending = False
        self.row_limit = None

    def select(self, columns="*"):
        self.columns = columns
        return self

    def insert(self, payload):
        self.operation = "insert"
        self.payload = payload
        return self

    def update(self, payload):
        self.operation = "update"
        self.payload = payload
        return self

    def eq(self, column, value):
        self.filters.append(("eq", column, value))
        return self

    def is_(self, column, value):
        self.filters.append(("is", column, value))
        return self

    def gt(self, column, value):
        self.filters.append(("gt", column, value))
        return self

    def in_(self, column, values):
        self.filters.append(("in", column, values))
        return self

    def order(self, column, desc=False):
        self.sort_column = column
        self.sort_descending = desc
        return self

    def limit(self, value):
        self.row_limit = value
        return self

    def single(self):
        self.return_single = True
        return self

    def maybe_single(self):
        self.return_single = True
        return self

    def _matches(self, row):
        for operation, column, value in self.filters:
            actual = row.get(column)
            if operation == "eq" and actual != value:
                return False
            if operation == "is" and actual is not None:
                return False
            if operation == "gt" and not actual > value:
                return False
            if operation == "in" and actual not in value:
                return False
        return True

    async def execute(self):
        rows = self.collection.rows
        if self.operation == "insert":
            payloads = self.payload if isinstance(self.payload, list) else [self.payload]
            inserted = []
            for payload in payloads:
                if self.collection.has_duplicate(payload):
                    raise APIError(
                        {
                            "message": "duplicate key",
                            "code": "23505",
                        }
                    )
                now = datetime.now(timezone.utc).isoformat()
                row = {
                    "id": str(uuid4()),
                    "created_at": now,
                    "updated_at": now,
                    **deepcopy(payload),
                }
                rows.append(row)
                inserted.append(row)
            result = inserted
        elif self.operation == "update":
            result = []
            for row in rows:
                if self._matches(row):
                    row.update(deepcopy(self.payload))
                    result.append(row)
        else:
            result = [row for row in rows if self._matches(row)]

        if self.sort_column:
            result.sort(
                key=lambda row: row.get(self.sort_column) or "",
                reverse=self.sort_descending,
            )
        if self.row_limit is not None:
            result = result[: self.row_limit]
        if self.columns != "*":
            selected_columns = [column.strip() for column in self.columns.split(",")]
            result = [
                {key: row.get(key) for key in selected_columns}
                for row in result
            ]
        if self.return_single:
            result = result[0] if result else None
        return SimpleNamespace(data=result)


class FakeCollection:
    def __init__(self, name):
        self.name = name
        self.rows = []

    def has_duplicate(self, payload):
        unique_columns = {
            "users": [("email",)],
            "sessions": [("token_hash",)],
            "bookings": [("reference",), ("user_id", "idempotency_key")],
            "payments": [("provider_reference",)],
        }.get(self.name, [])
        return any(
            any(
                all(row.get(column) == payload.get(column) for column in columns)
                for row in self.rows
            )
            for columns in unique_columns
        )


class FakeDatabase:
    def __init__(self):
        self.collections = {}

    def table(self, name):
        collection = self.collections.setdefault(name, FakeCollection(name))
        return FakeQuery(collection)
