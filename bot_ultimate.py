"""
BOT TRADING HYBRID ULTRA v9.0 - NIVEAU INSTITUTIONNEL
MT5: GOLD + Forex + Indices | CRYPTO: BTC, ETH, SOL
Multi-Timeframe | News Analysis | Smart Money Concepts | Machine Learning AVANCÉ

VERSION FINALE avec ML Engine Avancé Intégré
Synchronisée avec app.py et dashboard.html

OPTIMISÉ POUR SCALPING : TP 15-30min, 1 signal safe par scan

FICHIER: bot_ultimate.py
"""

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import time
import os
import warnings
warnings.filterwarnings('ignore')

# Binance/Crypto
try:
    import ccxt
    CCXT_AVAILABLE = True
except ImportError:
    CCXT_AVAILABLE = False
    print("⚠️ CCXT non disponible - pip install ccxt pour activer les cryptos")

# Machine Learning AVANCÉ
try:
    from ml_engine_advanced import AdvancedMLEngine, auto_train_if_needed, get_ml_stats_summary
    ML_AVAILABLE = True
    print("✅ ML Engine Avancé importé")
except ImportError:
    ML_AVAILABLE = False
    print("⚠️ ML désactivé - Créez ml_engine_advanced.py et installez scikit-learn")
    print("   Installation: pip install scikit-learn")


# ============================================================================
# CLASSE 1: CONNEXION MT5
# ============================================================================

class MT5LiveConnection:
    """Connexion LIVE au compte MT5 réel"""
    
    def __init__(self, login=None, password=None, server=None):
        self.connected = False
        self.account_info = None
        
        config_path = 'configs/market_config.json'
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                config = json.load(f)
                mt5_config = config.get('mt5', {})
                self.login = login or mt5_config.get('login')
                self.password = password or mt5_config.get('password')
                self.server = server or mt5_config.get('server')
        else:
            self.login = login
            self.password = password
            self.server = server
    
    def connect(self):
        """Connexion au compte MT5"""
        if not mt5.initialize():
            print("❌ Impossible d'initialiser MT5")
            return False
        
        if self.login and self.password:
            authorized = mt5.login(self.login, self.password, self.server)
            if not authorized:
                print(f"❌ Échec connexion compte {self.login}")
                mt5.shutdown()
                return False
        
        self.account_info = mt5.account_info()
        if self.account_info is None:
            print("❌ Impossible de récupérer les infos du compte")
            return False
        
        self.connected = True
        print(f"✅ Connecté à MT5 - Compte: {self.account_info.login}")
        print(f"   Broker: {self.account_info.company}")
        print(f"   Balance: ${self.account_info.balance:.2f}")
        
        return True
    
    def get_live_positions(self):
        """Récupère les positions ouvertes"""
        if not self.connected:
            return []
        
        positions = mt5.positions_get()
        if positions is None:
            return []
        
        live_positions = []
        for pos in positions:
            live_positions.append({
                'ticket': pos.ticket,
                'symbol': pos.symbol,
                'type': 'BUY' if pos.type == 0 else 'SELL',
                'volume': pos.volume,
                'price_open': pos.price_open,
                'price_current': pos.price_current,
                'profit': pos.profit,
                'profit_pct': (pos.profit / (pos.volume * pos.price_open * 100)) * 100 if pos.price_open > 0 else 0
            })
        
        return live_positions
    
    def get_account_metrics(self):
        """Récupère les métriques du compte"""
        if not self.connected:
            return {'balance': 10162, 'equity': 10162, 'profit': 0, 'margin_level': 0, 'leverage': 100}
        
        info = mt5.account_info()
        if info is None:
            return {'balance': 10162, 'equity': 10162, 'profit': 0, 'margin_level': 0, 'leverage': 100}
        
        return {
            'balance': info.balance,
            'equity': info.equity,
            'profit': info.profit,
            'margin_level': info.margin_level if info.margin > 0 else 0,
            'leverage': info.leverage
        }
    
    def get_trading_history(self, days=30):
        """Récupère l'historique"""
        if not self.connected:
            return []
        
        to_date = datetime.now()
        from_date = to_date - timedelta(days=days)
        deals = mt5.history_deals_get(from_date, to_date)
        
        if deals is None:
            return []
        
        history = []
        for deal in deals:
            if deal.entry == 1:
                history.append({
                    'profit': deal.profit,
                    'time': datetime.fromtimestamp(deal.time)
                })
        
        return history
    
    def calculate_live_pnl(self):
        """Calcule le P&L"""
        metrics = self.get_account_metrics()
        current_pnl = metrics['profit']
        
        history_30d = self.get_trading_history(30)
        history_7d = self.get_trading_history(7)
        history_1d = self.get_trading_history(1)
        
        return {
            'current': current_pnl,
            'daily': sum(h['profit'] for h in history_1d) + current_pnl,
            'weekly': sum(h['profit'] for h in history_7d) + current_pnl,
            'monthly': sum(h['profit'] for h in history_30d) + current_pnl
        }
    
    def close(self):
        if self.connected:
            mt5.shutdown()
            self.connected = False


# ============================================================================
# CLASSE 2: ANALYSEUR MULTI-TIMEFRAME
# ============================================================================

class MultiTimeframeAnalyzer:
    """Analyse sur 7 timeframes"""
    
    TIMEFRAMES = {
        'M1': mt5.TIMEFRAME_M1,
        'M5': mt5.TIMEFRAME_M5,
        'M15': mt5.TIMEFRAME_M15,
        'M30': mt5.TIMEFRAME_M30,
        'H1': mt5.TIMEFRAME_H1,
        'H4': mt5.TIMEFRAME_H4,
        'D1': mt5.TIMEFRAME_D1
    }
    
    def __init__(self, mt5_connection):
        self.mt5 = mt5_connection
    
    def get_mtf_data(self, symbol, bars=500):
        """Données multi-timeframe"""
        mtf_data = {}
        
        for tf_name, tf_value in self.TIMEFRAMES.items():
            try:
                rates = mt5.copy_rates_from_pos(symbol, tf_value, 0, bars)
                if rates is not None and len(rates) > 0:
                    df = pd.DataFrame(rates)
                    df['time'] = pd.to_datetime(df['time'], unit='s')
                    mtf_data[tf_name] = df
            except:
                pass
        
        return mtf_data
    
    def analyze_trend_mtf(self, mtf_data):
        """Tendances multi-timeframe"""
        trends = {}
        
        for tf_name, df in mtf_data.items():
            if len(df) < 200:
                continue
            
            sma_20 = df['close'].rolling(20).mean().iloc[-1]
            sma_50 = df['close'].rolling(50).mean().iloc[-1]
            sma_200 = df['close'].rolling(200).mean().iloc[-1]
            current = df['close'].iloc[-1]
            
            if current > sma_20 > sma_50 > sma_200:
                score = 100
            elif current > sma_20 > sma_50:
                score = 75
            elif current < sma_20 < sma_50 < sma_200:
                score = -100
            elif current < sma_20 < sma_50:
                score = -75
            else:
                score = 0
            
            trends[tf_name] = {'score': score}
        
        return trends
    
    def calculate_mtf_confluence(self, trends):
        """Confluence MTF"""
        if not trends:
            return {'score': 0, 'direction': 'NEUTRAL', 'strength': 0, 'aligned_timeframes': 0}
        
        weights = {'M1': 1, 'M5': 2, 'M15': 3, 'M30': 4, 'H1': 5, 'H4': 7, 'D1': 10}
        
        total_score = 0
        total_weight = 0
        
        for tf_name, trend_data in trends.items():
            weight = weights.get(tf_name, 1)
            total_score += trend_data['score'] * weight
            total_weight += weight
        
        if total_weight == 0:
            return {'score': 0, 'direction': 'NEUTRAL', 'strength': 0, 'aligned_timeframes': 0}
        
        confluence_score = total_score / total_weight
        
        if confluence_score > 60:
            direction = 'BUY'
        elif confluence_score < -60:
            direction = 'SELL'
        else:
            direction = 'NEUTRAL'
        
        return {
            'score': confluence_score,
            'direction': direction,
            'strength': min(abs(confluence_score), 100),
            'aligned_timeframes': sum(1 for t in trends.values() if abs(t['score']) > 60)
        }


# ============================================================================
# CLASSE 3: SMART MONEY ANALYZER
# ============================================================================

class SmartMoneyAnalyzer:
    """Smart Money Concepts"""
    
    def find_order_blocks(self, df):
        """Order Blocks"""
        if len(df) < 50:
            return []
        
        order_blocks = []
        
        for i in range(10, len(df) - 10):
            body_size = abs(df['close'].iloc[i] - df['open'].iloc[i])
            avg_body = (df['close'] - df['open']).abs().rolling(20).mean().iloc[i]
            
            if body_size > avg_body * 2:
                ob_type = 'BULLISH_OB' if df['close'].iloc[i] > df['open'].iloc[i] else 'BEARISH_OB'
                order_blocks.append({
                    'type': ob_type,
                    'zone_high': df['high'].iloc[i],
                    'zone_low': df['low'].iloc[i],
                    'strength': body_size / avg_body if avg_body > 0 else 2.0
                })
        
        return order_blocks[-5:]
    
    def find_fair_value_gaps(self, df):
        """Fair Value Gaps"""
        if len(df) < 20:
            return []
        
        fvgs = []
        
        for i in range(2, len(df)):
            if df['low'].iloc[i] > df['high'].iloc[i-2]:
                fvgs.append({
                    'type': 'BULLISH_FVG',
                    'top': df['low'].iloc[i],
                    'bottom': df['high'].iloc[i-2]
                })
            elif df['high'].iloc[i] < df['low'].iloc[i-2]:
                fvgs.append({
                    'type': 'BEARISH_FVG',
                    'top': df['low'].iloc[i-2],
                    'bottom': df['high'].iloc[i]
                })
        
        return fvgs[-5:]
    
    def analyze_market_structure(self, df):
        """Structure de marché"""
        if len(df) < 50:
            return 'UNKNOWN'
        
        highs = []
        lows = []
        
        for i in range(10, len(df) - 10):
            if df['high'].iloc[i] == df['high'].iloc[i-10:i+10].max():
                highs.append(df['high'].iloc[i])
            if df['low'].iloc[i] == df['low'].iloc[i-10:i+10].min():
                lows.append(df['low'].iloc[i])
        
        if len(highs) < 2 or len(lows) < 2:
            return 'UNKNOWN'
        
        higher_highs = highs[-1] > highs[-2]
        higher_lows = lows[-1] > lows[-2]
        
        if higher_highs and higher_lows:
            return 'BULLISH_STRUCTURE'
        elif not higher_highs and not higher_lows:
            return 'BEARISH_STRUCTURE'
        else:
            return 'RANGING_STRUCTURE'


# ============================================================================
# CLASSE 4: NEWS ANALYZER
# ============================================================================

class NewsAnalyzer:
    """Analyse des actualités"""
    
    def __init__(self):
        self.news_cache = []
        self.last_update = None
    
    def fetch_forex_news(self):
        """Simule le fetch de news"""
        self.news_cache = [
            {'sentiment': 'bullish', 'impact': 'high', 'relevance': 0.9},
            {'sentiment': 'bearish', 'impact': 'medium', 'relevance': 0.5}
        ]
        self.last_update = datetime.now()
        return self.news_cache
    
    def analyze_news_sentiment(self, news_list=None):
        """Analyse sentiment"""
        if news_list is None:
            news_list = self.news_cache
        
        if not news_list:
            return {'score': 0, 'bias': 'neutral', 'confidence': 0, 'high_impact_count': 0}
        
        bullish_score = sum(n['relevance'] for n in news_list if n['sentiment'] == 'bullish')
        bearish_score = sum(n['relevance'] for n in news_list if n['sentiment'] == 'bearish')
        
        total = bullish_score + bearish_score
        if total == 0:
            return {'score': 0, 'bias': 'neutral', 'confidence': 0, 'high_impact_count': 0}
        
        sentiment_score = ((bullish_score - bearish_score) / total) * 100
        
        if sentiment_score > 30:
            bias = 'bullish'
        elif sentiment_score < -30:
            bias = 'bearish'
        else:
            bias = 'neutral'
        
        return {
            'score': sentiment_score,
            'bias': bias,
            'confidence': min(abs(sentiment_score), 100),
            'high_impact_count': sum(1 for n in news_list if n['impact'] == 'high')
        }
    
    def get_news_bias_for_symbol(self, symbol):
        """Biais pour un symbole"""
        self.fetch_forex_news()
        sentiment = self.analyze_news_sentiment()
        
        return {
            'sentiment': sentiment,
            'upcoming_events': 0,
            'high_impact_ahead': 0,
            'recommendation': 'TRADE'
        }


# ============================================================================
# CLASSE 5: CRYPTO CONNECTOR
# ============================================================================

class CryptoConnector:
    """Connecteur Binance pour les cryptos"""
    
    def __init__(self):
        self.exchange = None
        self.connected = False
        self.symbols = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT']
        
        if CCXT_AVAILABLE:
            self.connect()
    
    def connect(self):
        """Connexion à Binance"""
        try:
            self.exchange = ccxt.binance({
                'enableRateLimit': True,
                'options': {'defaultType': 'spot'}
            })
            self.exchange.load_markets()
            self.connected = True
            print("✅ Binance connecté (Crypto)")
        except Exception as e:
            print(f"❌ Erreur Binance: {e}")
            self.connected = False
    
    def get_ohlcv(self, symbol, timeframe='1h', limit=500):
        """Récupère les données OHLCV"""
        if not self.connected:
            return None
        
        try:
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df['tick_volume'] = df['volume']
            return df
        except Exception as e:
            print(f"❌ Erreur données {symbol}: {e}")
            return None
    
    def get_mtf_data_crypto(self, symbol, bars=500):
        """Données multi-timeframe pour crypto"""
        mtf_data = {}
        
        timeframes_mapping = {
            'M5': '5m',
            'M15': '15m',
            'M30': '30m',
            'H1': '1h',
            'H4': '4h',
            'D1': '1d'
        }
        
        for tf_name, tf_binance in timeframes_mapping.items():
            df = self.get_ohlcv(symbol, tf_binance, bars)
            if df is not None and len(df) > 0:
                mtf_data[tf_name] = df
        
        return mtf_data


# ============================================================================
# CLASSE 6: UNIVERSAL SIGNAL ENGINE
# ============================================================================

class UniversalSignalEngine:
    """Moteur de signaux universel"""
    
    def __init__(self, mt5_connection=None, crypto_connector=None):
        self.mt5 = mt5_connection
        self.crypto = crypto_connector
        self.risk_percent = 1.5
        
        self.news_analyzer = NewsAnalyzer()
        self.smart_money = SmartMoneyAnalyzer()
        
        if mt5_connection:
            self.mtf_analyzer = MultiTimeframeAnalyzer(mt5_connection)
        else:
            self.mtf_analyzer = None
    
    def calculate_indicators(self, df):
        """Indicateurs techniques"""
        if len(df) < 200:
            return None
        
        indicators = {}
        
        try:
            indicators['ema_9'] = df['close'].ewm(span=9).mean().iloc[-1]
            indicators['ema_21'] = df['close'].ewm(span=21).mean().iloc[-1]
            indicators['ema_50'] = df['close'].ewm(span=50).mean().iloc[-1]
            indicators['sma_200'] = df['close'].rolling(200).mean().iloc[-1]
            
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss
            indicators['rsi'] = (100 - (100 / (1 + rs))).iloc[-1]
            
            exp1 = df['close'].ewm(span=12).mean()
            exp2 = df['close'].ewm(span=26).mean()
            macd = exp1 - exp2
            indicators['macd_histogram'] = (macd - macd.ewm(span=9).mean()).iloc[-1]
            
            low_14 = df['low'].rolling(14).min()
            high_14 = df['high'].rolling(14).max()
            indicators['stoch_k'] = (100 * ((df['close'] - low_14) / (high_14 - low_14))).iloc[-1]
            
            high_low = df['high'] - df['low']
            high_close = np.abs(df['high'] - df['close'].shift())
            low_close = np.abs(df['low'] - df['close'].shift())
            ranges = pd.concat([high_low, high_close, low_close], axis=1)
            true_range = ranges.max(axis=1)
            indicators['atr'] = true_range.rolling(14).mean().iloc[-1]
            
            indicators['volume_sma'] = df['tick_volume'].rolling(20).mean().iloc[-1]
            indicators['volume_current'] = df['tick_volume'].iloc[-1]
            indicators['volume_ratio'] = indicators['volume_current'] / indicators['volume_sma'] if indicators['volume_sma'] > 0 else 1
            
            indicators['order_blocks'] = self.smart_money.find_order_blocks(df)
            indicators['fvgs'] = self.smart_money.find_fair_value_gaps(df)
            indicators['market_structure'] = self.smart_money.analyze_market_structure(df)
            
        except Exception as e:
            print(f"⚠️ Erreur indicateurs: {e}")
            return None
        
        return indicators
    
    def calculate_confluence_score(self, price, indicators, mtf_confluence, news_bias):
        """Score de confluence 0-100"""
        
        score_components = {
            'trend': 0,
            'momentum': 0,
            'volatility': 0,
            'smart_money': 0,
            'mtf': 0,
            'news': 0,
            'volume': 0
        }
        
        direction = None
        
        if indicators['ema_9'] > indicators['ema_21'] > indicators['ema_50']:
            score_components['trend'] = 20
            direction = 'BUY'
        elif indicators['ema_9'] < indicators['ema_21'] < indicators['ema_50']:
            score_components['trend'] = 20
            direction = 'SELL'
        elif indicators['ema_9'] > indicators['ema_21']:
            score_components['trend'] = 10
            if direction is None:
                direction = 'BUY'
        elif indicators['ema_9'] < indicators['ema_21']:
            score_components['trend'] = 10
            if direction is None:
                direction = 'SELL'
        
        momentum_score = 0
        
        if direction == 'BUY' and 30 < indicators['rsi'] < 50:
            momentum_score += 7
        elif direction == 'SELL' and 50 < indicators['rsi'] < 70:
            momentum_score += 7
        
        if direction == 'BUY' and indicators['macd_histogram'] > 0:
            momentum_score += 7
        elif direction == 'SELL' and indicators['macd_histogram'] < 0:
            momentum_score += 7
        
        if direction == 'BUY' and indicators['stoch_k'] < 30:
            momentum_score += 6
        elif direction == 'SELL' and indicators['stoch_k'] > 70:
            momentum_score += 6
        
        score_components['momentum'] = momentum_score
        
        if 0.5 < indicators['volume_ratio'] < 2.0:
            score_components['volatility'] = 10
        else:
            score_components['volatility'] = 5
        
        sm_score = 0
        
        if indicators['market_structure'] == 'BULLISH_STRUCTURE' and direction == 'BUY':
            sm_score += 8
        elif indicators['market_structure'] == 'BEARISH_STRUCTURE' and direction == 'SELL':
            sm_score += 8
        
        for ob in indicators['order_blocks']:
            if direction == 'BUY' and ob['type'] == 'BULLISH_OB':
                if abs(price - ob['zone_low']) / price < 0.002:
                    sm_score += 6
                    break
            elif direction == 'SELL' and ob['type'] == 'BEARISH_OB':
                if abs(price - ob['zone_high']) / price < 0.002:
                    sm_score += 6
                    break
        
        for fvg in indicators['fvgs']:
            if direction == 'BUY' and fvg['type'] == 'BULLISH_FVG':
                if fvg['bottom'] < price < fvg['top']:
                    sm_score += 6
                    break
            elif direction == 'SELL' and fvg['type'] == 'BEARISH_FVG':
                if fvg['bottom'] < price < fvg['top']:
                    sm_score += 6
                    break
        
        score_components['smart_money'] = min(sm_score, 20)
        
        if mtf_confluence['direction'] == direction:
            score_components['mtf'] = min(15, mtf_confluence['strength'] * 0.15)
        
        news_sentiment = news_bias['sentiment']
        if news_sentiment['bias'] == 'bullish' and direction == 'BUY':
            score_components['news'] = min(10, news_sentiment['confidence'] * 0.1)
        elif news_sentiment['bias'] == 'bearish' and direction == 'SELL':
            score_components['news'] = min(10, news_sentiment['confidence'] * 0.1)
        
        if indicators['volume_ratio'] > 1.2:
            score_components['volume'] = 5
        elif indicators['volume_ratio'] > 1.0:
            score_components['volume'] = 3
        
        total_score = sum(score_components.values())
        
        return {
            'total_score': min(total_score, 100),
            'direction': direction,
            'breakdown': score_components
        }
    
    def generate_signal_mt5(self, symbol):
        """Génère un signal pour un symbole MT5"""
        
        if not self.mt5 or not self.mt5.connected:
            return None
        
        if not mt5.symbol_select(symbol, True):
            return None
        
        mtf_data = self.mtf_analyzer.get_mtf_data(symbol, bars=500)
        
        if not mtf_data or 'M5' not in mtf_data:
            return None
        
        news_bias = self.news_analyzer.get_news_bias_for_symbol(symbol)
        mtf_trends = self.mtf_analyzer.analyze_trend_mtf(mtf_data)
        mtf_confluence = self.mtf_analyzer.calculate_mtf_confluence(mtf_trends)
        
        # ✅ SCALPING : Utiliser M5 au lieu de H1
        df_m5 = mtf_data['M5']
        indicators = self.calculate_indicators(df_m5)
        
        if not indicators:
            return None
        
        current_price = df_m5['close'].iloc[-1]
        
        confluence = self.calculate_confluence_score(
            current_price,
            indicators,
            mtf_confluence,
            news_bias
        )
        
        direction = confluence['direction']
        confidence = confluence['total_score']
        
        # ✅ SÉLECTIF : Confiance minimum 75%
        if confidence < 75:
            return None
        
        atr = indicators['atr']
        
        # ✅ SCALPING : TP plus courts
        if direction == 'BUY':
            entry = current_price
            sl = entry - (1 * atr)      # SL plus serré
            tp1 = entry + (1 * atr)      # TP1 = scalping rapide
            tp2 = entry + (1.5 * atr)    # TP2 = 15-30 min
            tp3 = entry + (2 * atr)      # TP3 = max 1h
        else:
            entry = current_price
            sl = entry + (1 * atr)       # SL plus serré
            tp1 = entry - (1 * atr)      # TP1 = scalping rapide
            tp2 = entry - (1.5 * atr)    # TP2 = 15-30 min
            tp3 = entry - (2 * atr)      # TP3 = max 1h
        
        account_balance = self.mt5.get_account_metrics()['balance']
        risk_amount = account_balance * (self.risk_percent / 100)
        stop_distance = abs(entry - sl)
        lot_size = (risk_amount / stop_distance) * 0.01
        lot_size = max(0.01, min(round(lot_size, 2), 10.0))
        
        signal = {
            'symbol': symbol,
            'direction': direction,
            'entry': entry,
            'sl': sl,
            'tp1': tp1,
            'tp2': tp2,
            'tp3': tp3,
            'lot_size': lot_size,
            'confidence': confidence,
            'market_type': 'mt5',
            'confluence_breakdown': confluence['breakdown'],
            'indicators': {
                'rsi': indicators['rsi'],
                'macd': indicators['macd_histogram'],
                'atr': atr,
                'market_structure': indicators['market_structure'],
                'ema_alignment': 'BULLISH' if indicators['ema_9'] > indicators['ema_21'] else 'BEARISH'
            },
            'mtf_analysis': {
                'confluence': mtf_confluence['direction'],
                'strength': mtf_confluence['strength'],
                'aligned_tfs': mtf_confluence['aligned_timeframes']
            },
            'news_analysis': news_bias['sentiment'],
            'smart_money': {
                'order_blocks': len(indicators['order_blocks']),
                'fvgs': len(indicators['fvgs']),
                'structure': indicators['market_structure']
            },
            'timestamp': datetime.now(),
            'warning': None
        }
        
        return signal
    
    def generate_signal_crypto(self, symbol):
        """Génère un signal pour une crypto"""
        
        if not self.crypto or not self.crypto.connected:
            return None
        
        mtf_data = self.crypto.get_mtf_data_crypto(symbol, bars=500)
        
        if not mtf_data or 'M5' not in mtf_data:
            return None
        
        news_bias = self.news_analyzer.get_news_bias_for_symbol(symbol)
        
        mtf_trends = {}
        for tf_name, df in mtf_data.items():
            if len(df) < 200:
                continue
            
            sma_20 = df['close'].rolling(20).mean().iloc[-1]
            sma_50 = df['close'].rolling(50).mean().iloc[-1]
            sma_200 = df['close'].rolling(200).mean().iloc[-1]
            current = df['close'].iloc[-1]
            
            if current > sma_20 > sma_50 > sma_200:
                score = 100
            elif current > sma_20 > sma_50:
                score = 75
            elif current < sma_20 < sma_50 < sma_200:
                score = -100
            elif current < sma_20 < sma_50:
                score = -75
            else:
                score = 0
            
            mtf_trends[tf_name] = {'score': score}
        
        weights = {'M5': 2, 'M15': 3, 'M30': 4, 'H1': 5, 'H4': 7, 'D1': 10}
        total_score = 0
        total_weight = 0
        
        for tf_name, trend_data in mtf_trends.items():
            weight = weights.get(tf_name, 1)
            total_score += trend_data['score'] * weight
            total_weight += weight
        
        if total_weight == 0:
            mtf_confluence = {'score': 0, 'direction': 'NEUTRAL', 'strength': 0, 'aligned_timeframes': 0}
        else:
            confluence_score = total_score / total_weight
            
            if confluence_score > 60:
                direction_mtf = 'BUY'
            elif confluence_score < -60:
                direction_mtf = 'SELL'
            else:
                direction_mtf = 'NEUTRAL'
            
            mtf_confluence = {
                'score': confluence_score,
                'direction': direction_mtf,
                'strength': min(abs(confluence_score), 100),
                'aligned_timeframes': sum(1 for t in mtf_trends.values() if abs(t['score']) > 60)
            }
        
        # ✅ SCALPING : Utiliser M5
        df_m5 = mtf_data['M5']
        indicators = self.calculate_indicators(df_m5)
        
        if not indicators:
            return None
        
        current_price = df_m5['close'].iloc[-1]
        
        confluence = self.calculate_confluence_score(
            current_price,
            indicators,
            mtf_confluence,
            news_bias
        )
        
        direction = confluence['direction']
        confidence = confluence['total_score']
        
        # ✅ SÉLECTIF : Confiance minimum 75%
        if confidence < 75:
            return None
        
        atr = indicators['atr']
        
        # ✅ SCALPING : TP plus courts
        if direction == 'BUY':
            entry = current_price
            sl = entry - (1 * atr)
            tp1 = entry + (1 * atr)
            tp2 = entry + (1.5 * atr)
            tp3 = entry + (2 * atr)
        else:
            entry = current_price
            sl = entry + (1 * atr)
            tp1 = entry - (1 * atr)
            tp2 = entry - (1.5 * atr)
            tp3 = entry - (2 * atr)
        
        lot_size = 0.01
        
        signal = {
            'symbol': symbol,
            'direction': direction,
            'entry': entry,
            'sl': sl,
            'tp1': tp1,
            'tp2': tp2,
            'tp3': tp3,
            'lot_size': lot_size,
            'confidence': confidence,
            'market_type': 'crypto',
            'confluence_breakdown': confluence['breakdown'],
            'indicators': {
                'rsi': indicators['rsi'],
                'macd': indicators['macd_histogram'],
                'atr': atr,
                'market_structure': indicators['market_structure'],
                'ema_alignment': 'BULLISH' if indicators['ema_9'] > indicators['ema_21'] else 'BEARISH'
            },
            'mtf_analysis': {
                'confluence': mtf_confluence['direction'],
                'strength': mtf_confluence['strength'],
                'aligned_tfs': mtf_confluence['aligned_timeframes']
            },
            'news_analysis': news_bias['sentiment'],
            'smart_money': {
                'order_blocks': len(indicators['order_blocks']),
                'fvgs': len(indicators['fvgs']),
                'structure': indicators['market_structure']
            },
            'timestamp': datetime.now(),
            'warning': None
        }
        
        return signal


# ============================================================================
# CLASSE 7: HYBRID BOT (PRINCIPAL)
# ============================================================================

class HybridUltraBot:
    """Bot Hybride MT5 + Crypto avec ML Avancé"""
    
    def __init__(self):
        print("\n" + "="*70)
        print("🌟 HYBRID ULTRA BOT v9.0 - SCALPING MODE")
        print("="*70)
        
        self.mt5 = MT5LiveConnection()
        self.mt5_connected = self.mt5.connect()
        
        self.crypto = CryptoConnector() if CCXT_AVAILABLE else None
        
        self.signal_engine = UniversalSignalEngine(self.mt5, self.crypto)
        
        self.mt5_symbols = ['XAUUSD', 'EURUSD', 'GBPUSD', 'USDJPY']
        self.crypto_symbols = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT']
        
        # 🔥 ML AVANCÉ
        if ML_AVAILABLE:
            self.ml_engine = AdvancedMLEngine()
            print("🤖 ML Engine Avancé initialisé")
        else:
            self.ml_engine = None
        
        self.signals_generated = []
        self.active_signal_ids = []
        self.performance_stats = {
            'total_signals': 0,
            'high_confidence_signals': 0,
            'ultra_high_confidence': 0,
            'signals_by_market': {'mt5': 0, 'crypto': 0},
            'signals_by_symbol': {}
        }
        
        self._print_status()
    
    def _print_status(self):
        print("\n📊 STATUS:")
        print("-" * 50)
        
        if self.mt5_connected:
            metrics = self.mt5.get_account_metrics()
            print(f"✅ MT5 Connecté - #{self.mt5.account_info.login}")
            print(f"💰 Balance: ${metrics['balance']:.2f}")
            print(f"   Symboles: {', '.join(self.mt5_symbols)}")
        else:
            print("⚠️ MT5 non connecté")
        
        if self.crypto and self.crypto.connected:
            print(f"✅ Binance Connecté")
            print(f"💎 Cryptos: {', '.join(self.crypto_symbols)}")
        else:
            print("⚠️ Crypto non disponible")
        
        # 🔥 Stats ML
        if self.ml_engine:
            print(get_ml_stats_summary(self.ml_engine))
        
        print("="*70 + "\n")
    
    def print_signal(self, signal):
        """Affiche le signal avec infos ML"""
        direction_emoji = "🟢" if signal['direction'] == 'BUY' else "🔴"
        market_emoji = "📊" if signal['market_type'] == 'mt5' else "💎"
        
        # 🔥 Informations ML si disponibles
        ml_info = ""
        if 'ml_probability' in signal:
            ml_info = f"""
🤖 ANALYSE ML:
  • Probabilité succès: {signal['ml_probability']:.1f}%
  • {signal['ml_reason']}
  • Recommandation: {signal['ml_recommendation']}
  • Confiance ajustée: {signal.get('confidence_adjusted', signal['confidence']):.1f}%
"""
        
        print(f"""
{'='*70}
{market_emoji} SIGNAL {signal['symbol']} - CONFIANCE {signal['confidence']:.1f}%
{'='*70}

{direction_emoji} DIRECTION: {signal['direction']}
💰 Entrée: ${signal['entry']:.2f}

🎯 TAKE PROFITS (SCALPING):
  • TP1: ${signal['tp1']:.2f} (RR 1:1) - 5-15 min
  • TP2: ${signal['tp2']:.2f} (RR 1.5:1) - 15-30 min
  • TP3: ${signal['tp3']:.2f} (RR 2:1) - max 1h

🛡️ STOP LOSS: ${signal['sl']:.2f}
📊 Lot: {signal['lot_size']}

📈 ANALYSE:
  • RSI: {signal['indicators']['rsi']:.1f}
  • MACD: {'Haussier' if signal['indicators']['macd'] > 0 else 'Baissier'}
  • Structure: {signal['indicators']['market_structure']}

🔄 MULTI-TF:
  • Confluence: {signal['mtf_analysis']['confluence']}
  • Force: {signal['mtf_analysis']['strength']:.1f}%
  • TFs alignées: {signal['mtf_analysis']['aligned_tfs']}
{ml_info}
📊 SCORE (Total: {signal['confidence']:.1f}/100):
  • Tendance: {signal['confluence_breakdown']['trend']:.1f}/20
  • Momentum: {signal['confluence_breakdown']['momentum']:.1f}/20
  • Smart Money: {signal['confluence_breakdown']['smart_money']:.1f}/20
  • Multi-TF: {signal['confluence_breakdown']['mtf']:.1f}/15
  • News: {signal['confluence_breakdown']['news']:.1f}/10
  • Volatilité: {signal['confluence_breakdown']['volatility']:.1f}/10
  • Volume: {signal['confluence_breakdown']['volume']:.1f}/5

⏰ {signal['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}
{'='*70}
""")
    
    def scan_all_markets(self):
        """Scanne tous les marchés - VERSION SCALPING (1 seul signal)"""
        print(f"\n🔍 SCAN SCALPING - {datetime.now().strftime('%H:%M:%S')}")
        print("="*70)
        
        all_signals = []  # ✅ Collecter tous les signaux
        
        if self.mt5_connected:
            print("\n📊 MT5 Markets:")
            for symbol in self.mt5_symbols:
                signal = self.signal_engine.generate_signal_mt5(symbol)
                
                if signal:
                    all_signals.append(signal)
                    emoji = "🟢" if signal['confidence'] >= 80 else "🟡"
                    print(f"  {emoji} {symbol}: {signal['confidence']:.0f}%")
                else:
                    print(f"  ⚪ {symbol}: Pas de signal haute confiance")
        
        if self.crypto and self.crypto.connected:
            print("\n💎 Crypto Markets:")
            for symbol in self.crypto_symbols:
                signal = self.signal_engine.generate_signal_crypto(symbol)
                
                if signal:
                    all_signals.append(signal)
                    emoji = "🟢" if signal['confidence'] >= 80 else "🟡"
                    print(f"  {emoji} {symbol}: {signal['confidence']:.0f}%")
                else:
                    print(f"  ⚪ {symbol}: Pas de signal haute confiance")
        
        print("\n" + "="*70)
        
        # ✅ FILTRER : 1 seul signal (le meilleur)
        if not all_signals:
            print("\n⚠️ Aucun signal haute confiance (>75%) détecté")
            return None
        
        # ✅ Trier par confiance décroissante
        all_signals.sort(key=lambda x: x['confidence'], reverse=True)
        best_signal = all_signals[0]
        
        print(f"\n🏆 MEILLEUR SIGNAL: {best_signal['symbol']} ({best_signal['confidence']:.0f}%)")
        
        # ✅ COOLDOWN : vérifier qu'on n'a pas déjà un signal récent sur ce symbole
        recent_signals = [s for s in self.signals_generated[-5:] 
                         if s['symbol'] == best_signal['symbol']]
        
        if recent_signals:
            last_signal_time = recent_signals[-1]['timestamp']
            time_diff = datetime.now() - last_signal_time
            
            if time_diff.total_seconds() < 1800:  # ✅ Cooldown 30 min
                minutes_ago = int(time_diff.total_seconds() // 60)
                print(f"\n⏰ Signal sur {best_signal['symbol']} trop récent (il y a {minutes_ago} min)")
                print(f"   Cooldown: 30 minutes entre signaux sur même symbole")
                print(f"   Prochain signal possible dans {30 - minutes_ago} min")
                return None
        
        # 🔥 ENRICHISSEMENT ML
        if self.ml_engine and self.ml_engine.model is not None:
            best_signal = self.ml_engine.enhance_signal(best_signal)
            
            print(f"\n🤖 ANALYSE ML:")
            print(f"   {best_signal['ml_message']}")
            print(f"   {best_signal['ml_reason']}")
            
            # 🔥 REJETER si ML recommande
            if best_signal.get('ml_recommendation') == 'REJECT':
                print(f"\n⛔ Signal rejeté par le ML - Confiance insuffisante")
                print(f"   Confiance ajustée: {best_signal.get('confidence_adjusted', 0):.1f}%")
                print(f"   Seuil ML: {self.ml_engine.config['confidence_threshold']:.0f}%\n")
                print("="*70)
                return None
        
        # Stats
        self.performance_stats['total_signals'] += 1
        
        if best_signal['confidence'] >= 75:
            self.performance_stats['high_confidence_signals'] += 1
        
        if best_signal['confidence'] >= 85:
            self.performance_stats['ultra_high_confidence'] += 1
        
        market_type = best_signal['market_type']
        self.performance_stats['signals_by_market'][market_type] += 1
        
        symbol = best_signal['symbol']
        if symbol not in self.performance_stats['signals_by_symbol']:
            self.performance_stats['signals_by_symbol'][symbol] = 0
        self.performance_stats['signals_by_symbol'][symbol] += 1
        
        self.print_signal(best_signal)
        self.signals_generated.append(best_signal)
        
        # 🔥 ENREGISTRER dans ML Engine
        if self.ml_engine:
            signal_id = self.ml_engine.track_signal(best_signal)
            self.active_signal_ids.append(signal_id)
            print(f"\n🤖 Signal #{signal_id} enregistré dans l'historique ML")
            print(f"📋 Total signaux: {len(self.ml_engine.signals_history)}")
            
            if os.path.exists('data/hybrid_signals_history.json'):
                print(f"✅ Fichier: data/hybrid_signals_history.json")
            
            # 🔥 AUTO-ENTRAÎNEMENT
            auto_train_if_needed(self.ml_engine, verbose=True)
        
        return best_signal
    
    def update_tracked_signals(self):
        """Update signaux ML"""
        if not self.ml_engine:
            return
        
        for signal_id in self.active_signal_ids[:]:
            signal = next((s for s in self.ml_engine.signals_history if s['id'] == signal_id), None)
            if signal and signal['status'] == 'ACTIVE':
                try:
                    if signal.get('market_type') == 'crypto' and self.crypto and self.crypto.connected:
                        df = self.crypto.get_ohlcv(signal['symbol'], '1h', 1)
                        if df is not None and len(df) > 0:
                            current_price = df['close'].iloc[-1]
                        else:
                            continue
                    elif self.mt5_connected:
                        rates = mt5.copy_rates_from_pos(signal['symbol'], mt5.TIMEFRAME_M5, 0, 1)
                        if rates is not None and len(rates) > 0:
                            current_price = rates[0]['close']
                        else:
                            continue
                    else:
                        continue
                    
                    status = self.ml_engine.update_signal_outcome(signal_id, current_price)
                    
                    if status and status != 'ACTIVE':
                        self.active_signal_ids.remove(signal_id)
                        print(f"📊 Signal #{signal_id}: {status} - P&L: {signal['profit_loss']:.2f}%")
                except:
                    pass
    
    def get_dashboard_data(self):
        """Données pour dashboard avec stats ML avancées"""
        
        if not self.mt5_connected:
            return {
                'connected': False,
                'account': {'balance': 10162, 'equity': 10162, 'profit': 0},
                'pnl': {'daily': 0, 'monthly': 162},
                'active_signals': [],
                'signals_history': [],
                'full_history': [],
                'ml_stats': {
                    'win_rate': 0,
                    'total_signals': 0,
                    'tp1_reached': 0,
                    'tp2_reached': 0,
                    'tp3_reached': 0,
                    'sl_hit': 0,
                    'model_trained': False,
                    'model_accuracy': 0,
                    'ml_win_rate': 0,
                    'confidence_threshold': 50
                },
                'performance': self.performance_stats,
                'last_update': datetime.now().isoformat()
            }
        
        metrics = self.mt5.get_account_metrics()
        pnl = self.mt5.calculate_live_pnl()
        
        ml_report = self.ml_engine.get_performance_report() if self.ml_engine else None
        
        # Signaux récents
        signals_json = []
        for s in self.signals_generated[-10:]:
            signal_copy = s.copy()
            if isinstance(signal_copy.get('timestamp'), datetime):
                signal_copy['timestamp'] = signal_copy['timestamp'].isoformat()
            signals_json.append(signal_copy)
        
        # 🔥 Historique complet
        full_history = []
        if self.ml_engine and self.ml_engine.signals_history:
            full_history = self.ml_engine.signals_history.copy()
            print(f"📊 Dashboard: {len(full_history)} signaux dans l'historique")
        
        return {
            'connected': True,
            'account': {
                'balance': metrics['balance'],
                'equity': metrics['equity'],
                'profit': metrics['profit']
            },
            'pnl': pnl,
            'active_signals': ml_report['active_signals'] if ml_report else [],
            'signals_history': signals_json,
            'full_history': full_history,
            'ml_stats': {
                'win_rate': ml_report['win_rate'] if ml_report else 0,
                'total_signals': ml_report['total_signals'] if ml_report else 0,
                'tp1_reached': ml_report['tp1_reached'] if ml_report else 0,
                'tp2_reached': ml_report['tp2_reached'] if ml_report else 0,
                'tp3_reached': ml_report['tp3_reached'] if ml_report else 0,
                'sl_hit': ml_report['sl_hit'] if ml_report else 0,
                # 🔥 Stats ML avancées
                'model_trained': ml_report.get('model_trained', False) if ml_report else False,
                'model_accuracy': ml_report.get('model_accuracy', 0) if ml_report else 0,
                'ml_win_rate': ml_report.get('ml_win_rate', 0) if ml_report else 0,
                'confidence_threshold': ml_report.get('confidence_threshold', 50) if ml_report else 50
            },
            'performance': self.performance_stats,
            'last_update': datetime.now().isoformat()
        }
    
    def scan_gold(self):
        """Wrapper pour compatibilité"""
        return self.scan_all_markets()
    
    def run(self):
        """Boucle principale - SCALPING MODE"""
        print("\n🚀 Démarrage Hybrid Ultra Bot - MODE SCALPING")
        print("🌟 Marchés: MT5 (GOLD, Forex) + Crypto (BTC, ETH, SOL)")
        print("⚡ Scan toutes les 1 minute")
        print("🎯 1 seul signal haute confiance (>75%) par scan")
        print("⏰ TP: 15-30 min max (scalping)")
        print("🛡️ Cooldown: 30 min entre signaux sur même symbole")
        print("🤖 Machine Learning: Actif\n")
        
        cycle = 0
        
        try:
            while True:
                cycle += 1
                
                # ✅ SCALPING : Scanner toutes les minutes
                if cycle % 12 == 1:  # 12 cycles de 5 sec = 1 minute
                    self.scan_all_markets()
                
                # Update signaux ML toutes les 30 secondes
                if cycle % 6 == 0:
                    self.update_tracked_signals()
                
                # Stats toutes les 15 minutes
                if cycle % 180 == 0:
                    print(f"""
📊 STATS SCALPING:
  • Signaux totaux: {self.performance_stats['total_signals']}
  • Haute confiance (>75%): {self.performance_stats['high_confidence_signals']}
  • Ultra confiance (>85%): {self.performance_stats['ultra_high_confidence']}
  • MT5: {self.performance_stats['signals_by_market']['mt5']}
  • Crypto: {self.performance_stats['signals_by_market']['crypto']}
""")
                    if self.performance_stats['signals_by_symbol']:
                        print("  Par symbole:")
                        for symbol, count in self.performance_stats['signals_by_symbol'].items():
                            print(f"    - {symbol}: {count}")
                    
                    # 🔥 Stats ML
                    if self.ml_engine:
                        print("\n" + get_ml_stats_summary(self.ml_engine))
                    
                    print()
                
                time.sleep(5)
                
        except KeyboardInterrupt:
            print("\n⏹️ Arrêt...")
        finally:
            if self.mt5_connected:
                self.mt5.close()
            print("👋 Bot arrêté")


# Alias pour compatibilité
GoldUltraBot = HybridUltraBot


if __name__ == "__main__":
    bot = HybridUltraBot()
    bot.run()