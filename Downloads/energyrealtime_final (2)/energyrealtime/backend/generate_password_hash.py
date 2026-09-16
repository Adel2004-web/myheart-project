"""
Génère le hash bcrypt à mettre dans ADMIN_PASSWORD_HASH (.env).

Usage :
    python generate_password_hash.py "MonMotDePasse"
"""
import sys

from app.security import hash_password

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage : python generate_password_hash.py \"MonMotDePasse\"")
        sys.exit(1)

    password = sys.argv[1]
    print("\nAjoutez cette ligne dans votre .env :\n")
    print(f"ADMIN_PASSWORD_HASH={hash_password(password)}\n")
