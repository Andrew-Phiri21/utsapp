import streamlit as st
import pandas as pd
import io
import matplotlib.pyplot as plt
from datetime import timedelta, datetime

# --- 1. SETTINGS & VISIBILITY ---
st.set_page_config(page_title="E-toll Analysis Solution", page_icon="⚖️", layout="wide")

st.markdown("""
    <style>
    [data-testid="stMetricValue"] { color: black !important; font-size: 1.8rem !important; }
    [data-testid="stMetricLabel"] { color: #444 !important; font-weight: bold !important; }
    div[data-testid="stMetric"] { 
        background-color: #f8f9fa; 
        border: 2px solid #006B33; 
        padding: 15px; 
        border-radius: 10px;
    }
    footer {visibility: hidden;}
    .footer {
        position: fixed; left: 0; bottom: 0; width: 100%;
        background-color: white; color: #888; text-align: center;
        padding: 10px; font-family: monospace; border-top: 1px solid #eee;
    }
    .header-box {
        background-color: #f0f4f1;
        padding: 15px;
        border-radius: 8px;
        border-left: 5px solid #006B33;
        margin-bottom: 20px;
    }
    </style>
    """, unsafe_allow_html=True)

# --- 2. CORE AUDIT LOGIC (PRECISION ENGINE) ---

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
        special_plaza_fees = {400, 600, 800}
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
        # Convert Date to YYYY-MM-DD string and append Time string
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


# --- 3. UI & ANALYTICS ---
st.title("E-toll Analysis Solution")
st.sidebar.title("🔍 Analysis Filters")

uploaded_file = st.sidebar.file_uploader("Upload E-toll transaction file", type=["xlsx"])

if uploaded_file:
    if 'main_df' not in st.session_state or st.session_state.get('current_file') != uploaded_file.name:
        with st.spinner("Analyzing data, please wait..."):
            st.session_state.main_df = run_analysis(pd.read_excel(uploaded_file))
            st.session_state.current_file = uploaded_file.name
    
    df = st.session_state.main_df
    
    # --- PRONOUNCED HEADER (Station & Period) ---
    plazas = [p for p in df['Station'].unique() if pd.notna(p)] if 'Station' in df.columns else []
    plaza_text = ", ".join(map(str, plazas)) if plazas else "Station Not Specified"
    
    if 'DateTime' in df.columns and df['DateTime'].notna().any():
        start_dt = df['DateTime'].min().strftime('%d %B %Y')
        end_dt = df['DateTime'].max().strftime('%d %B %Y')
    else:
        start_dt, end_dt = "N/A", "N/A"

    st.markdown(f"""
        <div class="header-box">
            <h4 style="margin: 0; color: #006B33; font-family: sans-serif;">📍 Plaza: {plaza_text}</h4>
            <h4 style="margin: 5px 0 0 0; color: #555; font-weight: normal;">📅 Transaction Period: {start_dt} — {end_dt}</h4>
        </div>
    """, unsafe_allow_html=True)
    
    # 1. SIDEBAR CONTROLS
    st.sidebar.subheader("Search & Filter")
    search_query = st.sidebar.text_input("Search Vehicle Plate", "").strip().upper()
    
    st.sidebar.subheader("Data View")
    filter_mode = st.sidebar.radio(
        "View Only:", 
        ["Flagged Transactions", "All Data", "Exempt Abuse", "Inconsistencies", "Duplicates", "Irregular Amounts"]
    )

    working_df = df.copy()
    if search_query:
        working_df = working_df[working_df['reg_clean'].astype(str).str.contains(search_query, na=False)]
        
    if filter_mode == "Flagged Transactions": working_df = working_df[working_df['Audit_Reason'] != ""]
    elif filter_mode == "Inconsistencies": working_df = working_df[working_df['Inconsistent_Class'] == 'Yes']
    elif filter_mode == "Duplicates": working_df = working_df[working_df['Duplicate'] == 'Yes']
    elif filter_mode == "Exempt Abuse": working_df = working_df[working_df['Exempt_Abuse'] == "Yes"]
    elif filter_mode == "Irregular Amounts": working_df = working_df[working_df['Irregular_Charge'] == 'Yes']

    # 2. METRICS
    gross = df['_amt_num'].sum()
    leakage_df = df[df['Audit_Reason'] != ""]
    leakage_total = leakage_df['_amt_num'].sum()
    
    db1, db2, db3 = st.columns(3)
    db1.metric("System Amount", f"K{gross:,.2f}", f"{len(df):,} Transactions")
    db2.metric("Flagged Transactions", f"K{leakage_total:,.2f}", f"{len(leakage_df):,} Flags", delta_color="inverse")
    db3.metric("Reconciled Revenue", f"K{gross - leakage_total:,.2f}", "Verified")

    st.markdown("---")

    # 3. CENTER: DATA LOG
    st.subheader(f"Detailed Data Log: {filter_mode}")
    exclude_cols = {'reg_clean', '_amt_num', 'Exempt_Abuse', 'Hour', 'DateTime', 'Is_Excess_Duplicate'}
    display_cols = [c for c in working_df.columns if c not in exclude_cols]
    st.dataframe(working_df[display_cols], use_container_width=True)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        working_df[display_cols].to_excel(writer, index=False, sheet_name='Audit_Export')
    st.download_button("📥 Download Filtered Log (Excel)", output.getvalue(), f"Audit_{datetime.now().strftime('%Y%m%d')}.xlsx")

    st.markdown("---")

    # 4. BOTTOM: ANALYTICS
    st.header("📊 Revenue & Operational Performance")
    
    # Vehicle Class Line Graph + Table
    st.subheader("Vehicle Class: Traffic vs Revenue")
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

    g_col, t_col = st.columns([2, 1])
    with g_col:
        fig, ax1 = plt.subplots(figsize=(10, 5))
        ax1.plot(class_stats['Category'], class_stats['Traffic_Count'], color='#006B33', marker='o', linewidth=3, label='Traffic')
        ax1.set_ylabel('Traffic', color='#006B33', fontweight='bold')
        ax1.tick_params(axis='x', rotation=20)
        ax2 = ax1.twinx()
        ax2.plot(class_stats['Category'], class_stats['Total_Revenue'], color='#FFA500', marker='s', linewidth=3, label='Revenue')
        ax2.set_ylabel('Revenue (K)', color='#FFA500', fontweight='bold')
        plt.title('Vehicle Class Traffic vs Revenue', fontsize=12, fontweight='bold')
        plt.tight_layout()
        st.pyplot(fig)
    with t_col:
        st.write("#### Numerical Summary")
        st.table(class_stats.style.format({"Traffic_Count": "{:,}", "Total_Revenue": "K{:,.2f}"}))

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Flagged Transaction Breakdown")
        reasons = leakage_df['Audit_Reason'].value_counts()
        if not reasons.empty:
            fig_pie, ax_pie = plt.subplots(figsize=(6, 4))
            ax_pie.pie(reasons, labels=reasons.index, autopct='%1.1f%%', startangle=140, colors=['#006B33', '#FF4B4B', '#FFA500', '#007BFF'])
            st.pyplot(fig_pie)
        else:
            st.info("No flagged transactions found.")
            
    with c2:
        st.subheader("Toll Collector Risk Ranking")
        collector_col = 'User' if 'User' in df.columns else 'Cashier'
        if collector_col in df.columns:
            cash_s = df.groupby(collector_col).agg(
                Total=(receipt_col, 'count'), 
                Flags=('Audit_Reason', lambda x: (x != "").sum())
            ).reset_index()
            cash_s['Risk'] = (cash_s['Flags'] / cash_s['Total']) * 100
            st.table(cash_s.sort_values(by='Flags', ascending=False).head(10).style.format({"Risk": "{:.1f}%"}))
        else:
            st.info("User/Cashier field not available in uploaded dataset.")

    # --- HOURLY TRAFFIC & LEAKAGE HEATMAP ---
    st.markdown("---")
    st.subheader("⏰ Hourly Traffic & Flagged Transactions Heatmap")
    
    if 'DateTime' in df.columns and df['DateTime'].notna().any():
        df['Hour'] = df['DateTime'].dt.hour
        hourly_stats = df.groupby('Hour').agg(
            Total_Traffic=(receipt_col, 'count'),
            Flagged_Traffic=('Audit_Reason', lambda x: (x.astype(str).str.len() > 0).sum())
        ).reindex(range(24), fill_value=0)

        fig_h, ax_h = plt.subplots(figsize=(12, 5))
        
        ax_h.bar(hourly_stats.index, hourly_stats['Total_Traffic'], color="#82b892", label='Traffic', alpha=0.8)
        ax_h.set_ylabel("Total Traffic Volume", fontweight='bold', color='#666')
        ax_h.set_ylim(0, max(hourly_stats['Total_Traffic'].max() * 1.1, 10))

        ax2 = ax_h.twinx()
        ax2.plot(hourly_stats.index, hourly_stats['Flagged_Traffic'], color='#FF4B4B', marker='o', linewidth=0, label='Flag Count')
        ax2.set_ylabel("Flagged Transactions", color='#FF4B4B', fontweight='bold')
        ax2.set_ylim(0, max(hourly_stats['Flagged_Traffic'].max() * 1.5, 5))

        for i, count in enumerate(hourly_stats['Flagged_Traffic']):
            if count > 0:
                ax_h.bar(i, count, color='#FF4B4B', alpha=0.9) 
                ax2.annotate(f"🚩 {count}", (i, count), textcoords="offset points", xytext=(0,5), 
                             ha='center', color='#FF4B4B', fontweight='bold', fontsize=10)

        ax_h.set_xticks(range(24))
        ax_h.set_xticklabels([f"{h:02d}:00" for h in range(24)], rotation=45)
        ax_h.set_xlabel("Hour of Day (24h)", fontweight='bold')
        
        lines, labels = ax_h.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax_h.legend(lines + lines2, labels + labels2, loc='upper left')
        
        plt.title("Hourly Operational Risk Profile (Red Markers = Flagged Transactions)", fontsize=13, fontweight='bold')
        st.pyplot(fig_h)
    else:
        st.info("DateTime data required for hourly heatmap rendering.")

else:
    st.info("Awaiting file upload for analysis...")

st.markdown("""<div class="footer">Powered by <a href="https://dataamnis.netlify.app/?#" target="_blank" style="color: #006B33; text-decoration: none; font-weight: bold;">DataAmnis</a></div>""", unsafe_allow_html=True)
