from time import sleep

import httpx

from app.config import PORTFOLIO_ATTEMPTS, PORTFOLIO_PAUSE, PORTFOLIO_TIMEOUT, PORTFOLIO_URL
from app.logger import logger


def delete_portfolio(email: str, request_id: str) -> bool:
    '''
    Chiede a portfolio di cancellare il portafoglio dell'utente.
    La chiamata è idempotente (cancellare due volte lascia lo stesso stato), quindi si può ritentare.
    :param email: l'utente di cui cancellare il portafoglio
    :param request_id: il request id da propagare a portfolio, per seguire la richiesta nei log
    :return: True se il portafoglio non c'è più (cancellato ora, o non esisteva); False se portfolio non risponde
    '''
    for attempt in range(1, PORTFOLIO_ATTEMPTS + 1):
        try:
            response = httpx.delete(
                f"{PORTFOLIO_URL}/portfolio/{email}",
                headers={"X-Request-ID": request_id},
                timeout=PORTFOLIO_TIMEOUT,
            )
            if response.status_code in (204, 404):
                return True
            logger.warning(f"[{request_id}] portfolio attempt {attempt} answered {response.status_code}")
        except httpx.TransportError as e:
            logger.warning(f"[{request_id}] portfolio attempt {attempt} failed: {e}")
        if attempt < PORTFOLIO_ATTEMPTS:
            sleep(PORTFOLIO_PAUSE * attempt)
    return False
