@echo off
title Installation Trading Bot Ultimate
color 0A
cls

echo ==================================================
echo    INSTALLATION DU TRADING BOT ULTIMATE v4.0
echo ==================================================
echo.
echo Ce script va installer tout le necessaire
echo.
pause
cls

echo ==================================================
echo ETAPE 1/5 : CREATION DES DOSSIERS
echo ==================================================
echo.

echo Creation du dossier templates...
if not exist templates (
    mkdir templates
    echo [OK] Dossier templates cree
) else (
    echo [OK] Dossier templates existe deja
)

echo Creation du dossier configs...
if not exist configs (
    mkdir configs
    echo [OK] Dossier configs cree
) else (
    echo [OK] Dossier configs existe deja
)

echo Creation du dossier logs...
if not exist logs (
    mkdir logs
    echo [OK] Dossier logs cree
) else (
    echo [OK] Dossier logs existe deja
)

echo.
echo ==================================================
echo ETAPE 2/5 : INSTALLATION DES PACKAGES PYTHON
echo ==================================================
echo.

echo Installation de Flask (Dashboard Web)...
pip install flask flask-cors
echo.

echo Installation de CCXT (Binance/Crypto)...
pip install ccxt
echo.

echo Installation de Pandas et NumPy (Analyse)...
pip install pandas numpy
echo.

echo Installation de MetaTrader5 (Forex/Indices)...
pip install MetaTrader5
echo.

echo Installation de yfinance (Actions/Stocks)...
pip install yfinance
echo.

echo Installation des packages supplementaires...
pip install requests websocket-client python-dotenv
echo.

echo ==================================================
echo ETAPE 3/5 : CREATION DU FICHIER DE CONFIGURATION
echo ==================================================
echo.

if not exist configs\market_config.json (
    echo Creation du fichier de configuration...
    (
        echo {
        echo   "binance": {
        echo     "api_key": "",
        echo     "api_secret": "",
        echo     "testnet": false,
        echo     "symbols": ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT"]
        echo   },
        echo   "mt5": {
        echo     "login": 0,
        echo     "password": "",
        echo     "server": "MetaQuotes-Demo",
        echo     "symbols": {
        echo       "forex": ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD"],
        echo       "indices": ["SPX500", "NAS100", "DAX40"],
        echo       "commodities": ["XAUUSD", "XAGUSD", "WTI"]
        echo     }
        echo   },
        echo   "yahoo": {
        echo     "symbols": ["AAPL", "MSFT", "NVDA", "COIN", "MSTR"],
        echo     "interval": "1m",
        echo     "period": "1d"
        echo   }
        echo }
    ) > configs\market_config.json
    echo [OK] Fichier de configuration cree
) else (
    echo [OK] Fichier de configuration existe deja
)

echo.
echo ==================================================
echo ETAPE 4/5 : VERIFICATION DES INSTALLATIONS
echo ==================================================
echo.

echo Test de Python...
python --version
if errorlevel 1 (
    echo [ERREUR] Python n'est pas installe !
    echo Telechargez Python sur https://www.python.org
    pause
    exit
) else (
    echo [OK] Python detecte
)
echo.

echo Test des modules installes...
echo.

python -c "import flask; print('[OK] Flask installe')" 2>nul || echo [ERREUR] Flask non installe
python -c "import ccxt; print('[OK] CCXT installe')" 2>nul || echo [ERREUR] CCXT non installe
python -c "import MetaTrader5; print('[OK] MetaTrader5 installe')" 2>nul || echo [ERREUR] MetaTrader5 non installe
python -c "import yfinance; print('[OK] YFinance installe')" 2>nul || echo [ERREUR] YFinance non installe
python -c "import pandas; print('[OK] Pandas installe')" 2>nul || echo [ERREUR] Pandas non installe
python -c "import numpy; print('[OK] NumPy installe')" 2>nul || echo [ERREUR] NumPy non installe

echo.
echo ==================================================
echo ETAPE 5/5 : VERIFICATION DES FICHIERS
echo ==================================================
echo.

if exist app.py (
    echo [OK] app.py trouve
) else (
    echo [ATTENTION] app.py manquant - Creez ce fichier
)

if exist bot_ultimate.py (
    echo [OK] bot_ultimate.py trouve
) else (
    if exist bot-ultimate-final.py (
        echo [INFO] Renommage de bot-ultimate-final.py en bot_ultimate.py
        ren bot-ultimate-final.py bot_ultimate.py
        echo [OK] bot_ultimate.py cree
    ) else (
        echo [ATTENTION] bot_ultimate.py manquant - Creez ce fichier
    )
)

if exist market_connector.py (
    echo [OK] market_connector.py trouve
) else (
    echo [ATTENTION] market_connector.py manquant - Creez ce fichier
)

if exist templates\dashboard.html (
    echo [OK] dashboard.html trouve
) else (
    echo [ATTENTION] templates\dashboard.html manquant
)

echo.
echo ==================================================
echo    INSTALLATION TERMINEE !
echo ==================================================
echo.
echo PROCHAINES ETAPES :
echo.
echo 1. Pour configurer MetaTrader 5 (optionnel) :
echo    - Telecharger MT5 sur www.metatrader5.com
echo    - Creer un compte demo
echo    - Ajouter login/password dans configs\market_config.json
echo.
echo 2. Pour demarrer le bot :
echo    - Lancer start_all.bat
echo    - Choisir option 1 (Dashboard + Bot)
echo.
echo 3. Ouvrir le dashboard :
echo    - http://localhost:5000
echo.
echo ==================================================
echo.
pause