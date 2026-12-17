from load_data import data

for name, df in data.items():
    print(f"\n{'='*40}")
    print(f"DATASET: {name.upper()}")
    print(f"{'='*40}")

    print("Rows and Columns:", df.shape)

    print("\nData Types:")
    print(df.dtypes)

    print("\nMissing Values:")
    print(df.isnull().sum())

    print("\nDuplicate Rows:", df.duplicated().sum())