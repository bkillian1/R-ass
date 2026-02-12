import streamlit as st

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# --- 1. CONFIGURATION DE LA PAGE ---
st.set_page_config(page_title="Simulateur Réassurance XL", layout="wide")

st.title("📊 Simulateur de Traité Excess of Loss (XL)")
st.markdown("""
Cette application permet de simuler l'impact d'un traité de réassurance non-proportionnel.
**Modifiez les paramètres dans le menu à gauche** pour observer les réactions du traité.
""")

# --- 2. SIDEBAR (PARAMÈTRES) ---
st.sidebar.header("Paramètres du Traité")

priorite = st.sidebar.number_input("Priorité (Rétention Cédante)", value=100000, step=10000)
portee = st.sidebar.number_input("Portée (Limite Réassureur)", value=400000, step=10000)
prime_initiale = st.sidebar.number_input("Prime Initiale (MDP)", value=25000, step=1000)

limit_max = priorite + portee

st.sidebar.markdown("---")
st.sidebar.info(f"Structure : **{portee/1000:,.0f}k xs {priorite/1000:,.0f}k**")
st.sidebar.caption(f"Le réassureur intervient de {priorite:,.0f}€ à {limit_max:,.0f}€.")

# --- 3. DONNÉES & CALCULS ---
data = {
    'ID_Sinistre': range(1, 11),
    'Montant_Sinistre': [10000, 50000, 120000, 95000, 550000, 8000, 300000, 100000, 45000, 1000000]
}
df = pd.DataFrame(data)

def calcul_reassurance(sinistre, prio, port):
    if sinistre <= prio:
        return 0
    else:
        return min(sinistre - prio, port)

# Calculs des parts
df['Part_Reassureur'] = df['Montant_Sinistre'].apply(lambda x: calcul_reassurance(x, priorite, portee))
df['Part_Cedante'] = df['Montant_Sinistre'] - df['Part_Reassureur']

# Calcul Reconstitution
df['Taux_Conso'] = df['Part_Reassureur'] / portee
df['Cout_Reconst'] = df['Taux_Conso'] * prime_initiale

# Calculs pour le graphique
df['Visu_Retention'] = df['Montant_Sinistre'].apply(lambda x: min(x, priorite))
df['Visu_Depassement'] = df['Montant_Sinistre'].apply(lambda x: max(0, x - limit_max))

# --- 4. KPI (INDICATEURS CLÉS) ---
col1, col2, col3, col4 = st.columns(4)

total_sinistres = df['Montant_Sinistre'].sum()
total_reass = df['Part_Reassureur'].sum()
total_reconst = df['Cout_Reconst'].sum()
nb_sinistres_touches = df[df['Part_Reassureur'] > 0].shape[0]

col1.metric("Total Sinistres", f"{total_sinistres:,.0f} €")
col2.metric("Coût pour Réassureur", f"{total_reass:,.0f} €")
col3.metric("Primes Reconstitutions", f"{total_reconst:,.0f} €", delta_color="inverse")
col4.metric("Fréquence au Traité", f"{nb_sinistres_touches}", help="Nombre de sinistres ayant dépassé la priorité")

st.markdown("---")

# --- 5. GRAPHIQUE ET ANALYSE ---
st.subheader("1. Visualisation des Couches (Layers)")

# On sépare l'écran en 2 colonnes : Graphique à gauche, Explications à droite
col_graph, col_text = st.columns([2, 1])

with col_graph:
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(df['ID_Sinistre'].astype(str), df['Visu_Retention'], label='Conservation (Cédante)', color='#3498db', alpha=0.8)
    ax.bar(df['ID_Sinistre'].astype(str), df['Part_Reassureur'], bottom=df['Visu_Retention'], label='Réassurance', color='#f39c12', alpha=0.9)
    ax.bar(df['ID_Sinistre'].astype(str), df['Visu_Depassement'], bottom=df['Visu_Retention'] + df['Part_Reassureur'], label='Dépassement', color='#e74c3c', hatch='//', alpha=0.8)
    
    ax.axhline(y=priorite, color='black', linestyle='--', linewidth=1)
    ax.axhline(y=limit_max, color='red', linestyle='--', linewidth=1)
    
    ax.set_ylabel("Montant (€)")
    ax.set_xlabel("ID Sinistre")
    ax.legend(loc='upper left')
    ax.grid(axis='y', alpha=0.3)
    st.pyplot(fig)

with col_text:
    st.markdown("### 💡 Analyse de l'Expert")
    
    # Logique conditionnelle pour le texte
    nb_depassements = df[df['Visu_Depassement'] > 0].shape[0]
    plus_gros_sinistre = df['Montant_Sinistre'].max()
    
    if nb_depassements > 0:
        st.error(f"⚠️ **Alerte Dépassement !** \n\n {nb_depassements} sinistre(s) ont crevé le plafond de couverture ({limit_max:,.0f} €). La cédante doit payer le surplus.")
    else:
        st.success("✅ **Couverture Suffisante** \n\n Aucun sinistre n'a dépassé la limite du traité. La capacité de {portee:,.0f}€ est adéquate pour cet historique.")
        
    st.info(f"ℹ️ **Sinistre Max :** {plus_gros_sinistre:,.0f} € \n\n Le réassureur commence à payer à partir de {priorite:,.0f} €.")

# --- 6. TABLEAU ET RENTABILITÉ ---
st.markdown("---")
st.subheader("2. Bilan Technique & Financier")

# Calcul de la rentabilité pour le réassureur
revenu_total_reassureur = prime_initiale + total_reconst
perte_profit = revenu_total_reassureur - total_reass
loss_ratio = (total_reass / revenu_total_reassureur) * 100 if revenu_total_reassureur > 0 else 0

# Affichage dynamique du bilan
if perte_profit < 0:
    st.error(f"❌ **PERTE TECHNIQUE POUR LE RÉASSUREUR** : {perte_profit:,.0f} €")
    st.markdown(f"Le réassureur a payé plus de sinistres qu'il n'a reçu de primes. **Ratio S/P : {loss_ratio:.1f}%**")
else:
    st.success(f"✅ **PROFIT TECHNIQUE POUR LE RÉASSUREUR** : +{perte_profit:,.0f} €")
    st.markdown(f"Le traité est profitable. **Ratio S/P : {loss_ratio:.1f}%**")

# Tableau détaillé (caché par défaut dans un "expander" pour faire propre)
with st.expander("Voir le détail des calculs par sinistre"):
    st.dataframe(df.style.format({
        'Montant_Sinistre': '{:,.0f} €',
        'Part_Reassureur': '{:,.0f} €',
        'Cout_Reconst': '{:,.0f} €',
        'Taux_Conso': '{:.1%}'
    }).background_gradient(subset=['Part_Reassureur'], cmap='Oranges'))

