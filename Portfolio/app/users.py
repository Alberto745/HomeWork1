import httpx
from app.config import USERS_URL, USERS_TIMEOUT, USERS_PAUSE,USERS_ATTEMPTS
from fastapi import HTTPException
from time import sleep
from app.logger import logger
def check_user_exists(user:str, idempotency_key:str)->bool:
        for attempt in range(1, USERS_ATTEMPTS+1):
            try:
                logger.info(f"[{idempotency_key}] Calling Users for user: {user}")
                response = httpx.get(f"{USERS_URL}/users/{user}", timeout=USERS_TIMEOUT)
            except httpx.TransportError as e:
                logger.warning(f"[{idempotency_key}] Users attempt {attempt} failed: {e}")
                if attempt == USERS_ATTEMPTS:
                    logger.error(f"[{idempotency_key}] Users attempt {attempt} failed: {e}, aborting")
                    raise HTTPException(status_code=503, detail= "Users service not available")
                sleep(USERS_PAUSE*attempt)
                continue
            if response.status_code == 404:
                return False
            response.raise_for_status()
            return True
