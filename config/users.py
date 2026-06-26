from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class User:
    username: str
    password: str
    role: str = ""

    def __str__(self) -> str:
        return f"{self.username} ({self.role})" if self.role else self.username


class UserRegistry:
    """
    Load users từ JSON file hoặc từ CLI args.

    JSON format:
        {
            "admin": { "password": "secret", "role": "admin" },
            "viewer": { "password": "view123", "role": "viewer" }
        }
    """

    def __init__(self, users: list[User]) -> None:
        self._users: dict[str, User] = {u.username: u for u in users}

    # ── Factory methods ───────────────────────────────────────────────────────

    @classmethod
    def from_file(cls, path: str | Path) -> UserRegistry:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        users = [User(username=username, **info) for username, info in data.items()]
        return cls(users)

    @classmethod
    def from_cli(cls, raw_args: list[str]) -> UserRegistry:
        """
        Parse CLI --user args.
        Format: username:password  hoặc  username:password:role
        """
        users = [cls._parse(entry) for entry in raw_args]
        return cls(users)

    @staticmethod
    def _parse(entry: str) -> User:
        parts = entry.split(":")
        match parts:
            case [username, password, role]:
                return User(username=username, password=password, role=role)
            case [username, password]:
                return User(username=username, password=password)
            case _:
                raise ValueError(
                    f"Invalid --user format: '{entry}'\n"
                    f"Expected: username:password  or  username:password:role"
                )

    # ── Lookup ────────────────────────────────────────────────────────────────

    def get(self, username: str) -> User:
        user = self._users.get(username)
        if not user:
            raise KeyError(
                f"User '{username}' not found in registry.\nAvailable: {list(self._users.keys())}"
            )
        return user

    def by_role(self, role: str) -> list[User]:
        return [u for u in self._users.values() if u.role == role]

    def first_by_role(self, role: str) -> User | None:
        results = self.by_role(role)
        return results[0] if results else None

    def all(self) -> list[User]:
        return list(self._users.values())

    def __len__(self) -> int:
        return len(self._users)

    def __repr__(self) -> str:
        return f"UserRegistry({list(self._users.keys())})"
