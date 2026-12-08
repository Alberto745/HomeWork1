from config import MARKET_DATA_PAUSE, MARKET_DATA_URL, MARKET_DATA_ATTEMPTS, MARKET_DATA_TIMEOUT
import httpx
from fastapi import HTTPException
from time import sleep
def retrieve_title_data(title:str) -> dict | None:
    '''

    :param title: Title identifier (example. APL for APPLE)
    :return: A dict that should contain at least (hopefully only) market price for title and the datetime at which the price was registered
    '''
    for attempt in range(1, MARKET_DATA_ATTEMPTS + 1):
        try:
            #Serve la route di Market-Data affinché funzioni
            response = httpx.get(f"{MARKET_DATA_URL}/title/values",timeout=MARKET_DATA_TIMEOUT)
            pass
        except httpx.TransportError:
            if attempt == MARKET_DATA_ATTEMPTS:
                raise HTTPException(status_code=503, detail= "Market-Data service not available")
            sleep(MARKET_DATA_PAUSE * attempt)
            continue
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()
