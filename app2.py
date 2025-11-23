import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
import os 
import streamlit_authenticator as stauth 

# -------------------------
# GLOBAL CONFIGURATION & DATA PATHS
# -------------------------
st.set_page_config(page_title="AURICAI AI", layout="wide", initial_sidebar_state="collapsed") 

BORDER_DARK = '#31333F' 

# UPRAVENÉ NÁZVY SOUBORŮ
CSV_FILE_PATH = "usd_macro_history_2.csv.txt" 
DXY_LINES_PATH = "dxy_linechart_history_2.csv.txt" 
DXY_HEATMAP_PATH = "dxy_seasonality_heatmap_history_2.csv.txt" 

LOOKBACK_DAYS = 90  
TODAY = datetime.utcnow()
START_DATE = TODAY - timedelta(days=LOOKBACK_DAYS)

# -------------------------
# AUTENTIZACE & UŽIVATELSKÁ DATA (Simulace DB)
# -------------------------

# Uživatelé a hesla (Hesla musí být hashována!)
names = ['Admin User', 'Free Trader']
usernames = ['admin', 'freetrader']
# Hashovaná hesla pro: password123 a free123
hashed_passwords = ['$2b$12$R.S4lQd8I/Iq3ZlA5tQ9uOxFp/H32mXJjK/iM0V1n4hR', 
                    '$2b$12$t3n1S7pC2pP7tKjO9XbH9OqT3yGgY7Xw8tW1wG7p8r'] 

# Úroveň přístupu (Tier)
user_tiers = {'admin': 'PAID', 'freetrader': 'FREE'}

authenticator = stauth.Authenticate(names, usernames, hashed_passwords,
    'auricai_cookie_2', 'abcdef', cookie_expiry_days=30)

# Inicializace Session State pro navigaci a stav
if 'authentication_status' not in st.session_state:
    st.session_state['authentication_status'] = None
if 'user_tier' not in st.session_state:
    st.session_state['user_tier'] = 'LOGGED_OUT'
if 'page' not in st.session_state:
    st.session_state['page'] = 'home'
if 'active_tab' not in st.session_state:
    st.session_state['active_tab'] = 'watchlist'

# -------------------------
# DATA HELPERS 
# -------------------------

@st.cache_data
def load_events_from_csv():
    # Zde by se načítala fundamentální data, ale je to zjednodušeno pro MVP
    if not os.path.exists(CSV_FILE_PATH):
        return pd.DataFrame()
    try:
        # V reálu implementujte logiku načítání z usd_macro_history_2.csv.txt
        return pd.DataFrame() 
    except Exception:
        return pd.DataFrame()

@st.cache_data
def load_seasonality_heatmap_data():
    if not os.path.exists(DXY_HEATMAP_PATH):
        # Vrátí mock data, pokud soubor nenajde
        data = {
            'Year': ['2020'] * 12 + ['2021'] * 12 + ['2022'] * 12 + ['2023'] * 12 + ['2024'] * 12,
            'Month': ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"] * 4 + ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
            'Return': [0.87, 0.78, 0.89, 0.11, -0.82, -0.92, -4.05, -1.36, 1.78, 0.06, -2.01, -2.25, 0.68, 0.43, 2.51, -2.05, -1.64, 2.86, -0.29, 0.61, 1.79, -0.20, 1.99, -0.41, 0.98, 0.18, 1.65, 4.73, -1.18, 2.88, 1.17, 2.64, 3.15, -0.53, -5.00, -2.29, -1.37, 2.71, -2.25, -0.82, 2.62, -1.35, -1.03, 1.74, 2.45, 0.47, -3.01, -2.02, 2.13, 0.59, 0.33, 1.76, -1.60, 1.19, -0.71, -2.23, -0.96, 3.11, 1.83]
        }
        df = pd.DataFrame(data)
        # Používá se pro simulaci dat, pokud soubor chybí
        st.warning(f"Data file {DXY_HEATMAP_PATH} not found. Using internal mock data for heatmap.")
    else:
        try:
            df = pd.read_csv(DXY_HEATMAP_PATH, sep=',', decimal='.') 
        except Exception:
            return pd.DataFrame() # Vrátí prázdný DF při chybě čtení
            
    df['Return'] = pd.to_numeric(df['Return'], errors='coerce', downcast='float')
    df = df[df['Return'].notna()]
    df['Year'] = df['Year'].astype(str)
    month_to_index = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
    df['Month_Index'] = df['Month'].map(month_to_index)
    return df.sort_values(['Year', 'Month_Index'], ascending=[False, True]).reset_index(drop=True)

@st.cache_data
def load_seasonality_lines_data():
    if not os.path.exists(DXY_LINES_PATH):
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        return pd.DataFrame({
            "Month": months,
            "Return_15Y": [0.16, 0.52, 0.03, -0.65, 1.19, -0.33, -0.35, 0.10, 0.62, 0.40, 0.67, -0.56],
            "Return_10Y": [0.35, 0.55, 0.05, -0.60, 0.90, -0.30, -0.50, 0.10, 0.70, 0.45, 0.80, -0.60],
            "Return_5Y": [0.15, 0.40, 0.20, -0.45, 1.20, -0.10, -0.35, 0.00, 0.55, 0.30, 0.65, -0.40]
        })
    try:
        df = pd.read_csv(DXY_LINES_PATH, decimal='.', sep=',')
        return df
    except Exception:
        return pd.DataFrame()
        
# -------------------------
# UI COMPONENTS (Heatmap a Dashboard)
# -------------------------

def display_dxy_heatmap(df_seasonality_heatmap):
    st.subheader("USDX Monthly Return Heatmap (Red=Negative, Green=Positive)")

    if df_seasonality_heatmap.empty:
        st.info("Heatmap data unavailable or empty.")
        return

    df_seasonality_heatmap['Return_Text'] = df_seasonality_heatmap['Return'].apply(lambda x: f"{x:+.2f}")
    df_pivot = df_seasonality_heatmap.pivot(index='Year', columns='Month', values='Return')
    df_text_pivot = df_seasonality_heatmap.pivot(index='Year', columns='Month', values='Return_Text')
    
    df_lines = load_seasonality_lines_data()
    month_order = df_lines['Month'].tolist() if not df_lines.empty else ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    year_order = sorted(df_seasonality_heatmap['Year'].unique(), key=lambda x: int(x), reverse=True)
    
    df_pivot = df_pivot.reindex(index=year_order, columns=month_order)
    df_text_pivot = df_text_pivot.reindex(index=year_order, columns=month_order)
    
    min_val = np.nanmin(df_pivot.values) if not df_pivot.empty else -1
    max_val = np.nanmax(df_pivot.values) if not df_pivot.empty else 1
    range_val = max_val - min_val
    P0 = (0 - min_val) / range_val if range_val != 0 else 0.5
    
    custom_two_color_scale = [
        [0.0, 'red'],
        [P0 - 1e-9, 'red'], 
        [P0 + 1e-9, 'green'], 
        [1.0, 'green']
    ]
    
    heatmap = go.Heatmap(
        z=df_pivot.values,
        x=df_pivot.columns.tolist(),
        y=df_pivot.index.tolist(),
        text=df_text_pivot.values,
        texttemplate="%{text}",
        textfont={"size": 10, "color": "black"},
        colorscale=custom_two_color_scale,
        zmin=min_val,
        zmax=max_val,
        hoverinfo='text',
        hovertemplate="Měsíc: %{x}<br>Rok: %{y}<br>Návratnost: %{z:.2f}<extra></extra>"
    )

    fig_heatmap = go.Figure(data=[heatmap])
    fig_heatmap.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", 
        paper_bgcolor="rgba(0,0,0,0)",
        title="Monthly Return Heatmap by Year (Red=Negative, Green=Positive)",
        coloraxis_colorbar=dict(title="Return (%)") 
    )
    st.plotly_chart(fig_heatmap, use_container_width=True)


def display_currency_dashboard(currency="USD"):
    st.title(f"📊 {currency} MACRO AI DASHBOARD")
    st.markdown("---")
    
    df_heatmap = load_seasonality_heatmap_data() 
    
    # Placeholder pro Fundamental Score
    st.markdown(f"**Total Fundamental Score:** +5 (BULLISH) - *Placeholder*", unsafe_allow_html=True)
    st.markdown("---")

    # Heatmapa (používá USD data jako placeholder)
    display_dxy_heatmap(df_heatmap)

    # Placeholder pro Line Chart
    st.subheader(f"{currency} Seasonality Over Time")
    df_lines = load_seasonality_lines_data()
    if not df_lines.empty:
         df_melted = df_lines.melt(
            id_vars=['Month'], 
            value_vars=['Return_15Y', 'Return_10Y', 'Return_5Y'],
            var_name='Period', 
            value_name='Average Return (%)'
        )
         fig_season_lines = px.line(df_melted, 
                            x="Month", y="Average Return (%)", color="Period", 
                            title=f"Average Monthly Return for {currency}")
         st.plotly_chart(fig_season_lines, use_container_width=True)
    else:
        st.info("Line chart data unavailable.")


# -------------------------
# APLIKAČNÍ STRÁNKY (Marketing & Dashboard)
# -------------------------

def render_marketing_page():
    # Marketingový obsah
    st.markdown("<p class='motto' style='text-align:center;'>\"BEAT THE ODDS\"</p>", unsafe_allow_html=True) 
    st.title("USD MACRO AI DASHBOARD")
    st.markdown("---")
    st.header("Co software AURICAI AI umí:")
    st.info("""
    * **Makroekonomická Sezónnost:** Identifikujte silné a slabé měsíce pro klíčové měnové indexy (USDX, EUR).
    * **Fundamentální Skóre:** Získejte okamžité Býčí/Medvědí hodnocení na základě čerstvě zveřejněných dat (NFP, CPI, FED).
    * **AI Predikce:** Využijte naši AI pro krátkodobé a střednědobé predikce tržních pohybů.
    """)
    st.header("Srovnání FREE vs. PAID")
    col_free, col_paid = st.columns(2)
    with col_free:
        st.subheader("FREE Účet")
        st.success("✅ **ZDARMA NAVŽDY**")
        st.markdown("* Watchlist: **1 Asset** (Např. SPX) - Zobrazení jen základních statistik.")
        st.markdown("* Historická data: Omezena na **posledních 12 měsíců**.")
        st.markdown("* Currency Overview: **Žádný přístup** k detailním dashboardům (USD, EUR).")
        st.button("Registrovat se ZDARMA", key="register_free")
        
    with col_paid:
        st.subheader("PAID Účet (PREMIUM)")
        st.error("🔒 **NEOMEZENÝ PŘÍSTUP**")
        st.markdown("* Watchlist: **Neomezený počet assetů** (FX, Indexy, Komodity).")
        st.markdown("* Historická data: **Plná historie** (5, 10, 15 let).")
        st.markdown("* Currency Overview: **Plný přístup** (USD, EUR, GBP dashboardy).")
        st.markdown("* **Exkluzivní AI Reporty** a upozornění.")
        st.button("Získat Premium Přístup", key="register_paid")
    st.markdown("---")
    st.header("Recenze a Důvěryhodnost")
    st.markdown("> *„AI Fundamentální skóre mi ušetřilo desítky hodin analýzy. Naprosto klíčový nástroj.“* – J. Novák, FX Trader")

def render_dashboard_content():
    
    # Pravá Navigace (Sidebar)
    st.sidebar.title("Navigace")
    st.sidebar.markdown(f"**Uživatel:** {st.session_state['name']}")
    st.sidebar.markdown(f"**Tier:** **{st.session_state['user_tier']}**")
    st.sidebar.markdown("---")
    
    # Logika přepínání záložek
    if st.sidebar.button("Watchlist", key="nav_watchlist"):
        st.session_state['active_tab'] = 'watchlist'
    
    if st.sidebar.button("Currency Overview", key="nav_currency"):
        st.session_state['active_tab'] = 'currency'

    # ---------------------------------
    # HLAVNÍ OBSAH (Podle Aktivní Záložky)
    # ---------------------------------
    
    if st.session_state['active_tab'] == 'watchlist':
        st.header("👁️ Váš Watchlist")
        if st.session_state['user_tier'] == 'FREE':
            st.warning("🚨 **FREE LIMIT:** Váš watchlist je omezen na 1 asset (SPX). Upgradujte pro neomezený přístup!")
            st.subheader("SPX - S&P 500 Index (Základní přehled)")
            display_currency_dashboard("SPX (FREE)")
        else:
            st.subheader("SPX - S&P 500 Index (Detailní analýza)")
            display_currency_dashboard("SPX (PAID)")
            st.subheader("EUR/USD (Detailní analýza)")
            display_currency_dashboard("EUR/USD (PAID)")
            
    elif st.session_state['active_tab'] == 'currency':
        st.header("🌍 Přehled Měn (Currency Overview)")
        if st.session_state['user_tier'] == 'PAID':
            st.subheader("🇺🇸 USD Macro Dashboard (Plný přístup)")
            display_currency_dashboard("USD")
            st.subheader("🇪🇺 EUR Macro Dashboard (Plný přístup)")
            display_currency_dashboard("EUR")
        else:
             st.error("🔒 **Přístup odepřen:** USD a EUR Dashboard jsou dostupné pouze v Premium plánu. Upgradujte nyní!")


# -------------------------
# HLAVNÍ ARCHITEKTURA A VSTUPNÍ BOD
# -------------------------

def render_header():
    st.markdown("""
    <style>
    .fixed-header {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        z-index: 100;
        background-color: #0e1117; 
        padding: 10px 50px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.5);
    }
    .block-container {
        padding-top: 70px; 
    }
    </style>
    """, unsafe_allow_html=True)
    
    st.markdown('<div class="fixed-header">', unsafe_allow_html=True)
    col_logo, col_cta = st.columns([2, 1])

    with col_logo:
        st.markdown("## AURICAI AI 💎", unsafe_allow_html=True)

    with col_cta:
        if st.session_state['authentication_status']:
            st.markdown(f"Vítejte, **{st.session_state['name']}**")
            authenticator.logout('Odhlásit se', 'main')
        else:
            st.button("Registrovat/Přihlásit se", key="go_login_form", on_click=lambda: st.session_state.update(page='login_signup'))

    st.markdown('</div>', unsafe_allow_html=True)


# HLAVNÍ ŘÍZENÍ APLIKACE
render_header()

if st.session_state['page'] == 'home':
    render_marketing_page()
    
elif st.session_state['page'] == 'login_signup':
    st.header("Přihlášení a Registrace")
    
    name, authentication_status, username = authenticator.login('Login', 'main')

    if authentication_status:
        st.session_state['authentication_status'] = authentication_status
        st.session_state['name'] = name
        st.session_state['username'] = username
        st.session_state['user_tier'] = user_tiers.get(username, 'LOGGED_OUT')
        st.session_state['page'] = 'dashboard'
        st.experimental_rerun()
        
    elif authentication_status is False:
        st.error('Uživatelské jméno/heslo je nesprávné')
    elif authentication_status is None:
        st.warning('Zadejte své uživatelské jméno a heslo')
        
    st.markdown("---")
    st.button("Zpět na přehled produktu", key="go_home_from_login", on_click=lambda: st.session_state.update(page='home'))
    
elif st.session_state['page'] == 'dashboard':
    if st.session_state['authentication_status']:
        render_dashboard_content()
    else:
        st.session_state['page'] = 'login_signup'
        st.experimental_rerun()