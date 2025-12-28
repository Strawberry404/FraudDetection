from flask import Flask, jsonify
import pandas as pd
import glob
import threading
import time
from datetime import datetime
import numpy as np

app = Flask(__name__)

# Global cache
cache = {
    "summary": {},
    "ready": False
}

DATA_LAKE_PATH = "data-lake"

def background_loader():
    """Heavy lifting happens here in the background."""
    while True:
        try:
            files = sorted(glob.glob(f"{DATA_LAKE_PATH}/**/*.parquet", recursive=True))

            # Optimization: Read last 50 files (adjust as needed)
            if files:
                recent_files = files[-50:]
                dfs = []
                for f in recent_files:
                    try:
                        dfs.append(pd.read_parquet(f))
                    except:
                        continue

                if dfs:
                    full_df = pd.concat(dfs, ignore_index=True)
                    fraud_df = full_df[full_df['predictionLabel'] == 'FRAUD']

                    # --- 1. Basic Stats ---
                    stats = {
                        "total_transactions": int(len(full_df)),
                        "fraud_count": int(len(fraud_df)),
                        "total_amount": float(full_df['amount'].sum()),
                        "fraud_amount": float(fraud_df['amount'].sum()),
                        "avg_transaction": float(full_df['amount'].mean()) if not full_df.empty else 0,
                        "avg_fraud_amount": float(fraud_df['amount'].mean()) if not fraud_df.empty else 0,
                        "max_transaction": float(full_df['amount'].max()) if not full_df.empty else 0,
                        "unique_types": int(full_df['type'].nunique()) if 'type' in full_df.columns else 0,
                        "last_updated": datetime.now().strftime('%H:%M:%S')
                    }

                    # --- 2. Time Series (Fixed) ---
                    if 'timestamp' in full_df.columns:
                        full_df['timestamp'] = pd.to_datetime(full_df['timestamp'])
                        # Group by minute and label
                        grouped = full_df.groupby([pd.Grouper(key='timestamp', freq='1min'), 'predictionLabel']).size().unstack(fill_value=0)

                        # Convert Index to String
                        grouped.index = grouped.index.astype(str)

                        # --- CRITICAL CHANGE HERE ---
                        # Use orient='index' so keys are Timestamps, not "FRAUD"
                        time_series = grouped.to_dict(orient='index')
                    else:
                        time_series = {}

                    # --- 3. Fraud by Type (For Bar Chart) ---
                    if not fraud_df.empty and 'type' in fraud_df.columns:
                        type_counts = fraud_df['type'].value_counts().to_dict()
                    else:
                        type_counts = {}

                    # --- 4. Amount Distribution (Pre-calculated bins) ---
                    bins = [0, 1000, 5000, 10000, 50000, 100000, float('inf')]
                    labels = ['0-1K', '1K-5K', '5K-10K', '10K-50K', '50K-100K', '100K+']
                    # Use numpy for fast binning
                    full_df['amount_range'] = pd.cut(full_df['amount'], bins=bins, labels=labels).astype(str)

                    # We need nested dict: { '0-1K': {'FRAUD': 10, 'LEGITIMATE': 500}, ... }
                    amount_dist = full_df.groupby(['amount_range', 'predictionLabel']).size().unstack(fill_value=0).to_dict(orient='index')

                    # --- 5. Top 10 Fraud (For Table) ---
                    top_fraud = []
                    if not fraud_df.empty:
                        # Convert all columns to string/float to ensure JSON serializable
                        top = fraud_df.nlargest(10, 'amount').copy()
                        if 'timestamp' in top.columns:
                            top['timestamp'] = top['timestamp'].astype(str)
                        top_fraud = top.to_dict(orient='records')

                    # Save to Cache
                    cache["summary"] = {
                        "stats": stats,
                        "time_series": time_series,
                        "type_counts": type_counts,
                        "amount_dist": amount_dist,
                        "top_fraud": top_fraud
                    }
                    cache["ready"] = True
                    print(f"[{stats['last_updated']}] Data Refreshed: {stats['total_transactions']} rows")

        except Exception as e:
            print(f"Error in loader: {e}")

        time.sleep(3) # Update every 3 seconds

# Start background thread
thread = threading.Thread(target=background_loader, daemon=True)
thread.start()

@app.route('/stats')
def get_stats():
    if not cache["ready"]:
        return jsonify({})
    return jsonify(cache["summary"])

if __name__ == '__main__':
    app.run(port=5000)