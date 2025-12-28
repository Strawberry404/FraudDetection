import pandas as pd
import os

print("=" * 50)
print("Fraud Detection - Data Splitter")
print("=" * 50)

# Read the CSV
csv_path = "src/main/scala/Fraud.csv"
print(f"\n>>> Reading {csv_path}...")

try:
    df = pd.read_csv(csv_path)
    print(f">>> Total records: {len(df):,}")
    
    # Show fraud distribution
    fraud_counts = df['isFraud'].value_counts()
    print(f"\n>>> Original distribution:")
    print(f"    - Non-fraud: {fraud_counts.get(0, 0):,}")
    print(f"    - Fraud: {fraud_counts.get(1, 0):,}")
    
    # Shuffle the data
    df_shuffled = df.sample(frac=1, random_state=42).reset_index(drop=True)
    
    # Split 50-50
    split_point = len(df_shuffled) // 2
    training_df = df_shuffled[:split_point]
    simulation_df = df_shuffled[split_point:]
    
    print(f"\n>>> Splitting data:")
    print(f"    - Training set: {len(training_df):,} records")
    print(f"    - Simulation set: {len(simulation_df):,} records")
    
    # Save training data
    training_path = "src/main/scala/Fraud_Training.csv"
    print(f"\n>>> Saving training data to {training_path}...")
    training_df.to_csv(training_path, index=False)
    
    # Save simulation data
    simulation_path = "src/main/scala/Fraud_Simulation.csv"
    print(f">>> Saving simulation data to {simulation_path}...")
    simulation_df.to_csv(simulation_path, index=False)
    
    print("\n" + "=" * 50)
    print("SUCCESS! Files created:")
    print(f"  ✓ {training_path}")
    print(f"  ✓ {simulation_path}")
    print("=" * 50)
    print("\nNext step: Run ModelTrainer to train the model")
    
except FileNotFoundError:
    print(f"\n ERROR: File not found: {csv_path}")
    print("Make sure Fraud.csv exists in src/main/scala/")
except Exception as e:
    print(f"\n ERROR: {e}")