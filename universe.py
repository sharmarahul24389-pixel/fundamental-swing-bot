"""
universe.py — Large-cap profitable US stock universe.

Primary source: S&P 500 fetched dynamically from Wikipedia at startup
               (uses a browser User-Agent to avoid 403 blocks).
Fallback:      Hardcoded list of current S&P 500 components (Aug 2026).

All S&P 500 members are:
  - Large cap (market cap > $14B for index inclusion)
  - Profitable (positive GAAP earnings required)
  - US-listed
"""

import logging

logger = logging.getLogger(__name__)

# ── Hardcoded S&P 500 fallback (cleaned Aug 2026) ────────────────────────────
# Removed: acquired/delisted/bankrupt tickers (SIVB, FRC, K, HES, PXD, MRO,
#   DFS, ANTM→ELV, ABC→COR, JNPR, WBA, JWN, DEN, GPS, SGEN, PKI→RVTY, etc.)
# Corrected: CINTAS→CTAS, IQVIA→IQV, L3H→LHX, DARDEN→DRI, ANTM→ELV, HYH→H
_SP500_FALLBACK = [
    # Technology
    "AAPL","MSFT","NVDA","AVGO","ORCL","CRM","AMD","QCOM","TXN","INTU",
    "AMAT","ADI","LRCX","KLAC","SNPS","CDNS","MCHP","NXPI","TEL","STX",
    "WDC","KEYS","ANSS","CTSH","AKAM","HPQ","HPE","NTAP","CDW",
    "IT","EPAM","GDDY","LDOS","DXC","SWKS","QRVO","TDY","GLW","JKHY",
    "FFIV","PTC","TYL","GEN","CSCO","IBM","ACN","FIS","FISV","PYPL",
    "CRWD","PANW","NOW","SNOW","DDOG","ZS","MDB","NET","OKTA","FTNT",
    # Communication Services
    "GOOGL","GOOG","META","NFLX","DIS","VZ","T","CHTR","CMCSA","TMUS",
    "PARA","WBD","OMC","NWSA","NWS","LYV","EA","TTWO","MTCH",
    "FOXA","FOX","SPOT",
    # Consumer Discretionary
    "AMZN","TSLA","HD","MCD","NKE","LOW","TJX","BKNG","SBUX","TGT",
    "CMG","ORLY","AZO","ROST","DHI","LEN","PHM","GM","F","APTV",
    "BWA","LEA","MHK","NVR","TOL","PVH","HAS","MAT","BBWI","TPR",
    "RL","VFC","M","KSS","ULTA","ETSY","EBAY","EXPE",
    "MAR","HLT","H","RCL","CCL","NCLH","MGM","WYNN","LVS","CZR",
    "YUM","DPZ","QSR","DRI","CAKE",
    # Consumer Staples
    "WMT","COST","PG","KO","PEP","PM","MO","MDLZ","CL","KHC",
    "GIS","KLG","CPB","HRL","SJM","MKC","CHD","CLX","EL","COTY",
    "TSN","CAG","ADM","BG","SYY","USFD","KR","ACI","CVS",
    # Energy
    "XOM","CVX","COP","EOG","SLB","PSX","VLO","MPC","OXY",
    "DVN","FANG","APA","HAL","BKR","EQT","RRC",
    "AR","SM","OVV","KMI","WMB","OKE","LNG","ET","EPD","TRP",
    # Financials
    "JPM","BAC","WFC","GS","MS","C","BLK","SCHW","AXP","V","MA",
    "COF","SYF","AIG","MET","PRU","AFL","ALL","PGR","CB",
    "TRV","HIG","UNM","LNC","CNA","CINF","FNF","ICE","CME","CBOE",
    "NDAQ","SPGI","MCO","MSCI","FDS","BR","SEIC","AMG","IVZ",
    "BEN","TROW","STT","BK","USB","PNC","TFC","RF","CFG","HBAN",
    "MTB","KEY","ZION","FHN","WAL","WTFC",
    "KKR","BX","APO","ARES","BAM",
    # Healthcare
    "UNH","JNJ","LLY","ABT","TMO","DHR","MDT","ISRG","BMY","ABBV",
    "MRK","AMGN","GILD","REGN","VRTX","BIIB","IDXX","EW","BSX","SYK",
    "ZBH","BDX","BAX","HSIC","MLAB","GEHC","DXCM","PODD","NVCR",
    "INCY","RARE","ALNY","JAZZ","NBIX","IONS","BMRN",
    "HCA","CNC","ELV","CI","HUM","MOH","DVA","CVS","MCK",
    "COR","CAH","PRGO","RVTY","WAT","IQV","CRL","HOLX","PDCO",
    # Industrials
    "GE","GEV","CAT","HON","UNP","UPS","RTX","DE","LMT","BA","NOC",
    "GD","LHX","TDG","HEI","AXON","DRS","LDOS","SAIC","CACI",
    "EMR","ETN","PH","ITW","ROK","XYL","AME","ROP","IEX","GNRC",
    "AOS","IR","JCI","TT","LII","WMS","CARR","OTIS","FAST","GWW",
    "SNA","SWK","PNR","NDSN","FTV","MAS","ZWS","ALLE",
    "URI","RSG","WM","CSGP","VRSK","ADP",
    "PAYX","R","CTAS","KNX","CHRW","EXPD","XPO","ODFL",
    "SAIA","JBHT","NSC","CSX","CP","CNI","WAB","TRN","GATX",
    "AAL","DAL","UAL","LUV","ALK","SKYW","SWX",
    # Materials
    "LIN","APD","ECL","SHW","PPG","RPM","EMN","HUN","CC",
    "LYB","WLK","AVNT","ASH","FMC","SMG","CF","MOS",
    "NTR","MLM","VMC","EXP","USLM","NUE","STLD","RS",
    "CMC","CLF","ATI","AA","CENX","FCX","FNV","NEM","GOLD",
    "AEM","KGC","AG","WPM","RGLD","OR",
    # Real Estate
    "PLD","AMT","EQIX","CCI","PSA","O","SPG","VTR","WELL","ARE",
    "EQR","AVB","UDR","MAA","CPT","ESS","AIV","NNN","ADC",
    "KIM","REG","FRT","BXP","SLG","VICI","GLPI",
    "DOC","SBAC","AMH","INVH","TRNO","COLD","FR",
    # Utilities
    "NEE","DUK","SO","D","AEP","EXC","SRE","XEL","WEC","ES",
    "AWK","CMS","AES","LNT","EVRG","PNW","NI","ATO","OGS",
    "UGI","NJR","AVA","MGEE","OTTR",
    "CEG","VST","NRG","AEE",
]

# Remove duplicates while preserving order
_SP500_FALLBACK = list(dict.fromkeys(_SP500_FALLBACK))


def get_universe() -> list[str]:
    """
    Return the current S&P 500 ticker list.
    Tries Wikipedia first with a browser User-Agent (avoids 403);
    falls back to the hardcoded list if that fails.
    """
    try:
        import io
        import requests
        import pandas as pd

        resp = requests.get(
            "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
            headers={"User-Agent": "Mozilla/5.0 (compatible; swing-bot/1.0)"},
            timeout=15,
        )
        resp.raise_for_status()
        tables  = pd.read_html(io.StringIO(resp.text))
        tickers = tables[0]["Symbol"].str.replace(".", "-", regex=False).tolist()
        if len(tickers) > 400:
            logger.info(f"Universe: {len(tickers)} tickers from Wikipedia S&P 500")
            return tickers
        logger.warning("Wikipedia table too small — using fallback")
    except Exception as exc:
        logger.warning(f"Wikipedia fetch failed ({exc}) — using hardcoded fallback")

    logger.info(f"Universe: {len(_SP500_FALLBACK)} tickers (hardcoded fallback)")
    return _SP500_FALLBACK
