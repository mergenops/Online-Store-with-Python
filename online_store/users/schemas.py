import marshmallow as ma

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
MIN_USERNAME_LENGTH = 4
MAX_NAME_LENGTH = 50


def check_password_strength(password: str) -> None:
    """Collect every broken rule, so the user can fix them in one go."""
    problems = []
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        problems.append(
            f"Password must be {MIN_PASSWORD_LENGTH} to {MAX_PASSWORD_LENGTH} characters long."
        )
    if not any(character.isupper() for character in password):
        problems.append("Password must contain at least one uppercase letter.")
    if not any(character.islower() for character in password):
        problems.append("Password must contain at least one lowercase letter.")
    if all(character.isalnum() or character.isspace() for character in password):
        problems.append("Password must contain at least one special character.")
    if problems:
        raise ma.ValidationError(problems)


def _name_field(description: str, min_length: int = 1) -> ma.fields.String:
    return ma.fields.String(
        required=True,
        validate=ma.validate.Length(min=min_length, max=MAX_NAME_LENGTH),
        metadata={"description": description},
    )


class RegisterSchema(ma.Schema):
    username = _name_field("Kullanıcı adı, benzersiz", MIN_USERNAME_LENGTH)
    password = ma.fields.String(
        required=True,
        load_only=True,
        validate=check_password_strength,
        metadata={
            "description": "En az 8 karakter; büyük harf, küçük harf ve özel karakter içerir"
        },
    )
    email = ma.fields.Email(required=True, metadata={"description": "E-posta adresi, benzersiz"})
    name = _name_field("Ad")
    surname = _name_field("Soyad")


class LoginSchema(ma.Schema):
    username = ma.fields.String(required=True, metadata={"description": "Kullanıcı adı"})
    password = ma.fields.String(
        required=True, load_only=True, metadata={"description": "Kullanıcının şifresi"}
    )


class UserStatusSchema(ma.Schema):
    is_active = ma.fields.Boolean(
        required=True, metadata={"description": "false gönderilirse kullanıcı giriş yapamaz"}
    )


class UserSchema(ma.Schema):
    """Public view of a user. The password hash never leaves the database."""

    id = ma.fields.String(attribute="_id", metadata={"description": "Kullanıcı kimliği"})
    username = ma.fields.String(metadata={"description": "Kullanıcı adı"})
    email = ma.fields.String(metadata={"description": "E-posta adresi"})
    name = ma.fields.String(metadata={"description": "Ad"})
    surname = ma.fields.String(metadata={"description": "Soyad"})
    role = ma.fields.String(metadata={"description": "Rol: admin veya client"})
    is_active = ma.fields.Boolean(metadata={"description": "Hesap etkin mi"})
