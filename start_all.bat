@echo off
title Trading Bot Ultimate - Control Panel
color 0B

:menu
cls
echo ==================================================
echo    TRADING BOT ULTIMATE v4.0 - CONTROL PANEL
echo ==================================================
echo.
echo    [1] LANCER Bot + Dashboard (RECOMMANDE)
echo    [2] Dashboard seulement
echo    [3] Bot seulement
echo    [4] Tester les connexions
echo    [5] Configuration MT5
echo    [6] Voir les logs
echo    [7] Arreter tout
echo    [8] Installer/Mettre a jour
echo    [9] Quitter
echo.
echo ==================================================
echo.
set /p choice="Selectionnez une option (1-9): "

if "%choice%"=="1" goto start_all
if "%choice%"=="2" goto start_dashboard
if "%choice%"=="3" goto start_bot
if "%choice%"=="4" goto test_connections
if "%choice%"=="5" goto config_mt5
if "%choice%"=="6" goto view_logs
if "%choice%"=="7" goto stop_all
if "%choice%"=="8" goto install_update
if "%choice%"=="9" goto exit_program

echo.
echo Option invalide ! Appuyez sur une touche...
pause >nul
goto menu

:start_all
cls
echo ==================================================
echo    DEMARRAGE COMPLET DU SYSTEME
echo ==================================================
echo.
echo [1/3] Verification des fichiers...

if not exist app.py (
    echo [ERREUR] app.py manquant !
    echo Creez ce fichier d'abord.
    pause
    goto menu
)

if not exist templates\dashboard.html (
    echo [ERREUR] templates\dashboard.html manquant !
    echo Creez ce fichier d'abord.
    pause
    goto menu
)

echo [OK] Fichiers trouves
echo.
echo [2/3] Demarrage du Dashboard...
start "Trading Dashboard" cmd /c "color 0A && echo DASHBOARD TRADING BOT && echo ==================== && echo. && python app.py"
timeout /t 3 >nul

echo [3/3] Demarrage du Bot...
start "Trading Bot" cmd /c "color 0E && echo BOT TRADING ULTIMATE && echo ==================== && echo. && python bot_ultimate.py"
timeout /t 2 >nul

echo.
echo ==================================================
echo    SYSTEME DEMARRE AVEC SUCCES !
echo ==================================================
echo.
echo Dashboard Web : http://localhost:5000
echo.
echo Les deux fenetres doivent rester ouvertes :
echo - Fenetre 1 : Dashboard (vert)
echo - Fenetre 2 : Bot (jaune)
echo.
echo Pour arreter : Fermez les fenetres ou option 7
echo ==================================================
echo.
pause
goto menu

:start_dashboard
cls
echo ==================================================
echo    DEMARRAGE DU DASHBOARD SEULEMENT
echo ==================================================
echo.
echo Lancement du serveur web...
echo Ouvrez http://localhost:5000 dans votre navigateur
echo.
echo Appuyez sur Ctrl+C pour arreter
echo ==================================================
echo.
python app.py
pause
goto menu

:start_bot
cls
echo ==================================================
echo    DEMARRAGE DU BOT SEULEMENT
echo ==================================================
echo.
echo Lancement du bot de trading...
echo.
echo Appuyez sur Ctrl+C pour arreter
echo ==================================================
echo.
python bot_ultimate.py
pause
goto menu

:test_connections
cls
echo ==================================================
echo    TEST DES CONNEXIONS
echo ==================================================
echo.

if exist test_connection.py (
    python test_connection.py
) else (
    echo Test rapide des modules...
    echo.
    python -c "import ccxt; print('[OK] Binance/CCXT')" 2>nul || echo [ERREUR] CCXT non installe
    python -c "import MetaTrader5; print('[OK] MetaTrader5')" 2>nul || echo [ERREUR] MT5 non installe
    python -c "import yfinance; print('[OK] Yahoo Finance')" 2>nul || echo [ERREUR] YFinance non installe
    echo.
    
    echo Test du connecteur...
    python -c "from market_connector import MarketConnector; c=MarketConnector(); c.test_connections()" 2>nul || echo [ERREUR] Connecteur non fonctionnel
)

echo.
pause
goto menu

:config_mt5
cls
echo ==================================================
echo    CONFIGURATION METATRADER 5
echo ==================================================
echo.
echo ETAPE 1 : TELECHARGER MT5
echo -------------------------
echo Site : https://www.metatrader5.com/fr/download
echo.
echo ETAPE 2 : CREER UN COMPTE DEMO
echo ------------------------------
echo 1. Ouvrir MetaTrader 5
echo 2. Menu : Fichier - Ouvrir un compte demo
echo 3. Rechercher : MetaQuotes-Demo
echo 4. Remplir le formulaire (email fictif OK)
echo 5. Noter le LOGIN et PASSWORD
echo.
echo ETAPE 3 : CONFIGURER LE BOT
echo ---------------------------
echo Editer : configs\market_config.json
echo Ajouter votre login et password MT5
echo.
echo ETAPE 4 : TESTER
echo ----------------
echo Utiliser l'option 4 pour tester la connexion
echo.
echo ==================================================
echo.

if exist configs\market_config.json (
    set /p edit="Voulez-vous editer le fichier config maintenant ? (O/N): "
    if /i "%edit%"=="O" (
        notepad configs\market_config.json
    )
)

pause
goto menu

:view_logs
cls
echo ==================================================
echo    AFFICHAGE DES LOGS
echo ==================================================
echo.

if exist logs\trading.log (
    echo Dernières lignes du log :
    echo -------------------------
    type logs\trading.log | more
) else (
    echo Aucun fichier de log trouve.
    echo Les logs seront crees au premier lancement du bot.
)

echo.
pause
goto menu

:stop_all
cls
echo ==================================================
echo    ARRET DE TOUS LES PROCESSUS
echo ==================================================
echo.
echo Arret des processus Python en cours...

taskkill /FI "WINDOWTITLE eq Trading Dashboard*" /F 2>nul
taskkill /FI "WINDOWTITLE eq Trading Bot*" /F 2>nul
taskkill /FI "WINDOWTITLE eq Administrator:  Trading*" /F 2>nul
taskkill /F /IM python.exe 2>nul

echo.
echo [OK] Tous les processus ont ete arretes.
echo.
pause
goto menu

:install_update
cls
echo ==================================================
echo    INSTALLATION / MISE A JOUR
echo ==================================================
echo.
echo Lancement du script d'installation...
echo.

if exist install.bat (
    call install.bat
) else (
    echo Installation rapide des packages...
    pip install --upgrade flask flask-cors ccxt MetaTrader5 yfinance pandas numpy
    echo.
    echo [OK] Packages mis a jour
)

echo.
pause
goto menu

:exit_program
cls
echo ==================================================
echo    FERMETURE DU CONTROL PANEL
echo ==================================================
echo.
echo Verification des processus actifs...

tasklist | find "python.exe" >nul
if %errorlevel% equ 0 (
    echo.
    echo [ATTENTION] Des processus Python sont encore actifs !
    echo.
    set /p stop="Voulez-vous les arreter ? (O/N): "
    if /i "%stop%"=="O" (
        taskkill /F /IM python.exe 2>nul
        echo [OK] Processus arretes
    )
)

echo.
echo Merci d'avoir utilise Trading Bot Ultimate !
echo.
timeout /t 2 >nul
exit