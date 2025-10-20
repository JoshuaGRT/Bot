"""
ADVANCED ML ENGINE - Machine Learning Avancé pour Trading Bot
VERSION COMPLÈTE CORRIGÉE - Gestion des erreurs d'entraînement

FICHIER: ml_engine_advanced.py
"""

import numpy as np
import pandas as pd
from datetime import datetime
import json
import os
import warnings
warnings.filterwarnings('ignore')

try:
    from sklearn.ensemble import GradientBoostingClassifier
    from sklearn.model_selection import train_test_split, cross_val_score
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import classification_report, accuracy_score
    import joblib
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    print("⚠️ scikit-learn non disponible - pip install scikit-learn")


class AdvancedMLEngine:
    """Moteur ML avancé avec vrai apprentissage automatique"""
    
    def __init__(self, history_path='data/hybrid_signals_history.json'):
        if not ML_AVAILABLE:
            raise ImportError("scikit-learn requis - pip install scikit-learn")
        
        self.model = None
        self.scaler = StandardScaler()
        self.signals_history = []
        
        self.model_path = 'models/advanced_ml_model.pkl'
        self.scaler_path = 'models/advanced_scaler.pkl'
        self.config_path = 'models/ml_config.json'
        self.history_path = history_path
        
        self.config = {
            'confidence_threshold': 50.0,
            'min_samples_training': 30,
            'retrain_interval': 50,
            'model_type': 'GradientBoosting',
            'test_size': 0.2,
            'cv_folds': 5
        }
        
        self.performance_metrics = {
            'total_signals': 0,
            'tp1_reached': 0,
            'tp2_reached': 0,
            'tp3_reached': 0,
            'sl_hit': 0,
            'model_accuracy': 0.0,
            'model_cv_score': 0.0,
            'last_training': 0,
            'training_count': 0
        }
        
        self.load_config()
        self.load_history()
        self.load_model()
        
        print(f"🤖 ML Engine initialisé - {len(self.signals_history)} signaux en mémoire")
    
    # PARTIE 1: GESTION DES FICHIERS
    
    def load_config(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    loaded_config = json.load(f)
                    self.config.update(loaded_config)
                print(f"✅ Config ML chargée - Seuil: {self.config['confidence_threshold']:.0f}%")
            except Exception as e:
                print(f"⚠️ Erreur chargement config: {e}")
    
    def save_config(self):
        os.makedirs('models', exist_ok=True)
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def load_history(self):
        if os.path.exists(self.history_path):
            try:
                with open(self.history_path, 'r') as f:
                    self.signals_history = json.load(f)
                
                for signal in self.signals_history:
                    status = signal.get('status', 'ACTIVE')
                    if status == 'TP1':
                        self.performance_metrics['tp1_reached'] += 1
                    elif status == 'TP2':
                        self.performance_metrics['tp2_reached'] += 1
                    elif status == 'TP3':
                        self.performance_metrics['tp3_reached'] += 1
                    elif status == 'SL':
                        self.performance_metrics['sl_hit'] += 1
                
                self.performance_metrics['total_signals'] = len(self.signals_history)
                
            except Exception as e:
                print(f"⚠️ Erreur chargement historique: {e}")
                self.signals_history = []
        else:
            os.makedirs('data', exist_ok=True)
            self.signals_history = []
    
    def save_history(self):
        os.makedirs('data', exist_ok=True)
        with open(self.history_path, 'w') as f:
            json.dump(self.signals_history, f, indent=2, default=str)
    
    def load_model(self):
        if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
            try:
                self.model = joblib.load(self.model_path)
                self.scaler = joblib.load(self.scaler_path)
                
                if os.path.exists(self.config_path):
                    with open(self.config_path, 'r') as f:
                        config = json.load(f)
                        if 'performance_metrics' in config:
                            self.performance_metrics.update(config['performance_metrics'])
                
                print(f"✅ Modèle ML chargé - Accuracy: {self.performance_metrics.get('model_accuracy', 0)*100:.1f}%")
                
                if hasattr(self.model, 'feature_importances_'):
                    self._print_feature_importance(top_n=3)
                
            except Exception as e:
                print(f"⚠️ Erreur chargement modèle: {e}")
                self.model = None
        else:
            completed = [s for s in self.signals_history if s.get('status') != 'ACTIVE']
            needed = self.config['min_samples_training'] - len(completed)
            if needed > 0:
                print(f"📊 Pas de modèle - Besoin de {needed} signaux pour entraîner")
    
    def save_model(self):
        if self.model is not None:
            os.makedirs('models', exist_ok=True)
            joblib.dump(self.model, self.model_path)
            joblib.dump(self.scaler, self.scaler_path)
            
            self.config['performance_metrics'] = self.performance_metrics
            self.save_config()
            
            print("💾 Modèle ML sauvegardé")
    
    # PARTIE 2: FEATURE ENGINEERING
    
    def _get_feature_names(self):
        return [
            'confluence_trend', 'confluence_momentum', 'confluence_smart_money',
            'confluence_mtf', 'confluence_news', 'confluence_volatility', 'confluence_volume',
            'rsi', 'macd', 'stoch_k', 'atr_normalized',
            'ema_9_21_ratio', 'ema_21_50_ratio', 'ema_50_200_ratio',
            'mtf_strength', 'mtf_aligned_tfs',
            'order_blocks_count', 'fvgs_count',
            'volume_ratio',
            'structure_bullish', 'structure_bearish', 'structure_ranging',
            'hour_of_day', 'day_of_week',
            'confidence_score', 'direction_buy', 'market_crypto'
        ]
    
    def extract_features(self, signal):
        features = []
        
        confluence = signal.get('confluence_breakdown', {})
        features.extend([
            confluence.get('trend', 0) / 20.0,
            confluence.get('momentum', 0) / 20.0,
            confluence.get('smart_money', 0) / 20.0,
            confluence.get('mtf', 0) / 15.0,
            confluence.get('news', 0) / 10.0,
            confluence.get('volatility', 0) / 10.0,
            confluence.get('volume', 0) / 5.0
        ])
        
        indicators = signal.get('indicators', {})
        features.extend([
            indicators.get('rsi', 50) / 100.0,
            (indicators.get('macd', 0) + 100) / 200.0,
            0.5,
            min(indicators.get('atr', 0) / signal.get('entry', 1), 0.1) / 0.1
        ])
        
        ema_alignment = indicators.get('ema_alignment', 'NEUTRAL')
        features.extend([
            1.02 if ema_alignment == 'BULLISH' else 0.98,
            1.02 if ema_alignment == 'BULLISH' else 0.98,
            1.02 if ema_alignment == 'BULLISH' else 0.98
        ])
        
        mtf = signal.get('mtf_analysis', {})
        features.extend([
            mtf.get('strength', 0) / 100.0,
            mtf.get('aligned_tfs', 0) / 7.0
        ])
        
        sm = signal.get('smart_money', {})
        features.extend([
            min(sm.get('order_blocks', 0) / 5.0, 1.0),
            min(sm.get('fvgs', 0) / 5.0, 1.0)
        ])
        
        features.append(min(confluence.get('volume', 0) / 5.0, 1.0))
        
        structure = indicators.get('market_structure', 'UNKNOWN')
        features.extend([
            1.0 if structure == 'BULLISH_STRUCTURE' else 0.0,
            1.0 if structure == 'BEARISH_STRUCTURE' else 0.0,
            1.0 if structure == 'RANGING_STRUCTURE' else 0.0
        ])
        
        timestamp = signal.get('timestamp')
        if isinstance(timestamp, str):
            try:
                timestamp = datetime.fromisoformat(timestamp)
            except:
                timestamp = datetime.now()
        elif not isinstance(timestamp, datetime):
            timestamp = datetime.now()
        
        features.extend([
            timestamp.hour / 24.0,
            timestamp.weekday() / 7.0
        ])
        
        features.extend([
            signal.get('confidence', 50) / 100.0,
            1.0 if signal.get('direction') == 'BUY' else 0.0,
            1.0 if signal.get('market_type', 'mt5') == 'crypto' else 0.0
        ])
        
        return np.array(features).reshape(1, -1)
    
    def create_label(self, signal):
        status = signal.get('status', 'ACTIVE')
        if status in ['TP1', 'TP2', 'TP3']:
            return 1
        elif status == 'SL':
            return 0
        else:
            return None
    
    def _print_feature_importance(self, top_n=5):
        if not hasattr(self.model, 'feature_importances_'):
            return
        
        feature_names = self._get_feature_names()
        importances = self.model.feature_importances_
        indices = np.argsort(importances)[::-1]
        
        print(f"\n🎯 Top {top_n} Features:")
        for i in range(min(top_n, len(indices))):
            idx = indices[i]
            print(f"   {i+1}. {feature_names[idx]}: {importances[idx]:.3f}")
    
    # PARTIE 3: ENTRAÎNEMENT (CORRIGÉE)
    
    def should_retrain(self):
        completed_signals = [s for s in self.signals_history if s.get('status') != 'ACTIVE']
        
        if len(completed_signals) < self.config['min_samples_training']:
            needed = self.config['min_samples_training'] - len(completed_signals)
            return False, f"Besoin de {needed} signaux de plus"
        
        if self.model is None:
            return True, "Aucun modèle existant"
        
        last_training = self.performance_metrics.get('last_training', 0)
        if len(completed_signals) - last_training >= self.config['retrain_interval']:
            return True, f"{len(completed_signals) - last_training} nouveaux signaux"
        
        return False, "Pas besoin de re-entraînement"
    
    def train_model(self, force=False, verbose=True):
        """Entraîne le modèle ML avec validation des données"""
        
        if not force:
            should_train, reason = self.should_retrain()
            if not should_train:
                if verbose:
                    print(f"⏸️ Pas d'entraînement: {reason}")
                return False
        
        if verbose:
            print("\n" + "="*60)
            print("🤖 ENTRAÎNEMENT DU MODÈLE ML")
            print("="*60)
        
        completed_signals = [s for s in self.signals_history if s.get('status') != 'ACTIVE']
        
        if len(completed_signals) < self.config['min_samples_training']:
            if verbose:
                print(f"⚠️ Pas assez de données: {len(completed_signals)}/{self.config['min_samples_training']}")
            return False
        
        X_list = []
        y_list = []
        
        for signal in completed_signals:
            try:
                features = self.extract_features(signal)
                label = self.create_label(signal)
                
                if label is not None:
                    X_list.append(features[0])
                    y_list.append(label)
            except Exception as e:
                if verbose:
                    print(f"⚠️ Erreur extraction signal: {e}")
                continue
        
        if len(X_list) < self.config['min_samples_training']:
            if verbose:
                print(f"⚠️ Pas assez de features: {len(X_list)}")
            return False
        
        X = np.array(X_list)
        y = np.array(y_list)
        
        # ========== VALIDATION CRITIQUE ==========
        unique_classes = np.unique(y)
        
        if len(unique_classes) < 2:
            if verbose:
                print(f"\n⚠️ ENTRAÎNEMENT IMPOSSIBLE:")
                print(f"   • Samples: {len(X)}")
                if unique_classes[0] == 1:
                    print(f"   • Tous les signaux sont des SUCCÈS (TP) ✅")
                    print(f"   • Besoin d'au moins quelques ÉCHECS (SL) pour entraîner")
                else:
                    print(f"   • Tous les signaux sont des ÉCHECS (SL) ❌")
                    print(f"   • Besoin d'au moins quelques SUCCÈS (TP) pour entraîner")
                print(f"\n💡 Le modèle ML sera entraîné quand vous aurez des résultats variés")
                print(f"   Continuez à trader, le système apprendra automatiquement !")
            return False
        
        class_counts = np.bincount(y.astype(int))
        min_class_count = min(class_counts[class_counts > 0])
        
        if min_class_count < 3:
            if verbose:
                print(f"\n⚠️ DONNÉES INSUFFISANTES:")
                print(f"   • Succès (TP): {np.sum(y == 1)}")
                print(f"   • Échecs (SL): {np.sum(y == 0)}")
                print(f"   • Besoin d'au moins 3 exemples de chaque classe")
                print(f"\n💡 Continuez à accumuler des signaux variés")
            return False
        # ========================================
        
        if verbose:
            print(f"\n📊 Données d'entraînement:")
            print(f"   • Samples: {len(X)}")
            print(f"   • Succès (TP): {np.sum(y == 1)} ({np.mean(y)*100:.1f}%)")
            print(f"   • Échecs (SL): {np.sum(y == 0)} ({(1-np.mean(y))*100:.1f}%)")
        
        try:
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=self.config['test_size'], random_state=42, stratify=y
            )
        except ValueError:
            if verbose:
                print("   ℹ️ Dataset petit, split sans stratification")
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=self.config['test_size'], random_state=42
            )
        
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        if verbose:
            print("\n🎯 Entraînement...")
        
        self.model = GradientBoostingClassifier(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42
        )
        
        self.model.fit(X_train_scaled, y_train)
        
        train_score = self.model.score(X_train_scaled, y_train)
        test_score = self.model.score(X_test_scaled, y_test)
        
        if verbose:
            print(f"\n✅ RÉSULTATS:")
            print(f"   • Précision train: {train_score*100:.1f}%")
            print(f"   • Précision test: {test_score*100:.1f}%")
        
        if len(X_train) >= 10:
            try:
                cv_folds = min(self.config['cv_folds'], len(X_train)//2)
                if cv_folds >= 2:
                    cv_scores = cross_val_score(self.model, X_train_scaled, y_train, cv=cv_folds)
                    cv_mean = cv_scores.mean()
                    
                    if verbose:
                        print(f"   • Cross-validation: {cv_mean*100:.1f}%")
                    
                    self.performance_metrics['model_cv_score'] = cv_mean
            except:
                if verbose:
                    print(f"   ℹ️ Cross-validation ignorée")
        
        if verbose:
            self._print_feature_importance(top_n=5)
        
        if test_score > 0.70:
            self.config['confidence_threshold'] = 40.0
            if verbose:
                print(f"\n📉 Seuil abaissé à 40% (modèle fiable)")
        elif test_score > 0.60:
            self.config['confidence_threshold'] = 50.0
            if verbose:
                print(f"\n📊 Seuil maintenu à 50%")
        else:
            self.config['confidence_threshold'] = 60.0
            if verbose:
                print(f"\n📈 Seuil élevé à 60%")
        
        self.performance_metrics['model_accuracy'] = test_score
        self.performance_metrics['last_training'] = len(completed_signals)
        self.performance_metrics['training_count'] += 1
        
        self.save_model()
        
        if verbose:
            print("="*60)
        
        return True
    
    # PARTIE 4: PRÉDICTION
    
    def predict_signal_success(self, signal):
        if self.model is None:
            base_confidence = signal.get('confidence', 50) / 100.0
            return base_confidence, "Pas de modèle ML"
        
        try:
            features = self.extract_features(signal)
            features_scaled = self.scaler.transform(features)
            
            proba = self.model.predict_proba(features_scaled)[0]
            success_proba = proba[1]
            
            ml_confidence = success_proba * 100
            original_confidence = signal.get('confidence', 50)
            
            reason = f"ML: {ml_confidence:.1f}% | Technique: {original_confidence:.1f}%"
            
            return success_proba, reason
            
        except Exception as e:
            base_confidence = signal.get('confidence', 50) / 100.0
            return base_confidence, f"Erreur: {e}"
    
    def enhance_signal(self, signal):
        success_prob, reason = self.predict_signal_success(signal)
        
        if self.model is not None:
            ml_confidence = success_prob * 100
            technical_confidence = signal.get('confidence', 50)
            adjusted_confidence = (ml_confidence * 0.7) + (technical_confidence * 0.3)
        else:
            adjusted_confidence = signal.get('confidence', 50)
        
        signal['ml_probability'] = success_prob * 100
        signal['ml_reason'] = reason
        signal['confidence_adjusted'] = adjusted_confidence
        
        if adjusted_confidence < self.config['confidence_threshold']:
            signal['ml_recommendation'] = 'REJECT'
            signal['ml_message'] = f"⛔ ML rejette ({adjusted_confidence:.1f}% < {self.config['confidence_threshold']:.0f}%)"
        else:
            signal['ml_recommendation'] = 'ACCEPT'
            signal['ml_message'] = f"✅ ML valide ({adjusted_confidence:.1f}%)"
        
        return signal
    
    # PARTIE 5: STATISTIQUES
    
    def get_performance_report(self):
        active_signals = [s for s in self.signals_history if s['status'] == 'ACTIVE']
        completed_signals = [s for s in self.signals_history if s['status'] != 'ACTIVE']
        
        win_rate = 0
        if completed_signals:
            winners = sum(1 for s in completed_signals if s.get('profit_loss', 0) > 0)
            win_rate = (winners / len(completed_signals)) * 100
        
        ml_accepted = [s for s in completed_signals if s.get('ml_recommendation') == 'ACCEPT']
        ml_win_rate = 0
        if ml_accepted:
            ml_winners = sum(1 for s in ml_accepted if s.get('profit_loss', 0) > 0)
            ml_win_rate = (ml_winners / len(ml_accepted)) * 100
        
        return {
            'total_signals': len(self.signals_history),
            'active_signals': active_signals,
            'completed_signals': len(completed_signals),
            'win_rate': win_rate,
            'tp1_reached': self.performance_metrics['tp1_reached'],
            'tp2_reached': self.performance_metrics['tp2_reached'],
            'tp3_reached': self.performance_metrics['tp3_reached'],
            'sl_hit': self.performance_metrics['sl_hit'],
            'model_trained': self.model is not None,
            'model_accuracy': self.performance_metrics.get('model_accuracy', 0) * 100,
            'model_cv_score': self.performance_metrics.get('model_cv_score', 0) * 100,
            'confidence_threshold': self.config['confidence_threshold'],
            'training_count': self.performance_metrics.get('training_count', 0),
            'ml_signals_count': len(ml_accepted),
            'ml_win_rate': ml_win_rate
        }
    
    # PARTIE 6: TRACKING DES SIGNAUX
    
    def track_signal(self, signal):
        if self.signals_history:
            max_id = max(s.get('id', 0) for s in self.signals_history)
            signal_id = max_id + 1
        else:
            signal_id = 1
        
        tracked_signal = signal.copy()
        tracked_signal['id'] = signal_id
        tracked_signal['status'] = 'ACTIVE'
        tracked_signal['profit_loss'] = 0
        tracked_signal['entry_time'] = datetime.now().isoformat()
        tracked_signal['last_update'] = datetime.now().isoformat()
        
        if isinstance(tracked_signal.get('timestamp'), datetime):
            tracked_signal['timestamp'] = tracked_signal['timestamp'].isoformat()
        
        self.signals_history.append(tracked_signal)
        self.performance_metrics['total_signals'] = len(self.signals_history)
        
        self.save_history()
        
        print(f"✅ Signal #{signal_id} enregistré - {signal['symbol']} {signal['direction']}")
        
        return signal_id
    
    def update_signal_outcome(self, signal_id, current_price):
        signal = None
        for s in self.signals_history:
            if s.get('id') == signal_id:
                signal = s
                break
        
        if not signal or signal.get('status') != 'ACTIVE':
            return None
        
        direction = signal['direction']
        entry = signal['entry']
        sl = signal['sl']
        tp1 = signal['tp1']
        tp2 = signal['tp2']
        tp3 = signal['tp3']
        
        new_status = None
        profit_loss = 0
        
        if direction == 'BUY':
            price_move = current_price - entry
            profit_loss = (price_move / entry) * 100
            
            if current_price <= sl:
                new_status = 'SL'
                self.performance_metrics['sl_hit'] += 1
            elif current_price >= tp3:
                new_status = 'TP3'
                self.performance_metrics['tp3_reached'] += 1
            elif current_price >= tp2:
                new_status = 'TP2'
                self.performance_metrics['tp2_reached'] += 1
            elif current_price >= tp1:
                new_status = 'TP1'
                self.performance_metrics['tp1_reached'] += 1
        else:
            price_move = entry - current_price
            profit_loss = (price_move / entry) * 100
            
            if current_price >= sl:
                new_status = 'SL'
                self.performance_metrics['sl_hit'] += 1
            elif current_price <= tp3:
                new_status = 'TP3'
                self.performance_metrics['tp3_reached'] += 1
            elif current_price <= tp2:
                new_status = 'TP2'
                self.performance_metrics['tp2_reached'] += 1
            elif current_price <= tp1:
                new_status = 'TP1'
                self.performance_metrics['tp1_reached'] += 1
        
        if new_status:
            signal['status'] = new_status
            signal['profit_loss'] = profit_loss
            signal['exit_price'] = current_price
            signal['exit_time'] = datetime.now().isoformat()
            signal['last_update'] = datetime.now().isoformat()
            
            self.save_history()
            
            emoji = "✅" if profit_loss > 0 else "❌"
            print(f"{emoji} Signal #{signal_id} fermé: {new_status} - P&L: {profit_loss:.2f}%")
            
            return new_status
        else:
            signal['profit_loss'] = profit_loss
            signal['current_price'] = current_price
            signal['last_update'] = datetime.now().isoformat()
            
            if signal_id % 10 == 0:
                self.save_history()
            
            return None
    
    def get_active_signals(self):
        return [s for s in self.signals_history if s.get('status') == 'ACTIVE']
    
    def get_signal_by_id(self, signal_id):
        for signal in self.signals_history:
            if signal.get('id') == signal_id:
                return signal
        return None
    
    def close_signal_manually(self, signal_id, reason='MANUAL_CLOSE'):
        signal = self.get_signal_by_id(signal_id)
        
        if not signal or signal.get('status') != 'ACTIVE':
            return False
        
        signal['status'] = reason
        signal['exit_time'] = datetime.now().isoformat()
        signal['last_update'] = datetime.now().isoformat()
        
        self.save_history()
        
        print(f"⚠️ Signal #{signal_id} fermé manuellement: {reason}")
        
        return True


# FONCTIONS UTILITAIRES

def auto_train_if_needed(ml_engine, verbose=True):
    should_train, reason = ml_engine.should_retrain()
    
    if should_train:
        if verbose:
            print(f"\n🔄 Auto-entraînement: {reason}")
        return ml_engine.train_model(verbose=verbose)
    
    return False


def get_ml_stats_summary(ml_engine):
    report = ml_engine.get_performance_report()
    
    lines = [
        f"📊 ML Engine Stats:",
        f"   • Modèle: {'✅ Entraîné' if report['model_trained'] else '❌ Pas entraîné'}",
        f"   • Accuracy: {report['model_accuracy']:.1f}%",
        f"   • Win Rate ML: {report['ml_win_rate']:.1f}%",
        f"   • Seuil: {report['confidence_threshold']:.0f}%",
        f"   • Signaux: {report['total_signals']} total, {len(report['active_signals'])} actifs"
    ]
    
    return "\n".join(lines)