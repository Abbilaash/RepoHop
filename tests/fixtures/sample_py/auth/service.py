import os

def verify_token(token):
    secret = os.getenv("JWT_SECRET")
    return bool(token and secret)
