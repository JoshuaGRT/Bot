"""
Connecteur unifié Binance + MT5 pour Trading Bot
Gestion complète des connexions et données temps réel
"""

import ccxt
import MetaTrader5 as mt5
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
import json
import time
import threading
from typing import Dict, List, Optional, Tuple

class MarketConnector:
    """Connecteur principal pour tous les marchés"""
    
    def __init__(self, config_file='configs/market_config.json'):
        """
        Initialise les connexions aux marchés
        """
        print("\n" + "="*60)
        print("🔌 INITIALISATION DU CONNECTEUR DE MARCHÉS")
        print("="*60)
        
        # Charger la configuration
        self.config = self._load_config(config_file)
        
        # Status des connexions
        self.connections = {
            'binance': False,
            'mt5': False,
            'yahoo': False
        }
        
        # Cache des données
        self.market_data = {
            'crypto': {},
            'forex': {},
            'indices': {},
            'commodities': {},
            'stocks': {}
        }
        
        # Initialiser les connexions
        self._init_binance()
        self._init_mt5()
        self._init_yahoo()
        
        # Thread pour les mises à jour
        self.running = False
        self.update_thread = None
        
        self._print_status()
    
    def _load_config(self, config_file):
        """Charge ou crée la configuration"""
        default_config = {
            'binance': {
                'api_key': '',
                'api_secret': '',
                'testnet': False,
                'symbols': ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'BNB/USDT']
            },
            'mt5': {
                'login': 0,  # À remplacer
                'password': '',  # À remplacer
                'server': 'MetaQuotes-Demo',
                'path': None,
                'symbols': {
                    'forex': ['EURUSD', 'GBPUSD', 'USDJPY', 'AUDUSD'],
                    'indices': ['SPX500', 'NAS100', 'DAX40'],
                    'commodities': ['XAUUSD', 'XAGUSD', 'WTI']
                }
            },
            'yahoo': {
                'symbols': ['AAPL', 'MSFT', 'NVDA', 'COIN', 'MSTR'],
                'interval': '1m',
                'period': '1d'
            },
            'update_intervals': {
                'crypto': 1,  # secondes
                'forex': 2,
                'stocks': 60  # 1 minute (car délai)
            }
        }
        
        try:
            with open(config_file, 'r') as f:
                loaded_config = json.load(f)
                # Merger avec config par défaut
                for key in default_config:
                    if key not in loaded_config:
                        loaded_config[key] = default_config[key]
                return loaded_config
        except:
            print("⚠️ Fichier de config non trouvé, création avec valeurs par défaut")
            # Créer le fichier
            import os
            os.makedirs('configs', exist_ok=True)
            with open(config_file, 'w') as f:
                json.dump(default_config, f, indent=2)
            return default_config
    
    # ============= BINANCE CONNECTION =============
    
    def _init_binance(self):
        """Initialise la connexion Binance"""
        try:
            # Connexion sans clés pour données publiques
            self.exchange = ccxt.binance({
                'enableRateLimit': True,
                'options': {'defaultType': 'spot'}
            })
            
            # Test de connexion
            self.exchange.load_markets()
            self.connections['binance'] = True
            print("✅ Binance connecté (mode public)")
            
            # Si clés API fournies
            if self.config['binance']['api_key']:
                self.exchange.apiKey = self.config['binance']['api_key']
                self.exchange.secret = self.config['binance']['api_secret']
                
                try:
                    balance = self.exchange.fetch_balance()
                    print(f"✅ Binance authentifié - Balance USDT: {balance.get('USDT', {}).get('free', 0):.2f}")
                except:
                    print("⚠️ Clés API invalides - Mode lecture seule")
                    
        except Exception as e:
            print(f"❌ Erreur Binance: {e}")
            self.connections['binance'] = False
    
    def get_binance_price(self, symbol='BTC/USDT'):
        """Récupère le prix temps réel Binance"""
        if not self.connections['binance']:
            return None
        
        try:
            ticker = self.exchange.fetch_ticker(symbol)
            return {
                'symbol': symbol,
                'price': ticker['last'],
                'bid': ticker['bid'],
                'ask': ticker['ask'],
                'volume': ticker['baseVolume'],
                'change_24h': ticker['percentage'],
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            print(f"❌ Erreur prix Binance {symbol}: {e}")
            return None
    
    def get_all_binance_prices(self):
        """Récupère tous les prix Binance configurés"""
        prices = {}
        for symbol in self.config['binance']['symbols']:
            price_data = self.get_binance_price(symbol)
            if price_data:
                prices[symbol] = price_data
                self.market_data['crypto'][symbol] = price_data
        return prices
    
    # ============= MT5 CONNECTION =============
    
    def _init_mt5(self):
        """Initialise la connexion MT5"""
        try:
            # Initialiser MT5
            if not mt5.initialize():
                print("❌ MT5 n'est pas installé ou fermé")
                print("   📥 Téléchargez MetaTrader 5 sur www.metatrader5.com")
                self.connections['mt5'] = False
                return
            
            # Si login fourni, se connecter
            if self.config['mt5']['login'] > 0:
                authorized = mt5.login(
                    login=self.config['mt5']['login'],
                    password=self.config['mt5']['password'],
                    server=self.config['mt5']['server']
                )
                
                if authorized:
                    account = mt5.account_info()
                    print(f"✅ MT5 connecté - Compte: {account.login}")
                    print(f"   Balance: {account.balance:.2f} {account.currency}")
                    self.connections['mt5'] = True
                else:
                    print("❌ Échec connexion MT5 - Vérifiez login/password")
                    self._show_mt5_demo_instructions()
                    self.connections['mt5'] = False
            else:
                print("⚠️ MT5 initialisé mais pas de login configuré")
                self._show_mt5_demo_instructions()
                self.connections['mt5'] = False
                
        except Exception as e:
            print(f"❌ Erreur MT5: {e}")
            self.connections['mt5'] = False
    
    def _show_mt5_demo_instructions(self):
        """Affiche les instructions pour créer un compte démo MT5"""
        print("\n" + "="*50)
        print("📝 COMMENT CRÉER UN COMPTE DÉMO MT5:")
        print("="*50)
        print("1. Ouvrez MetaTrader 5")
        print("2. Fichier → Ouvrir un compte démo")
        print("3. Recherchez 'MetaQuotes-Demo'")
        print("4. Remplissez le formulaire (email quelconque)")
        print("5. Notez votre login et mot de passe")
        print("6. Ajoutez dans configs/market_config.json:")
        print('   "login": 12345678,')
        print('   "password": "votre_password"')
        print("="*50 + "\n")
    
    def get_mt5_price(self, symbol='EURUSD'):
        """Récupère le prix temps réel MT5"""
        if not self.connections['mt5']:
            return None
        
        try:
            # Sélectionner le symbole
            if not mt5.symbol_select(symbol, True):
                print(f"⚠️ Symbole {symbol} non disponible")
                return None
            
            # Obtenir le tick
            tick = mt5.symbol_info_tick(symbol)
            if tick is None:
                return None
            
            # Info du symbole
            info = mt5.symbol_info(symbol)
            
            return {
                'symbol': symbol,
                'bid': tick.bid,
                'ask': tick.ask,
                'price': (tick.bid + tick.ask) / 2,
                'spread': info.spread if info else 0,
                'volume': tick.volume,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"❌ Erreur prix MT5 {symbol}: {e}")
            return None
    
    def get_all_mt5_prices(self):
        """Récupère tous les prix MT5 configurés"""
        if not self.connections['mt5']:
            return {}
        
        prices = {}
        
        # Forex
        for symbol in self.config['mt5']['symbols']['forex']:
            price_data = self.get_mt5_price(symbol)
            if price_data:
                prices[symbol] = price_data
                self.market_data['forex'][symbol] = price_data
        
        # Indices
        for symbol in self.config['mt5']['symbols']['indices']:
            price_data = self.get_mt5_price(symbol)
            if price_data:
                prices[symbol] = price_data
                self.market_data['indices'][symbol] = price_data
        
        # Commodities
        for symbol in self.config['mt5']['symbols']['commodities']:
            price_data = self.get_mt5_price(symbol)
            if price_data:
                prices[symbol] = price_data
                self.market_data['commodities'][symbol] = price_data
        
        return prices
    
    # ============= YAHOO CONNECTION =============
    
    def _init_yahoo(self):
        """Initialise Yahoo Finance (toujours disponible)"""
        try:
            # Test avec un symbole
            test = yf.Ticker("AAPL")
            test.info
            self.connections['yahoo'] = True
            print("✅ Yahoo Finance connecté (délai 15min)")
        except:
            print("❌ Yahoo Finance non disponible")
            self.connections['yahoo'] = False
    
    def get_yahoo_prices(self):
        """Récupère les prix Yahoo (avec délai)"""
        if not self.connections['yahoo']:
            return {}
        
        prices = {}
        for symbol in self.config['yahoo']['symbols']:
            try:
                ticker = yf.Ticker(symbol)
                info = ticker.info
                
                price_data = {
                    'symbol': symbol,
                    'price': info.get('regularMarketPrice', 0),
                    'change': info.get('regularMarketChangePercent', 0),
                    'volume': info.get('regularMarketVolume', 0),
                    'timestamp': datetime.now().isoformat(),
                    'delayed': True,  # Marquer comme délayé
                    'delay_minutes': 15
                }
                
                prices[symbol] = price_data
                self.market_data['stocks'][symbol] = price_data
                
            except Exception as e:
                print(f"⚠️ Erreur Yahoo {symbol}: {e}")
        
        return prices
    
    # ============= UNIFIED METHODS =============
    
    def get_all_prices(self):
        """Récupère tous les prix de toutes les sources"""
        all_prices = {
            'crypto': {},
            'forex': {},
            'indices': {},
            'commodities': {},
            'stocks': {}
        }
        
        # Binance (Crypto)
        if self.connections['binance']:
            all_prices['crypto'] = self.get_all_binance_prices()
        
        # MT5 (Forex, Indices, Commodities)
        if self.connections['mt5']:
            mt5_prices = self.get_all_mt5_prices()
            for symbol, data in mt5_prices.items():
                if 'USD' in symbol and 'XAU' not in symbol:
                    all_prices['forex'][symbol] = data
                elif any(idx in symbol for idx in ['SPX', 'NAS', 'DAX']):
                    all_prices['indices'][symbol] = data
                else:
                    all_prices['commodities'][symbol] = data
        
        # Yahoo (Stocks)
        if self.connections['yahoo']:
            all_prices['stocks'] = self.get_yahoo_prices()
        
        return all_prices
    
    def start_live_feed(self):
        """Démarre le flux de données en temps réel"""
        if self.running:
            print("⚠️ Feed déjà actif")
            return
        
        self.running = True
        
        def update_loop():
            while self.running:
                try:
                    # Mise à jour crypto (chaque seconde)
                    if self.connections['binance']:
                        self.get_all_binance_prices()
                    
                    # Mise à jour MT5 (chaque 2 secondes)
                    if self.connections['mt5']:
                        time.sleep(1)
                        self.get_all_mt5_prices()
                    
                    # Mise à jour stocks (chaque minute)
                    # Géré séparément
                    
                    time.sleep(1)
                    
                except Exception as e:
                    print(f"❌ Erreur dans le feed: {e}")
                    time.sleep(5)
        
        self.update_thread = threading.Thread(target=update_loop)
        self.update_thread.daemon = True
        self.update_thread.start()
        
        print("🚀 Feed temps réel démarré")
    
    def stop_live_feed(self):
        """Arrête le flux de données"""
        self.running = False
        if self.update_thread:
            self.update_thread.join(timeout=5)
        print("⏹️ Feed arrêté")
    
    def _print_status(self):
        """Affiche le statut des connexions"""
        print("\n📊 STATUT DES CONNEXIONS:")
        print("-" * 40)
        
        status = {
            'Binance (Crypto)': '✅' if self.connections['binance'] else '❌',
            'MT5 (Forex/Indices)': '✅' if self.connections['mt5'] else '❌',
            'Yahoo (Stocks)': '✅' if self.connections['yahoo'] else '⚠️ (15min délai)'
        }
        
        for source, state in status.items():
            print(f"{state} {source}")
        
        print("-" * 40)
        
        # Compter les actifs disponibles
        total_symbols = (
            len(self.config['binance']['symbols']) +
            sum(len(v) for v in self.config['mt5']['symbols'].values()) +
            len(self.config['yahoo']['symbols'])
        )
        
        print(f"📈 Total actifs configurés: {total_symbols}")
        print("="*60 + "\n")
    
    def test_connections(self):
        """Test toutes les connexions avec prix exemples"""
        print("\n🧪 TEST DES CONNEXIONS")
        print("="*60)
        
        # Test Binance
        if self.connections['binance']:
            btc = self.get_binance_price('BTC/USDT')
            if btc:
                print(f"✅ Binance: BTC/USDT = ${btc['price']:,.2f}")
        
        # Test MT5
        if self.connections['mt5']:
            eur = self.get_mt5_price('EURUSD')
            if eur:
                print(f"✅ MT5: EUR/USD = {eur['price']:.5f}")
            
            gold = self.get_mt5_price('XAUUSD')
            if gold:
                print(f"✅ MT5: GOLD = ${gold['price']:,.2f}")
        
        # Test Yahoo
        if self.connections['yahoo']:
            prices = self.get_yahoo_prices()
            if prices and 'AAPL' in prices:
                print(f"⚠️ Yahoo: AAPL = ${prices['AAPL']['price']:.2f} (délai 15min)")
        
        print("="*60)
    
    def close(self):
        """Ferme toutes les connexions proprement"""
        self.stop_live_feed()
        
        if self.connections['mt5']:
            mt5.shutdown()
            print("🔌 MT5 déconnecté")
        
        print("👋 Connecteur fermé")


# ============= TEST DU CONNECTEUR =============

if __name__ == "__main__":
    # Créer le connecteur
    connector = MarketConnector()
    
    # Tester les connexions
    connector.test_connections()
    
    # Obtenir tous les prix
    print("\n📊 PRIX ACTUELS:")
    print("-" * 40)
    
    all_prices = connector.get_all_prices()
    
    for market, symbols in all_prices.items():
        if symbols:
            print(f"\n{market.upper()}:")
            for symbol, data in list(symbols.items())[:3]:  # Top 3 par marché
                price = data.get('price', 0)
                change = data.get('change_24h', data.get('change', 0))
                delayed = " (15min délai)" if data.get('delayed') else ""
                print(f"  {symbol}: {price:.4f} ({change:+.2f}%){delayed}")
    
    # Démarrer le feed temps réel
    print("\n🚀 Démarrage du feed temps réel...")
    connector.start_live_feed()
    
    # Attendre 10 secondes
    import time
    time.sleep(10)
    
    # Arrêter
    connector.close()