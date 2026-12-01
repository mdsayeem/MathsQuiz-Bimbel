import getpass

from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import User, UserRole


def read_non_empty_value(prompt: str) -> str:
    while True:
        value = input(prompt).strip()

        if value:
            return value

        print("Nilai ini wajib diisi.")


def read_password() -> str:
    while True:
        password = getpass.getpass(
            "Password Admin: ",
        )

        if len(password) < 8:
            print(
                "Password harus memiliki minimal 8 karakter."
            )
            continue

        confirmation = getpass.getpass(
            "Ulangi password: ",
        )

        if password != confirmation:
            print("Password tidak sama. Coba lagi.")
            continue

        return password


def create_admin() -> None:
    name = read_non_empty_value(
        "Nama Admin: ",
    )

    email = read_non_empty_value(
        "Email Admin: ",
    ).lower()

    password = read_password()

    with SessionLocal() as database:
        existing_user = database.scalar(
            select(User).where(
                func.lower(User.email) == email,
            )
        )

        if existing_user is not None:
            print(
                f"User dengan email {email} sudah ada."
            )
            return

        admin = User(
            name=name,
            email=email,
            password_hash=hash_password(password),
            role=UserRole.ADMIN,
            is_active=True,
        )

        database.add(admin)
        database.commit()
        database.refresh(admin)

        print()
        print("Admin berhasil dibuat.")
        print(f"ID: {admin.id}")
        print(f"Nama: {admin.name}")
        print(f"Email: {admin.email}")


if __name__ == "__main__":
    create_admin()