"""
GOLD ULTRA BOT v11.0 - SMC/LIQUIDITY/FIBONACCI PURE STRATEGY
Focus: XAUUSD (Gold) uniquement
Stratégie: Smart Money Concepts + Liquidity Pools + Fibonacci Retracement
Objectif: 5-6 signaux par jour minimum

Concepts clés:
- Liquidity Sweeps (Stop Hunts)
- Order Blocks & Fair Value Gaps
- Fibonacci OTE (0.618-0.786)
- Premium/Discount Zones
- Break of Structure (BOS)
- Equal Highs/Lows (Liquidity Pools)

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

# Machine Learning (optionnel)
try:
    from ml_engine_advanced import AdvancedMLEngine, auto_train_if_needed, get_ml_stats_summary
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False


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
    
    def close(self):
        if self.connected:
            mt5.shutdown()
            self.connected = False


# ============================================================================
# CLASSE 2: SMC ANALYZER (SMART MONEY CONCEPTS)
# ============================================================================

class SMCAnalyzer:
    """Analyseur Smart Money Concepts pur"""
    
    def __init__(self):
        pass
    
    def find_swing_points(self, df, lookback=10):
        """Trouve les swing highs et lows"""
        swing_highs = []
        swing_lows = []
        
        for i in range(lookback, len(df) - lookback):
            if df['high'].iloc[i] == df['high'].iloc[i-lookback:i+lookback+1].max():
                swing_highs.append({
                    'index': i,
                    'price': df['high'].iloc[i],
                    'time': df['time'].iloc[i] if 'time' in df.columns else i
                })
            
            if df['low'].iloc[i] == df['low'].iloc[i-lookback:i+lookback+1].min():
                swing_lows.append({
                    'index': i,
                    'price': df['low'].iloc[i],
                    'time': df['time'].iloc[i] if 'time' in df.columns else i
                })
        
        return swing_highs, swing_lows
    
    def detect_liquidity_sweeps(self, df):
        """Détecte les Liquidity Sweeps (Stop Hunts)"""
        swing_highs, swing_lows = self.find_swing_points(df, lookback=5)
        
        if len(df) < 20:
            return []
        
        sweeps = []
        
        # Vérifie les 10 dernières bougies
        for i in range(max(0, len(df) - 10), len(df)):
            candle_low = df['low'].iloc[i]
            candle_high = df['high'].iloc[i]
            candle_close = df['close'].iloc[i]
            
            # Bullish Sweep: casse un low puis ferme au-dessus
            for swing in swing_lows[-5:]:
                if swing['index'] < i - 3:
                    if candle_low < swing['price'] and candle_close > swing['price']:
                        sweeps.append({
                            'type': 'BULLISH_SWEEP',
                            'level': swing['price'],
                            'candle_index': i,
                            'distance': i - swing['index']
                        })
            
            # Bearish Sweep: casse un high puis ferme en dessous
            for swing in swing_highs[-5:]:
                if swing['index'] < i - 3:
                    if candle_high > swing['price'] and candle_close < swing['price']:
                        sweeps.append({
                            'type': 'BEARISH_SWEEP',
                            'level': swing['price'],
                            'candle_index': i,
                            'distance': i - swing['index']
                        })
        
        return sweeps[-5:]  # 5 derniers sweeps
    
    def find_equal_highs_lows(self, df, tolerance=0.0015):
        """Trouve les Equal Highs/Lows (Liquidity Pools)"""
        swing_highs, swing_lows = self.find_swing_points(df)
        
        equal_highs = []
        equal_lows = []
        
        # Compare les swings récents
        for i in range(max(0, len(swing_highs) - 10), len(swing_highs) - 1):
            for j in range(i + 1, len(swing_highs)):
                price_diff = abs(swing_highs[i]['price'] - swing_highs[j]['price'])
                if price_diff / swing_highs[i]['price'] < tolerance:
                    equal_highs.append({
                        'level': (swing_highs[i]['price'] + swing_highs[j]['price']) / 2,
                        'count': 2,
                        'type': 'EQUAL_HIGHS'
                    })
        
        for i in range(max(0, len(swing_lows) - 10), len(swing_lows) - 1):
            for j in range(i + 1, len(swing_lows)):
                price_diff = abs(swing_lows[i]['price'] - swing_lows[j]['price'])
                if price_diff / swing_lows[i]['price'] < tolerance:
                    equal_lows.append({
                        'level': (swing_lows[i]['price'] + swing_lows[j]['price']) / 2,
                        'count': 2,
                        'type': 'EQUAL_LOWS'
                    })
        
        return {
            'equal_highs': equal_highs[-3:],
            'equal_lows': equal_lows[-3:]
        }
    
    def detect_break_of_structure(self, df):
        """Détecte Break of Structure (BOS)"""
        swing_highs, swing_lows = self.find_swing_points(df)
        
        if len(swing_highs) < 2 or len(swing_lows) < 2:
            return None
        
        current_price = df['close'].iloc[-1]
        last_high = swing_highs[-1]['price']
        last_low = swing_lows[-1]['price']
        
        # BOS haussier: prix casse le dernier high
        if current_price > last_high:
            return {
                'type': 'BULLISH_BOS',
                'level': last_high,
                'strength': (current_price - last_high) / last_high * 100
            }
        
        # BOS baissier: prix casse le dernier low
        if current_price < last_low:
            return {
                'type': 'BEARISH_BOS',
                'level': last_low,
                'strength': (last_low - current_price) / last_low * 100
            }
        
        return None
    
    def find_order_blocks(self, df):
        """Trouve les Order Blocks"""
        if len(df) < 50:
            return []
        
        order_blocks = []
        
        # Cherche les bougies avec un gros body
        for i in range(20, len(df) - 5):
            body_size = abs(df['close'].iloc[i] - df['open'].iloc[i])
            avg_body = (df['close'] - df['open']).abs().rolling(20).mean().iloc[i]
            
            # Order Block = grosse bougie (>1.5x moyenne)
            if body_size > avg_body * 1.5:
                ob_type = 'BULLISH_OB' if df['close'].iloc[i] > df['open'].iloc[i] else 'BEARISH_OB'
                
                order_blocks.append({
                    'type': ob_type,
                    'zone_high': df['high'].iloc[i],
                    'zone_low': df['low'].iloc[i],
                    'candle_index': i,
                    'strength': body_size / avg_body if avg_body > 0 else 1.5
                })
        
        return order_blocks[-10:]  # 10 derniers OB
    
    def find_fair_value_gaps(self, df):
        """Trouve les Fair Value Gaps (FVG)"""
        if len(df) < 20:
            return []
        
        fvgs = []
        
        # FVG = gap entre 3 bougies consécutives
        for i in range(2, len(df)):
            # FVG haussier: low[i] > high[i-2]
            if df['low'].iloc[i] > df['high'].iloc[i-2]:
                gap_size = df['low'].iloc[i] - df['high'].iloc[i-2]
                fvgs.append({
                    'type': 'BULLISH_FVG',
                    'top': df['low'].iloc[i],
                    'bottom': df['high'].iloc[i-2],
                    'size': gap_size,
                    'candle_index': i
                })
            
            # FVG baissier: high[i] < low[i-2]
            elif df['high'].iloc[i] < df['low'].iloc[i-2]:
                gap_size = df['low'].iloc[i-2] - df['high'].iloc[i]
                fvgs.append({
                    'type': 'BEARISH_FVG',
                    'top': df['low'].iloc[i-2],
                    'bottom': df['high'].iloc[i],
                    'size': gap_size,
                    'candle_index': i
                })
        
        return fvgs[-10:]  # 10 derniers FVG
    
    def calculate_premium_discount(self, df, lookback=100):
        """Calcule Premium/Discount Zones"""
        if len(df) < lookback:
            return None
        
        recent_data = df.iloc[-lookback:]
        swing_high = recent_data['high'].max()
        swing_low = recent_data['low'].min()
        current = df['close'].iloc[-1]
        
        range_size = swing_high - swing_low
        if range_size == 0:
            return None
        
        # Position en %
        position = (current - swing_low) / range_size * 100
        
        if position >= 70:
            zone = 'PREMIUM'
            quality = 'EXCELLENT_SELLS'
        elif position >= 50:
            zone = 'EQUILIBRIUM'
            quality = 'NEUTRAL'
        elif position >= 30:
            zone = 'DISCOUNT'
            quality = 'GOOD_BUYS'
        else:
            zone = 'DEEP_DISCOUNT'
            quality = 'EXCELLENT_BUYS'
        
        return {
            'zone': zone,
            'position': position,
            'quality': quality,
            'swing_high': swing_high,
            'swing_low': swing_low
        }


# ============================================================================
# CLASSE 3: FIBONACCI ANALYZER
# ============================================================================

class FibonacciAnalyzer:
    """Analyseur Fibonacci Retracement"""
    
    def __init__(self):
        pass
    
    def calculate_fibonacci_levels(self, df, lookback=100):
        """Calcule les niveaux Fibonacci"""
        if len(df) < lookback:
            return None
        
        recent_data = df.iloc[-lookback:]
        swing_high = recent_data['high'].max()
        swing_low = recent_data['low'].min()
        diff = swing_high - swing_low
        
        return {
            'swing_high': swing_high,
            'swing_low': swing_low,
            'fib_0': swing_high,
            'fib_236': swing_high - 0.236 * diff,
            'fib_382': swing_high - 0.382 * diff,
            'fib_50': swing_high - 0.5 * diff,
            'fib_618': swing_high - 0.618 * diff,  # OTE niveau 1
            'fib_786': swing_high - 0.786 * diff,  # OTE niveau 2
            'fib_100': swing_low
        }
    
    def find_optimal_trade_entry(self, df, lookback=100):
        """Trouve OTE (Optimal Trade Entry) - Zone 0.618-0.786"""
        fib = self.calculate_fibonacci_levels(df, lookback)
        
        if not fib:
            return None
        
        current = df['close'].iloc[-1]
        
        # OTE haussier (0.618-0.786 depuis le bas)
        ote_bullish_high = fib['fib_618']
        ote_bullish_low = fib['fib_786']
        in_bullish_ote = ote_bullish_low <= current <= ote_bullish_high
        
        # OTE baissier (0.618-0.786 depuis le haut)
        range_size = fib['swing_high'] - fib['swing_low']
        ote_bearish_high = fib['swing_high'] - 0.618 * range_size
        ote_bearish_low = fib['swing_high'] - 0.786 * range_size
        in_bearish_ote = ote_bearish_low <= current <= ote_bearish_high
        
        # Distance aux niveaux clés
        dist_to_618 = abs(current - fib['fib_618']) / current * 100
        dist_to_786 = abs(current - fib['fib_786']) / current * 100
        
        return {
            'in_bullish_ote': in_bullish_ote,
            'in_bearish_ote': in_bearish_ote,
            'fib_618': fib['fib_618'],
            'fib_786': fib['fib_786'],
            'dist_to_618': dist_to_618,
            'dist_to_786': dist_to_786,
            'swing_high': fib['swing_high'],
            'swing_low': fib['swing_low']
        }


# ============================================================================
# CLASSE 4: GOLD SIGNAL ENGINE (SMC/LIQUIDITY/FIBO)
# ============================================================================

class GoldSignalEngine:
    """Moteur de signaux GOLD - Stratégie SMC/Liquidity/Fibo pure"""
    
    def __init__(self, mt5_connection):
        self.mt5 = mt5_connection
        self.smc = SMCAnalyzer()
        self.fib = FibonacciAnalyzer()
        self.symbol = 'XAUUSD'
        self.risk_percent = 1.5
    
    def get_data(self, timeframe=mt5.TIMEFRAME_M5, bars=500):
        """Récupère les données Gold"""
        if not self.mt5 or not self.mt5.connected:
            return None
        
        if not mt5.symbol_select(self.symbol, True):
            return None
        
        rates = mt5.copy_rates_from_pos(self.symbol, timeframe, 0, bars)
        if rates is None or len(rates) == 0:
            return None
        
        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        return df
    
    def calculate_smc_score(self, price, smc_data, fib_data):
        """🎯 Score SMC/Liquidity/Fibo (0-100) - VERSION SIMPLIFIÉE"""
        
        score = 0
        direction = None
        details = []
        
        # ============================================
        # 1. LIQUIDITY SWEEPS (30 points max)
        # ============================================
        sweeps = smc_data['sweeps']
        recent_sweeps = [s for s in sweeps if s['distance'] <= 10]
        
        if recent_sweeps:
            last_sweep = recent_sweeps[-1]
            
            if last_sweep['type'] == 'BULLISH_SWEEP':
                score += 30
                direction = 'BUY'
                details.append(f"✅ Bullish Sweep détecté (niveau {last_sweep['level']:.2f})")
            
            elif last_sweep['type'] == 'BEARISH_SWEEP':
                score += 30
                direction = 'SELL'
                details.append(f"✅ Bearish Sweep détecté (niveau {last_sweep['level']:.2f})")
        
        # ============================================
        # 2. FIBONACCI OTE (25 points max)
        # ============================================
        if fib_data:
            if fib_data['in_bullish_ote']:
                score += 25
                if direction is None:
                    direction = 'BUY'
                details.append(f"✅ Prix dans OTE haussier (0.618-0.786)")
            
            elif fib_data['in_bearish_ote']:
                score += 25
                if direction is None:
                    direction = 'SELL'
                details.append(f"✅ Prix dans OTE baissier (0.618-0.786)")
            
            # Proximité aux niveaux Fib (10 points bonus)
            elif fib_data['dist_to_618'] < 0.5 or fib_data['dist_to_786'] < 0.5:
                score += 10
                details.append(f"✅ Proche d'un niveau Fibonacci clé")
        
        # ============================================
        # 3. ORDER BLOCKS (15 points max)
        # ============================================
        order_blocks = smc_data['order_blocks']
        recent_obs = [ob for ob in order_blocks if len(smc_data['df']) - ob['candle_index'] <= 50]
        
        if recent_obs:
            for ob in recent_obs[-3:]:
                # Prix proche d'un OB
                dist_to_ob = min(
                    abs(price - ob['zone_high']) / price,
                    abs(price - ob['zone_low']) / price
                ) * 100
                
                if dist_to_ob < 0.5:
                    if ob['type'] == 'BULLISH_OB' and (direction == 'BUY' or direction is None):
                        score += 15
                        direction = 'BUY'
                        details.append(f"✅ Prix sur Order Block haussier")
                        break
                    
                    elif ob['type'] == 'BEARISH_OB' and (direction == 'SELL' or direction is None):
                        score += 15
                        direction = 'SELL'
                        details.append(f"✅ Prix sur Order Block baissier")
                        break
        
        # ============================================
        # 4. FAIR VALUE GAPS (10 points max)
        # ============================================
        fvgs = smc_data['fvgs']
        recent_fvgs = [f for f in fvgs if len(smc_data['df']) - f['candle_index'] <= 30]
        
        for fvg in recent_fvgs:
            # Prix dans un FVG
            if fvg['bottom'] <= price <= fvg['top']:
                if fvg['type'] == 'BULLISH_FVG' and (direction == 'BUY' or direction is None):
                    score += 10
                    direction = 'BUY'
                    details.append(f"✅ Prix dans Fair Value Gap haussier")
                    break
                
                elif fvg['type'] == 'BEARISH_FVG' and (direction == 'SELL' or direction is None):
                    score += 10
                    direction = 'SELL'
                    details.append(f"✅ Prix dans Fair Value Gap baissier")
                    break
        
        # ============================================
        # 5. EQUAL HIGHS/LOWS (10 points max)
        # ============================================
        equal_levels = smc_data['equal_levels']
        
        for eh in equal_levels['equal_highs']:
            dist = abs(price - eh['level']) / price * 100
            if dist < 0.3:
                score += 10
                if direction is None or direction == 'SELL':
                    direction = 'SELL'
                details.append(f"✅ Prix proche Equal Highs (liquidity pool)")
                break
        
        for el in equal_levels['equal_lows']:
            dist = abs(price - el['level']) / price * 100
            if dist < 0.3:
                score += 10
                if direction is None or direction == 'BUY':
                    direction = 'BUY'
                details.append(f"✅ Prix proche Equal Lows (liquidity pool)")
                break
        
        # ============================================
        # 6. PREMIUM/DISCOUNT ZONE (10 points max)
        # ============================================
        pd = smc_data['premium_discount']
        if pd:
            if direction == 'BUY' and pd['quality'] in ['GOOD_BUYS', 'EXCELLENT_BUYS']:
                score += 10
                details.append(f"✅ Achat en zone Discount ({pd['position']:.0f}%)")
            
            elif direction == 'SELL' and pd['quality'] == 'EXCELLENT_SELLS':
                score += 10
                details.append(f"✅ Vente en zone Premium ({pd['position']:.0f}%)")
        
        # Si pas de direction claire, prendre le BOS
        if direction is None and smc_data['bos']:
            if smc_data['bos']['type'] == 'BULLISH_BOS':
                direction = 'BUY'
                score += 5
                details.append(f"✅ Break of Structure haussier")
            elif smc_data['bos']['type'] == 'BEARISH_BOS':
                direction = 'SELL'
                score += 5
                details.append(f"✅ Break of Structure baissier")
        
        return {
            'score': score,
            'direction': direction,
            'details': details
        }
    
    def generate_signal(self):
        """Génère un signal GOLD"""
        
        print(f"\n🔍 Analyse GOLD en cours...")
        
        # Récupère les données
        df = self.get_data(mt5.TIMEFRAME_M5, 500)
        if df is None or len(df) < 200:
            print(f"❌ Pas assez de données")
            return None
        
        current_price = df['close'].iloc[-1]
        print(f"💰 Prix Gold: ${current_price:.2f}")
        
        # Analyse SMC
        sweeps = self.smc.detect_liquidity_sweeps(df)
        equal_levels = self.smc.find_equal_highs_lows(df)
        bos = self.smc.detect_break_of_structure(df)
        order_blocks = self.smc.find_order_blocks(df)
        fvgs = self.smc.find_fair_value_gaps(df)
        premium_discount = self.smc.calculate_premium_discount(df)
        
        # Analyse Fibonacci
        fib_data = self.fib.find_optimal_trade_entry(df)
        
        smc_data = {
            'sweeps': sweeps,
            'equal_levels': equal_levels,
            'bos': bos,
            'order_blocks': order_blocks,
            'fvgs': fvgs,
            'premium_discount': premium_discount,
            'df': df
        }
        
        # Calcul du score
        result = self.calculate_smc_score(current_price, smc_data, fib_data)
        
        direction = result['direction']
        score = result['score']
        
        print(f"📊 Direction: {direction}")
        print(f"📊 Score SMC: {score}/100")
        
        for detail in result['details']:
            print(f"   {detail}")
        
        # ✅ SEUIL 40% (très accessible pour avoir 5-6 signaux/jour)
        if score < 40:
            print(f"⚠️ Score trop bas ({score}/100 < 40)")
            return None
        
        if direction is None:
            print(f"⚠️ Pas de direction claire")
            return None
        
        print(f"✅ Signal valide !")
        
        # Calcul ATR pour SL/TP
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)
        atr = true_range.rolling(14).mean().iloc[-1]
        
        # Calcul entry/SL/TP
        if direction == 'BUY':
            entry = current_price
            sl = entry - (1.5 * atr)  # SL plus large pour Gold
            tp1 = entry + (1.5 * atr)
            tp2 = entry + (2.5 * atr)
            tp3 = entry + (3.5 * atr)
        else:  # SELL
            entry = current_price
            sl = entry + (1.5 * atr)
            tp1 = entry - (1.5 * atr)
            tp2 = entry - (2.5 * atr)
            tp3 = entry - (3.5 * atr)
        
        # Calcul lot size
        account_balance = self.mt5.get_account_metrics()['balance']
        risk_amount = account_balance * (self.risk_percent / 100)
        stop_distance = abs(entry - sl)
        lot_size = (risk_amount / stop_distance) * 0.01
        lot_size = max(0.01, min(round(lot_size, 2), 10.0))
        
        signal = {
            'symbol': self.symbol,
            'direction': direction,
            'entry': entry,
            'sl': sl,
            'tp1': tp1,
            'tp2': tp2,
            'tp3': tp3,
            'lot_size': lot_size,
            'confidence': score,
            'strategy': 'SMC_LIQUIDITY_FIBO',
            'market_type': 'mt5',
            'smc_analysis': {
                'sweeps_count': len(sweeps),
                'liquidity_pools': len(equal_levels['equal_highs']) + len(equal_levels['equal_lows']),
                'order_blocks': len(order_blocks),
                'fvgs': len(fvgs),
                'bos': bos['type'] if bos else None,
                'premium_discount': premium_discount['zone'] if premium_discount else None,
                'in_ote': fib_data['in_bullish_ote'] if direction == 'BUY' else fib_data['in_bearish_ote'] if fib_data else False
            },
            'details': result['details'],
            'timestamp': datetime.now()
        }
        
        return signal


# ============================================================================
# CLASSE 5: GOLD ULTRA BOT
# ============================================================================

class GoldUltraBot:
    """Gold Ultra Bot v11.0 - SMC/Liquidity/Fibo Strategy"""
    
    def __init__(self):
        print("\n" + "="*70)
        print("🏆 GOLD ULTRA BOT v11.0 - SMC/LIQUIDITY/FIBONACCI STRATEGY")
        print("="*70)
        print("🎯 Focus: XAUUSD (Gold) uniquement")
        print("📈 Stratégie: Smart Money + Liquidity Pools + Fibonacci")
        print("⚡ Objectif: 5-6 signaux/jour minimum")
        print("🔥 Seuil: 40% (agressif mais smart)")
        print("="*70 + "\n")
        
        # Connexion MT5
        self.mt5 = MT5LiveConnection()
        self.mt5_connected = self.mt5.connect()
        
        if not self.mt5_connected:
            print("❌ MT5 non connecté - Le bot ne peut pas fonctionner")
            return
        
        # Signal Engine
        self.signal_engine = GoldSignalEngine(self.mt5)
        
        # ML (optionnel)
        if ML_AVAILABLE:
            self.ml_engine = AdvancedMLEngine()
            print("🤖 ML Engine activé")
        else:
            self.ml_engine = None
        
        # Stats
        self.signals_generated = []
        self.active_signal_ids = []
        self.performance_stats = {
            'total_signals': 0,
            'high_confidence_signals': 0,
            'ultra_high_signals': 0,
            'avg_confidence': 0,
            'signals_by_market': {'mt5': 0, 'crypto': 0}
        }
        
        print("✅ Bot initialisé et prêt\n")
    
    def print_signal(self, signal):
        """Affiche le signal"""
        direction_emoji = "🟢" if signal['direction'] == 'BUY' else "🔴"
        
        print(f"""
{'='*70}
{direction_emoji} SIGNAL GOLD {signal['direction']} - CONFIANCE {signal['confidence']:.0f}%
{'='*70}

💰 ENTRÉE: ${signal['entry']:.2f}
🛡️ STOP LOSS: ${signal['sl']:.2f}

🎯 TAKE PROFITS:
  • TP1: ${signal['tp1']:.2f} (RR 1:1.5)
  • TP2: ${signal['tp2']:.2f} (RR 1:2.5)
  • TP3: ${signal['tp3']:.2f} (RR 1:3.5)

📊 LOT SIZE: {signal['lot_size']}

🔍 ANALYSE SMC:
  • Liquidity Sweeps: {signal['smc_analysis']['sweeps_count']}
  • Liquidity Pools: {signal['smc_analysis']['liquidity_pools']}
  • Order Blocks: {signal['smc_analysis']['order_blocks']}
  • Fair Value Gaps: {signal['smc_analysis']['fvgs']}
  • Break of Structure: {signal['smc_analysis']['bos'] or 'None'}
  • Zone: {signal['smc_analysis']['premium_discount'] or 'N/A'}
  • Dans OTE Fibo: {'✅' if signal['smc_analysis']['in_ote'] else '❌'}

💡 RAISONS DU SIGNAL:
""")
        for detail in signal['details']:
            print(f"  {detail}")
        
        print(f"""
⏰ {signal['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}
{'='*70}
""")
    
    def scan_gold(self):
        """Scanne Gold"""
        print(f"\n🔍 SCAN GOLD - {datetime.now().strftime('%H:%M:%S')}")
        print("="*70)
        
        signal = self.signal_engine.generate_signal()
        
        if not signal:
            print("\n⚠️ Aucun signal >40% détecté\n")
            return None
        
        # Cooldown: évite les signaux trop rapprochés
        if self.signals_generated:
            last_signal_time = self.signals_generated[-1]['timestamp']
            time_diff = datetime.now() - last_signal_time
            
            if time_diff.total_seconds() < 1200:  # 20 min cooldown
                minutes_ago = int(time_diff.total_seconds() // 60)
                print(f"\n⏰ Cooldown actif (dernier signal il y a {minutes_ago} min)")
                print(f"   Prochain signal possible dans {20 - minutes_ago} min\n")
                return None
        
        # ML enhancement (optionnel)
        if self.ml_engine and self.ml_engine.model is not None:
            signal = self.ml_engine.enhance_signal(signal)
            
            if signal.get('ml_recommendation') == 'REJECT':
                print(f"\n⛔ Signal rejeté par ML\n")
                return None
        
        # Stats
        self.performance_stats['total_signals'] += 1
        self.performance_stats['signals_by_market']['mt5'] += 1
        
        if signal['confidence'] >= 60:
            self.performance_stats['high_confidence_signals'] += 1
        if signal['confidence'] >= 80:
            self.performance_stats['ultra_high_signals'] += 1
        
        confidences = [s['confidence'] for s in self.signals_generated] + [signal['confidence']]
        self.performance_stats['avg_confidence'] = sum(confidences) / len(confidences)
        
        # Affichage
        self.print_signal(signal)
        self.signals_generated.append(signal)
        
        # ML tracking
        if self.ml_engine:
            signal_id = self.ml_engine.track_signal(signal)
            self.active_signal_ids.append(signal_id)
            auto_train_if_needed(self.ml_engine, verbose=True)
        
        return signal
    
    def scan_all_markets(self):
        """✅ Alias pour compatibilité avec l'interface web"""
        return self.scan_gold()
    
    def update_tracked_signals(self):
        """Update des signaux ML"""
        if not self.ml_engine:
            return
        
        for signal_id in self.active_signal_ids[:]:
            signal = next((s for s in self.ml_engine.signals_history if s['id'] == signal_id), None)
            if signal and signal['status'] == 'ACTIVE':
                try:
                    rates = mt5.copy_rates_from_pos(signal['symbol'], mt5.TIMEFRAME_M5, 0, 1)
                    if rates is not None and len(rates) > 0:
                        current_price = rates[0]['close']
                        status = self.ml_engine.update_signal_outcome(signal_id, current_price)
                        
                        if status and status != 'ACTIVE':
                            self.active_signal_ids.remove(signal_id)
                            print(f"📊 Signal #{signal_id}: {status}")
                except:
                    pass
    
    def get_dashboard_data(self):
        """Données pour dashboard"""
        
        if not self.mt5_connected:
            return {
                'connected': False,
                'account': {'balance': 10162, 'equity': 10162, 'profit': 0},
                'pnl': {'daily': 0, 'monthly': 162},
                'active_signals': [],
                'signals_history': [],
                'full_history': [],
                'ml_stats': {},
                'performance': self.performance_stats,
                'last_update': datetime.now().isoformat()
            }
        
        metrics = self.mt5.get_account_metrics()
        pnl = self.mt5.calculate_live_pnl()
        
        ml_report = self.ml_engine.get_performance_report() if self.ml_engine else None
        
        signals_json = []
        for s in self.signals_generated[-20:]:  # 20 derniers signaux
            signal_copy = s.copy()
            if isinstance(signal_copy.get('timestamp'), datetime):
                signal_copy['timestamp'] = signal_copy['timestamp'].isoformat()
            signals_json.append(signal_copy)
        
        full_history = []
        if self.ml_engine and self.ml_engine.signals_history:
            full_history = self.ml_engine.signals_history.copy()
        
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
                'model_trained': ml_report.get('model_trained', False) if ml_report else False,
                'model_accuracy': ml_report.get('model_accuracy', 0) if ml_report else 0
            } if ml_report else {},
            'performance': self.performance_stats,
            'last_update': datetime.now().isoformat()
        }
    
    def run(self):
        """Boucle principale"""
        print("\n🚀 Démarrage Gold Ultra Bot v11.0")
        print("🎯 Scan toutes les 2 minutes")
        print("⏰ Cooldown: 20 min entre signaux")
        print("🔥 Objectif: 5-6 signaux/jour\n")
        
        cycle = 0
        
        try:
            while True:
                cycle += 1
                
                # Scan toutes les 2 minutes (24 scans/heure)
                if cycle % 24 == 1:
                    self.scan_gold()
                
                # Update ML tracking
                if cycle % 6 == 0:
                    self.update_tracked_signals()
                
                # Stats toutes les 3 heures
                if cycle % 360 == 0:
                    print(f"""
📊 STATISTIQUES:
  • Signaux totaux: {self.performance_stats['total_signals']}
  • Confiance >60%: {self.performance_stats['high_confidence_signals']}
  • Confiance >80%: {self.performance_stats['ultra_high_signals']}
  • Confiance moyenne: {self.performance_stats['avg_confidence']:.1f}%
""")
                    if self.ml_engine:
                        print(get_ml_stats_summary(self.ml_engine))
                
                time.sleep(5)  # 5 secondes
                
        except KeyboardInterrupt:
            print("\n⏹️ Arrêt du bot...")
        finally:
            if self.mt5_connected:
                self.mt5.close()
            print("👋 Bot arrêté proprement")


# ============================================================================
# ALIAS POUR COMPATIBILITÉ
# ============================================================================

# Alias pour app.py qui cherche HybridUltraBot
HybridUltraBot = GoldUltraBot


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    bot = GoldUltraBot()
    bot.run()