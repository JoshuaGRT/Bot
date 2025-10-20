import MetaTrader5 as mt5

# Connexion à MT5
if not mt5.initialize():
    print("Erreur initialisation MT5")
    quit()

# Afficher les infos du compte
account = mt5.account_info()
print(f"✅ Connecté - Compte: {account.login}")
print(f"   Serveur: {account.server}")
print("="*60)

# Récupérer TOUS les symboles
symbols = mt5.symbols_get()
print(f"\n📊 TOTAL: {len(symbols)} symboles disponibles\n")

# Organiser par catégorie
forex = []
metals = []
indices = []
crypto = []
autres = []

for symbol in symbols:
    name = symbol.name
    # Catégoriser
    if any(x in name for x in ['EUR', 'USD', 'GBP', 'JPY', 'CHF', 'CAD', 'AUD', 'NZD']):
        if 'XAU' not in name and 'XAG' not in name:
            forex.append(name)
    elif 'XAU' in name or 'GOLD' in name:
        metals.append(name)
    elif 'XAG' in name or 'SILVER' in name:
        metals.append(name)
    elif any(x in name for x in ['US500', 'US100', 'US30', 'SP500', 'NAS', 'DJ', 'DAX', 'FTSE']):
        indices.append(name)
    elif 'BTC' in name or 'ETH' in name or 'CRYPTO' in name:
        crypto.append(name)
    else:
        autres.append(name)

# Afficher par catégorie
print("🔸 FOREX:")
for s in forex[:10]:  # Top 10
    print(f"   {s}")

print("\n🔸 MÉTAUX:")
for s in metals:
    print(f"   {s}")

print("\n🔸 INDICES:")
for s in indices[:10]:
    print(f"   {s}")

print("\n🔸 CRYPTO:")
for s in crypto[:5]:
    print(f"   {s}")

# Fermer MT5
mt5.shutdown()