from jose import jwt, JWTError
from datetime import datetime, timedelta, timezone
import time

SECRET_KEY = 'secret_key'
ALGORITHM = 'HS256'
expires_at = datetime.now(timezone.utc) + timedelta(seconds=5)
payload = {"sub": "3333333333", "name": "Artem Hs", "exp": expires_at}

encoded_jwt = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
print(encoded_jwt)

try:
    decoded_jwt = jwt.decode(encoded_jwt, SECRET_KEY, algorithms=[ALGORITHM])
    print(decoded_jwt)

    time.sleep(6)
    decoded_jwt_sleep = jwt.decode(encoded_jwt, SECRET_KEY, algorithms=[ALGORITHM])
    print(decoded_jwt_sleep)


except JWTError as e:
    print(e)

def create_token(data: dict, lifetime_seconds, scope):
    to_encode = data.copy()
    if lifetime_seconds:
        lifetime = datetime.now(timezone.utc) + timedelta(seconds=lifetime_seconds)
    else:
        lifetime = datetime.now(timezone.utc) + timedelta(seconds=5)
    to_encode.update({"iat": datetime.now(timezone.utc), "exp": lifetime, "scope": scope})
    jwt_access_token = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return jwt_access_token
