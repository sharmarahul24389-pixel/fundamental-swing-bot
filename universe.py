"""
universe.py — Large-cap profitable US stock universe.

Primary source: S&P 500 fetched dynamically from Wikipedia at startup.
Fallback:       Hardcoded list of ~480 S&P 500 components (in case Wikipedia is down).

All S&P 500 members are:
  - Large cap (market cap > $14B for inclusion)
  - Profitable (GAAP earnings required for index inclusion)
  - US-listed
"""

import logging

logger = logging.getLogger(__name__)

# ── Hardcoded S&P 500 fallback list ───────────────────────────────────────────
# Last updated Aug 2026 — refresh periodically or rely on Wikipedia fetch
_SP500_FALLBACK = [
    # Technology
    "AAPL","MSFT","NVDA","AVGO","ORCL","CRM","AMD","QCOM","TXN","INTU",
    "AMAT","ADI","LRCX","KLAC","SNPS","CDNS","MCHP","NXPI","TEL","STX",
    "WDC","KEYS","ANSS","CTSH","AKAM","HPQ","HPE","JNPR","NTAP","CDW",
    "IT","EPAM","GDDY","LDOS","DXC","SWKS","QRVO","TDY","GLW","JKHY",
    "FFIV","PTC","TYL","GEN","CSCO","IBM","ACN","FIS","FISV","PYPL",
    # Communication Services
    "GOOGL","META","NFLX","DIS","VZ","T","CHTR","CMCSA","TMUS","PARA",
    "WBD","OMC","IPG","NWSA","NWS","LYV","EA","TTWO","MTCH","ZM",
    "FOXA","FOX",
    # Consumer Discretionary
    "AMZN","TSLA","HD","MCD","NKE","LOW","TJX","BKNG","SBUX","TGT",
    "CMG","ORLY","AZO","ROST","DHI","LEN","PHM","GM","F","APTV",
    "BWA","LEA","MHK","NVR","TOL","PVH","HAS","MAT","BBWI","TPR",
    "RL","VFC","GPS","M","KSS","JWN","ULTA","ETSY","EBAY","EXPE",
    "MAR","HLT","HYH","RCL","CCL","NCLH","MGM","WYNN","LVS","CZR",
    "YUM","DPZ","QSR","DARDEN","CAKE","JACK",
    # Consumer Staples
    "WMT","COST","PG","KO","PEP","PM","MO","MDLZ","CL","KHC",
    "GIS","K","CPB","HRL","SJM","MKC","CHD","CLX","EL","COTY",
    "TSN","CAG","ADM","BG","SYY","US","KR","ACI","WBA","CVS",
    # Energy
    "XOM","CVX","COP","EOG","SLB","PSX","VLO","MPC","OXY","HES",
    "PXD","DVN","FANG","APA","MRO","HAL","BKR","CTRA","EQT","RRC",
    "AR","SM","OVV","DEN","KMI","WMB","OKE","LNG","ET","EPD",
    # Financials
    "JPM","BAC","WFC","GS","MS","C","BLK","SCHW","AXP","V","MA",
    "COF","DFS","SYF","AIG","MET","PRU","AFL","ALL","PGR","CB",
    "TRV","HIG","UNM","LNC","CNA","CINF","FNF","ICE","CME","CBOE",
    "NDAQ","SPGI","MCO","MSCI","FDS","BR","SEIC","AMG","IVZ",
    "BEN","TROW","STT","BK","USB","PNC","TFC","RF","CFG","HBAN",
    "MTB","KEY","CMA","ZION","FHN","FRC","SIVB","WAL","WTFC",
    # Healthcare
    "UNH","JNJ","LLY","ABT","TMO","DHR","MDT","ISRG","BMY","ABBV",
    "MRK","AMGN","GILD","REGN","VRTX","BIIB","IDXX","EW","BSX","SYK",
    "ZBH","BDX","BAX","HSIC","HOLX","MLAB","GEHC","DXCM","PODD","NVCR",
    "INCY","EXAS","RARE","ALNY","JAZZ","NBIX","SGEN","IONS","BMRN",
    "HCA","CNC","ELV","CI","HUM","MOH","DVA","ANTM","CVS","MCK",
    "ABC","CAH","PRGO","PKI","WAT","IQV","CRL","IQVIA","PDCO",
    # Industrials
    "GE","CAT","HON","UNP","UPS","RTX","DE","LMT","BA","NOC",
    "GD","L3H","TDG","HEI","AXON","TDY","DRS","LDOS","SAIC","CACI",
    "EMR","ETN","PH","ITW","ROK","XYL","AME","ROP","IEX","GNRC",
    "AOS","IR","JCI","TT","LII","WMS","CARR","OTIS","FAST","GWW",
    "MSC","SNA","SWK","PNR","NDSN","RXN","FTV","MAS","CFX","ALLE",
    "GFF","BWA","URI","RSG","WM","CSGP","VRSK","INFO","MAN","ADP",
    "PAYX","CINTAS","R","DSP","CTAS","KNX","CHRW","EXPD","XPO","ODFL",
    "SAIA","JBHT","NSC","CSX","CP","CNI","WAB","TRN","GATX","GBX",
    "AAL","DAL","UAL","LUV","ALK","HA","SKYW","MESA","SWX","ASA",
    # Materials
    "LIN","APD","ECL","SHW","PPG","RPM","EMN","HUN","CC","OLN",
    "LYB","WLK","AVNT","OLIN","ASH","FMC","ICL","SMG","CF","MOS",
    "NTR","IPI","MLM","VMC","SUM","EXP","USLM","NUE","STLD","RS",
    "CMC","X","CLF","ATI","AA","CENX","FCX","FNV","NEM","GOLD",
    "AEM","KGC","AG","WPM","RGLD","SAND","OR",
    # Real Estate
    "PLD","AMT","EQIX","CCI","PSA","O","SPG","VTR","WELL","ARE",
    "DRE","EQR","AVB","UDR","MAA","CPT","ESS","AIV","NNN","ADC",
    "KIM","REG","WRI","FRT","ROIC","BXP","SLG","VICI","GLPI",
    "PEAK","DOC","SBAC","SBA","AMH","INVH","TRNO","COLD","FR",
    # Utilities
    "NEE","DUK","SO","D","AEP","EXC","SRE","XEL","WEC","ES",
    "AWK","CMS","AES","LNT","EVRG","PNW","NI","ATO","NW","OGS",
    "UGI","NJR","SWX","AVA","MGEE","OTTR","MSEX","ARTNA",
    "CEG","VST","NRG","DYN","AEE","CEN",
]

# Remove duplicates while preserving order
_SP500_FALLBACK = list(dict.fromkeys(_SP500_FALLBACK))


def get_universe() -> list[str]:
    """
    Return the current S&P 500 ticker list.
    Tries Wikipedia first (always up-to-date); falls back to hardcoded list.
    """
    try:
        import pandas as pd
        tables = pd.read_html(
            "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
            header=0,
        )
        tickers = tables[0]["Symbol"].str.replace(".", "-", regex=False).tolist()
        # Sanity check
        if len(tickers) > 400:
            logger.info(f"Universe: {len(tickers)} tickers from Wikipedia S&P 500")
            return tickers
    except Exception as exc:
        logger.warning(f"Wikipedia fetch failed ({exc}) — using hardcoded fallback")

    logger.info(f"Universe: {len(_SP500_FALLBACK)} tickers (hardcoded fallback)")
    return _SP500_FALLBACK
