from getpass import getpass
from .database import initialise, connect
from .security import hash_password

def main():
    initialise()
    with connect() as db:
        exists = db.execute("SELECT 1 FROM app_user WHERE id=1").fetchone()
        if exists:
            print("MediaHub login is already configured. Use the password-change feature once available.")
            return
    while True:
        password = getpass("Create your MediaHub password (minimum 12 characters): ")
        confirm = getpass("Confirm password: ")
        if len(password) < 12:
            print("Use at least 12 characters.")
        elif password != confirm:
            print("Passwords do not match.")
        else:
            break
    with connect() as db:
        db.execute("INSERT INTO app_user (id, password_hash) VALUES (1, ?)", (hash_password(password),))
    print("MediaHub login created.")

if __name__ == "__main__":
    main()
