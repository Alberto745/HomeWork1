from app.config import MARKET_DATA_PAUSE, MARKET_DATA_URL, MARKET_DATA_ATTEMPTS, MARKET_DATA_TIMEOUT
import httpx
from fastapi import HTTPException
from time import sleep
from app.schemas import LastPriceOut
from app.logger import logger

def retrieve_title_price(title:str, idempotency_key:str="") -> LastPriceOut| None:
    '''

    :param title: Title identifier (example. APL for APPLE)
    :param idempotency_key: Only for logging, no actual idempotency tools required
    :return: A dict that should contain at least (hopefully only) market price for title and the datetime at which the price was registered

    '''
    for attempt in range(1, MARKET_DATA_ATTEMPTS + 1):
        try:
            logger.info(f"[{idempotency_key}] Calling Market Data for symbol: {title}")
            response= httpx.get(f"{MARKET_DATA_URL}/prices/{title}/last",timeout=MARKET_DATA_TIMEOUT)
        except httpx.TransportError as e:
            logger.warning(f"[{idempotency_key}] market-data attempt {attempt} failed: {e}")
            if attempt == MARKET_DATA_ATTEMPTS:
                logger.error(f"[{idempotency_key}] market-data attempt {attempt} failed: {e}, aborting")
                raise HTTPException(status_code=503, detail= "Market-Data service not available")
            sleep(MARKET_DATA_PAUSE * attempt)
            continue
        if response.status_code == 404:
            return None
        response.raise_for_status()
        data = LastPriceOut(**response.json())
        return data
