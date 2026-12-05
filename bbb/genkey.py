"""In ra một khoá mã hoá mới cho BOT_SECRET_KEY:  python -m bbb.genkey"""
from cryptography.fernet import Fernet

if __name__ == "__main__":
    print(Fernet.generate_key().decode())
