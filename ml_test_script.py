"""
SCRIPT DE TEST ET MAINTENANCE - ML Engine
Permet de tester le ML indépendamment du bot principal

FICHIER: test_ml_engine.py

USAGE:
    python test_ml_engine.py                    # Test complet
    python test_ml_engine.py --train            # Forcer entraînement
    python test_ml_engine.py --stats            # Voir stats uniquement
    python test_ml_engine.py --predict          # Tester prédiction
"""

import sys
import json
from datetime import datetime

try:
    from ml_engine_advanced import AdvancedMLEngine, get_ml_stats_summary, auto_train_if_needed
    ML_AVAILABLE = True
except ImportError as e:
    print(f"❌ Erreur import ML Engine: {e}")
    print("Vérifiez que ml_engine_advanced.py existe et que scikit-learn est installé")
    sys.exit(1)


def print_header(title):
    """Affiche un header formaté"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70)


def test_initialization():
    """Test 1: Initialisation du ML Engine"""
    print_header("TEST 1: Initialisation")
    
    try:
        ml_engine = AdvancedMLEngine()
        print("✅ ML Engine initialisé avec succès")
        print(f"   • Signaux en mémoire: {len(ml_engine.signals_history)}")
        print(f"   • Modèle chargé: {'✅' if ml_engine.model is not None else '❌'}")
        print(f"   • Seuil confiance: {ml_engine.config['confidence_threshold']:.0f}%")
        return ml_engine
    except Exception as e:
        print(f"❌ Erreur initialisation: {e}")
        return None


def test_data_quality(ml_engine):
    """Test 2: Qualité des données"""
    print_header("TEST 2: Qualité des Données")
    
    if not ml_engine.signals_history:
        print("⚠️ Aucun signal dans l'historique")
        print("   → Lancez le bot pour générer des signaux")
        return False
    
    print(f"📊 Total signaux: {len(ml_engine.signals_history)}")
    
    # Analyser les statuts
    status_counts = {}
    for signal in ml_engine.signals_history:
        status = signal.get('status', 'UNKNOWN')
        status_counts[status] = status_counts.get(status, 0) + 1
    
    print("\n📈 Distribution des statuts:")
    for status, count in sorted(status_counts.items()):
        emoji = "🟢" if status.startswith('TP') else "🔴" if status == 'SL' else "🟡"
        print(f"   {emoji} {status}: {count} ({count/len(ml_engine.signals_history)*100:.1f}%)")
    
    # Vérifier les données manquantes
    required_fields = ['symbol', 'direction', 'entry', 'sl', 'confidence', 'status']
    signals_with_issues = 0
    
    for signal in ml_engine.signals_history:
        for field in required_fields:
            if field not in signal:
                signals_with_issues += 1
                break
    
    if signals_with_issues > 0:
        print(f"\n⚠️ {signals_with_issues} signaux avec champs manquants")
    else:
        print(f"\n✅ Tous les signaux ont les champs requis")
    
    # Signaux complétés
    completed = [s for s in ml_engine.signals_history if s.get('status') != 'ACTIVE']
    print(f"\n📊 Signaux complétés: {len(completed)}/{len(ml_engine.signals_history)}")
    
    if len(completed) < 30:
        print(f"⚠️ Besoin de {30 - len(completed)} signaux de plus pour entraîner")
        return False
    else:
        print(f"✅ Assez de données pour entraînement ({len(completed)} ≥ 30)")
        return True


def test_feature_extraction(ml_engine):
    """Test 3: Extraction de features"""
    print_header("TEST 3: Extraction de Features")
    
    if not ml_engine.signals_history:
        print("⚠️ Pas de signaux pour tester")
        return False
    
    # Prendre le premier signal complété
    test_signal = None
    for signal in ml_engine.signals_history:
        if signal.get('status') != 'ACTIVE':
            test_signal = signal
            break
    
    if not test_signal:
        print("⚠️ Aucun signal complété pour tester")
        return False
    
    print(f"📝 Test sur signal: {test_signal['symbol']} {test_signal['direction']}")
    
    try:
        features = ml_engine.extract_features(test_signal)
        print(f"✅ Features extraites: shape {features.shape}")
        print(f"   • Nombre de features: {features.shape[1]}")
        print(f"   • Attendu: 27 features")
        
        if features.shape[1] == 27:
            print("✅ Nombre de features correct")
            
            # Afficher quelques features
            feature_names = ml_engine._get_feature_names()
            print("\n🔍 Échantillon de features:")
            for i in [0, 7, 14, 20, 26]:
                if i < len(feature_names):
                    print(f"   • {feature_names[i]}: {features[0][i]:.3f}")
            
            return True
        else:
            print(f"❌ Nombre de features incorrect: {features.shape[1]} au lieu de 27")
            return False
            
    except Exception as e:
        print(f"❌ Erreur extraction: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_training(ml_engine, force=False):
    """Test 4: Entraînement du modèle"""
    print_header("TEST 4: Entraînement du Modèle")
    
    # Vérifier si on peut entraîner
    should_train, reason = ml_engine.should_retrain()
    
    if not should_train and not force:
        print(f"⏸️ Pas besoin d'entraînement: {reason}")
        if ml_engine.model is not None:
            print("✅ Modèle déjà disponible")
            return True
        else:
            print("⚠️ Pas de modèle et pas assez de données")
            return False
    
    print(f"🎯 Entraînement {'forcé' if force else 'nécessaire'}: {reason}")
    
    try:
        success = ml_engine.train_model(force=force, verbose=True)
        
        if success:
            print("\n✅ Entraînement réussi")
            print(f"   • Accuracy: {ml_engine.performance_metrics['model_accuracy']*100:.1f}%")
            print(f"   • Seuil ajusté: {ml_engine.config['confidence_threshold']:.0f}%")
            return True
        else:
            print("\n❌ Échec de l'entraînement")
            return False
            
    except Exception as e:
        print(f"\n❌ Erreur lors de l'entraînement: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_prediction(ml_engine):
    """Test 5: Prédiction"""
    print_header("TEST 5: Prédiction ML")
    
    if ml_engine.model is None:
        print("⚠️ Pas de modèle entraîné")
        print("   → Lancez avec --train pour entraîner")
        return False
    
    # Prendre un signal actif ou le dernier complété
    test_signal = None
    for signal in reversed(ml_engine.signals_history):
        if signal.get('status') == 'ACTIVE' or signal.get('status') in ['TP1', 'TP2', 'TP3', 'SL']:
            test_signal = signal
            break
    
    if not test_signal:
        print("⚠️ Aucun signal pour tester")
        return False
    
    print(f"📝 Prédiction pour: {test_signal['symbol']} {test_signal['direction']}")
    print(f"   • Confiance technique: {test_signal.get('confidence', 50):.1f}%")
    print(f"   • Statut actuel: {test_signal.get('status', 'UNKNOWN')}")
    
    try:
        # Prédire
        success_prob, reason = ml_engine.predict_signal_success(test_signal)
        
        print(f"\n🤖 PRÉDICTION ML:")
        print(f"   • Probabilité succès: {success_prob*100:.1f}%")
        print(f"   • Détail: {reason}")
        
        # Enrichir le signal
        enhanced_signal = ml_engine.enhance_signal(test_signal.copy())
        
        print(f"\n📊 SIGNAL ENRICHI:")
        print(f"   • Confiance ajustée: {enhanced_signal['confidence_adjusted']:.1f}%")
        print(f"   • Recommandation: {enhanced_signal['ml_recommendation']}")
        print(f"   • Message: {enhanced_signal['ml_message']}")
        
        # Comparer avec le résultat réel si disponible
        if test_signal.get('status') != 'ACTIVE':
            actual_success = test_signal.get('status', '').startswith('TP')
            predicted_success = success_prob > 0.5
            
            print(f"\n🎯 COMPARAISON:")
            print(f"   • Résultat réel: {'✅ Succès' if actual_success else '❌ Échec'}")
            print(f"   • Prédiction ML: {'✅ Succès' if predicted_success else '❌ Échec'}")
            print(f"   • Correct: {'✅' if actual_success == predicted_success else '❌'}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur prédiction: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_performance_report(ml_engine):
    """Test 6: Rapport de performance"""
    print_header("TEST 6: Rapport de Performance")
    
    try:
        report = ml_engine.get_performance_report()
        
        print(f"📊 STATISTIQUES GLOBALES:")
        print(f"   • Total signaux: {report['total_signals']}")
        print(f"   • Actifs: {len(report['active_signals'])}")
        print(f"   • Complétés: {report['completed_signals']}")
        print(f"   • Win Rate: {report['win_rate']:.1f}%")
        
        print(f"\n🎯 DISTRIBUTION RÉSULTATS:")
        print(f"   • TP1: {report['tp1_reached']}")
        print(f"   • TP2: {report['tp2_reached']}")
        print(f"   • TP3: {report['tp3_reached']}")
        print(f"   • SL: {report['sl_hit']}")
        
        if report['model_trained']:
            print(f"\n🤖 PERFORMANCE ML:")
            print(f"   • Modèle entraîné: ✅")
            print(f"   • Accuracy: {report['model_accuracy']:.1f}%")
            print(f"   • CV Score: {report['model_cv_score']:.1f}%")
            print(f"   • Signaux ML: {report['ml_signals_count']}")
            print(f"   • Win Rate ML: {report['ml_win_rate']:.1f}%")
            print(f"   • Seuil: {report['confidence_threshold']:.0f}%")
            print(f"   • Entraînements: {report['training_count']}")
            
            # Amélioration
            if report['ml_signals_count'] > 0:
                improvement = report['ml_win_rate'] - report['win_rate']
                if improvement > 0:
                    print(f"\n📈 Amélioration ML: +{improvement:.1f}% vs baseline")
                else:
                    print(f"\n📉 Dégradation ML: {improvement:.1f}% vs baseline")
        else:
            print(f"\n🤖 PERFORMANCE ML:")
            print(f"   • Modèle entraîné: ❌")
            print(f"   • Besoin de plus de données pour entraîner")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur rapport: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests(force_train=False):
    """Lance tous les tests"""
    print_header("🧪 TEST COMPLET DU ML ENGINE")
    
    results = {}
    
    # Test 1: Init
    ml_engine = test_initialization()
    results['init'] = ml_engine is not None
    
    if not ml_engine:
        print("\n❌ Échec initialisation - Tests arrêtés")
        return False
    
    # Test 2: Data Quality
    results['data'] = test_data_quality(ml_engine)
    
    # Test 3: Features
    results['features'] = test_feature_extraction(ml_engine)
    
    # Test 4: Training
    results['training'] = test_training(ml_engine, force=force_train)
    
    # Test 5: Prediction (seulement si modèle OK)
    if results['training']:
        results['prediction'] = test_prediction(ml_engine)
    else:
        results['prediction'] = False
    
    # Test 6: Report
    results['report'] = test_performance_report(ml_engine)
    
    # Résumé
    print_header("📊 RÉSUMÉ DES TESTS")
    
    for test_name, passed in results.items():
        emoji = "✅" if passed else "❌"
        print(f"   {emoji} {test_name.upper()}: {'PASS' if passed else 'FAIL'}")
    
    total = len(results)
    passed = sum(results.values())
    
    print(f"\n🎯 SCORE: {passed}/{total} ({passed/total*100:.0f}%)")
    
    if passed == total:
        print("\n✅ Tous les tests passent - ML Engine opérationnel !")
        return True
    else:
        print(f"\n⚠️ {total - passed} test(s) échoué(s)")
        return False


def show_stats_only():
    """Affiche uniquement les stats"""
    print_header("📊 STATISTIQUES ML ENGINE")
    
    try:
        ml_engine = AdvancedMLEngine()
        print(get_ml_stats_summary(ml_engine))
        
        # Détails supplémentaires
        report = ml_engine.get_performance_report()
        
        if report['model_trained']:
            print(f"\n🔍 DÉTAILS MODÈLE:")
            print(f"   • Type: Gradient Boosting")
            print(f"   • Features: 27")
            print(f"   • Entraînements: {report['training_count']}")
            print(f"   • Dernier entraînement: {report.get('completed_signals', 0)} signaux")
        
        # Prochaine étape
        should_train, reason = ml_engine.should_retrain()
        if should_train:
            print(f"\n⏭️ PROCHAINE ÉTAPE:")
            print(f"   • {reason}")
            print(f"   • Lancer: python test_ml_engine.py --train")
        else:
            print(f"\n✅ À JOUR:")
            print(f"   • {reason}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False


def main():
    """Point d'entrée principal"""
    
    # Parser les arguments
    args = sys.argv[1:]
    
    if not args or args[0] in ['--all', '--test']:
        # Test complet
        run_all_tests(force_train='--train' in args)
        
    elif args[0] == '--train':
        # Forcer entraînement
        print_header("🎓 ENTRAÎNEMENT FORCÉ")
        ml_engine = AdvancedMLEngine()
        if ml_engine:
            test_training(ml_engine, force=True)
        
    elif args[0] == '--stats':
        # Stats uniquement
        show_stats_only()
        
    elif args[0] == '--predict':
        # Test prédiction
        print_header("🔮 TEST PRÉDICTION")
        ml_engine = AdvancedMLEngine()
        if ml_engine:
            test_prediction(ml_engine)
        
    elif args[0] in ['--help', '-h']:
        print("""
Usage: python test_ml_engine.py [OPTIONS]

Options:
    (aucun)     Lance tous les tests
    --train     Force l'entraînement du modèle
    --stats     Affiche les statistiques uniquement
    --predict   Teste la prédiction ML
    --help      Affiche cette aide

Exemples:
    python test_ml_engine.py              # Test complet
    python test_ml_engine.py --train      # Entraîner
    python test_ml_engine.py --stats      # Voir stats
""")
    else:
        print(f"❌ Option inconnue: {args[0]}")
        print("Utilisez --help pour voir les options disponibles")


if __name__ == "__main__":
    main()
