import streamlit as st
import pandas as pd
import io
import matplotlib.pyplot as plt
from datetime import timedelta, datetime

# --- 1. SETTINGS & ADAPTIVE THEME (DARK & LIGHT MODE COMPATIBLE) ---
st.set_page_config(
    page_title="UTS Analysis Tool",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 4.5rem;
    }

    /* Prominent, Theme-Adaptive Spinner */
    [data-testid="stSpinner"] {
        background-color: var(--secondary-background-color);
        border: 1.5px solid #10b981;
        border-radius: 12px;
        padding: 22px 28px;
        margin: 16px 0;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.18);
    }
    [data-testid="stSpinner"] > div {
        color: var(--text-color) !important;
        font-size: 1.05rem !important;
        font-weight: 600 !important;
    }

    /* Hero Banner - Deep Emerald works cleanly in both Light & Dark modes */
    .hero-banner {
        background: linear-gradient(135deg, #064e3b 0%, #047857 65%, #059669 100%);
        color: #ffffff;
        padding: 24px 28px;
        border-radius: 14px;
        border: 1px solid rgba(16, 185, 129, 0.35);
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.14);
        margin-bottom: 24px;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 16px;
    }
    .hero-title {
        font-size: 1.75rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: -0.02em;
        color: #ffffff !important;
    }
    .hero-subtitle {
        font-size: 0.92rem;
        color: #d1fae5 !important;
        margin: 4px 0 0 0;
    }
    .hero-badges {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
    }
    .badge-pill {
        background-color: rgba(0, 0, 0, 0.22);
        border: 1px solid rgba(255, 255, 255, 0.25);
        color: #ffffff !important;
        padding: 7px 14px;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 500;
    }

    /* Theme-Adaptive KPI Metric Cards */
    div[data-testid="stMetric"] {
        background-color: var(--secondary-background-color);
        border: 1px solid rgba(128, 128, 128, 0.22);
        border-top: 4px solid #10b981;
        padding: 18px 20px;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 18px rgba(0, 0, 0, 0.12);
    }
    /* Flagged Transactions Card Accent */
    div[data-testid="column"]:nth-of-type(2) div[data-testid="stMetric"] {
        border-top-color: #ef4444;
    }
    /* Reconciled Revenue Card Accent */
    div[data-testid="column"]:nth-of-type(3) div[data-testid="stMetric"] {
        border-top-color: #0ea5e9;
    }
    [data-testid="stMetricLabel"] {
        color: var(--text-color) !important;
        opacity: 0.78;
        font-size: 0.82rem !important;
        font-weight: 600 !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    [data-testid="stMetricValue"] {
        color: var(--text-color) !important;
        font-size: 1.85rem !important;
        font-weight: 700 !important;
    }

    /* Section Header */
    .section-header {
        font-size: 1.1rem;
        font-weight: 600;
        color: var(--text-color);
        margin-bottom: 14px;
        padding-bottom: 8px;
        border-bottom: 1px solid rgba(128, 128, 128, 0.25);
    }

    /* Adaptive Empty State Card */
    .empty-state {
        background-color: var(--secondary-background-color);
        border: 1.5px dashed rgba(16, 185, 129, 0.45);
        border-radius: 14px;
        padding: 48px 24px;
        text-align: center;
        color: var(--text-color);
        margin-top: 12px;
    }
    .empty-state h3 {
        color: #10b981 !important;
        margin-top: 0;
        font-weight: 600;
    }
    .empty-state p {
        color: var(--text-color);
        opacity: 0.8;
        max-width: 520px;
        margin: 8px auto 0 auto;
        line-height: 1.55;
    }

    /* Adaptive Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background-color: var(--secondary-background-color);
        padding: 6px;
        border-radius: 10px;
        border: 1px solid rgba(128, 128, 128, 0.18);
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 500;
        color: var(--text-color);
    }
    .stTabs [aria-selected="true"] {
        background-color: rgba(16, 185, 129, 0.16) !important;
        color: #10b981 !important;
        font-weight: 600 !important;
    }

    /* Primary Download Button */
    .stDownloadButton > button {
        background-color: #059669;
        color: #ffffff !important;
        border: 1px solid rgba(16, 185, 129, 0.4);
        border-radius: 8px;
        padding: 0.5rem 1.2rem;
        font-weight: 600;
    }
    .stDownloadButton > button:hover {
        background-color: #047857;
        border-color: #10b981;
    }

    /* Adaptive Footer */
    footer {visibility: hidden;}
    .footer {
        position: fixed; left: 0; bottom: 0; width: 100%;
        background-color: var(--background-color);
        color: var(--text-color);
        opacity: 0.85;
        text-align: center;
        padding: 10px; font-size: 0.82rem;
        border-top: 1px solid rgba(128, 128, 128, 0.2);
        z-index: 999;
    }
    </style>
    """, unsafe_allow_html=True)

# --- 2. CORE AUDIT LOGIC (PRECISION ENGINE - UNTOUCHED) ---

def clean_vehicle_reg(reg):
    if pd.isna(reg):
        return ""
    reg = str(reg).strip().upper().replace(" ", "")
    return reg[:-2] if reg.endswith('ZM') else reg

def check_irregular_plaza(row):
    """
    Evaluates irregular charges based on standard toll rates and plaza-specific fee rules.
    Includes Michael Chilufya Sata (MCS) and Anderson Kambela Mazoka (AKM).
    """
    if str(row.get('Reversal_Status', '')).strip().capitalize() == 'Reversed': 
        return "No"
    try:
        amt = abs(float(row.get('_amt_num', 0)))
        plaza = str(row.get('Station', '')).upper()
        
        # Standard fees valid across standard stations
        standard_fees = {0, 2, 5, 10, 15, 20, 40, 50, 200, 300, 1000, 3000}
        
        # Plaza-specific fees for Michael Chilufya Sata (MCS) & Anderson Kambela Mazoka (AKM)
        special_plaza_fees = {400, 490, 600, 800, 820}
        special_keywords = ["MICHAEL", "SATA", "MCS", "ANDERSON", "KAMBELA", "MAZOKA", "AKM"]
        is_special_plaza = any(keyword in plaza for keyword in special_keywords)
        
        if amt in standard_fees: 
            return "No"
        if is_special_plaza and amt in special_plaza_fees: 
            return "No"
        return "Yes"
    except Exception:
        return "No"

def parse_combined_datetime(df: pd.DataFrame) -> pd.Series:
    """Combines separate Date and Time columns into a single pandas DateTime Series."""
    if 'Date' not in df.columns:
        return pd.Series(pd.NaT, index=df.index)
    
    date_part = pd.to_datetime(df['Date'], errors='coerce')
    if 'Time' in df.columns:
        date_str = date_part.dt.strftime('%Y-%m-%d')
        time_str = df['Time'].astype(str).str.strip()
        combined = pd.to_datetime(date_str + ' ' + time_str, errors='coerce')
        return combined.fillna(date_part)
    return date_part

def run_analysis(raw_df: pd.DataFrame) -> pd.DataFrame:
    df = raw_df.copy()
    df.columns = df.columns.str.strip()
    
    # Standardize columns for the new layout
    df['DateTime'] = parse_combined_datetime(df)
    df['reg_clean'] = df['Vehicle Plate'].apply(clean_vehicle_reg) if 'Vehicle Plate' in df.columns else ""
    df['Duplicate'] = 'No'
    df['Is_Excess_Duplicate'] = False 
    df['Reversal_Status'] = 'No'
    df['Irregular_Charge'] = 'No'
    df['Inconsistent_Class'] = 'No' 
    df['Audit_Reason'] = ""
    
    amt_col = 'Amount Collected' if 'Amount Collected' in df.columns else 'Amount'
    df['_amt_num'] = pd.to_numeric(df[amt_col], errors='coerce').fillna(0) if amt_col in df.columns else 0.0

    # A. REVERSALS (Check explicit 'Reversed' column + negative amounts)
    if 'Reversed' in df.columns:
        df.loc[df['Reversed'].astype(str).str.strip().str.lower() == 'yes', 'Reversal_Status'] = 'Reversed'
    if 'Receipt' in df.columns:
        receipts_with_negative = df.loc[df['_amt_num'] < 0, 'Receipt'].unique()
        df.loc[df['Receipt'].isin(receipts_with_negative), 'Reversal_Status'] = 'Reversed'

    # B. DUPLICATES (5-Min Window using Vehicle Plate + Account/Card)
    account_col = 'Account' if 'Account' in df.columns else 'Card Number'
    if account_col in df.columns and 'DateTime' in df.columns:
        df[account_col] = df[account_col].astype(str).str.strip()
        df = df.sort_values(by=['reg_clean', account_col, 'DateTime'])
        active_df = df[df['Reversal_Status'] == 'No'].copy()
        active_indices = active_df.index.tolist()
        
        for i in range(len(active_indices) - 1):
            curr_idx, nxt_idx = active_indices[i], active_indices[i+1]
            if (df.at[curr_idx, 'reg_clean'] != "" and
                df.at[curr_idx, 'reg_clean'] == df.at[nxt_idx, 'reg_clean'] and 
                df.at[curr_idx, account_col] == df.at[nxt_idx, account_col] and 
                pd.notna(df.at[curr_idx, 'DateTime']) and pd.notna(df.at[nxt_idx, 'DateTime']) and
                df.at[curr_idx, 'DateTime'].date() == df.at[nxt_idx, 'DateTime'].date()):
                
                diff = abs(df.at[curr_idx, 'DateTime'] - df.at[nxt_idx, 'DateTime'])
                if diff <= timedelta(minutes=5):
                    df.at[curr_idx, 'Duplicate'] = 'Yes'
                    df.at[nxt_idx, 'Duplicate'] = 'Yes'
                    amt1, amt2 = df.at[curr_idx, '_amt_num'], df.at[nxt_idx, '_amt_num']
                    if amt1 < amt2:
                        df.at[curr_idx, 'Is_Excess_Duplicate'] = True
                        df.at[curr_idx, 'Audit_Reason'] = f"Duplicate (Under): K{amt1:g}<K{amt2:g}"
                    elif amt1 > amt2:
                        df.at[curr_idx, 'Is_Excess_Duplicate'] = True
                        df.at[curr_idx, 'Audit_Reason'] = f"Duplicate (Over): K{amt1:g}>K{amt2:g}"
                    else:
                        df.at[nxt_idx, 'Is_Excess_Duplicate'] = True
                        df.at[nxt_idx, 'Audit_Reason'] = "Duplicate Trans"

    # C. PRECISION INCONSISTENCY (ODD-ONE-OUT LOGIC)
    small_discount = {2.0, 5.0, 20.0}
    bus_discount = {10.0, 15.0, 40.0}

    valid_txs = df[(df['reg_clean'] != "") & (df['Reversal_Status'] == 'No')].copy()
    if not valid_txs.empty:
        modes = valid_txs.groupby('reg_clean')['_amt_num'].apply(
            lambda x: abs(x).mode().iloc[0] if not x.mode().empty else 0
        )
        
        for reg, majority_amt in modes.items():
            if majority_amt == 0:
                continue
            
            idx_list = valid_txs[valid_txs['reg_clean'] == reg].index
            for idx in idx_list:
                current_amt = abs(df.at[idx, '_amt_num'])
                if current_amt == majority_amt:
                    continue
                
                is_discount = (
                    (majority_amt in small_discount and current_amt in small_discount) or
                    (majority_amt in bus_discount and current_amt in bus_discount)
                )
                
                if not is_discount:
                    df.at[idx, 'Inconsistent_Class'] = 'Yes'
                    if df.at[idx, 'Audit_Reason'] == "":
                        df.at[idx, 'Audit_Reason'] = f"Inconsistent Charge: Vehicle usually pays K{int(majority_amt)}"

    # D. EXEMPT AUDIT
    official_prefixes = ('AF', 'PS', 'ZP', 'ZAF', 'AB')
    def check_exempt(row):
        toll_type = str(row.get('Toll Type', '')).strip().upper()
        is_exempt_type = toll_type in {'EXEMPT', 'EXEMPTION'}
        is_free = is_exempt_type or (abs(float(row.get('_amt_num', 0))) == 0)
        if is_free:
            plate = str(row.get('reg_clean', '')).upper()
            if not plate.startswith(official_prefixes):
                return "Yes"
        return "No"
        
    df['Exempt_Abuse'] = df.apply(check_exempt, axis=1)
    df.loc[(df['Exempt_Abuse'] == 'Yes') & (df['Audit_Reason'] == ""), 'Audit_Reason'] = "Potential Exempt Abuse"

    # E. PLAZA-AWARE IRREGULAR CHARGE
    df['Irregular_Charge'] = df.apply(check_irregular_plaza, axis=1)
    df.loc[(df['Irregular_Charge'] == 'Yes') & (df['Audit_Reason'] == ""), 'Audit_Reason'] = "Irregular Amount (Plaza Rate)"
    
    # Restore chronological order for display
    return df.sort_index()


# --- 3. HELPER FOR THEME-SAFE CHARTS ---
def style_adaptive_axis(ax, fig):
    """Applies transparent backgrounds and neutral slate text/ticks legible in both Dark and Light modes."""
    fig.patch.set_alpha(0.0)
    ax.patch.set_alpha(0.0)
    neutral_ink = "#8e9ba8"
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color(neutral_ink)
    ax.spines['bottom'].set_color(neutral_ink)
    ax.tick_params(colors=neutral_ink, labelsize=9)
    ax.xaxis.label.set_color(neutral_ink)
    ax.yaxis.label.set_color(neutral_ink)
    ax.title.set_color(neutral_ink)
    ax.grid(axis='y', linestyle='--', alpha=0.22, color=neutral_ink)


# --- 4. UI & ANALYTICS ---
with st.sidebar:
    st.markdown("### ⚖️ UTS Control Panel")
    st.caption("Filter Options and Menu")
    uploaded_file = st.file_uploader("Upload Card Collections (.xlsx)", type=["xlsx"])
    st.markdown("---")

if uploaded_file:
    if 'main_df' not in st.session_state or st.session_state.get('current_file') != uploaded_file.name:
        st.markdown("""
            <div class="hero-banner">
                <div>
                    <h1 class="hero-title">UTS Analysis Tool</h1>
                    <p class="hero-subtitle">Automated Card Transaction Audit & Revenue Analysis Tool</p>
                </div>
            </div>
        """, unsafe_allow_html=True)
        status_placeholder = st.empty()
        with status_placeholder.container():
            with st.spinner("⏳ Analyzing Data, Please wait..."):
                st.session_state.main_df = run_analysis(pd.read_excel(uploaded_file))
                st.session_state.current_file = uploaded_file.name
        status_placeholder.empty()
        st.rerun()
    
    df = st.session_state.main_df
    
    # --- HERO BANNER ---
    plazas = [p for p in df['Station'].unique() if pd.notna(p)] if 'Station' in df.columns else []
    plaza_text = ", ".join(map(str, plazas)) if plazas else "Station Not Specified"
    
    if 'DateTime' in df.columns and df['DateTime'].notna().any():
        start_dt = df['DateTime'].min().strftime('%d %b %Y')
        end_dt = df['DateTime'].max().strftime('%d %b %Y')
    else:
        start_dt, end_dt = "N/A", "N/A"

    st.markdown(f"""
        <div class="hero-banner">
            <div>
                <h1 class="hero-title">UTS Analysis Tool</h1>
                <p class="hero-subtitle">Automated Card Transaction Analysis</p>
            </div>
            <div class="hero-badges">
                <span class="badge-pill">📍 <strong>Plaza:</strong> {plaza_text}</span>
                <span class="badge-pill">📅 <strong>Period:</strong> {start_dt} — {end_dt}</span>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # 1. SIDEBAR CONTROLS
    with st.sidebar:
        st.markdown("#### 🔍 Search & Filter")
        search_query = st.text_input("Vehicle Plate Number", placeholder="e.g. ABC1234").strip().upper()
        
        st.markdown("#### 📂 View")
        filter_mode = st.radio(
            "Select Transaction View:", 
            ["Flagged Transactions", "All Data", "Exempt Abuse", "Inconsistencies", "Duplicates", "Irregular Amounts"],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        st.caption(f"Active File: **{uploaded_file.name}**")

    working_df = df.copy()
    if search_query:
        working_df = working_df[working_df['reg_clean'].astype(str).str.contains(search_query, na=False)]
        
    if filter_mode == "Flagged Transactions": working_df = working_df[working_df['Audit_Reason'] != ""]
    elif filter_mode == "Inconsistencies": working_df = working_df[working_df['Inconsistent_Class'] == 'Yes']
    elif filter_mode == "Duplicates": working_df = working_df[working_df['Duplicate'] == 'Yes']
    elif filter_mode == "Exempt Abuse": working_df = working_df[working_df['Exempt_Abuse'] == "Yes"]
    elif filter_mode == "Irregular Amounts": working_df = working_df[working_df['Irregular_Charge'] == 'Yes']

    # 2. TOP KPI METRICS
    gross = df['_amt_num'].sum()
    leakage_df = df[df['Audit_Reason'] != ""]
    leakage_total = leakage_df['_amt_num'].sum()
    
    db1, db2, db3 = st.columns(3)
    db1.metric("System Amount", f"K{gross:,.2f}", f"{len(df):,} Total Transactions")
    db2.metric("Flagged Transactions", f"K{leakage_total:,.2f}", f"{len(leakage_df):,} Flags Identified", delta_color="inverse")
    db3.metric("Reconciled Revenue", f"K{gross - leakage_total:,.2f}", "Verified Net Collection")

    st.markdown("<br>", unsafe_allow_html=True)

    # 3. ORGANIZED WORKSPACE TABS
    tab_log, tab_class, tab_risk, tab_hourly = st.tabs([
        f"📋 Analyzed Data Findings ({len(working_df):,})",
        "📊 Vehicle Class & Revenue",
        "🚨 Leakage & Collector Risk",
        "⏰ Hourly Operations Heatmap"
    ])

    # --- TAB 1: DETAILED DATA LOG ---
    with tab_log:
        col_head, col_dl = st.columns([3, 1])
        with col_head:
            st.markdown(f'<div class="section-header">Viewing: {filter_mode}</div>', unsafe_allow_html=True)
        with col_dl:
            exclude_cols = {'reg_clean', '_amt_num', 'Exempt_Abuse', 'Hour', 'DateTime', 'Is_Excess_Duplicate'}
            display_cols = [c for c in working_df.columns if c not in exclude_cols]
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                working_df[display_cols].to_excel(writer, index=False, sheet_name='Audit_Export')
            st.download_button(
                "📥 Export Filtered Excel",
                output.getvalue(),
                f"UTS_Audit_{datetime.now().strftime('%Y%m%d')}.xlsx",
                use_container_width=True
            )

        st.dataframe(working_df[display_cols], use_container_width=True, height=460)

    # --- TAB 2: VEHICLE CLASS TRAFFIC VS REVENUE ---
    with tab_class:
        st.markdown('<div class="section-header">Vehicle Class: Traffic Volume vs. Revenue Contribution</div>', unsafe_allow_html=True)
        
        def map_class(amt):
            a = abs(amt)
            if a in [2, 5, 20]: return "Small Vehicle"
            if a in [10, 15, 40]: return "Minibus / Light"
            if a in [50]: return "Bus / Light Truck"
            if a in [200, 400]: return "Medium Heavy Truck"
            if a in [300, 600]: return "Semi Truck"
            if a >= 800: return "Abnormal Load"
            return "Exempt" if a == 0 else "Other"

        active_only = df[df['Reversal_Status'] == 'No'].copy()
        if 'Class' in active_only.columns and active_only['Class'].notna().any():
            active_only['Category'] = active_only['Class'].fillna("Other")
        else:
            active_only['Category'] = active_only['_amt_num'].apply(map_class)
        
        receipt_col = 'Receipt' if 'Receipt' in active_only.columns else df.columns[0]
        class_stats = active_only.groupby('Category').agg(
            Traffic_Count=(receipt_col, 'count'), 
            Total_Revenue=('_amt_num', 'sum')
        ).reset_index().sort_values(by='Total_Revenue', ascending=False)

        g_col, t_col = st.columns([1.7, 1.3], gap="large")
        with g_col:
            fig, ax1 = plt.subplots(figsize=(9, 4.8))
            style_adaptive_axis(ax1, fig)
            
            line1 = ax1.plot(class_stats['Category'], class_stats['Traffic_Count'], color='#10b981', marker='o', markersize=7, linewidth=2.8, label='Traffic Count')
            ax1.set_ylabel('Traffic Count', color='#10b981', fontweight='bold', fontsize=10)
            ax1.tick_params(axis='x', rotation=20)
            ax1.tick_params(axis='y', colors='#10b981')
            
            ax2 = ax1.twinx()
            ax2.patch.set_alpha(0.0)
            ax2.spines['top'].set_visible(False)
            ax2.spines['left'].set_visible(False)
            ax2.spines['right'].set_color('#f59e0b')
            line2 = ax2.plot(class_stats['Category'], class_stats['Total_Revenue'], color='#f59e0b', marker='s', markersize=7, linewidth=2.8, label='Revenue (ZMW)')
            ax2.set_ylabel('Revenue (K)', color='#f59e0b', fontweight='bold', fontsize=10)
            ax2.tick_params(axis='y', colors='#f59e0b')
            
            lines = line1 + line2
            labels = [l.get_label() for l in lines]
            legend = ax1.legend(lines, labels, loc='upper right', frameon=True)
            legend.get_frame().set_alpha(0.15)
            
            plt.title('Traffic vs. Revenue by Vehicle Category', fontsize=11.5, fontweight='bold', pad=12)
            plt.tight_layout()
            st.pyplot(fig)
            
        with t_col:
            st.markdown("##### Numerical Breakdown")
            st.dataframe(
                class_stats,
                column_config={
                    "Category": st.column_config.TextColumn("Vehicle Class"),
                    "Traffic_Count": st.column_config.NumberColumn("Traffic", format="%d"),
                    "Total_Revenue": st.column_config.NumberColumn("Revenue (ZMW)", format="K%.2f"),
                },
                hide_index=True,
                use_container_width=True
            )

    # --- TAB 3: LEAKAGE BREAKDOWN & COLLECTOR RISK ---
    with tab_risk:
        c1, c2 = st.columns(2, gap="large")
        with c1:
            st.markdown('<div class="section-header">Flagged Transaction Breakdown</div>', unsafe_allow_html=True)
            reasons = leakage_df['Audit_Reason'].value_counts()
            if not reasons.empty:
                fig_pie, ax_pie = plt.subplots(figsize=(6, 4.5))
                fig_pie.patch.set_alpha(0.0)
                ax_pie.patch.set_alpha(0.0)
                palette = ['#10b981', '#ef4444', '#f59e0b', '#0ea5e9', '#8b5cf6', '#14b8a6']
                wedges, texts, autotexts = ax_pie.pie(
                    reasons,
                    labels=reasons.index,
                    autopct='%1.1f%%',
                    startangle=140,
                    pctdistance=0.78,
                    colors=palette[:len(reasons)],
                    wedgeprops=dict(width=0.45, edgecolor='none')
                )
                for text in texts:
                    text.set_fontsize(8.5)
                    text.set_color('#8e9ba8')
                for autotext in autotexts:
                    autotext.set_fontsize(8)
                    autotext.set_fontweight('bold')
                    autotext.set_color('#ffffff')
                plt.tight_layout()
                st.pyplot(fig_pie)
            else:
                st.success("✅ No flagged transactions found in this dataset.")
                
        with c2:
            st.markdown('<div class="section-header">Toll Collector Risk Ranking (Top 10)</div>', unsafe_allow_html=True)
            collector_col = 'User' if 'User' in df.columns else 'Cashier'
            if collector_col in df.columns:
                cash_s = df.groupby(collector_col).agg(
                    Total=(receipt_col, 'count'), 
                    Flags=('Audit_Reason', lambda x: (x != "").sum())
                ).reset_index()
                cash_s['Risk'] = (cash_s['Flags'] / cash_s['Total']) * 100
                top_cash = cash_s.sort_values(by='Flags', ascending=False).head(10)
                st.dataframe(
                    top_cash,
                    column_config={
                        collector_col: st.column_config.TextColumn("Collector ID"),
                        "Total": st.column_config.NumberColumn("Total Tx", format="%d"),
                        "Flags": st.column_config.NumberColumn("Flags", format="%d"),
                        "Risk": st.column_config.ProgressColumn("Risk Rate", format="%.1f%%", min_value=0, max_value=100),
                    },
                    hide_index=True,
                    use_container_width=True
                )
            else:
                st.info("User/Cashier field not available in uploaded dataset.")

    # --- TAB 4: HOURLY TRAFFIC & LEAKAGE HEATMAP ---
    with tab_hourly:
        st.markdown('<div class="section-header">Hourly Traffic & Flagged Transactions Profile (24-Hour)</div>', unsafe_allow_html=True)
        
        if 'DateTime' in df.columns and df['DateTime'].notna().any():
            df['Hour'] = df['DateTime'].dt.hour
            hourly_stats = df.groupby('Hour').agg(
                Total_Traffic=(receipt_col, 'count'),
                Flagged_Traffic=('Audit_Reason', lambda x: (x.astype(str).str.len() > 0).sum())
            ).reindex(range(24), fill_value=0)

            fig_h, ax_h = plt.subplots(figsize=(12, 4.8))
            style_adaptive_axis(ax_h, fig_h)
            
            ax_h.bar(hourly_stats.index, hourly_stats['Total_Traffic'], color="#10b981", label='Total Traffic', alpha=0.65, width=0.65)
            ax_h.set_ylabel("Total Traffic Volume", fontweight='bold', color='#10b981')
            ax_h.set_ylim(0, max(hourly_stats['Total_Traffic'].max() * 1.15, 10))

            ax2 = ax_h.twinx()
            ax2.patch.set_alpha(0.0)
            ax2.spines['top'].set_visible(False)
            ax2.spines['left'].set_visible(False)
            ax2.spines['right'].set_color('#ef4444')
            ax2.plot(hourly_stats.index, hourly_stats['Flagged_Traffic'], color='#ef4444', marker='o', linewidth=0, label='Flagged Count')
            ax2.set_ylabel("Flagged Transactions", color='#ef4444', fontweight='bold')
            ax2.tick_params(axis='y', colors='#ef4444')
            ax2.set_ylim(0, max(hourly_stats['Flagged_Traffic'].max() * 1.5, 5))

            for i, count in enumerate(hourly_stats['Flagged_Traffic']):
                if count > 0:
                    ax_h.bar(i, count, color='#ef4444', alpha=0.9, width=0.65) 
                    ax2.annotate(f"🚩 {count}", (i, count), textcoords="offset points", xytext=(0, 6), 
                                 ha='center', color='#ef4444', fontweight='bold', fontsize=9)

            ax_h.set_xticks(range(24))
            ax_h.set_xticklabels([f"{h:02d}:00" for h in range(24)], rotation=45, fontsize=9)
            ax_h.set_xlabel("Hour of Day (24h)", fontweight='bold')
            
            lines, labels = ax_h.get_legend_handles_labels()
            lines2, labels2 = ax2.get_legend_handles_labels()
            legend = ax_h.legend(lines + lines2, labels + labels2, loc='upper left', frameon=True)
            legend.get_frame().set_alpha(0.15)
            
            plt.title("Hourly Operational Risk Profile (Red Bars/Markers = Flagged Transactions)", fontsize=11.5, fontweight='bold', pad=12)
            plt.tight_layout()
            st.pyplot(fig_h)
        else:
            st.info("DateTime data required for hourly heatmap rendering.")

else:
    st.markdown("""
        <div class="hero-banner">
            <div>
                <h1 class="hero-title">UTS Analysis Tool</h1>
                <p class="hero-subtitle">Automated Card Transaction Audit & Revenue Analysis Tool</p>
            </div>
        </div>
        <div class="empty-state">
            <h3>📂 Upload Card Collections Report to Begin</h3>
            <p>
                Select an Excel (<code>.xlsx</code>) card collection log in the left sidebar to automatically audit duplicates, class inconsistencies, exempt abuse, and plaza-specific rate anomalies.
            </p>
        </div>
    """, unsafe_allow_html=True)

st.markdown("""
    <div class="footer">
        Powered by <a href="https://dataamnis.netlify.app/?#" target="_blank" style="color: #10b981; text-decoration: none; font-weight: 700;">DataAmnis</a>
    </div>
""", unsafe_allow_html=True)
