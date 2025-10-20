"""
Dashboard Web MT5 LIVE - Connexion temps réel au compte MT5
Affiche les positions, P&L et signaux en direct
VERSION CORRIGÉE avec bouton scan + endpoint ML Stats

FICHIER: app.py
"""

from flask import Flask, render_template, jsonify
from flask_cors import CORS
import threading
import time
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)

# Instance globale du bot
bot = None
bot_thread = None

# ============================================================================
# ROUTES HTML
# ============================================================================

@app.route('/')
def index():
    """Page principale du dashboard"""
    return render_template('dashboard.html')

# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.route('/api/dashboard')
def api_dashboard():
    """API pour les données du dashboard"""
    global bot
    
    if bot is None:
        # Mode démo si bot non disponible
        return jsonify({
            'connected': False,
            'demo_mode': True,
            'account': {
                'balance': 10162,
                'equity': 10162,
                'profit': 0
            },
            'pnl': {
                'current': 0,
                'daily': 0,
                'weekly': 0,
                'monthly': 162
            },
            'signals_history': [],
            'full_history': [],
            'ml_stats': {
                'win_rate': 0,
                'total_signals': 0,
                'tp1_reached': 0,
                'tp2_reached': 0,
                'tp3_reached': 0,
                'sl_hit': 0
            },
            'performance': {
                'total_signals': 0,
                'high_confidence_signals': 0,
                'ultra_high_confidence': 0
            },
            'last_update': datetime.now().isoformat()
        })
    
    try:
        data = bot.get_dashboard_data()
        return jsonify(data)
    except Exception as e:
        print(f"❌ Erreur API dashboard: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'connected': False,
            'error': str(e)
        })

@app.route('/api/scan', methods=['POST', 'GET'])
def api_scan():
    """Force un scan manuel des marchés"""
    global bot
    
    if not bot:
        return jsonify({
            'success': False,
            'message': 'Bot non initialisé'
        }), 503
    
    try:
        print(f"\n🎯 SCAN MANUEL DÉCLENCHÉ DEPUIS LE DASHBOARD - {datetime.now().strftime('%H:%M:%S')}")
        
        # Lancer le scan (scan_all_markets)
        signal = bot.scan_all_markets()
        
        if signal:
            return jsonify({
                'success': True,
                'message': f'Signal {signal["direction"]} détecté avec {signal["confidence"]:.1f}% de confiance',
                'signal': {
                    'symbol': signal['symbol'],
                    'direction': signal['direction'],
                    'confidence': signal['confidence'],
                    'entry': signal['entry'],
                    'market_type': signal.get('market_type', 'mt5')
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Aucun signal de qualité détecté pour le moment'
            })
            
    except Exception as e:
        print(f"❌ Erreur scan manuel: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Erreur: {str(e)}'
        }), 500

@app.route('/api/positions')
def api_positions():
    """API pour les positions ouvertes"""
    if bot and hasattr(bot, 'mt5_connected') and bot.mt5_connected:
        try:
            positions = bot.mt5.get_live_positions()
            return jsonify(positions)
        except Exception as e:
            print(f"Erreur positions: {e}")
            return jsonify([])
    return jsonify([])

@app.route('/api/status')
def api_status():
    """Statut du système"""
    if bot is None:
        return jsonify({
            'running': False,
            'connected': False,
            'demo_mode': True,
            'mt5_connected': False,
            'crypto_connected': False
        })
    
    return jsonify({
        'running': True,
        'connected': bot.mt5_connected if hasattr(bot, 'mt5_connected') else False,
        'demo_mode': False,
        'mt5_connected': bot.mt5_connected if hasattr(bot, 'mt5_connected') else False,
        'crypto_connected': bot.crypto.connected if hasattr(bot, 'crypto') and bot.crypto else False,
        'ml_enabled': bot.ml_engine is not None if hasattr(bot, 'ml_engine') else False,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/ml-stats')
def api_ml_stats():
    """API pour les statistiques ML avancées"""
    if bot is None or not hasattr(bot, 'ml_engine') or bot.ml_engine is None:
        return jsonify({
            'model_trained': False,
            'training_count': 0,
            'model_accuracy': 0,
            'model_cv_score': 0,
            'ml_win_rate': 0,
            'confidence_threshold': 50,
            'total_signals': 0,
            'completed_signals': 0,
            'success_count': 0,
            'failure_count': 0,
            'win_rate': 0,
            'tp1_reached': 0,
            'tp2_reached': 0,
            'tp3_reached': 0,
            'sl_hit': 0,
            'ml_accepted_count': 0,
            'ml_rejected_count': 0,
            'feature_importance': [],
            'training_history': []
        })
    
    try:
        ml_engine = bot.ml_engine
        
        # Calculer les stats
        total_signals = len(ml_engine.signals_history)
        completed = [s for s in ml_engine.signals_history if s['status'] != 'ACTIVE']
        success = [s for s in completed if s['status'] and s['status'].startswith('TP')]
        failures = [s for s in completed if s['status'] == 'SL']  # ✅ CORRIGÉ: 'SL' au lieu de 'SL_HIT'
        
        # ✅ CORRIGÉ: Statuts corrects
        tp1_count = len([s for s in ml_engine.signals_history if s['status'] == 'TP1'])
        tp2_count = len([s for s in ml_engine.signals_history if s['status'] == 'TP2'])
        tp3_count = len([s for s in ml_engine.signals_history if s['status'] == 'TP3'])
        sl_count = len(failures)
        
        win_rate = (len(success) / len(completed) * 100) if len(completed) > 0 else 0
        ml_win_rate = win_rate
        
        # Feature importance
        feature_importance = []
        if ml_engine.model is not None and hasattr(ml_engine.model, 'feature_importances_'):
            importances = ml_engine.model.feature_importances_
            feature_names = [
                'RSI', 'MACD', 'Stochastic', 'Volume Ratio', 'ATR',
                'EMA 9', 'EMA 21', 'EMA 50', 'SMA 200', 'Trend Score',
                'MTF Confluence', 'MTF Strength', 'News Sentiment',
                'Smart Money', 'Order Blocks', 'FVG Count', 'Market Structure',
                'Volatility', 'Price Distance SMA200', 'High-Low Range',
                'Close Position', 'Volume Trend', 'RSI Divergence',
                'MACD Signal', 'Momentum', 'Support Distance', 'Resistance Distance'
            ]
            
            # Top 5
            indices = importances.argsort()[-5:][::-1]
            for idx in indices:
                if idx < len(feature_names):
                    feature_importance.append({
                        'name': feature_names[idx],
                        'importance': float(importances[idx])
                    })
        
        # Training history
        training_history = []
        if hasattr(ml_engine, 'training_history'):
            training_history = ml_engine.training_history[-5:]
        
        # ML accepted/rejected
        ml_accepted = len([s for s in ml_engine.signals_history if s.get('ml_recommendation') == 'ACCEPT'])
        ml_rejected = len([s for s in ml_engine.signals_history if s.get('ml_recommendation') == 'REJECT'])
        
        return jsonify({
            'model_trained': ml_engine.model is not None,
            'training_count': len(training_history),
            'model_accuracy': getattr(ml_engine, 'model_accuracy', 0) * 100,
            'model_cv_score': getattr(ml_engine, 'cv_score', 0) * 100,
            'ml_win_rate': ml_win_rate,
            'confidence_threshold': ml_engine.config.get('confidence_threshold', 50),
            'total_signals': total_signals,
            'completed_signals': len(completed),
            'success_count': len(success),
            'failure_count': len(failures),
            'win_rate': win_rate,
            'tp1_reached': tp1_count,
            'tp2_reached': tp2_count,
            'tp3_reached': tp3_count,
            'sl_hit': sl_count,
            'ml_accepted_count': ml_accepted,
            'ml_rejected_count': ml_rejected,
            'feature_importance': feature_importance,
            'training_history': training_history
        })
        
    except Exception as e:
        print(f"❌ Erreur ML Stats: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'model_trained': False,
            'training_count': 0,
            'model_accuracy': 0,
            'model_cv_score': 0,
            'ml_win_rate': 0,
            'confidence_threshold': 50,
            'total_signals': 0,
            'completed_signals': 0,
            'success_count': 0,
            'failure_count': 0,
            'win_rate': 0,
            'tp1_reached': 0,
            'tp2_reached': 0,
            'tp3_reached': 0,
            'sl_hit': 0,
            'ml_accepted_count': 0,
            'ml_rejected_count': 0,
            'feature_importance': [],
            'training_history': []
        })

# ============================================================================
# BOT THREAD
# ============================================================================

def run_bot():
    """Thread pour faire tourner le bot"""
    global bot
    
    try:
        # Importer le bot
        from bot_ultimate import HybridUltraBot
        
        print("🤖 Initialisation du Hybrid Ultra Bot...")
        bot = HybridUltraBot()
        
        print("✅ Bot initialisé avec succès")
        print("🚀 Démarrage de la boucle principale...")
        
        cycle = 0
        while True:
            try:
                cycle += 1
                
                # Scanner toutes les 3 minutes (36 cycles de 5 secondes)
                if cycle % 36 == 1:
                    print(f"\n🔍 Scan automatique - {datetime.now().strftime('%H:%M:%S')}")
                    bot.scan_all_markets()
                
                # Update signaux ML toutes les 30 secondes
                if cycle % 6 == 0 and hasattr(bot, 'update_tracked_signals'):
                    bot.update_tracked_signals()
                
                # Stats toutes les 15 minutes
                if cycle % 180 == 0:
                    stats = bot.performance_stats if hasattr(bot, 'performance_stats') else {}
                    print(f"""
📊 STATS:
  • Signaux: {stats.get('total_signals', 0)}
  • Haute confiance: {stats.get('high_confidence_signals', 0)}
  • MT5: {stats.get('signals_by_market', {}).get('mt5', 0)}
  • Crypto: {stats.get('signals_by_market', {}).get('crypto', 0)}
""")
                
                time.sleep(5)
                
            except Exception as e:
                print(f"❌ Erreur cycle bot: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(30)
        
    except Exception as e:
        print(f"❌ Erreur critique bot: {e}")
        import traceback
        traceback.print_exc()
        print("\n⚠️ Le bot ne peut pas démarrer - Le dashboard fonctionnera en mode DÉMO")

# ============================================================================
# LANCEMENT
# ============================================================================

if __name__ == '__main__':
    print("\n" + "="*70)
    print("🚀 HYBRID ULTRA BOT - DASHBOARD LIVE")
    print("="*70)
    print("\n📊 Dashboard temps réel")
    print("💰 Suivi des P&L en direct")
    print("🎯 Multi-marchés: MT5 (GOLD, Forex) + Crypto (BTC, ETH, SOL)")
    print("📈 Scan automatique toutes les 3 minutes")
    print("🔎 Scan manuel via bouton dans l'onglet Signaux")
    
    # Vérifier que dashboard.html existe
    template_path = os.path.join('templates', 'dashboard.html')
    if not os.path.exists(template_path):
        print("\n⚠️ ATTENTION: templates/dashboard.html non trouvé !")
        print("   Créez le dossier 'templates' et ajoutez dashboard.html")
    else:
        print(f"\n✅ Template dashboard.html trouvé")
    
    # Démarrer le bot dans un thread séparé
    print("\n🔄 Démarrage du bot en arrière-plan...")
    bot_thread = threading.Thread(target=run_bot, daemon=True)
    bot_thread.start()
    
    # Attendre que le bot soit initialisé
    print("⏳ Initialisation du bot...")
    time.sleep(3)
    
    print("\n🌐 Dashboard accessible sur: http://localhost:5000")
    print("   - Dashboard: http://localhost:5000")
    print("   - API Status: http://localhost:5000/api/status")
    print("   - API Dashboard: http://localhost:5000/api/dashboard")
    print("   - API ML Stats: http://localhost:5000/api/ml-stats")
    print("\n💡 Appuyez sur Ctrl+C pour arrêter")
    print("="*70 + "\n")
    
    # Démarrer Flask
    try:
        app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False)
    except KeyboardInterrupt:
        print("\n\n⏹️ Arrêt du serveur...")
        if bot and hasattr(bot, 'mt5_connected') and bot.mt5_connected:
            bot.mt5.close()
        print("👋 Serveur arrêté proprement")