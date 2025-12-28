import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import time

# --- Configuration ---
st.set_page_config(
    page_title="Fraud Detection Dashboard",
    page_icon="🚨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS (Your original styling)
st.markdown("""
    <style>
    .main { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
    .stMetric { background-color: white; padding: 15px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1); }
    h1 { color: white; text-align: center; text-shadow: 2px 2px 4px rgba(0,0,0,0.3); }
    h2, h3 { color: white; }
    .stDataFrame { background-color: white; border-radius: 10px; padding: 10px; }
    </style>
    """, unsafe_allow_html=True)

st.title("🚨 Real-Time Fraud Detection Dashboard")
st.markdown("---")

# --- Sidebar ---
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/security-shield-green.png", width=100)
    st.title("⚙️ Controls")
    auto_refresh = st.checkbox("🔄 Auto-refresh", value=True)
    refresh_rate = st.slider("Refresh Rate (s)", 1, 5, 1)
    st.success("✅ Connected to Engine")

# --- Main Loop ---
placeholder = st.empty()

while True:
    try:
        # Fetch pre-calculated stats from Backend
        response = requests.get("http://localhost:5000/stats")

        if response.status_code == 200:
            data = response.json()

            if not data:
                with placeholder.container():
                    st.info("⏳ Engine is warming up... processing data lake...")
                time.sleep(2)
                continue

            # Unpack Data
            stats = data['stats']

            # Calculations
            total = stats['total_transactions']
            fraud = stats['fraud_count']
            legit = total - fraud
            fraud_pct = (fraud / total * 100) if total > 0 else 0

            with placeholder.container():
                # --- Row 1: Metrics ---
                c1, c2, c3, c4, c5, c6 = st.columns(6)
                c1.metric("📊 Transactions", f"{total:,}", "Live")
                c2.metric("🚨 Fraud Detected", f"{fraud:,}", f"{fraud_pct:.2f}%", delta_color="inverse")
                c3.metric("✅ Legitimate", f"{legit:,}")
                c4.metric("💰 Total Volume", f"${stats['total_amount']:,.0f}")
                c5.metric("💸 Fraud Volume", f"${stats['fraud_amount']:,.0f}", delta_color="inverse")

                color = "🟢" if fraud_pct < 1 else "🔴"
                c6.metric(f"{color} Fraud Rate", f"{fraud_pct:.2f}%")

                st.markdown("---")

                # --- Row 2: Charts ---
                col_left, col_right = st.columns(2)

                # 1. Time Series Chart
                with col_left:
                    st.markdown("### 📈 Fraud Over Time")
                    ts_raw = data.get('time_series', {})
                    if ts_raw:
                        # Reconstruct DataFrame from JSON
                        rows = []
                        for timestamp_str, values in ts_raw.items():
                            row = {'timestamp': timestamp_str}
                            row.update(values) # Adds FRAUD: x, LEGITIMATE: y
                            rows.append(row)

                        ts_df = pd.DataFrame(rows)
                        if not ts_df.empty:
                            ts_df['timestamp'] = pd.to_datetime(ts_df['timestamp'])
                            ts_df = ts_df.sort_values('timestamp')

                            # Melting for Plotly Express
                            ts_melted = ts_df.melt(id_vars='timestamp', var_name='predictionLabel', value_name='count')

                            fig_time = px.line(
                                ts_melted, x='timestamp', y='count', color='predictionLabel',
                                color_discrete_map={'FRAUD': '#e74c3c', 'LEGITIMATE': '#2ecc71'},
                                markers=True
                            )
                            fig_time.update_layout(plot_bgcolor='rgba(255,255,255,0.9)', height=350)
                            st.plotly_chart(fig_time, use_container_width=True , key="time_series_chart")
                    else:
                        st.info("Gathering time series data...")

                # 2. Fraud by Type
                with col_right:
                    st.markdown("### 🔍 Fraud by Type")
                    type_raw = data.get('type_counts', {})
                    if type_raw:
                        type_df = pd.DataFrame(list(type_raw.items()), columns=['type', 'count'])
                        fig_type = px.bar(
                            type_df, x='type', y='count', color='type',
                            color_discrete_sequence=px.colors.qualitative.Set2
                        )
                        fig_type.update_layout(plot_bgcolor='rgba(255,255,255,0.9)', showlegend=False, height=350)
                        st.plotly_chart(fig_type, use_container_width=True , key="type_bar_chart")
                    else:
                        st.info("No fraud types detected yet.")

                # --- Row 3: Charts ---
                col_left2, col_right2 = st.columns(2)

                # 3. Amount Distribution
                with col_left2:
                    st.markdown("### 💵 Amount Distribution")
                    dist_raw = data.get('amount_dist', {})
                    if dist_raw:
                        # Reconstruct DataFrame: { '0-1K': {'FRAUD': 1}, ... }
                        dist_rows = []
                        for amt_range, counts in dist_raw.items():
                            row = {'amount_range': amt_range}
                            row.update(counts)
                            dist_rows.append(row)

                        dist_df = pd.DataFrame(dist_rows)
                        # Ensure correct sorting of labels
                        sorter = ['0-1K', '1K-5K', '5K-10K', '10K-50K', '50K-100K', '100K+']
                        dist_df['amount_range'] = pd.Categorical(dist_df['amount_range'], categories=sorter, ordered=True)
                        dist_df = dist_df.sort_values('amount_range')

                        dist_melted = dist_df.melt(id_vars='amount_range', var_name='Type', value_name='Count')

                        fig_amt = px.bar(
                            dist_melted, x='amount_range', y='Count', color='Type', barmode='group',
                            color_discrete_map={'FRAUD': '#e74c3c', 'LEGITIMATE': '#2ecc71'}
                        )
                        fig_amt.update_layout(plot_bgcolor='rgba(255,255,255,0.9)', height=350)
                        st.plotly_chart(fig_amt, use_container_width=True , key="amount_dist_chart")

                # 4. Gauge Chart
                with col_right2:
                    st.markdown("### 🎯 Fraud Detection Rate")
                    fig_gauge = go.Figure(go.Indicator(
                        mode="gauge+number",
                        value=fraud_pct,
                        title={'text': "Fraud %", 'font': {'size': 24}},
                        gauge={
                            'axis': {'range': [None, 10]},
                            'bar': {'color': "darkblue"},
                            'steps': [
                                {'range': [0, 1], 'color': '#2ecc71'},
                                {'range': [1, 5], 'color': '#f39c12'},
                                {'range': [5, 10], 'color': '#e74c3c'}
                            ],
                            'threshold': {'line': {'color': "red", 'width': 4}, 'thickness': 0.75, 'value': 5}
                        }
                    ))
                    fig_gauge.update_layout(paper_bgcolor='rgba(255,255,255,0.9)', height=350)
                    st.plotly_chart(fig_gauge, use_container_width=True , key="gauge_chart")

                # --- Row 4: Top Fraud Table ---
                st.markdown("### 🚨 High Value Fraud Alerts")
                top_fraud = data.get('top_fraud', [])
                if top_fraud:
                    tf_df = pd.DataFrame(top_fraud)
                    # Clean up columns for display
                    cols = ['timestamp', 'amount', 'type', 'nameOrig', 'nameDest']
                    existing_cols = [c for c in cols if c in tf_df.columns]

                    st.dataframe(
                        tf_df[existing_cols].style.format({'amount': "${:,.2f}"}),
                        use_container_width=True,
                        height=300
                    )
                else:
                    st.success("No high-value fraud transactions found.")

                # --- Footer Stats ---
                st.markdown("---")
                c_s1, c_s2, c_s3, c_s4 = st.columns(4)
                c_s1.info(f"Avg Tx: ${stats['avg_transaction']:,.2f}")
                c_s2.error(f"Avg Fraud: ${stats['avg_fraud_amount']:,.2f}")
                c_s3.warning(f"Max Tx: ${stats['max_transaction']:,.2f}")
                c_s4.success(f"Tx Types: {stats['unique_types']}")

                st.caption(f"Last updated: {stats['last_updated']} | Backend: Flask + Spark Data Lake")

        else:
            st.error("Cannot connect to backend API.")

    except Exception as e:
        # Don't crash the UI, just show a polite error
        with placeholder.container():
            st.warning(f"Waiting for backend service... ({str(e)})")

    if not auto_refresh:
        break

    time.sleep(1) # Fast UI refresh rate