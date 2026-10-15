"""
Generate and curate ready-to-use test datasets for MatchIQ demos and review evaluations.
Creates organized folders under data/test_datasets/ with clear descriptions and sample pairs.
"""
from pathlib import Path
import pandas as pd
import recordlinkage
from recordlinkage.datasets import load_febrl1, load_febrl3, load_febrl4
from matchiq.synthetic.generator import GeneratorConfig, generate

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = PROJECT_ROOT / "data" / "test_datasets"
BASE_DIR.mkdir(parents=True, exist_ok=True)

def create_quick_demo():
    """Dataset 1: Quick 200-row Indian customer dataset for rapid live demo."""
    out = BASE_DIR / "01_quick_demo_india"
    out.mkdir(parents=True, exist_ok=True)
    cfg = GeneratorConfig(n_entities=200, overlap_frac=0.85, noise_level=0.15, seed=42)
    stats = generate(cfg, out_dir=out)
    
    with open(out / "README.txt", "w") as f:
        f.write("Dataset 1: Quick Demo (India)\n")
        f.write("-----------------------------\n")
        f.write(f"Size: {stats['n_A']} rows in A, {stats['n_B']} rows in B\n")
        f.write(f"True Matches: {stats['n_true_links']}\n")
        f.write("Best for: Fast 2-second live demo during viva/presentation.\n")
        f.write("Mapping: Map name, phone, email, address, city, postcode.\n")
    print("Created 01_quick_demo_india")

def create_standard_india():
    """Dataset 2: 1,000-row realistic Indian customer dataset."""
    out = BASE_DIR / "02_synthetic_india_standard"
    out.mkdir(parents=True, exist_ok=True)
    cfg = GeneratorConfig(n_entities=1000, overlap_frac=0.75, noise_level=0.25, seed=123)
    stats = generate(cfg, out_dir=out)
    
    with open(out / "README.txt", "w") as f:
        f.write("Dataset 2: Standard Synthetic India\n")
        f.write("----------------------------------\n")
        f.write(f"Size: {stats['n_A']} rows in A, {stats['n_B']} rows in B\n")
        f.write(f"True Matches: {stats['n_true_links']}\n")
        f.write(f"Hard Negatives: {stats['n_hard_negatives']}\n")
        f.write("Best for: Standard evaluation demonstrating F1 > 99%.\n")
    print("Created 02_synthetic_india_standard")

def create_hard_mode_india():
    """Dataset 3: Hard Mode (No Phone, No Email) - tests purely fuzzy name + address."""
    out = BASE_DIR / "03_synthetic_india_hard_mode"
    out.mkdir(parents=True, exist_ok=True)
    cfg = GeneratorConfig(n_entities=500, overlap_frac=0.8, noise_level=0.25, seed=777)
    stats = generate(cfg, out_dir=out)
    
    # Remove phone and email columns to create 'hard mode'
    df_a = pd.read_csv(out / "A.csv")
    df_b = pd.read_csv(out / "B.csv")
    df_a_hard = df_a.drop(columns=["phone", "email"])
    df_b_hard = df_b.drop(columns=["phone", "email"])
    df_a_hard.to_csv(out / "A.csv", index=False)
    df_b_hard.to_csv(out / "B.csv", index=False)

    with open(out / "README.txt", "w") as f:
        f.write("Dataset 3: Hard Mode (No Contact Info)\n")
        f.write("-------------------------------------\n")
        f.write(f"Size: {stats['n_A']} rows in A, {stats['n_B']} rows in B\n")
        f.write(f"True Matches: {stats['n_true_links']}\n")
        f.write("Special note: 'phone' and 'email' columns are completely removed.\n")
        f.write("Best for: Proving the ML model matches on name, address, and city without relying on phone numbers.\n")
    print("Created 03_synthetic_india_hard_mode")

def create_high_noise_india():
    """Dataset 4: High Noise (40% corruption rate) - tests extreme typos & permutations."""
    out = BASE_DIR / "04_synthetic_india_high_noise"
    out.mkdir(parents=True, exist_ok=True)
    cfg = GeneratorConfig(n_entities=500, overlap_frac=0.8, noise_level=0.45, seed=999)
    stats = generate(cfg, out_dir=out)

    with open(out / "README.txt", "w") as f:
        f.write("Dataset 4: High Noise & Corruptions\n")
        f.write("----------------------------------\n")
        f.write(f"Size: {stats['n_A']} rows in A, {stats['n_B']} rows in B\n")
        f.write(f"True Matches: {stats['n_true_links']}\n")
        f.write("Best for: Demonstrating robustness to severe typos, name swaps, and spelling variants.\n")
    print("Created 04_synthetic_india_high_noise")

def create_febrl1():
    """Dataset 5: Classic FEBRL 1 benchmark (1,000 records, Australian public data)."""
    out = BASE_DIR / "05_febrl1_australia"
    out.mkdir(parents=True, exist_ok=True)
    df = load_febrl1()
    # Split into 500 originals and 500 duplicates
    df_a = df[df.index.str.contains("-org")].copy()
    df_b = df[df.index.str.contains("-dup-0")].copy()
    
    # Save with rec_id column
    df_a.to_csv(out / "A.csv", index_label="rec_id")
    df_b.to_csv(out / "B.csv", index_label="rec_id")

    # True links are where base id matches
    links = []
    for a_id in df_a.index:
        base = a_id.replace("-org", "")
        b_id = f"{base}-dup-0"
        if b_id in df_b.index:
            links.append((a_id, b_id))
    pd.DataFrame(links, columns=["id_A", "id_B"]).to_csv(out / "truth.csv", index=False)

    with open(out / "README.txt", "w") as f:
        f.write("Dataset 5: FEBRL 1 Benchmark\n")
        f.write("---------------------------\n")
        f.write(f"Size: {len(df_a)} rows in A, {len(df_b)} rows in B\n")
        f.write(f"True Matches: {len(links)}\n")
        f.write("Origin: Australian National University Record Linkage Benchmark.\n")
        f.write("Columns: given_name, surname, street_number, address_1, address_2, suburb, postcode, state, date_of_birth, soc_sec_id.\n")
    print("Created 05_febrl1_australia")

def main():
    print("Generating curated test datasets...")
    create_quick_demo()
    create_standard_india()
    create_hard_mode_india()
    create_high_noise_india()
    create_febrl1()
    print("\nAll datasets generated in data/test_datasets/!")

if __name__ == "__main__":
    main()
