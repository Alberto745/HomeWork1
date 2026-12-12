import httpx
from app.config import USERS_URL, USERS_TIMEOUT, USERS_PAUSE,USERS_ATTEMPTS
from fastapi import HTTPException
from time import sleep
def check_user_exists(user:str)->bool:
        for attempt in range(1, USERS_ATTEMPTS+1):
            try:
                response = httpx.get(f"{USERS_URL}/users/{user}", timeout=USERS_TIMEOUT)
            except httpx.TransportError:
                if attempt == USERS_ATTEMPTS:
                    raise HTTPException(status_code=503, detail= "Users service not available")
                sleep(USERS_PAUSE*attempt)
                continue
            if response.status_code == 404:
                return False
            response.raise_for_status()
            return True
