"""
ingest.py — Load the CSV, convert rows to text, embed & store in ChromaDB.
Run once: python ingest.py
"""

import pandas as pd
import chromadb
from sentence_transformers import SentenceTransformer

CSV_PATH = "../data/dataset/India_Land_Verification_Dataset.csv"
CHROMA_DIR = "../db/chroma_db"
COLLECTION_NAME = "land_records"


def row_to_text(row):
    """Convert a CSV row into a readable text chunk for the LLM."""
    return (
        f"Record ID: {row['Record ID']}. "
        f"Scenario: {row['Scenario Type']}. "
        f"Property Type: {row['Property Type']}. "
        f"Location: {row['Village Town']}, {row['District']}, {row['State']}. "
        f"Address: {row['Property Address']}. "
        f"Survey Number: {row['Survey Number']}. "
        f"Area: {row['Property Area']} {row['Area Unit']}. "
        f"Land Classification: {row['Land Classification']}. "
        f"Land Record Type: {row['Land Record Type']}. "
        f"Current Owner: {row['Current Owner Name']}. "
        f"Previous Owners: {row['Previous Owner 1']} ({row['Previous Owner 1 Sale Date']}), "
        f"{row['Previous Owner 2']} ({row['Previous Owner 2 Sale Date']}), "
        f"{row['Previous Owner 3']} ({row['Previous Owner 3 Sale Date']}). "
        f"Chain Complete: {row['Chain Complete']} ({row['Chain Years Covered']} years). "
        f"Sale Price: ₹{row['Sale Price INR']:,}. "
        f"Market Value: ₹{row['Market Guideline Value INR']:,}. "
        f"Registration Date: {row['Registration Date']}. "
        f"Registration Number: {row['Registration Number']}. "
        f"Stamp Duty Correct: {row['Stamp Duty Correct']}. "
        f"EC Status: {row['EC Status']}. "
        f"CERSAI Status: {row['CERSAI Status']}. "
        f"Mortgage Amount: ₹{row['Mortgage Amount INR']:,} (Lender: {row['Mortgage Lender']}). "
        f"Court Case: {row['Court Case Status']}. "
        f"Tax Status: {row['Tax Paid Status']} (paid till {row['Tax Paid Till']}). "
        f"Mutation Status: {row['Mutation Status']}. "
        f"Red Flags: {row['Red Flag Types']} (Severity: {row['Red Flag Severity']}). "
        f"Critical Issues: {row['Critical Issues']}. "
        f"Medium Issues: {row['Medium Issues']}. "
        f"Risk Score: {row['Overall Risk Score']}. "
        f"Risk Level: {row['Risk Level']}. "
        f"Title Marketable: {row['Title Marketable']}. "
        f"Recommended Action: {row['Recommended Action']}. "
        f"Confidence Score: {row['Confidence Score']}."
    )


def main():
    print("Loading dataset...")
    df = pd.read_csv(CSV_PATH)
    print(f"  Loaded {len(df)} records.")

    print("Initialising ChromaDB...")
    client = chromadb.PersistentClient(path=CHROMA_DIR)

    # Delete existing collection so re-runs are clean
    try:
        client.delete_collection(COLLECTION_NAME)
        print("  Deleted existing collection.")
    except Exception:
        pass

    collection = client.create_collection(COLLECTION_NAME)

    print("Loading embedding model (sentence-transformers)...")
    model = SentenceTransformer("all-MiniLM-L6-v2")

    print("Converting rows to text and embedding...")
    texts = [row_to_text(row) for _, row in df.iterrows()]
    ids = [str(row["Record ID"]) for _, row in df.iterrows()]

    # Embed in batches of 100
    batch_size = 100
    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i : i + batch_size]
        batch_ids = ids[i : i + batch_size]
        embeddings = model.encode(batch_texts, show_progress_bar=False).tolist()
        collection.add(documents=batch_texts, embeddings=embeddings, ids=batch_ids)
        print(f"  Ingested {min(i + batch_size, len(texts))}/{len(texts)} records...")

    print(f"\nDone! {len(texts)} records stored in ChromaDB at '{CHROMA_DIR}'.")


if __name__ == "__main__":
    main()