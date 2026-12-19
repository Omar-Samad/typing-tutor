"""Validate account input before hashing or writing to SQLite."""

import re


class InvalidField(ValueError):
    def __init__(self, field, message):
        super().__init__(message)
        self.field = field


def valid_email(email):
    local, _, domain = email.partition("@")
    labels = domain.split(".")
    return (
        email.isascii() and len(email) <= 254 and ".." not in email
        and 1 <= len(local) <= 64 and not local.startswith(".")
        and not local.endswith(".")
        and re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+", local)
        and len(labels) >= 2
        and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                for label in labels)
    )


def validate_registration(data):
    fields = ("full_name", "username", "email", "password", "confirm_password")
    if not isinstance(data, dict) or data.keys() - set(fields):
        raise InvalidField(None, "Send only the registration fields.")
    for field in fields:
        value = data.get(field)
        if not isinstance(value, str) or not value or re.search(r"[\ud800-\udfff]", value):
            raise InvalidField(field, "Enter valid text.")

    name = data["full_name"].strip()
    username = data["username"].strip()
    email = data["email"].strip()
    password = data["password"]
    if not name or len(name) > 100 or not name.isprintable():
        raise InvalidField("full_name", "Enter a name of 1 to 100 printable characters.")
    if not re.fullmatch(r"[a-zA-Z0-9_]{3,32}", username):
        raise InvalidField("username", "Use 3 to 32 English letters, digits or underscores.")
    if not email.isascii() or not valid_email(email.lower()):
        raise InvalidField("email", "Enter a valid email address.")
    if not 8 <= len(password) <= 128:
        raise InvalidField("password", "Use 8 to 128 characters.")
    if password != data["confirm_password"]:
        raise InvalidField("confirm_password", "Passwords must match.")
    return name, username.lower(), email.lower(), password
