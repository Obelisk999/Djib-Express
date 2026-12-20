import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import seaborn as sns
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.svm import OneClassSVM
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, precision_score, recall_score, f1_score
from sklearn.decomposition import PCA
from sklearn.model_selection import train_test_split
import warnings
warnings.filterwarnings('ignore')

# ─── Helper: interpretation card ────────────────────────────────────────────
def show_interpretation(body_html: str, title: str = "Interprétation automatique"):
    """Display a styled interpretation card beneath a graph or table."""
    st.markdown(f"""
    <div class="interpretation-card">
        <div class="int-header"><span class="int-icon">i</span>{title}</div>
        <div class="int-body">{body_html}</div>
    </div>
    """, unsafe_allow_html=True)

# ─── Page Config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Detection de Fraude Bancaire",
    page_icon="https://cdn-icons-png.flaticon.com/512/2830/2830284.png",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── CSS ────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;600;700&family=Inter:wght@300;400;500;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background-color: #f5f0e8;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #2c1f14 !important;
    }
    [data-testid="stSidebar"] * {
        color: #e8d9c4 !important;
    }
    [data-testid="stSidebar"] .stSlider > div > div > div {
        background-color: #8b6347 !important;
    }
    [data-testid="stSidebar"] label {
        color: #c9b49a !important;
        font-size: 0.82rem;
        font-weight: 500;
        letter-spacing: 0.04em;
        text-transform: uppercase;
    }

    /* Main background */
    .main .block-container {
        background-color: #f5f0e8;
        padding-top: 1.5rem;
    }

    /* Hero header */
    .main-header {
        background: linear-gradient(135deg, #2c1f14 0%, #4a2f1a 50%, #6b3f20 100%);
        color: #f0e6d3;
        padding: 0;
        border-radius: 18px;
        margin-bottom: 2rem;
        overflow: hidden;
        position: relative;
        min-height: 220px;
        display: flex;
        align-items: center;
        box-shadow: 0 8px 32px rgba(44,31,20,0.3);
    }
    .main-header-bg {
        position: absolute;
        inset: 0;
        background-image:
            radial-gradient(circle at 20% 50%, rgba(200,160,100,0.15) 0%, transparent 50%),
            radial-gradient(circle at 80% 20%, rgba(180,130,80,0.12) 0%, transparent 40%),
            repeating-linear-gradient(
                45deg,
                transparent,
                transparent 30px,
                rgba(255,255,255,0.015) 30px,
                rgba(255,255,255,0.015) 31px
            );
        border-radius: 18px;
    }
    .main-header-content {
        position: relative;
        z-index: 2;
        padding: 2.5rem 3rem;
    }
    .main-header h1 {
        font-family: 'Playfair Display', serif;
        font-size: 2.4rem;
        font-weight: 700;
        margin: 0 0 0.5rem;
        color: #f5ead8;
        letter-spacing: -0.5px;
    }
    .main-header p {
        opacity: 0.78;
        margin: 0;
        font-size: 1rem;
        color: #d4b896;
        letter-spacing: 0.03em;
    }
    .header-tag {
        display: inline-block;
        background: rgba(255,255,255,0.12);
        border: 1px solid rgba(255,255,255,0.2);
        color: #f0d9be;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        padding: 0.2rem 0.7rem;
        border-radius: 20px;
        margin-bottom: 0.8rem;
    }

    /* Metric cards */
    .metric-card {
        background: #fffdf8;
        border: 1px solid #e0d5c4;
        border-radius: 14px;
        padding: 1.4rem 1.5rem;
        text-align: center;
        box-shadow: 0 2px 12px rgba(44,31,20,0.07);
        transition: transform 0.2s, box-shadow 0.2s;
    }
    .metric-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 6px 20px rgba(44,31,20,0.12);
    }
    .metric-card .label {
        color: #8b7355;
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.5rem;
    }
    .metric-card .value {
        color: #2c1f14;
        font-size: 1.8rem;
        font-weight: 700;
        font-family: 'Playfair Display', serif;
    }
    .metric-card .value.warm    { color: #8b6347; }
    .metric-card .value.danger  { color: #9b3a2a; }
    .metric-card .value.forest  { color: #4a6741; }

    /* Section headers */
    .section-header {
        font-family: 'Playfair Display', serif;
        font-size: 1.25rem;
        font-weight: 600;
        color: #2c1f14;
        border-left: 4px solid #8b6347;
        padding-left: 0.85rem;
        margin: 2rem 0 1.2rem;
    }

    /* Alerts */
    .alert-success {
        background: #f0ebe0;
        border: 1px solid #c8b89a;
        border-left: 4px solid #6b8c5a;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        color: #3a4f31;
        font-size: 0.92rem;
    }
    .alert-warning {
        background: #fdf5e8;
        border: 1px solid #e8cfa0;
        border-left: 4px solid #c4882a;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        color: #7a4e10;
    }
    .alert-info {
        background: #f0ebe0;
        border: 1px solid #d0c4a8;
        border-left: 4px solid #8b6347;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        color: #4a3520;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #6b3f20, #8b5a30);
        color: #f5ead8;
        border: none;
        border-radius: 10px;
        font-weight: 600;
        padding: 0.65rem 1.5rem;
        letter-spacing: 0.03em;
        transition: all 0.2s;
        box-shadow: 0 2px 8px rgba(107,63,32,0.3);
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(107,63,32,0.4);
        background: linear-gradient(135deg, #7a4a25, #9b6638);
    }

    /* Result badges */
    .result-badge-fraud  {
        display: inline-block;
        background: #f5e0dc;
        color: #7a2418;
        padding: 0.25rem 0.85rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.82rem;
        border: 1px solid #d4a09a;
    }
    .result-badge-normal {
        display: inline-block;
        background: #e0ead8;
        color: #2f4f28;
        padding: 0.25rem 0.85rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.82rem;
        border: 1px solid #a0b898;
    }

    /* Tabs */
    div[data-testid="stTabs"] button {
        font-weight: 500;
        font-size: 0.9rem;
        color: #8b7355;
    }
    div[data-testid="stTabs"] button[aria-selected="true"] {
        color: #4a2f1a;
        border-bottom-color: #8b6347;
        font-weight: 600;
    }

    /* Divider */
    hr { border-color: #d4c4a8; }

    /* Info box for landing */
    .info-card {
        background: #fffdf8;
        border: 1px solid #ddd0b8;
        border-radius: 14px;
        padding: 1.6rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 10px rgba(44,31,20,0.05);
    }
    .info-card h4 {
        font-family: 'Playfair Display', serif;
        color: #4a2f1a;
        margin: 0 0 0.6rem;
        font-size: 1.05rem;
    }
    .info-card p, .info-card li {
        color: #5a4030;
        font-size: 0.88rem;
        line-height: 1.6;
    }

    /* Sidebar image styling */
    .sidebar-img {
        border-radius: 10px;
        margin-bottom: 1rem;
        opacity: 0.85;
    }

    /* Image banner */
    .img-banner {
        width: 100%;
        border-radius: 12px;
        height: 160px;
        object-fit: cover;
        margin-bottom: 1.2rem;
        opacity: 0.9;
        box-shadow: 0 4px 16px rgba(44,31,20,0.15);
    }

    /* DataFrame */
    [data-testid="stDataFrame"] {
        border: 1px solid #ddd0b8;
        border-radius: 10px;
        overflow: hidden;
    }

    /* Interpretation card — appears after each graph/table */
    .interpretation-card {
        background: linear-gradient(135deg, #fdf9f0 0%, #f9f1e0 100%);
        border-left: 4px solid #c49050;
        border-radius: 10px;
        padding: 1.1rem 1.3rem;
        margin: 0.5rem 0 1.8rem 0;
        box-shadow: 0 2px 8px rgba(44,31,20,0.06);
    }
    .interpretation-card .int-header {
        font-family: 'Playfair Display', serif;
        color: #6b4020;
        font-size: 0.95rem;
        font-weight: 600;
        margin: 0 0 0.5rem 0;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    .interpretation-card .int-icon {
        display: inline-block;
        width: 22px; height: 22px;
        background: #c49050;
        color: #fffdf8;
        border-radius: 50%;
        text-align: center;
        line-height: 22px;
        font-size: 0.75rem;
        font-weight: bold;
        font-family: Georgia, serif;
    }
    .interpretation-card .int-body {
        color: #4a3020;
        font-size: 0.87rem;
        line-height: 1.65;
    }
    .interpretation-card .int-body b {
        color: #6b4020;
    }
    .interpretation-card .int-body .highlight {
        background: rgba(196,144,80,0.18);
        padding: 0.1rem 0.4rem;
        border-radius: 4px;
        font-weight: 600;
        color: #5a3015;
    }
</style>
""", unsafe_allow_html=True)

# ─── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
<svg viewBox="0 0 300 140" xmlns="http://www.w3.org/2000/svg" style="width:100%;border-radius:12px;margin-bottom:1.2rem;display:block;">
  <defs>
    <linearGradient id="sgBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#3d2410"/>
      <stop offset="100%" style="stop-color:#6b4020"/>
    </linearGradient>
    <linearGradient id="sgCard" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#8b6030"/>
      <stop offset="100%" style="stop-color:#c49050"/>
    </linearGradient>
  </defs>
  <!-- Background -->
  <rect width="300" height="140" fill="url(#sgBg)" rx="12"/>
  <!-- Subtle grid lines -->
  <line x1="0" y1="35" x2="300" y2="35" stroke="rgba(255,255,255,0.05)" stroke-width="1"/>
  <line x1="0" y1="70" x2="300" y2="70" stroke="rgba(255,255,255,0.05)" stroke-width="1"/>
  <line x1="0" y1="105" x2="300" y2="105" stroke="rgba(255,255,255,0.05)" stroke-width="1"/>
  <line x1="75" y1="0" x2="75" y2="140" stroke="rgba(255,255,255,0.05)" stroke-width="1"/>
  <line x1="150" y1="0" x2="150" y2="140" stroke="rgba(255,255,255,0.05)" stroke-width="1"/>
  <line x1="225" y1="0" x2="225" y2="140" stroke="rgba(255,255,255,0.05)" stroke-width="1"/>
  <!-- Credit card shape -->
  <rect x="30" y="30" width="150" height="90" rx="10" fill="url(#sgCard)" opacity="0.9"/>
  <rect x="30" y="55" width="150" height="20" fill="rgba(0,0,0,0.25)"/>
  <!-- Chip -->
  <rect x="50" y="38" width="22" height="16" rx="3" fill="#c8a050"/>
  <line x1="57" y1="38" x2="57" y2="54" stroke="#a07030" stroke-width="1"/>
  <line x1="64" y1="38" x2="64" y2="54" stroke="#a07030" stroke-width="1"/>
  <line x1="50" y1="46" x2="72" y2="46" stroke="#a07030" stroke-width="1"/>
  <!-- Card number dots -->
  <circle cx="50" cy="90" r="3" fill="rgba(255,255,255,0.5)"/>
  <circle cx="58" cy="90" r="3" fill="rgba(255,255,255,0.5)"/>
  <circle cx="66" cy="90" r="3" fill="rgba(255,255,255,0.5)"/>
  <circle cx="74" cy="90" r="3" fill="rgba(255,255,255,0.5)"/>
  <circle cx="90" cy="90" r="3" fill="rgba(255,255,255,0.5)"/>
  <circle cx="98" cy="90" r="3" fill="rgba(255,255,255,0.5)"/>
  <circle cx="106" cy="90" r="3" fill="rgba(255,255,255,0.5)"/>
  <circle cx="114" cy="90" r="3" fill="rgba(255,255,255,0.5)"/>
  <!-- Shield icon (right side) -->
  <path d="M235,40 L255,40 L255,75 L245,85 L235,75 Z" fill="rgba(255,255,255,0.12)" stroke="rgba(255,255,255,0.25)" stroke-width="1.5"/>
  <text x="245" y="67" text-anchor="middle" font-size="16" fill="rgba(255,255,255,0.6)">&#10003;</text>
  <!-- Text -->
  <text x="245" y="100" text-anchor="middle" font-size="8" fill="rgba(255,255,255,0.4)" font-family="Inter,sans-serif" letter-spacing="1">SECURITE</text>
  <text x="245" y="112" text-anchor="middle" font-size="8" fill="rgba(255,255,255,0.4)" font-family="Inter,sans-serif" letter-spacing="1">BANCAIRE</text>
</svg>
""", unsafe_allow_html=True)
    st.markdown("### Configuration")

    uploaded = st.file_uploader("Charger un dataset CSV", type=["csv"])

    st.markdown("---")
    st.markdown("**Methode de detection**")
    methode = st.selectbox("", ["Isolation Forest", "Local Outlier Factor", "Les deux"], label_visibility="collapsed")

    st.markdown("**Taille du dataset (lignes)**")
    n_rows = st.slider("", 5000, 100000, 15000, 1000, label_visibility="collapsed",
                       help="Nombre de lignes a charger (plus = plus lent)")

    st.markdown("**Parametres**")
    contamination = st.slider("Taux de contamination", 0.001, 0.05, 0.0017, 0.0005,
                               format="%.4f", help="Proportion estimee de fraudes dans les donnees")

    if methode in ["Isolation Forest", "Les deux"]:
        n_estimators = st.slider("Nb d'arbres (IF)", 50, 200, 100, 10)
    else:
        n_estimators = 100

    if methode in ["Local Outlier Factor", "Les deux"]:
        n_neighbors = st.slider("Nb de voisins (LOF)", 5, 50, 20, 5)
    else:
        n_neighbors = 20

    use_ocsvm = st.checkbox("Ajouter One-Class SVM (cours)", value=False,
                            help="Troisieme methode non supervisee vue en cours (nu = taux de contamination)")

    st.markdown("**Separation des donnees**")
    test_ratio = st.slider("% Test", 5, 30, 10, 5) / 100
    val_ratio  = st.slider("% Validation", 10, 30, 20, 5) / 100

    st.markdown("---")
    run = st.button("Lancer l'analyse", use_container_width=True)
    st.markdown("---")
    st.markdown(
        '<p style="font-size:0.78rem;color:#a08060;line-height:1.5;">'
        'Projet 5 — Intelligence Artificielle<br>'
        'Detection d\'anomalies bancaires<br>'
        'par apprentissage non supervise'
        '</p>',
        unsafe_allow_html=True
    )

# ─── Header ──────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <div class="main-header-bg"></div>
    <div class="main-header-content">
        <div class="header-tag">Intelligence Artificielle &nbsp;&middot;&nbsp; Apprentissage Non Supervise</div>
        <h1>Detection de Fraude Bancaire</h1>
        <p>Isolation Forest &nbsp;&middot;&nbsp; Local Outlier Factor &nbsp;&middot;&nbsp; Analyse des anomalies</p>
    </div>
</div>
""", unsafe_allow_html=True)

# ─── Helper functions ─────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def load_data(file_bytes, n_rows):
    import io
    df = pd.read_csv(io.BytesIO(file_bytes), sep=';', decimal='.', engine='python', nrows=n_rows)
    return df

def prep_data(df):
    features = [c for c in df.columns if c != 'Class']
    X = df[features].copy()
    y = df['Class'].values
    for col in X.columns:
        if X[col].dtype == 'object':
            X[col] = X[col].astype(str).str.replace(',', '.')
        X[col] = pd.to_numeric(X[col], errors='coerce')
    before = len(X)
    # Correction : on garde les etiquettes des MEMES lignes que X
    # (avant : y[:len(X)] decalait les etiquettes des qu'une ligne du milieu etait supprimee).
    mask = X.notna().all(axis=1).values
    X = X[mask]
    y = y[mask]
    return X, y, features, before - len(X)

# ─── Matplotlib style ─────────────────────────────────────────────────────────
BEIGE_BG   = '#faf6ef'
BROWN_DARK = '#2c1f14'
BROWN_MID  = '#8b6347'
BROWN_LITE = '#c9a882'
RUST       = '#9b3a2a'
SAGE       = '#4a6741'

def style_fig(fig):
    fig.patch.set_facecolor(BEIGE_BG)
    for ax in fig.axes:
        ax.set_facecolor(BEIGE_BG)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#c9a882')
        ax.spines['bottom'].set_color('#c9a882')
        ax.tick_params(colors=BROWN_DARK)
        ax.xaxis.label.set_color(BROWN_DARK)
        ax.yaxis.label.set_color(BROWN_DARK)
        ax.title.set_color(BROWN_DARK)
    return fig

def plot_class_dist(y):
    counts = pd.Series(y).value_counts()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    colors = [BROWN_MID, RUST]
    labels = ['Normal', 'Fraude']
    axes[0].bar(labels, [counts.get(0,0), counts.get(1,0)], color=colors, edgecolor=BEIGE_BG, width=0.5)
    axes[0].set_title('Nombre de transactions', fontweight='bold', fontsize=12)
    axes[0].set_ylabel('Transactions')
    for i, v in enumerate([counts.get(0,0), counts.get(1,0)]):
        axes[0].text(i, v + max(counts)*0.01, f'{v:,}', ha='center', fontsize=10, fontweight='bold', color=BROWN_DARK)
    axes[1].pie([counts.get(0,0), counts.get(1,0)], labels=labels, autopct='%1.3f%%',
                colors=colors, startangle=90, explode=(0, 0.1),
                textprops={'fontsize': 11, 'color': BROWN_DARK})
    axes[1].set_title('Proportion des classes', fontweight='bold', fontsize=12)
    plt.tight_layout()
    return style_fig(fig)

def plot_distributions(df):
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    amt = pd.to_numeric(df['Amount'], errors='coerce').dropna()
    axes[0,0].hist(amt, bins=80, color=BROWN_MID, alpha=0.85, edgecolor=BEIGE_BG, linewidth=0.3)
    axes[0,0].set_title('Distribution du Montant', fontweight='bold')
    axes[0,0].set_xlabel('Montant (EUR)'); axes[0,0].set_ylabel('Frequence')
    axes[0,0].set_yscale('log')

    normal = pd.to_numeric(df[df['Class']==0]['Amount'], errors='coerce').dropna()
    fraud  = pd.to_numeric(df[df['Class']==1]['Amount'], errors='coerce').dropna()
    axes[0,1].hist(normal, bins=60, alpha=0.6, label='Normal',  color=BROWN_MID)
    axes[0,1].hist(fraud,  bins=30, alpha=0.85, label='Fraude', color=RUST)
    axes[0,1].set_title('Montant : Normal vs Fraude', fontweight='bold')
    axes[0,1].set_xlabel('Montant (EUR)'); axes[0,1].legend(); axes[0,1].set_yscale('log')

    time_h = pd.to_numeric(df['Time'], errors='coerce').dropna() / 3600
    axes[1,0].hist(time_h, bins=80, color=SAGE, alpha=0.85, edgecolor=BEIGE_BG, linewidth=0.3)
    axes[1,0].set_title('Distribution Temporelle', fontweight='bold')
    axes[1,0].set_xlabel('Heures ecoules'); axes[1,0].set_ylabel('Frequence')

    df2 = df.copy()
    df2['Amount'] = pd.to_numeric(df2['Amount'], errors='coerce')
    bp_data = [df2[df2['Class']==0]['Amount'].dropna(), df2[df2['Class']==1]['Amount'].dropna()]
    bp = axes[1,1].boxplot(bp_data, labels=['Normal', 'Fraude'],
                      boxprops=dict(color=BROWN_DARK),
                      medianprops=dict(color=RUST, linewidth=2),
                      whiskerprops=dict(color=BROWN_MID),
                      capprops=dict(color=BROWN_MID))
    axes[1,1].set_title('Boxplot Montant par Classe', fontweight='bold')
    axes[1,1].set_ylabel('Montant (EUR)')
    plt.tight_layout()
    return style_fig(fig)

def plot_correlation(df):
    cols = [f'V{i}' for i in range(1,11)] + ['Amount','Class']
    cols = [c for c in cols if c in df.columns]
    df_corr = df[cols].copy()
    for c in df_corr.columns:
        df_corr[c] = pd.to_numeric(df_corr[c], errors='coerce')
    corr = df_corr.corr()
    fig, ax = plt.subplots(figsize=(11, 7))
    mask = np.triu(np.ones_like(corr, dtype=bool))
    cmap = sns.diverging_palette(20, 40, s=60, l=70, as_cmap=True)
    sns.heatmap(corr, annot=True, fmt='.2f', cmap='RdYlBu_r', center=0,
                mask=mask, linewidths=0.5, annot_kws={'size':8}, ax=ax,
                linecolor=BEIGE_BG)
    ax.set_title('Matrice de Correlation (V1-V10, Amount, Class)', fontsize=13, fontweight='bold')
    plt.tight_layout()
    return style_fig(fig)

def run_iso_forest(X_train, X_full, n_estimators, contamination):
    # Non supervise : la contamination vient du curseur, jamais des etiquettes (fuite evitee).
    model = IsolationForest(n_estimators=n_estimators, contamination=contamination,
                            random_state=42, n_jobs=-1)
    model.fit(X_train)
    preds  = model.predict(X_full.values if hasattr(X_full,'values') else X_full)
    scores = model.decision_function(X_full.values if hasattr(X_full,'values') else X_full)
    pred_bin = np.where(preds == -1, 1, 0)
    return pred_bin, scores, model

def run_lof(X_fit, X_eval, n_neighbors, contamination):
    # novelty=True : appris sur le train, applique au test (meme protocole que IF).
    model = LocalOutlierFactor(n_neighbors=n_neighbors, contamination=contamination, novelty=True)
    model.fit(X_fit)
    preds  = model.predict(X_eval)
    scores = model.decision_function(X_eval)
    pred_bin = np.where(preds == -1, 1, 0)
    return pred_bin, scores, model

def run_ocsvm(X_fit, X_eval, contamination):
    model = OneClassSVM(kernel='rbf', gamma='scale', nu=max(contamination, 0.001))
    model.fit(X_fit)
    preds  = model.predict(X_eval)
    scores = model.decision_function(X_eval)
    pred_bin = np.where(preds == -1, 1, 0)
    return pred_bin, scores, model

def compute_metrics(y_true, y_pred, scores=None):
    # ROC-AUC calcule sur le score continu (plus bas = plus anormal, d'ou le signe -),
    # et non sur la prediction 0/1 qui ecrase toute l'information de classement.
    if scores is not None and len(np.unique(y_true)) > 1:
        auc = roc_auc_score(y_true, -np.asarray(scores))
    elif len(np.unique(y_true)) > 1:
        auc = roc_auc_score(y_true, y_pred)
    else:
        auc = float('nan')
    return {
        'precision': precision_score(y_true, y_pred, zero_division=0),
        'recall':    recall_score(y_true, y_pred, zero_division=0),
        'f1':        f1_score(y_true, y_pred, zero_division=0),
        'roc_auc':   auc,
        'detected':  int(y_pred.sum()),
        'tp':        int(((y_pred==1)&(y_true==1)).sum()),
        'fp':        int(((y_pred==1)&(y_true==0)).sum()),
        'fn':        int(((y_pred==0)&(y_true==1)).sum()),
    }

def plot_confusion(y_true, y_pred, title):
    cm = confusion_matrix(y_true, y_pred)
    fig, ax = plt.subplots(figsize=(5, 4))
    cmap = sns.light_palette(BROWN_MID, as_cmap=True)
    sns.heatmap(cm, annot=True, fmt='d', cmap=cmap, ax=ax,
                xticklabels=['Normal','Fraude'], yticklabels=['Normal','Fraude'],
                linewidths=0.5, linecolor=BEIGE_BG)
    ax.set_title(title, fontweight='bold', fontsize=12)
    ax.set_ylabel('Reel'); ax.set_xlabel('Predit')
    plt.tight_layout()
    return style_fig(fig)

def plot_scores_dist(scores, y, title):
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(scores[y==0], bins=80, alpha=0.65, label='Normal', color=BROWN_MID, density=True)
    ax.hist(scores[y==1], bins=30, alpha=0.85, label='Fraude', color=RUST, density=True)
    ax.set_title(f'Distribution des scores — {title}', fontweight='bold')
    ax.set_xlabel("Score d'anomalie"); ax.set_ylabel('Densite')
    ax.legend()
    plt.tight_layout()
    return style_fig(fig)

def plot_pca(X_scaled, y, pred_iso=None, n_sample=5000):
    idx = np.random.choice(len(X_scaled), min(n_sample, len(X_scaled)), replace=False)
    X_s  = X_scaled[idx] if isinstance(X_scaled, np.ndarray) else X_scaled.values[idx]
    y_s  = y[idx]
    pca  = PCA(n_components=2, random_state=42)
    X_2d = pca.fit_transform(X_s)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    axes[0].scatter(X_2d[y_s==0,0], X_2d[y_s==0,1], c=BROWN_LITE, s=5, alpha=0.35, label='Normal')
    axes[0].scatter(X_2d[y_s==1,0], X_2d[y_s==1,1], c=RUST, s=25, alpha=0.85, label='Fraude reelle')
    axes[0].set_title('PCA — Labels reels', fontweight='bold')
    axes[0].legend(markerscale=3, fontsize=9)
    axes[0].set_xlabel('PC1'); axes[0].set_ylabel('PC2')

    if pred_iso is not None:
        p_s = pred_iso[idx]
        axes[1].scatter(X_2d[p_s==0,0], X_2d[p_s==0,1], c=BROWN_LITE, s=5, alpha=0.35, label='Predit Normal')
        axes[1].scatter(X_2d[p_s==1,0], X_2d[p_s==1,1], c=RUST, s=25, alpha=0.85, label='Predit Anomalie')
        axes[1].set_title('PCA — Predictions Isolation Forest', fontweight='bold')
        axes[1].legend(markerscale=3, fontsize=9)
        axes[1].set_xlabel('PC1'); axes[1].set_ylabel('PC2')
    else:
        axes[1].axis('off')
    plt.tight_layout()
    return style_fig(fig)

def plot_feature_importance(df_result, pred_col, score_col):
    feature_cols = [f'V{i}' for i in range(1,15)] + ['Amount']
    feature_cols = [c for c in feature_cols if c in df_result.columns]
    anomalies = df_result[df_result[pred_col]==1]
    normaux   = df_result[df_result[pred_col]==0]
    for c in feature_cols:
        df_result[c] = pd.to_numeric(df_result[c], errors='coerce')
        anomalies = anomalies.copy(); normaux = normaux.copy()
    mean_a = anomalies[feature_cols].mean()
    mean_n = normaux[feature_cols].mean()

    fig, axes = plt.subplots(2,1, figsize=(13, 9))
    x = np.arange(len(feature_cols))
    axes[0].bar(x-0.2, mean_n.values, 0.4, label='Normaux',   color=BROWN_MID, alpha=0.85)
    axes[0].bar(x+0.2, mean_a.values, 0.4, label='Anomalies', color=RUST,      alpha=0.85)
    axes[0].set_xticks(x); axes[0].set_xticklabels(feature_cols, rotation=45)
    axes[0].set_title('Profil moyen — Anomalies vs Normaux', fontweight='bold', fontsize=12)
    axes[0].set_ylabel('Valeur moyenne'); axes[0].legend()
    axes[0].axhline(0, color=BROWN_DARK, linewidth=0.8, linestyle='--')

    diff = (mean_a - mean_n).abs().sort_values(ascending=True)
    diff.plot(kind='barh', ax=axes[1], color=BROWN_MID, edgecolor=BEIGE_BG)
    axes[1].set_title('Importance des features — |Anomalie - Normal|', fontweight='bold', fontsize=12)
    axes[1].set_xlabel('Difference absolue des moyennes')
    plt.tight_layout()
    return style_fig(fig)

def compare_methods(m_iso, m_lof):
    labels = ['Precision', 'Recall', 'F1-Score', 'ROC-AUC']
    vals_iso = [m_iso['precision'], m_iso['recall'], m_iso['f1'], m_iso['roc_auc']]
    vals_lof = [m_lof['precision'], m_lof['recall'], m_lof['f1'], m_lof['roc_auc']]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(10, 5))
    bars1 = ax.bar(x-0.2, vals_iso, 0.38, label='Isolation Forest', color=BROWN_MID, alpha=0.9)
    bars2 = ax.bar(x+0.2, vals_lof, 0.38, label='LOF',              color=SAGE,      alpha=0.9)
    for bar in list(bars1) + list(bars2):
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.005,
                f'{bar.get_height():.3f}', ha='center', va='bottom', fontsize=9, fontweight='bold', color=BROWN_DARK)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=11)
    ax.set_ylim(0, 1.1); ax.set_ylabel('Score'); ax.legend(fontsize=11)
    ax.set_title('Comparaison des methodes de detection', fontweight='bold', fontsize=13)
    ax.axhline(1.0, color=BROWN_LITE, linewidth=0.5, linestyle='--')
    plt.tight_layout()
    return style_fig(fig)

# ─── Main logic ───────────────────────────────────────────────────────────────
if not run:
    st.markdown("""
    <div class="alert-info">
        <b>Bienvenue</b><br>
        Chargez votre fichier <code>creditcard.csv</code> dans la barre laterale, configurez les parametres, puis cliquez sur <b>Lancer l'analyse</b>.
    </div>
    """, unsafe_allow_html=True)

    # SVG Banner - data visualization themed
    st.markdown("""
<svg viewBox="0 0 900 160" xmlns="http://www.w3.org/2000/svg" style="width:100%;border-radius:14px;margin-bottom:1.4rem;display:block;box-shadow:0 4px 20px rgba(44,31,20,0.15);">
  <defs>
    <linearGradient id="bnBg" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" style="stop-color:#2c1f14"/>
      <stop offset="50%" style="stop-color:#4a2f1a"/>
      <stop offset="100%" style="stop-color:#5a3820"/>
    </linearGradient>
    <linearGradient id="bnBar1" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" style="stop-color:#8b6030"/>
      <stop offset="100%" style="stop-color:#c49a55"/>
    </linearGradient>
    <linearGradient id="bnBar2" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" style="stop-color:#6b3a20"/>
      <stop offset="100%" style="stop-color:#9b5535"/>
    </linearGradient>
  </defs>
  <rect width="900" height="160" fill="url(#bnBg)" rx="14"/>
  <!-- Subtle dots pattern -->
  <pattern id="dots" x="0" y="0" width="20" height="20" patternUnits="userSpaceOnUse">
    <circle cx="2" cy="2" r="1" fill="rgba(255,255,255,0.04)"/>
  </pattern>
  <rect width="900" height="160" fill="url(#dots)" rx="14"/>
  <!-- Bar chart decorative (right side) -->
  <rect x="560" y="95" width="18" height="50" rx="3" fill="url(#bnBar1)" opacity="0.7"/>
  <rect x="588" y="70" width="18" height="75" rx="3" fill="url(#bnBar1)" opacity="0.8"/>
  <rect x="616" y="55" width="18" height="90" rx="3" fill="url(#bnBar2)" opacity="0.85"/>
  <rect x="644" y="80" width="18" height="65" rx="3" fill="url(#bnBar1)" opacity="0.7"/>
  <rect x="672" y="40" width="18" height="105" rx="3" fill="url(#bnBar2)" opacity="0.9"/>
  <rect x="700" y="65" width="18" height="80" rx="3" fill="url(#bnBar1)" opacity="0.75"/>
  <rect x="728" y="85" width="18" height="60" rx="3" fill="url(#bnBar2)" opacity="0.7"/>
  <rect x="756" y="50" width="18" height="95" rx="3" fill="url(#bnBar1)" opacity="0.85"/>
  <rect x="784" y="75" width="18" height="70" rx="3" fill="url(#bnBar2)" opacity="0.8"/>
  <rect x="812" y="30" width="18" height="115" rx="3" fill="url(#bnBar1)" opacity="0.9"/>
  <rect x="840" y="60" width="18" height="85" rx="3" fill="url(#bnBar2)" opacity="0.75"/>
  <!-- Trend line -->
  <polyline points="560,90 588,65 616,50 644,72 672,35 700,58 728,78 756,42 784,68 812,25 860,40"
    fill="none" stroke="#d4a055" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" opacity="0.6"/>
  <!-- Anomaly dots on line -->
  <circle cx="644" cy="72" r="5" fill="#c04030" opacity="0.9"/>
  <circle cx="784" cy="68" r="5" fill="#c04030" opacity="0.9"/>
  <!-- Left side: shield + lock icon area -->
  <circle cx="80" cy="80" r="45" fill="rgba(139,96,48,0.15)" stroke="rgba(196,154,85,0.25)" stroke-width="1"/>
  <path d="M80,45 L105,55 L105,78 C105,95 80,110 80,110 C80,110 55,95 55,78 L55,55 Z"
    fill="rgba(139,96,48,0.4)" stroke="rgba(196,154,85,0.5)" stroke-width="1.5"/>
  <text x="80" y="87" text-anchor="middle" font-size="26" fill="rgba(220,180,120,0.8)">&#128274;</text>
  <!-- Main text -->
  <text x="155" y="68" font-family="Georgia,serif" font-size="22" font-weight="700" fill="#f0dfc0" letter-spacing="-0.3">Detection de Fraude</text>
  <text x="155" y="92" font-family="Inter,sans-serif" font-size="13" fill="rgba(200,170,120,0.8)" letter-spacing="0.5">284 807 transactions analysees · Apprentissage non supervise</text>
  <!-- Stats pills -->
  <rect x="155" y="108" width="90" height="24" rx="12" fill="rgba(139,96,48,0.35)" stroke="rgba(196,154,85,0.3)" stroke-width="1"/>
  <text x="200" y="124" text-anchor="middle" font-family="Inter,sans-serif" font-size="10" fill="#d4b07a" letter-spacing="0.5">492 FRAUDES</text>
  <rect x="255" y="108" width="110" height="24" rx="12" fill="rgba(139,96,48,0.35)" stroke="rgba(196,154,85,0.3)" stroke-width="1"/>
  <text x="310" y="124" text-anchor="middle" font-family="Inter,sans-serif" font-size="10" fill="#d4b07a" letter-spacing="0.5">30 FEATURES</text>
  <rect x="375" y="108" width="130" height="24" rx="12" fill="rgba(139,96,48,0.35)" stroke="rgba(196,154,85,0.3)" stroke-width="1"/>
  <text x="440" y="124" text-anchor="middle" font-family="Inter,sans-serif" font-size="10" fill="#d4b07a" letter-spacing="0.5">ISOLATION FOREST + LOF</text>
</svg>
""", unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        <div class="metric-card">
            <div class="label">Dataset</div>
            <div class="value warm">284 807</div>
            <div style="color:#8b7355;font-size:0.78rem;margin-top:0.3rem">transactions bancaires</div>
        </div>""", unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div class="metric-card">
            <div class="label">Fraudes reelles</div>
            <div class="value danger">492</div>
            <div style="color:#8b7355;font-size:0.78rem;margin-top:0.3rem">soit ~0.17% du dataset</div>
        </div>""", unsafe_allow_html=True)
    with col3:
        st.markdown("""
        <div class="metric-card">
            <div class="label">Features</div>
            <div class="value forest">30</div>
            <div style="color:#8b7355;font-size:0.78rem;margin-top:0.3rem">V1-V28 + Time + Amount</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("---")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("""
        <div class="info-card">
            <h4>Isolation Forest</h4>
            <ul>
                <li>Construit 100 arbres de decision aleatoires</li>
                <li>Les anomalies s'isolent plus vite (moins de coupures)</li>
                <li>Rapide et scalable : O(n log n)</li>
                <li>Ideal pour les grands datasets</li>
            </ul>
        </div>""", unsafe_allow_html=True)
    with col_b:
        st.markdown("""
        <div class="info-card">
            <h4>Local Outlier Factor (LOF)</h4>
            <ul>
                <li>Base sur la densite locale des voisins</li>
                <li>Compare chaque point a ses k-voisins</li>
                <li>Efficace pour detecter des clusters d'anomalies</li>
                <li>Plus precis mais plus lent : O(n²)</li>
            </ul>
        </div>""", unsafe_allow_html=True)

    st.markdown('<div class="section-header">Contexte du projet</div>', unsafe_allow_html=True)
    # Decorative SVG cards
    ci1, ci2, ci3 = st.columns(3)
    with ci1:
        st.markdown("""
<svg viewBox="0 0 280 140" xmlns="http://www.w3.org/2000/svg" style="width:100%;border-radius:12px;display:block;">
  <defs>
    <linearGradient id="c1bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#3a2510"/>
      <stop offset="100%" style="stop-color:#5a3818"/>
    </linearGradient>
  </defs>
  <rect width="280" height="140" fill="url(#c1bg)" rx="12"/>
  <!-- Shield layers -->
  <path d="M140,20 L180,35 L180,75 C180,102 140,120 140,120 C140,120 100,102 100,75 L100,35 Z"
    fill="rgba(139,96,48,0.25)" stroke="rgba(196,154,85,0.4)" stroke-width="2"/>
  <path d="M140,32 L168,44 L168,72 C168,92 140,107 140,107 C140,107 112,92 112,72 L112,44 Z"
    fill="rgba(139,96,48,0.3)" stroke="rgba(196,154,85,0.3)" stroke-width="1.5"/>
  <text x="140" y="82" text-anchor="middle" font-size="30" fill="rgba(220,175,100,0.85)">&#128737;</text>
  <text x="140" y="133" text-anchor="middle" font-family="Inter,sans-serif" font-size="9.5" fill="rgba(200,165,110,0.75)" letter-spacing="1.5">SECURITE PAIEMENTS</text>
</svg>""", unsafe_allow_html=True)

    with ci2:
        st.markdown("""
<svg viewBox="0 0 280 140" xmlns="http://www.w3.org/2000/svg" style="width:100%;border-radius:12px;display:block;">
  <defs>
    <linearGradient id="c2bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#2a1e12"/>
      <stop offset="100%" style="stop-color:#4a3015"/>
    </linearGradient>
  </defs>
  <rect width="280" height="140" fill="url(#c2bg)" rx="12"/>
  <!-- Bar chart -->
  <rect x="55" y="90" width="20" height="35" rx="3" fill="rgba(139,96,48,0.6)"/>
  <rect x="85" y="70" width="20" height="55" rx="3" fill="rgba(139,96,48,0.75)"/>
  <rect x="115" y="50" width="20" height="75" rx="3" fill="rgba(196,154,85,0.85)"/>
  <rect x="145" y="65" width="20" height="60" rx="3" fill="rgba(139,96,48,0.7)"/>
  <rect x="175" y="35" width="20" height="90" rx="3" fill="rgba(196,154,85,0.9)"/>
  <rect x="205" y="55" width="20" height="70" rx="3" fill="rgba(139,96,48,0.65)"/>
  <!-- Trend line -->
  <polyline points="65,88 95,68 125,48 155,62 185,32 215,52"
    fill="none" stroke="#d4a055" stroke-width="2" stroke-linecap="round" opacity="0.7"/>
  <!-- Anomaly point -->
  <circle cx="185" cy="32" r="5" fill="#c04030" opacity="0.9"/>
  <line x1="185" y1="15" x2="185" y2="28" stroke="#c04030" stroke-width="1.5" stroke-dasharray="3,2"/>
  <!-- Base line -->
  <line x1="45" y1="125" x2="235" y2="125" stroke="rgba(196,154,85,0.3)" stroke-width="1"/>
  <text x="140" y="138" text-anchor="middle" font-family="Inter,sans-serif" font-size="9.5" fill="rgba(200,165,110,0.75)" letter-spacing="1.5">ANALYSE DE DONNEES</text>
</svg>""", unsafe_allow_html=True)

    with ci3:
        st.markdown("""
<svg viewBox="0 0 280 140" xmlns="http://www.w3.org/2000/svg" style="width:100%;border-radius:12px;display:block;">
  <defs>
    <linearGradient id="c3bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#2c1f14"/>
      <stop offset="100%" style="stop-color:#4e3018"/>
    </linearGradient>
  </defs>
  <rect width="280" height="140" fill="url(#c3bg)" rx="12"/>
  <!-- Neural network nodes -->
  <!-- Input layer -->
  <circle cx="60" cy="35" r="10" fill="rgba(139,96,48,0.6)" stroke="rgba(196,154,85,0.5)" stroke-width="1.5"/>
  <circle cx="60" cy="65" r="10" fill="rgba(139,96,48,0.6)" stroke="rgba(196,154,85,0.5)" stroke-width="1.5"/>
  <circle cx="60" cy="95" r="10" fill="rgba(139,96,48,0.6)" stroke="rgba(196,154,85,0.5)" stroke-width="1.5"/>
  <!-- Hidden layer -->
  <circle cx="140" cy="25" r="10" fill="rgba(139,96,48,0.75)" stroke="rgba(196,154,85,0.6)" stroke-width="1.5"/>
  <circle cx="140" cy="55" r="10" fill="rgba(139,96,48,0.75)" stroke="rgba(196,154,85,0.6)" stroke-width="1.5"/>
  <circle cx="140" cy="85" r="10" fill="rgba(139,96,48,0.75)" stroke="rgba(196,154,85,0.6)" stroke-width="1.5"/>
  <circle cx="140" cy="108" r="10" fill="rgba(139,96,48,0.75)" stroke="rgba(196,154,85,0.6)" stroke-width="1.5"/>
  <!-- Output layer -->
  <circle cx="220" cy="45" r="12" fill="rgba(196,154,85,0.7)" stroke="rgba(220,180,120,0.7)" stroke-width="2"/>
  <circle cx="220" cy="85" r="12" fill="#8b3020" stroke="rgba(200,80,60,0.6)" stroke-width="2"/>
  <!-- Connections input→hidden -->
  <line x1="70" y1="35" x2="130" y2="25" stroke="rgba(196,154,85,0.2)" stroke-width="1"/>
  <line x1="70" y1="35" x2="130" y2="55" stroke="rgba(196,154,85,0.2)" stroke-width="1"/>
  <line x1="70" y1="65" x2="130" y2="25" stroke="rgba(196,154,85,0.2)" stroke-width="1"/>
  <line x1="70" y1="65" x2="130" y2="55" stroke="rgba(196,154,85,0.2)" stroke-width="1"/>
  <line x1="70" y1="65" x2="130" y2="85" stroke="rgba(196,154,85,0.2)" stroke-width="1"/>
  <line x1="70" y1="95" x2="130" y2="85" stroke="rgba(196,154,85,0.2)" stroke-width="1"/>
  <line x1="70" y1="95" x2="130" y2="108" stroke="rgba(196,154,85,0.2)" stroke-width="1"/>
  <!-- Connections hidden→output -->
  <line x1="150" y1="25" x2="208" y2="45" stroke="rgba(220,160,80,0.35)" stroke-width="1.2"/>
  <line x1="150" y1="55" x2="208" y2="45" stroke="rgba(220,160,80,0.35)" stroke-width="1.2"/>
  <line x1="150" y1="85" x2="208" y2="85" stroke="rgba(200,80,60,0.35)" stroke-width="1.2"/>
  <line x1="150" y1="108" x2="208" y2="85" stroke="rgba(200,80,60,0.35)" stroke-width="1.2"/>
  <!-- Labels -->
  <text x="220" y="49" text-anchor="middle" font-size="9" fill="rgba(240,210,160,0.9)" font-family="Inter,sans-serif">N</text>
  <text x="220" y="89" text-anchor="middle" font-size="8" fill="rgba(240,210,160,0.9)" font-family="Inter,sans-serif">F</text>
  <text x="140" y="130" text-anchor="middle" font-family="Inter,sans-serif" font-size="9.5" fill="rgba(200,165,110,0.75)" letter-spacing="1.5">MODELES PREDICTIFS</text>
</svg>""", unsafe_allow_html=True)

    st.stop()

# ─── Run analysis ─────────────────────────────────────────────────────────────
if uploaded is None:
    st.error("Veuillez d'abord charger le fichier `creditcard.csv` dans la barre laterale.")
    st.stop()

with st.spinner("Chargement et preparation des donnees..."):
    file_bytes = uploaded.read()
    df = load_data(file_bytes, n_rows)
    X, y_true, features, dropped = prep_data(df)

st.markdown(f"""
<div class="alert-success">
    <b>{len(X):,}</b> transactions chargees &nbsp;&middot;&nbsp;
    <b>{len(features)}</b> features &nbsp;&middot;&nbsp;
    <b>{int(y_true.sum())}</b> fraudes reelles ({y_true.mean()*100:.3f}%) &nbsp;&middot;&nbsp;
    <b>{dropped}</b> lignes supprimees (NaN)
</div>
""", unsafe_allow_html=True)

# ─── Tabs ─────────────────────────────────────────────────────────────────────
tabs = st.tabs(["Exploration", "Modeles", "Resultats", "Analyse", "Comparaison", "Guide du projet"])

# ═══ Tab 1 : EDA ══════════════════════════════════════════════════════════════
with tabs[0]:
    st.markdown('<div class="section-header">Distribution des Classes</div>', unsafe_allow_html=True)
    fig1 = plot_class_dist(y_true)
    st.pyplot(fig1, use_container_width=True)
    plt.close()

    # ── Interprétation auto : Distribution des classes ──
    _n_total = len(y_true)
    _n_fraud = int(y_true.sum())
    _n_norm  = _n_total - _n_fraud
    _pct_fraud = (_n_fraud / _n_total * 100) if _n_total else 0
    _ratio = (_n_norm / max(_n_fraud, 1))
    show_interpretation(f"""
    Sur les <span class="highlight">{_n_total:,}</span> transactions chargées,
    <b>{_n_norm:,}</b> sont normales et seulement <b>{_n_fraud}</b> sont des fraudes
    (soit <span class="highlight">{_pct_fraud:.3f} %</span> du total).
    Autrement dit, il y a environ <b>1 fraude pour {_ratio:.0f} transactions normales</b>.
    <br><br>
    <b>Ce que cela implique :</b> le dataset est extrêmement déséquilibré.
    Un modèle naïf qui prédirait « tout est normal » aurait déjà ~{100-_pct_fraud:.2f} % d'exactitude,
    ce qui est trompeur. C'est pour cela qu'on utilise les métriques <b>Précision / Rappel / F1</b>
    plutôt que la simple accuracy, et qu'on s'appuie sur des algorithmes de détection d'anomalies
    capables d'apprendre sur la classe majoritaire uniquement.
    """)

    st.markdown('<div class="section-header">Distributions des variables</div>', unsafe_allow_html=True)
    fig2 = plot_distributions(df.head(n_rows))
    st.pyplot(fig2, use_container_width=True)
    plt.close()

    # ── Interprétation auto : Distributions Time/Amount ──
    _amt = pd.to_numeric(df['Amount'].head(n_rows), errors='coerce').dropna()
    _time_h = pd.to_numeric(df['Time'].head(n_rows), errors='coerce').dropna() / 3600
    _amt_mean   = _amt.mean()
    _amt_median = _amt.median()
    _amt_max    = _amt.max()
    _amt_p95    = _amt.quantile(0.95)
    _time_span  = _time_h.max() - _time_h.min() if len(_time_h) else 0
    show_interpretation(f"""
    <b>Montant (Amount) :</b> la distribution est fortement asymétrique — la majorité des transactions
    sont petites (médiane = <span class="highlight">{_amt_median:.2f} €</span>, moyenne =
    <b>{_amt_mean:.2f} €</b>), mais quelques transactions atteignent <b>{_amt_max:,.0f} €</b>.
    95 % des transactions sont inférieures à {_amt_p95:.0f} €.
    <br><br>
    <b>Temps (Time) :</b> les données couvrent environ <b>{_time_span:.1f} heures</b> de transactions,
    ce qui correspond à environ 2 jours. On observe parfois deux « vagues » d'activité qui ressemblent
    à des cycles jour/nuit.
    <br><br>
    <b>Pourquoi c'est important :</b> les montants très élevés peuvent écraser les autres variables
    si on ne normalise pas. C'est pour cela qu'on applique le <b>StandardScaler</b> à l'étape suivante
    — pour ramener toutes les variables sur la même échelle.
    """)

    st.markdown('<div class="section-header">Matrice de Correlation</div>', unsafe_allow_html=True)
    fig3 = plot_correlation(df.head(n_rows))
    st.pyplot(fig3, use_container_width=True)
    plt.close()

    # ── Interprétation auto : Matrice de corrélation ──
    try:
        _corr_df = df.head(n_rows).apply(pd.to_numeric, errors='coerce').corr()
        # Corrélations avec Class (hors diagonale)
        _corr_with_class = _corr_df['Class'].drop('Class').abs().sort_values(ascending=False)
        _top3 = _corr_with_class.head(3)
        _top3_str = ", ".join([f"<b>{v}</b> ({_corr_with_class[v]:.3f})" for v in _top3.index])
    except Exception:
        _top3_str = "V14, V17, V12 (typiquement)"
    show_interpretation(f"""
    La matrice de corrélation montre essentiellement du bleu pâle entre les variables V1 à V28 :
    c'est <b>normal et attendu</b>, car ces variables sont issues d'une transformation <b>PCA</b>
    qui produit par construction des composantes non corrélées entre elles.
    <br><br>
    <b>Ce qui est intéressant</b>, c'est de regarder la dernière ligne/colonne (Class) :
    les variables les plus corrélées avec la fraude dans votre échantillon sont {_top3_str}.
    Ces variables seront probablement celles qui différencient le plus les anomalies des transactions
    normales dans la section « Profil des anomalies ».
    <br><br>
    Quelques corrélations avec <b>Amount</b> et <b>Time</b> apparaissent aussi, car contrairement
    aux Vi, ces deux variables sont brutes (non transformées par PCA).
    """)

    st.markdown('<div class="section-header">Statistiques descriptives</div>', unsafe_allow_html=True)
    desc = df[['Time','Amount']].copy()
    for c in desc.columns:
        desc[c] = pd.to_numeric(desc[c], errors='coerce')
    st.dataframe(desc.describe().round(3), use_container_width=True)

    # ── Interprétation auto : Stats descriptives ──
    _all_amt = pd.to_numeric(df['Amount'], errors='coerce').dropna()
    _std_amt = _all_amt.std()
    _cv = (_std_amt / _all_amt.mean()) if _all_amt.mean() else 0
    show_interpretation(f"""
    Le tableau confirme l'hétérogénéité des transactions :
    <br>
    • <b>Amount</b> a un écart-type de <span class="highlight">{_std_amt:.2f} €</span> pour une moyenne
    de {_all_amt.mean():.2f} € → coefficient de variation ≈ <b>{_cv:.2f}</b>.
    Une valeur aussi élevée indique une grande dispersion : quelques transactions très élevées
    tirent la distribution vers le haut.
    <br>
    • <b>Time</b> s'étale sur plusieurs dizaines de milliers de secondes, ce qui est cohérent avec
    environ 48 h d'enregistrement.
    <br><br>
    <b>Conclusion pour la modélisation :</b> sans normalisation, Amount pèserait bien plus que les
    variables V1 à V28 dans le calcul des distances — d'où la nécessité du StandardScaler.
    """)

# ═══ Tab 2 : Modeles ══════════════════════════════════════════════════════════
with tabs[1]:
    st.markdown('<div class="section-header">Preparation des donnees</div>', unsafe_allow_html=True)

    with st.spinner("Normalisation et split..."):
        X_arr = X.values.astype(np.float64)
        y_arr = y_true.astype(int)
        idx_all = np.arange(len(X_arr))

        # 1) On decoupe d'abord (sur les indices), 2) on ajuste le scaler sur le TRAIN seulement.
        #    Ajuster le scaler sur tout le jeu ferait fuiter les statistiques du test dans le modele.
        idx_train, idx_temp = train_test_split(
            idx_all, test_size=(val_ratio + test_ratio), random_state=42, stratify=y_arr)
        rel_test = test_ratio / (val_ratio + test_ratio)
        idx_val, idx_test = train_test_split(
            idx_temp, test_size=rel_test, random_state=42, stratify=y_arr[idx_temp])

        scaler = StandardScaler().fit(X_arr[idx_train])
        X_scaled = scaler.transform(X_arr)
        X_scaled_df = pd.DataFrame(X_scaled, columns=features)

        X_train, y_train = X_scaled_df.iloc[idx_train], y_arr[idx_train]
        X_val,   y_val   = X_scaled_df.iloc[idx_val],   y_arr[idx_val]
        X_test,  y_test  = X_scaled_df.iloc[idx_test],  y_arr[idx_test]

    col1, col2, col3 = st.columns(3)
    with col1:
        pct_train = len(X_train)/len(X_scaled_df)*100
        st.markdown(f"""<div class="metric-card">
            <div class="label">Train Set</div>
            <div class="value warm">{len(X_train):,}</div>
            <div style="color:#8b7355;font-size:0.78rem;margin-top:0.3rem">{pct_train:.0f}% — {y_train.sum()} fraudes</div>
        </div>""", unsafe_allow_html=True)
    with col2:
        pct_val = len(X_val)/len(X_scaled_df)*100
        st.markdown(f"""<div class="metric-card">
            <div class="label">Validation Set</div>
            <div class="value forest">{len(X_val):,}</div>
            <div style="color:#8b7355;font-size:0.78rem;margin-top:0.3rem">{pct_val:.0f}% — {y_val.sum()} fraudes</div>
        </div>""", unsafe_allow_html=True)
    with col3:
        pct_test = len(X_test)/len(X_scaled_df)*100
        st.markdown(f"""<div class="metric-card">
            <div class="label">Test Set</div>
            <div class="value danger">{len(X_test):,}</div>
            <div style="color:#8b7355;font-size:0.78rem;margin-top:0.3rem">{pct_test:.0f}% — {y_test.sum()} fraudes</div>
        </div>""", unsafe_allow_html=True)

    st.markdown('<div class="section-header">Entrainement des modeles</div>', unsafe_allow_html=True)

    metrics_iso, metrics_lof, metrics_svm = None, None, None
    pred_iso_full, scores_iso_full = None, None
    pred_lof_s, scores_lof_s, y_sample, X_sample = None, None, None, None
    pred_svm, scores_svm = None, None
    st.caption(f"Protocole : modeles ajustes sur le train ({len(idx_train):,} lignes), "
               f"metriques calculees sur le test ({len(idx_test):,} lignes, {int(y_test.sum())} fraudes) "
               "jamais vu pendant l'apprentissage.")

    if methode in ["Isolation Forest", "Les deux"]:
        with st.spinner("Entrainement Isolation Forest..."):
            pred_iso_full, scores_iso_full, model_iso = run_iso_forest(
                X_train.values, X_scaled_df, n_estimators, contamination)
            metrics_iso = compute_metrics(y_test, pred_iso_full[idx_test], scores_iso_full[idx_test])
        st.success(f"Isolation Forest entraine — {metrics_iso['detected']:,} anomalies detectees sur le test")

    if methode in ["Local Outlier Factor", "Les deux"]:
        MAX_LOF = 10000
        rng = np.random.default_rng(42)
        n_fit = min(MAX_LOF, len(idx_train))
        idx_fit = rng.choice(idx_train, n_fit, replace=False)
        with st.spinner(f"LOF appris sur {n_fit:,} lignes du train, evalue sur le test..."):
            X_sample = X_test.values
            y_sample = y_test
            pred_lof_s, scores_lof_s, model_lof = run_lof(
                X_scaled_df.values[idx_fit], X_sample, n_neighbors, contamination)
            metrics_lof = compute_metrics(y_sample, pred_lof_s, scores_lof_s)
        st.success(f"LOF entraine — {metrics_lof['detected']:,} anomalies detectees sur le test")

    if use_ocsvm:
        rng = np.random.default_rng(7)
        n_fit = min(5000, len(idx_train))
        idx_fit = rng.choice(idx_train, n_fit, replace=False)
        with st.spinner(f"One-Class SVM appris sur {n_fit:,} lignes du train..."):
            pred_svm, scores_svm, _ = run_ocsvm(X_scaled_df.values[idx_fit], X_test.values, contamination)
            metrics_svm = compute_metrics(y_test, pred_svm, scores_svm)
        st.success(f"One-Class SVM entraine — {metrics_svm['detected']:,} anomalies detectees sur le test")

    st.session_state['results'] = {
        'X_scaled': X_scaled, 'X_scaled_df': X_scaled_df,
        'y_arr': y_arr, 'X': X, 'df': df.head(n_rows),
        'pred_iso': pred_iso_full, 'scores_iso': scores_iso_full,
        'pred_lof': pred_lof_s, 'scores_lof': scores_lof_s,
        'y_sample': y_sample, 'X_sample': X_sample,
        'metrics_iso': metrics_iso, 'metrics_lof': metrics_lof, 'metrics_svm': metrics_svm,
        'idx_test': idx_test, 'y_test': y_test, 'pred_svm': pred_svm, 'scores_svm': scores_svm,
        'features': features,
    }

# ═══ Tab 3 : Resultats ════════════════════════════════════════════════════════
with tabs[2]:
    if 'results' not in st.session_state:
        st.info("Lancez d'abord l'analyse depuis la barre laterale.")
        st.stop()

    r = st.session_state['results']

    def show_metrics(m, title, color):
        st.markdown(f'<div class="section-header">{title}</div>', unsafe_allow_html=True)
        c1,c2,c3,c4 = st.columns(4)
        for col, lbl, val in zip([c1,c2,c3,c4],
                                  ['Precision','Rappel','F1-Score','ROC-AUC'],
                                  [m['precision'],m['recall'],m['f1'],m['roc_auc']]):
            with col:
                st.markdown(f"""<div class="metric-card">
                    <div class="label">{lbl}</div>
                    <div class="value {color}">{val:.3f}</div>
                </div>""", unsafe_allow_html=True)

    if r['metrics_iso']:
        show_metrics(r['metrics_iso'], "Isolation Forest", "warm")
        c1, c2 = st.columns(2)
        with c1:
            fig = plot_confusion(r['y_test'], r['pred_iso'][r['idx_test']], 'Matrice de confusion — IF (test)')
            st.pyplot(fig, use_container_width=True); plt.close()
        with c2:
            fig = plot_scores_dist(r['scores_iso'][r['idx_test']], r['y_test'], 'Isolation Forest (test)')
            st.pyplot(fig, use_container_width=True); plt.close()

        # ── Interprétation auto : Isolation Forest ──
        _mi = r['metrics_iso']
        _tp, _fp, _fn, _tn = _mi['tp'], _mi['fp'], _mi['fn'], _mi.get('tn', 0)
        _total_fraud = _tp + _fn
        _detect_rate = (_tp / _total_fraud * 100) if _total_fraud else 0
        _prec_pct = _mi['precision'] * 100
        _rec_pct  = _mi['recall']    * 100
        # qualité globale
        if _mi['roc_auc'] > 0.9:
            _quality = "excellente"
        elif _mi['roc_auc'] > 0.8:
            _quality = "bonne"
        elif _mi['roc_auc'] > 0.7:
            _quality = "correcte"
        else:
            _quality = "moyenne"
        show_interpretation(f"""
        <b>Matrice de confusion :</b> sur l'ensemble des {(_tp+_fp+_fn+_tn):,} transactions,
        le modèle a correctement détecté <b>{_tp}</b> vraies fraudes
        (<span class="highlight">{_detect_rate:.1f} %</span> des {_total_fraud} fraudes présentes),
        mais il a aussi levé <b>{_fp}</b> fausses alertes (transactions normales classées comme fraudes)
        et manqué <b>{_fn}</b> fraudes réelles.
        <br><br>
        <b>Lecture des métriques :</b>
        <br>• <b>Précision = {_prec_pct:.1f} %</b> : quand le modèle dit « fraude », il a raison
        {_prec_pct:.0f} fois sur 100.
        <br>• <b>Rappel = {_rec_pct:.1f} %</b> : il capture {_rec_pct:.0f} % des fraudes réellement présentes.
        <br>• <b>ROC-AUC = {_mi['roc_auc']:.3f}</b> → qualité de discrimination <b>{_quality}</b>
        (1.0 = parfait, 0.5 = aléatoire).
        <br><br>
        <b>Distribution des scores :</b> plus le score est bas (négatif), plus la transaction est
        considérée anormale. Idéalement, on voit deux pics distincts — un pour les transactions
        normales (score élevé) et un pour les fraudes (score bas). Si les deux distributions se
        chevauchent beaucoup, c'est que le modèle a du mal à séparer les classes.
        """, title="Interprétation — Isolation Forest")

    if r.get('metrics_svm'):
        show_metrics(r['metrics_svm'], "One-Class SVM (cours)", "danger")
        c1, c2 = st.columns(2)
        with c1:
            fig = plot_confusion(r['y_test'], r['pred_svm'], 'Matrice de confusion — OCSVM (test)')
            st.pyplot(fig, use_container_width=True); plt.close()
        with c2:
            fig = plot_scores_dist(r['scores_svm'], r['y_test'], 'One-Class SVM (test)')
            st.pyplot(fig, use_container_width=True); plt.close()

    if r['metrics_lof']:
        show_metrics(r['metrics_lof'], "Local Outlier Factor", "forest")
        c1, c2 = st.columns(2)
        with c1:
            fig = plot_confusion(r['y_sample'], r['pred_lof'], 'Matrice de confusion — LOF (test)')
            st.pyplot(fig, use_container_width=True); plt.close()
        with c2:
            fig = plot_scores_dist(r['scores_lof'], r['y_sample'], 'LOF')
            st.pyplot(fig, use_container_width=True); plt.close()

        # ── Interprétation auto : LOF ──
        _ml = r['metrics_lof']
        _tpl, _fpl, _fnl, _tnl = _ml['tp'], _ml['fp'], _ml['fn'], _ml.get('tn', 0)
        _total_fraud_l = _tpl + _fnl
        _detect_rate_l = (_tpl / _total_fraud_l * 100) if _total_fraud_l else 0
        _sample_size = len(r['y_sample']) if r['y_sample'] is not None else (_tpl+_fpl+_fnl+_tnl)
        show_interpretation(f"""
        <b>Rappel :</b> LOF apprend son voisinage sur un sous-échantillon du train (au plus 10 000 lignes,
        sa complexité O(n²) le rend trop lent sur tout le dataset), puis il est évalué sur le jeu de test
        (<b>{_sample_size:,} lignes</b>), le même que pour Isolation Forest.
        <br><br>
        Sur le test, LOF a trouvé <b>{_tpl}</b> fraudes réelles sur {_total_fraud_l}
        (<span class="highlight">{_detect_rate_l:.1f} %</span>), avec <b>{_fpl}</b> faux positifs
        et <b>{_fnl}</b> fraudes manquées.
        <br><br>
        <b>Précision = {_ml['precision']*100:.1f} %</b> | <b>Rappel = {_ml['recall']*100:.1f} %</b>
        | <b>F1 = {_ml['f1']:.3f}</b> | <b>ROC-AUC = {_ml['roc_auc']:.3f}</b>.
        <br><br>
        <b>À retenir :</b> LOF raisonne localement (densité des k plus proches voisins), alors
        qu'Isolation Forest raisonne globalement (profondeur d'isolement). Les deux approches
        capturent souvent des anomalies différentes — c'est pour ça qu'il est intéressant de les
        comparer.
        """, title="Interprétation — Local Outlier Factor")

    st.markdown('<div class="section-header">Visualisation PCA 2D</div>', unsafe_allow_html=True)
    fig = plot_pca(r['X_scaled'], r['y_arr'], r['pred_iso'], n_sample=5000)
    st.pyplot(fig, use_container_width=True); plt.close()

    # ── Interprétation auto : PCA ──
    show_interpretation(f"""
    La projection <b>PCA 2D</b> compresse les 30 dimensions d'origine en 2 axes qui conservent
    le maximum de variance. C'est une approximation visuelle, pas la « vraie » structure des données,
    mais elle permet de voir si les anomalies forment des groupes isolés ou si elles sont dispersées
    dans la masse des transactions normales.
    <br><br>
    <b>Comment lire ce graphique :</b>
    <br>• Les <b>points bleus</b> = transactions normales — elles forment typiquement un nuage dense
    au centre.
    <br>• Les <b>points rouges</b> = fraudes réelles (Class = 1).
    <br>• Les <b>contours</b> = régions où Isolation Forest détecte des anomalies.
    <br><br>
    <b>Idéalement</b>, les points rouges se trouvent en périphérie du nuage bleu et dans les zones
    détectées par IF. Si des points rouges sont au centre du nuage bleu, cela signifie que ces
    fraudes ressemblent beaucoup à des transactions normales — elles sont très difficiles à détecter
    sans informations supplémentaires.
    """, title="Interprétation — Visualisation PCA")

# ═══ Tab 4 : Analyse ══════════════════════════════════════════════════════════
with tabs[3]:
    if 'results' not in st.session_state:
        st.info("Lancez l'analyse pour acceder a cette section.")
        st.stop()

    r = st.session_state['results']

    if r['pred_iso'] is None:
        st.info("Lancez l'analyse avec Isolation Forest pour acceder a cette section.")
        st.stop()

    df_r = r['df'].copy()
    df_r = df_r.loc[r['X'].index].copy()
    df_r['score_iso']    = r['scores_iso']
    df_r['anomalie_iso'] = r['pred_iso']

    anomalies = df_r[df_r['anomalie_iso']==1]
    normaux   = df_r[df_r['anomalie_iso']==0]

    st.markdown('<div class="section-header">Profil des anomalies</div>', unsafe_allow_html=True)
    fig = plot_feature_importance(df_r, 'anomalie_iso', 'score_iso')
    st.pyplot(fig, use_container_width=True); plt.close()

    # ── Interprétation auto : Profil des anomalies ──
    # Calculer les variables qui différencient le plus anomalies vs normaux
    try:
        _num_cols = [c for c in df_r.columns if c.startswith('V')] + ['Amount']
        _diffs = {}
        for _c in _num_cols:
            _a = pd.to_numeric(anomalies[_c], errors='coerce').dropna()
            _n = pd.to_numeric(normaux[_c], errors='coerce').dropna()
            if len(_a) > 0 and len(_n) > 0 and _n.std() > 0:
                _diffs[_c] = abs(_a.mean() - _n.mean()) / _n.std()
        _top_discrim = sorted(_diffs.items(), key=lambda x: -x[1])[:3]
        _top_str = ", ".join([f"<b>{k}</b> (écart {v:.2f}σ)" for k,v in _top_discrim])
    except Exception:
        _top_str = "V14, V17, V12 (typique)"
    show_interpretation(f"""
    Ce graphique compare la distribution de chaque variable entre <b>anomalies détectées</b>
    (en rouge) et <b>transactions normales</b> (en bleu). Plus les deux courbes sont décalées,
    plus la variable est discriminante pour repérer les anomalies.
    <br><br>
    <b>Dans votre run</b>, les variables qui séparent le mieux les anomalies des transactions
    normales sont : {_top_str}.
    L'unité « σ » représente des écarts-types : un écart de 2σ est considérable, un écart
    de 0.5σ est faible.
    <br><br>
    <b>À quoi ça sert :</b> en production, on utiliserait ces variables pour construire des règles
    métier supplémentaires, ou pour alimenter un modèle supervisé plus performant une fois qu'on
    aurait accumulé assez de labels.
    """, title="Interprétation — Profil des anomalies")

    st.markdown('<div class="section-header">Top 10 anomalies les plus severes</div>', unsafe_allow_html=True)
    top = anomalies.nsmallest(10, 'score_iso')[['Time','Amount','Class','score_iso']].copy()
    for c in ['Time','Amount','score_iso']:
        top[c] = pd.to_numeric(top[c], errors='coerce')
    top['Classe']    = top['Class'].map({0:'Normal', 1:'Fraude'})
    top['Montant']   = top['Amount'].round(2).astype(str) + ' EUR'
    top['Score IF']  = top['score_iso'].round(4)
    top['Temps (h)'] = (top['Time']/3600).round(2)
    st.dataframe(top[['Temps (h)','Montant','Classe','Score IF']].reset_index(drop=True),
                 use_container_width=True)

    # ── Interprétation auto : Top 10 anomalies ──
    _top_real_fraud = int((top['Class'] == 1).sum())
    _top_montant_moy = pd.to_numeric(top['Amount'], errors='coerce').mean()
    _hit_rate_top = (_top_real_fraud / 10 * 100)
    show_interpretation(f"""
    Sur les <b>10 transactions les plus suspectes</b> selon Isolation Forest (scores les plus bas,
    donc les plus anormales) :
    <br>• <b>{_top_real_fraud} sur 10</b> sont effectivement des fraudes réelles
    (<span class="highlight">{_hit_rate_top:.0f} % de précision sur le top 10</span>).
    <br>• Le montant moyen de ces transactions est de <b>{_top_montant_moy:.2f} €</b>.
    <br><br>
    <b>Comment interpréter :</b> un bon modèle devrait avoir un <b>taux de hit élevé en haut de
    classement</b> — même s'il se trompe sur le reste. C'est le principe du « top-k » utilisé
    en production : au lieu de classer toutes les transactions en fraude/pas fraude, on priorise
    les k plus suspectes pour une revue humaine.
    <br><br>
    {'✓ <b>Résultat satisfaisant</b> : le modèle arrive à concentrer les vraies fraudes en tête de liste.' if _hit_rate_top >= 50 else '⚠ <b>À nuancer</b> : beaucoup de transactions du top 10 ne sont pas de vraies fraudes. Essayez de réduire le taux de contamination ou d\'augmenter le dataset.'}
    """, title="Interprétation — Top 10 anomalies")

    c1, c2, c3 = st.columns(3)
    amt_a = pd.to_numeric(anomalies['Amount'], errors='coerce')
    amt_n = pd.to_numeric(normaux['Amount'], errors='coerce')
    with c1:
        st.markdown(f"""<div class="metric-card">
            <div class="label">Anomalies detectees</div>
            <div class="value danger">{len(anomalies):,}</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class="metric-card">
            <div class="label">Montant moy. anomalies</div>
            <div class="value danger">{amt_a.mean():.2f} EUR</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""<div class="metric-card">
            <div class="label">Montant moy. normaux</div>
            <div class="value warm">{amt_n.mean():.2f} EUR</div>
        </div>""", unsafe_allow_html=True)

# ═══ Tab 5 : Comparaison ══════════════════════════════════════════════════════
with tabs[4]:
    if 'results' not in st.session_state:
        st.info("Lancez l'analyse.")
        st.stop()

    r = st.session_state['results']
    m_iso = r['metrics_iso']
    m_lof = r['metrics_lof']

    if m_iso and m_lof:
        st.markdown('<div class="section-header">Comparaison visuelle</div>', unsafe_allow_html=True)
        fig = compare_methods(m_iso, m_lof)
        st.pyplot(fig, use_container_width=True); plt.close()

        winner = "Isolation Forest" if m_iso['roc_auc'] >= m_lof['roc_auc'] else "Local Outlier Factor"
        st.markdown(f"""
        <div class="alert-success">
            <b>Meilleure methode (ROC-AUC) : {winner}</b>
        </div>
        """, unsafe_allow_html=True)

        # ── Interprétation auto : comparaison visuelle ──
        _better_prec = "Isolation Forest" if m_iso['precision'] >= m_lof['precision'] else "LOF"
        _better_rec  = "Isolation Forest" if m_iso['recall']    >= m_lof['recall']    else "LOF"
        _better_f1   = "Isolation Forest" if m_iso['f1']        >= m_lof['f1']        else "LOF"
        _better_auc  = "Isolation Forest" if m_iso['roc_auc']   >= m_lof['roc_auc']   else "LOF"
        _gap_auc = abs(m_iso['roc_auc'] - m_lof['roc_auc'])
        show_interpretation(f"""
        <b>Comparaison métrique par métrique :</b>
        <br>• <b>Précision</b> : {_better_prec} l'emporte
        ({m_iso['precision']:.3f} vs {m_lof['precision']:.3f})
        <br>• <b>Rappel</b> : {_better_rec} l'emporte
        ({m_iso['recall']:.3f} vs {m_lof['recall']:.3f})
        <br>• <b>F1-Score</b> : {_better_f1} l'emporte
        ({m_iso['f1']:.3f} vs {m_lof['f1']:.3f})
        <br>• <b>ROC-AUC</b> : {_better_auc} l'emporte
        ({m_iso['roc_auc']:.3f} vs {m_lof['roc_auc']:.3f})
        <br><br>
        L'écart de ROC-AUC entre les deux modèles est de <span class="highlight">{_gap_auc:.3f}</span>
        — {'c\'est un écart significatif' if _gap_auc > 0.05 else 'les deux modèles sont très proches en performance globale'}.
        <br><br>
        <b>Protocole :</b> les deux modèles sont ajustés sur le train et évalués sur
        <u>le même jeu de test</u> ({len(r['y_test']):,} lignes, jamais vues à l'apprentissage).
        La comparaison est donc équitable ; avec peu de fraudes dans le test, l'écart reste à confirmer
        sur plusieurs découpages.
        """, title="Interprétation — Comparaison des méthodes")

        st.markdown('<div class="section-header">Tableau recapitulatif</div>', unsafe_allow_html=True)
        comp_df = pd.DataFrame({
            'Metrique': ['Precision','Rappel','F1-Score','ROC-AUC','Detections','Vrais Positifs','Faux Positifs','Faux Negatifs'],
            'Isolation Forest': [f"{m_iso['precision']:.4f}", f"{m_iso['recall']:.4f}", f"{m_iso['f1']:.4f}",
                                  f"{m_iso['roc_auc']:.4f}", m_iso['detected'], m_iso['tp'], m_iso['fp'], m_iso['fn']],
            'LOF': [f"{m_lof['precision']:.4f}", f"{m_lof['recall']:.4f}", f"{m_lof['f1']:.4f}",
                    f"{m_lof['roc_auc']:.4f}", m_lof['detected'], m_lof['tp'], m_lof['fp'], m_lof['fn']],
        })
        st.dataframe(comp_df, use_container_width=True, hide_index=True)

        # ── Interprétation auto : Tableau récapitulatif ──
        # Recommandation selon le cas d'usage
        if m_iso['recall'] > m_lof['recall']:
            _reco_rappel = "Isolation Forest"
        else:
            _reco_rappel = "LOF"
        if m_iso['precision'] > m_lof['precision']:
            _reco_prec = "Isolation Forest"
        else:
            _reco_prec = "LOF"
        show_interpretation(f"""
        <b>Ce tableau résume tout :</b> on y voit en un coup d'œil les compromis de chaque algorithme.
        <br><br>
        <b>Quel modèle choisir selon le contexte ?</b>
        <br>• <b>Si on veut maximiser les fraudes détectées</b> (quitte à avoir plus de fausses
        alertes) → privilégier <b>{_reco_rappel}</b> car son rappel est meilleur.
        <br>• <b>Si on veut minimiser les fausses alertes</b> (clients qu'on dérange pour rien)
        → privilégier <b>{_reco_prec}</b> car sa précision est meilleure.
        <br>• <b>En banque réelle</b>, un faux négatif (fraude ratée) coûte plus cher qu'un faux
        positif (appel client), donc on tolère souvent un rappel élevé au prix d'une précision
        modeste — et on ajoute une <b>revue humaine</b> sur les transactions suspectes.
        <br><br>
        <b>Important :</b> ces résultats sont obtenus sans utiliser les labels pour l'entraînement
        (méthode non supervisée). En production, dès qu'on dispose de vraies étiquettes de fraude,
        on complète avec un modèle supervisé (XGBoost, Random Forest) qui fera beaucoup mieux.
        """, title="Interprétation — Tableau récapitulatif")

    elif m_iso:
        st.markdown('<div class="section-header">Resultats Isolation Forest</div>', unsafe_allow_html=True)
        st.info("Activez 'Les deux' methodes dans la barre laterale pour comparer.")
        comp_df = pd.DataFrame({
            'Metrique': ['Precision','Rappel','F1-Score','ROC-AUC','Detections','Vrais Positifs','Faux Positifs'],
            'Isolation Forest': [f"{m_iso['precision']:.4f}", f"{m_iso['recall']:.4f}", f"{m_iso['f1']:.4f}",
                                  f"{m_iso['roc_auc']:.4f}", m_iso['detected'], m_iso['tp'], m_iso['fp']],
        })
        st.dataframe(comp_df, use_container_width=True, hide_index=True)

        # ── Interprétation auto : IF seul ──
        show_interpretation(f"""
        Seul <b>Isolation Forest</b> a été entraîné dans cette analyse. Voici la lecture rapide :
        <br>• <b>{m_iso['detected']} détections</b> au total, dont <b>{m_iso['tp']} vraies fraudes</b>
        et <b>{m_iso['fp']} fausses alertes</b>.
        <br>• Précision = {m_iso['precision']*100:.1f} %, Rappel = {m_iso['recall']*100:.1f} %,
        ROC-AUC = {m_iso['roc_auc']:.3f}.
        <br><br>
        Pour un <b>comparatif complet</b> avec LOF, sélectionnez « Les deux » dans la barre latérale
        et relancez l'analyse.
        """, title="Interprétation — Isolation Forest (seul)")
    else:
        st.info("Lancez d'abord l'analyse pour voir les comparaisons.")

    st.markdown("---")
    st.markdown('<div class="section-header">Conclusion</div>', unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("""
        <div class="info-card">
            <h4>Isolation Forest</h4>
            <p><b>Avantages :</b> Scalable, rapide (O(n log n)), ideal pour grands datasets</p>
            <p><b>Limites :</b> Sensible au parametre contamination</p>
        </div>""", unsafe_allow_html=True)
    with col_b:
        st.markdown("""
        <div class="info-card">
            <h4>Local Outlier Factor</h4>
            <p><b>Avantages :</b> Detecte des clusters d'anomalies, precis localement</p>
            <p><b>Limites :</b> Lent O(n²), necessite sous-echantillonnage</p>
        </div>""", unsafe_allow_html=True)

    st.markdown("""
    <div class="info-card" style="margin-top:1rem;">
        <h4>Observations cles</h4>
        <ul>
            <li>Le desequilibre extreme (~0.17% fraudes) rend la tache difficile mais realiste</li>
            <li>Les features <b>V1-V28</b> (issues de PCA sur donnees anonymisees) portent l'essentiel de l'information</li>
            <li>Les anomalies se distinguent par des valeurs extremes sur certaines composantes PCA</li>
            <li>L'approche <b>non supervisee</b> est justifiee car les labels sont couteux et les fraudes evoluent</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

# ═══ Tab 6 : Guide du projet ══════════════════════════════════════════════════
with tabs[5]:

    # ── CSS supplementaire pour ce tab ──────────────────────────────────────
    st.markdown("""
    <style>
    .guide-hero {
        background: linear-gradient(135deg, #2c1f14 0%, #4a2f1a 60%, #6b3f20 100%);
        border-radius: 16px;
        padding: 2rem 2.5rem;
        margin-bottom: 2rem;
        position: relative;
        overflow: hidden;
    }
    .guide-hero::before {
        content: '';
        position: absolute;
        inset: 0;
        background: repeating-linear-gradient(45deg, transparent, transparent 30px,
            rgba(255,255,255,0.012) 30px, rgba(255,255,255,0.012) 31px);
    }
    .guide-hero h2 {
        font-family: 'Playfair Display', serif;
        font-size: 1.9rem;
        color: #f5ead8;
        margin: 0 0 0.5rem;
        position: relative;
    }
    .guide-hero p {
        color: #c9a882;
        font-size: 0.95rem;
        margin: 0;
        position: relative;
    }

    .guide-section {
        background: #fffdf8;
        border: 1px solid #e0d5c4;
        border-radius: 14px;
        padding: 1.6rem 1.8rem;
        margin-bottom: 1.4rem;
        box-shadow: 0 2px 10px rgba(44,31,20,0.05);
    }
    .guide-section h3 {
        font-family: 'Playfair Display', serif;
        font-size: 1.15rem;
        color: #2c1f14;
        margin: 0 0 1rem;
        padding-bottom: 0.6rem;
        border-bottom: 2px solid #d4b896;
    }
    .guide-section p {
        color: #4a3520;
        font-size: 0.9rem;
        line-height: 1.75;
        margin-bottom: 0.7rem;
    }
    .guide-section p:last-child { margin-bottom: 0; }

    .step-timeline {
        display: flex;
        flex-direction: column;
        gap: 0;
        position: relative;
        padding-left: 2.5rem;
    }
    .step-timeline::before {
        content: '';
        position: absolute;
        left: 0.9rem;
        top: 1.5rem;
        bottom: 1.5rem;
        width: 2px;
        background: linear-gradient(to bottom, #8b6347, #c9a882, #8b6347);
        border-radius: 2px;
    }
    .tl-step {
        position: relative;
        padding: 0 0 1.5rem 1.2rem;
    }
    .tl-step:last-child { padding-bottom: 0; }
    .tl-dot {
        position: absolute;
        left: -1.6rem;
        top: 0.15rem;
        width: 20px;
        height: 20px;
        border-radius: 50%;
        background: #8b6347;
        border: 3px solid #f5f0e8;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.65rem;
        font-weight: 700;
        color: #f5ead8;
        box-shadow: 0 0 0 2px #8b6347;
    }
    .tl-title {
        font-weight: 600;
        font-size: 0.92rem;
        color: #2c1f14;
        margin-bottom: 0.3rem;
    }
    .tl-body {
        font-size: 0.85rem;
        color: #5a4030;
        line-height: 1.65;
    }
    .tl-code {
        font-family: 'Courier New', monospace;
        font-size: 0.8rem;
        background: #f0e8d8;
        border: 1px solid #d4c4a8;
        border-radius: 6px;
        padding: 0.5rem 0.8rem;
        margin-top: 0.5rem;
        color: #4a2f1a;
        display: block;
    }

    .graph-card {
        background: #fffdf8;
        border: 1px solid #e0d5c4;
        border-radius: 12px;
        padding: 1.2rem 1.4rem;
        margin-bottom: 1rem;
        border-left: 4px solid #8b6347;
    }
    .graph-card h4 {
        font-family: 'Playfair Display', serif;
        font-size: 1rem;
        color: #2c1f14;
        margin: 0 0 0.6rem;
    }
    .graph-card p {
        font-size: 0.85rem;
        color: #5a4030;
        line-height: 1.65;
        margin: 0;
    }
    .graph-tag {
        display: inline-block;
        font-size: 0.7rem;
        font-weight: 600;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        padding: 0.15rem 0.6rem;
        border-radius: 4px;
        margin-bottom: 0.5rem;
    }
    .tag-eda  { background: #e8dcc8; color: #4a2f1a; }
    .tag-model { background: #d8e4cc; color: #2f4f28; }
    .tag-eval { background: #dce0f0; color: #2a3060; }

    .metric-explain {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 1rem;
        margin-top: 0.5rem;
    }
    .me-card {
        background: #f5f0e8;
        border: 1px solid #d4c4a8;
        border-radius: 10px;
        padding: 1rem 1.1rem;
    }
    .me-card .me-name {
        font-weight: 700;
        font-size: 1.1rem;
        color: #8b6347;
        font-family: 'Playfair Display', serif;
    }
    .me-card .me-formula {
        font-family: 'Courier New', monospace;
        font-size: 0.75rem;
        color: #8b6347;
        margin: 0.2rem 0 0.5rem;
    }
    .me-card .me-desc {
        font-size: 0.82rem;
        color: #4a3520;
        line-height: 1.6;
    }
    .me-card .me-ex {
        font-size: 0.78rem;
        color: #6b5040;
        font-style: italic;
        margin-top: 0.4rem;
    }

    .algo-compare {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 1rem;
    }
    .algo-box {
        border: 1px solid #d4c4a8;
        border-radius: 12px;
        overflow: hidden;
    }
    .algo-header {
        padding: 0.7rem 1rem;
        font-weight: 600;
        font-size: 0.88rem;
        color: #f5ead8;
    }
    .algo-header.iso { background: #6b3f20; }
    .algo-header.lof { background: #3a5230; }
    .algo-body {
        padding: 1rem;
        background: #fffdf8;
        font-size: 0.83rem;
        color: #4a3520;
        line-height: 1.65;
    }
    .algo-body li { list-style: none; padding: 0.15rem 0; }
    .algo-body li::before { content: "• "; color: #8b6347; font-weight: 700; }

    .callout {
        background: #f5ead8;
        border: 1px solid #d4b896;
        border-left: 4px solid #8b6347;
        border-radius: 0 10px 10px 0;
        padding: 1rem 1.2rem;
        margin: 1rem 0;
        font-size: 0.87rem;
        color: #3a2510;
        line-height: 1.65;
    }
    .callout strong { color: #2c1f14; }

    .result-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.85rem;
        margin-top: 0.5rem;
    }
    .result-table th {
        background: #4a2f1a;
        color: #f5ead8;
        padding: 0.5rem 0.8rem;
        text-align: left;
        font-weight: 600;
    }
    .result-table td {
        padding: 0.45rem 0.8rem;
        border-bottom: 1px solid #e0d5c4;
        color: #3a2510;
    }
    .result-table tr:nth-child(even) td { background: #f5f0e8; }
    .result-table tr:last-child td { border-bottom: none; }
    </style>
    """, unsafe_allow_html=True)

    # ── Hero ────────────────────────────────────────────────────────────────
    st.markdown("""
    <div class="guide-hero">
        <h2>Guide complet du projet</h2>
        <p>Comprendre le projet de A a Z — objectifs, pipeline, algorithmes, graphiques et resultats</p>
    </div>
    """, unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    # PARTIE 1 — CONTEXTE ET OBJECTIF
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<div class="section-header">1. Contexte et objectif du projet</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="guide-section">
        <h3>Pourquoi ce projet ?</h3>
        <p>La fraude bancaire par carte de credit est un probleme mondial majeur. Chaque annee, des milliards d'euros
        sont perdu a cause de transactions frauduleuses. Les banques doivent detecter ces fraudes en temps reel,
        parmi des millions de transactions quotidiennes legitimes.</p>
        <p>Le defi principal est le <strong>desequilibre extreme des donnees</strong> : sur 284 807 transactions,
        seulement 492 sont des fraudes, soit <strong>0.17%</strong>. C'est comme chercher 5 pommes pourries dans
        une caisse de 3 000 pommes.</p>
        <div class="callout">
            <strong>Approche choisie : apprentissage non supervise.</strong> Contrairement au supervise, on
            n'utilise PAS les etiquettes (fraude/normal) pendant l'entrainement. Les modeles apprennent
            seuls ce qu'est une transaction "normale", puis signalent celles qui s'en ecartent trop.
            C'est plus realiste : en production, les nouvelles fraudes ne sont pas encore etiquetees.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="guide-section">
        <h3>Le dataset : Credit Card Fraud Detection</h3>
        <p><strong>Source :</strong> Transactions reelles de porteurs de cartes europeens (septembre 2013, 2 jours).</p>
        <p><strong>Structure :</strong> 284 807 lignes et 31 colonnes :</p>
        <ul style="font-size:0.88rem;color:#4a3520;line-height:2;padding-left:1.5rem;">
            <li><strong>V1 a V28</strong> — 28 composantes issues d'une PCA (analyse en composantes principales)
            appliquee par la banque pour anonymiser les donnees. On ne connait pas leur signification reelle.</li>
            <li><strong>Time</strong> — Nombre de secondes ecoulees depuis la premiere transaction du dataset.</li>
            <li><strong>Amount</strong> — Montant de la transaction en euros.</li>
            <li><strong>Class</strong> — Etiquette : 0 = normal, 1 = fraude. Utilisee UNIQUEMENT pour evaluer les modeles.</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    # PARTIE 2 — LES ALGORITHMES
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<div class="section-header">2. Les deux algorithmes expliques</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="guide-section">
        <h3>Comment fonctionnent Isolation Forest et LOF ?</h3>
        <div class="algo-compare">
            <div class="algo-box">
                <div class="algo-header iso">Isolation Forest</div>
                <div class="algo-body">
                    <p style="font-size:0.83rem;color:#4a3520;margin-bottom:0.6rem;line-height:1.6;">
                    Principe : construire des arbres de decision aleatoires en decoupant l'espace des features
                    par des coupures aleatoires. Une transaction anormale est rare et differente — elle
                    s'isole donc en peu de coupures (arbre peu profond). Une transaction normale,
                    plus proche des autres, necessite plus de coupures pour etre isolee.
                    </p>
                    <ul>
                        <li>100 arbres construits aleatoirement</li>
                        <li>Score d'anomalie = profondeur moyenne d'isolation</li>
                        <li>Score bas = s'isole vite = anomalie</li>
                        <li>Parametre cle : contamination = taux attendu de fraudes</li>
                        <li>Tres rapide : O(n log n), tourne sur le dataset complet</li>
                        <li>Robuste aux donnees volumineuses</li>
                    </ul>
                </div>
            </div>
            <div class="algo-box">
                <div class="algo-header lof">Local Outlier Factor</div>
                <div class="algo-body">
                    <p style="font-size:0.83rem;color:#4a3520;margin-bottom:0.6rem;line-height:1.6;">
                    Principe : mesurer la densite locale de chaque point par rapport a ses k voisins les
                    plus proches. Un point est une anomalie si sa densite locale est nettement inferieure
                    a celle de ses voisins — il est dans une region plus "vide" que ceux qui l'entourent.
                    </p>
                    <ul>
                        <li>Compare chaque point a ses k=20 voisins</li>
                        <li>Score LOF > 1 = densite plus faible = anomalie</li>
                        <li>Detecte des anomalies dans des clusters de densites variables</li>
                        <li>Complexite O(n²) : lent sur grand dataset</li>
                        <li>Necessite un sous-echantillonnage (10 000 lignes ici)</li>
                        <li>Plus precis localement, moins scalable</li>
                    </ul>
                </div>
            </div>
        </div>
        <div class="callout" style="margin-top:1rem;">
            <strong>Pourquoi les deux ?</strong> Isolation Forest et LOF ont des logiques tres differentes.
            IF detecte les points qui s'ecartent geometriquement de la masse, LOF detecte ceux qui sont
            dans des zones peu denses. En les combinant, on couvre deux types de fraudes distincts.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    # PARTIE 4 — EXPLICATION DES GRAPHIQUES
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<div class="section-header">3. Explication de chaque graphique</div>', unsafe_allow_html=True)

    st.markdown('<div class="guide-section"><h3>Onglet Exploration — Analyse des donnees brutes</h3>', unsafe_allow_html=True)

    st.markdown("""
    <div class="graph-card">
        <span class="graph-tag tag-eda">EDA</span>
        <h4>Distribution des classes (barre + camembert)</h4>
        <p>Ce double graphique montre le <strong>desequilibre extreme</strong> du dataset.
        Le graphique en barres indique le nombre brut de transactions normales vs frauduleuses.
        Le camembert montre les proportions en pourcentage. On voit immediatement que les fraudes
        representent a peine 0.17% des transactions — ce qui signifie que si un modele predit
        "normal" pour TOUT, il aura quand meme 99.83% de "bonne" reponse. C'est pourquoi
        la simple accuracy est inutile ici et qu'on utilise F1-Score et ROC-AUC.</p>
    </div>

    <div class="graph-card">
        <span class="graph-tag tag-eda">EDA</span>
        <h4>Distribution du Montant (histogramme log)</h4>
        <p>L'axe Y est en echelle logarithmique car les transactions sont tres concentrees
        sur les petits montants. On voit que la grande majorite des transactions font moins de
        100 EUR. La distribution est fortement asymetrique a droite (longue queue). Le graphique
        comparatif Normal vs Fraude montre si les fraudes ont tendance a porter sur des montants
        particuliers — en general, les fraudes ont des montants plus variables et parfois plus eleves.</p>
    </div>

    <div class="graph-card">
        <span class="graph-tag tag-eda">EDA</span>
        <h4>Distribution Temporelle (histogramme Time)</h4>
        <p>L'axe X represente les heures ecoules depuis le debut du dataset (2 jours de donnees).
        On observe deux "creux" correspondant aux heures nocturnes ou l'activite bancaire diminue.
        Ce graphique permet de verifier si les fraudes sont concentrees a certaines heures —
        information potentiellement utile pour la detection.</p>
    </div>

    <div class="graph-card">
        <span class="graph-tag tag-eda">EDA</span>
        <h4>Boxplot Montant par Classe</h4>
        <p>Le boxplot compare la distribution des montants entre transactions normales et frauduleuses.
        La boite centrale represente les 50% du milieu (Q1 a Q3), la ligne mediane est la valeur centrale,
        et les points en dehors sont des valeurs extremes (outliers). On peut voir si les fraudes ont
        une mediane ou une variance de montant differente des transactions normales.</p>
    </div>

    <div class="graph-card">
        <span class="graph-tag tag-eda">EDA</span>
        <h4>Matrice de Correlation</h4>
        <p>Cette heatmap montre la correlation entre V1-V10, Amount et Class. Une couleur chaude
        (proche de rouge) indique une correlation positive forte, une couleur froide une correlation
        negative. Comme V1-V28 sont des composantes PCA, elles sont par construction peu correlees
        entre elles. En revanche, certaines (V1, V3, V4...) peuvent montrer une correlation notable
        avec Class — ce sont les features les plus discriminantes pour detecter la fraude.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="guide-section"><h3>Onglet Resultats — Evaluation des modeles</h3>', unsafe_allow_html=True)

    st.markdown("""
    <div class="graph-card">
        <span class="graph-tag tag-eval">Evaluation</span>
        <h4>Matrice de confusion</h4>
        <p>La matrice de confusion est la pierre angulaire de l'evaluation. Elle montre 4 cas possibles :<br>
        <strong>Vrai Positif (VP)</strong> — la transaction est une vraie fraude ET le modele l'a detectee (bonne detection)<br>
        <strong>Faux Positif (FP)</strong> — la transaction est normale MAIS le modele la signale comme fraude (fausse alarme, client bloque a tort)<br>
        <strong>Faux Negatif (FN)</strong> — la transaction est une fraude MAIS le modele ne la voit pas (fraude manquee, risque financier)<br>
        <strong>Vrai Negatif (VN)</strong> — la transaction est normale ET le modele la classe normale (correct)<br><br>
        Dans notre contexte, les FN sont les plus dangereux (fraudes non detectees) mais les FP aussi coutent
        cher (clients blesses). Le bon equilibre depends du seuil de tolerance de la banque.</p>
    </div>

    <div class="graph-card">
        <span class="graph-tag tag-eval">Evaluation</span>
        <h4>Distribution des scores d'anomalie</h4>
        <p>Ce graphique superpose la distribution des scores attribues par le modele aux transactions
        normales (marron) et aux fraudes (rouge). Un bon modele produit deux distributions bien separees :
        les fraudes ont des scores clairement plus bas (Isolation Forest) ou plus eleves (LOF) que les
        transactions normales. Si les distributions se chevauchent beaucoup, le modele a du mal a
        distinguer les deux classes — il y aura beaucoup de FP et FN.</p>
    </div>

    <div class="graph-card">
        <span class="graph-tag tag-eval">Evaluation</span>
        <h4>Visualisation PCA 2D</h4>
        <p>Pour visualiser 30 dimensions en 2D, on applique une PCA supplementaire qui reduit les
        donnees aux 2 composantes les plus informatives. Le graphique de gauche montre les vraies
        etiquettes (normal vs fraude reelle). Le graphique de droite montre ce qu'Isolation Forest
        a predit. Si les deux sont proches, le modele est bon. Les points rouges isoles sur la droite
        representent les fraudes detectees — idealement ils correspondent aux points rouges sur la gauche.
        Les clusters de bleus eloignes que le modele marque en rouge sont des FP.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="guide-section"><h3>Onglet Analyse — Profil des anomalies</h3>', unsafe_allow_html=True)

    st.markdown("""
    <div class="graph-card">
        <span class="graph-tag tag-model">Analyse</span>
        <h4>Profil moyen — Anomalies vs Normaux</h4>
        <p>Ce graphique en barres groupees compare la valeur moyenne de chaque feature (V1-V14, Amount)
        entre les transactions normales (marron) et les anomalies detectees (rouge fonce).
        Les features ou les deux barres sont les plus eloignees sont les plus <strong>discriminantes</strong> :
        ce sont celles qui different le plus entre une transaction normale et frauduleuse.
        V1, V3, V4, V10 ont generalement les plus grands ecarts dans ce dataset.</p>
    </div>

    <div class="graph-card">
        <span class="graph-tag tag-model">Analyse</span>
        <h4>Importance des features (difference absolue)</h4>
        <p>Le graphique en barres horizontales classe les features par ordre d'importance pour
        distinguer les anomalies. Plus la barre est longue, plus la feature est discriminante.
        C'est la valeur absolue de (moyenne anomalies - moyenne normaux). Cette analyse permet
        de comprendre sur quelles dimensions les fraudes se distinguent le plus, meme si on ne
        connait pas la signification reelle des V1-V28.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="guide-section"><h3>Onglet Comparaison — IF vs LOF</h3>', unsafe_allow_html=True)

    st.markdown("""
    <div class="graph-card">
        <span class="graph-tag tag-eval">Comparaison</span>
        <h4>Barplot comparatif des metriques</h4>
        <p>Ce graphique compare cote a cote les 4 metriques principales (Precision, Rappel, F1, ROC-AUC)
        pour Isolation Forest (marron) et LOF (vert). Chaque paire de barres represente une metrique.
        La methode avec les barres globalement plus hautes est la meilleure. Attention : une metrique
        parfaite de 1.0 n'est pas forcement realiste — elle peut indiquer un surapprentissage
        ou un sous-echantillonnage qui favorise le modele.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    # PARTIE 5 — METRIQUES
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<div class="section-header">4. Comprendre les metriques d\'evaluation</div>', unsafe_allow_html=True)

    st.markdown('<div class="guide-section"><h3>Les 4 metriques utilisees</h3>', unsafe_allow_html=True)
    st.markdown("""
    <div class="metric-explain">
        <div class="me-card">
            <div class="me-name">Precision</div>
            <div class="me-formula">VP / (VP + FP)</div>
            <div class="me-desc">Parmi toutes les transactions que le modele signale comme
            "fraude", combien sont vraiment des fraudes ? Une precision elevee = peu de fausses
            alarmes. Critique pour ne pas bloquer des clients innocents.</div>
            <div class="me-ex">Exemple : precision 0.80 = 8 alertes sur 10 sont de vraies fraudes.</div>
        </div>
        <div class="me-card">
            <div class="me-name">Rappel</div>
            <div class="me-formula">VP / (VP + FN)</div>
            <div class="me-desc">Parmi toutes les vraies fraudes du dataset, combien le modele
            en a detecte ? Un rappel eleve = peu de fraudes manquees. Critique pour minimiser
            les pertes financieres.</div>
            <div class="me-ex">Exemple : rappel 0.75 = le modele trouve 3 fraudes sur 4.</div>
        </div>
        <div class="me-card">
            <div class="me-name">F1-Score</div>
            <div class="me-formula">2 * (P * R) / (P + R)</div>
            <div class="me-desc">Moyenne harmonique entre Precision et Rappel. C'est la metrique
            de reference pour les datasets desequilibres. Elle penalise les modeles qui
            optimisent une seule dimension au detriment de l'autre.</div>
            <div class="me-ex">Exemple : F1 = 0.77 avec P=0.80 et R=0.75.</div>
        </div>
        <div class="me-card">
            <div class="me-name">ROC-AUC</div>
            <div class="me-formula">Aire sous la courbe ROC</div>
            <div class="me-desc">Mesure la capacite du modele a distinguer fraudes et transactions
            normales, quel que soit le seuil de decision. 0.5 = alea, 1.0 = parfait.
            Independante du seuil, elle donne une vue globale de la performance.</div>
            <div class="me-ex">Exemple : AUC 0.85 = le modele classe bien 85% des paires.</div>
        </div>
    </div>
    <div class="callout" style="margin-top:1rem;">
        <strong>Quel compromis choisir ?</strong> En detection de fraude, le <strong>rappel est souvent
        prioritaire</strong> (on prefere bloquer quelques clients innocents plutot que laisser passer des
        fraudes). Mais un rappel de 1.0 avec une precision de 0.01 serait inutile (tout serait marque fraude).
        Le F1-Score aide a trouver le bon equilibre.
    </div>
    """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    # PARTIE 6 — RESULTATS OBTENUS ET INTERPRETATION
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<div class="section-header">5. Resultats typiques et leur interpretation</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="guide-section">
        <h3>Que signifient les resultats obtenus ?</h3>
        <p>Voici comment interpreter les valeurs que vous obtenez apres avoir lance l'analyse.
        Les chiffres exacts varient selon les parametres choisis, mais voici les ordres de grandeur
        typiques sur ce dataset.</p>
        <table class="result-table">
            <tr>
                <th>Metrique</th>
                <th>Isolation Forest (typique)</th>
                <th>LOF (typique)</th>
                <th>Interpretation</th>
            </tr>
            <tr>
                <td><strong>Precision</strong></td>
                <td>0.05 - 0.30</td>
                <td>0.03 - 0.20</td>
                <td>Relativement faible : beaucoup de fausses alarmes, normal avec 0.17% de fraudes</td>
            </tr>
            <tr>
                <td><strong>Rappel</strong></td>
                <td>0.60 - 0.80</td>
                <td>0.50 - 0.75</td>
                <td>Correct : le modele detecte la majorite des vraies fraudes</td>
            </tr>
            <tr>
                <td><strong>F1-Score</strong></td>
                <td>0.10 - 0.40</td>
                <td>0.08 - 0.30</td>
                <td>Modere du au desequilibre, mais acceptable en non supervise</td>
            </tr>
            <tr>
                <td><strong>ROC-AUC</strong></td>
                <td>0.75 - 0.92</td>
                <td>0.65 - 0.85</td>
                <td>Bon a excellent : bien meilleur que le hasard (0.50)</td>
            </tr>
        </table>
        <div class="callout" style="margin-top:1rem;">
            <strong>Pourquoi la precision est-elle si faible ?</strong> Avec seulement 0.17% de fraudes,
            meme un modele qui detecte correctement la plupart des fraudes va inevitablement signaler
            beaucoup de transactions normales (FP). Si le modele detecte 2 000 anomalies et qu'il y a
            400 vraies fraudes parmi elles, la precision n'est que de 20% — ce qui est en realite un
            tres bon resultat pour un algorithme non supervise sur ce dataset.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="guide-section">
        <h3>Points forts et limites de l'approche</h3>
        <div class="algo-compare">
            <div class="algo-box">
                <div class="algo-header iso">Ce que le projet reussit bien</div>
                <div class="algo-body">
                    <ul>
                        <li>Detecter une majorite des vraies fraudes sans avoir vu d'exemples etiquetes</li>
                        <li>Comparer deux approaches complementaires sur le meme jeu de donnees</li>
                        <li>Fournir des scores continus (pas juste 0/1) permettant de regler le seuil de decision</li>
                        <li>Visualiser en 2D (PCA) la separation fraudes/normaux</li>
                        <li>Identifier les features les plus discriminantes pour la fraude</li>
                    </ul>
                </div>
            </div>
            <div class="algo-box">
                <div class="algo-header lof">Limites et ameliorations possibles</div>
                <div class="algo-body">
                    <ul>
                        <li>Precision faible due au desequilibre extreme (inevitable)</li>
                        <li>LOF necessite un sous-echantillonnage (perd de l'information)</li>
                        <li>V1-V28 anonymises rendent l'interpretation metier impossible</li>
                        <li>Piste d'amelioration : methodes ensemblistes (combiner IF + LOF)</li>
                        <li>Piste d'amelioration : Autoencoders (deep learning) pour des representations plus riches</li>
                    </ul>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    # PARTIE 7 — GUIDE D'UTILISATION DE L'APP
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<div class="section-header">6. Comment utiliser cette application</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="guide-section">
        <h3>Guide d'utilisation pas a pas</h3>
        <div class="step-timeline">
            <div class="tl-step">
                <div class="tl-dot">1</div>
                <div class="tl-title">Charger le dataset</div>
                <div class="tl-body">Dans la barre laterale gauche, cliquez sur "Charger un dataset CSV"
                et selectionnez votre fichier creditcard.csv. Attendez le chargement.</div>
            </div>
            <div class="tl-step">
                <div class="tl-dot">2</div>
                <div class="tl-title">Choisir la methode</div>
                <div class="tl-body">Selectionnez "Isolation Forest", "Local Outlier Factor", ou "Les deux"
                pour comparer. "Les deux" active l'onglet Comparaison.</div>
            </div>
            <div class="tl-step">
                <div class="tl-dot">3</div>
                <div class="tl-title">Regler les parametres</div>
                <div class="tl-body">
                    <strong>Taille du dataset</strong> : commencez par 5 000-10 000 lignes pour la rapidite.<br>
                    <strong>Contamination</strong> : laissez 0.0017 (valeur reelle du dataset).<br>
                    <strong>Nb d'arbres (IF)</strong> : 100 est un bon defaut, plus = plus precis mais plus lent.<br>
                    <strong>Nb de voisins (LOF)</strong> : 20 est standard, testez entre 10 et 30.
                </div>
            </div>
            <div class="tl-step">
                <div class="tl-dot">4</div>
                <div class="tl-title">Lancer l'analyse</div>
                <div class="tl-body">Cliquez sur "Lancer l'analyse". L'entrainement peut prendre
                quelques secondes a quelques minutes selon la taille choisie et la methode.</div>
            </div>
            <div class="tl-step">
                <div class="tl-dot">5</div>
                <div class="tl-title">Explorer les resultats</div>
                <div class="tl-body">Naviguez entre les onglets : Exploration (EDA), Modeles (split),
                Resultats (metriques + graphiques), Analyse (profil des anomalies), Comparaison (IF vs LOF).</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
