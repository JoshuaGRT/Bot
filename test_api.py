"""
Test des endpoints API pour vérifier la liaison bot-dashboard
"""

import requests
import json

print("\n" + "="*60)
print("TEST DES APIS DU DASHBOARD")
print("="*60 + "\n")

base_url = "http://localhost:5000"

# Test des endpoints
endpoints = [
    "/api/status",
    "/api/kpis",
    "/api/strategies",
    "/api/trades",
    "/api/decisions",
    "/api/risk"
]

for endpoint in endpoints:
    try:
        response = requests.get(base_url + endpoint)
        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ {endpoint}")
            print("-" * 40)
            
            if endpoint == "/api/kpis":
                print(f"Capital: ${data.get('capital', 'N/A')}")
                print(f"Positions: {data.get('positions_count', 'N/A')}/{data.get('positions_max', 'N/A')}")
                print(f"P&L Jour: ${data.get('daily_pnl', 'N/A')}")
                print(f"Exposition: {data.get('exposure', 'N/A')}%")
            elif endpoint == "/api/status":
                print(f"Mode: {data.get('mode', 'N/A')}")
                print(f"Connecté: {data.get('connected', False)}")
            elif endpoint == "/api/trades":
                print(f"Nombre de trades: {len(data)}")
            elif endpoint == "/api/decisions":
                print(f"Nombre de décisions: {len(data)}")
                if data:
                    print(f"Dernière: {data[0].get('title', 'N/A')}")
            else:
                print(json.dumps(data, indent=2)[:200] + "...")
        else:
            print(f"❌ {endpoint} - Erreur {response.status_code}")
    except Exception as e:
        print(f"❌ {endpoint} - Erreur: {e}")

print("\n" + "="*60)