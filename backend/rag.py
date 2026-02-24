"""
rag.py — Query ChromaDB for relevant records, then ask LLaMA via Ollama.
"""

import chromadb
import ollama
from sentence_transformers import SentenceTransformer

CHROMA_DIR = "../db/chroma_db"
COLLECTION_NAME = "land_records"
MODEL_NAME = "llama3"   # Change to "llama3.2:3b" or "mistral" if preferred
TOP_K = 5               # Number of records to retrieve per query

_model = None
_collection = None


def _load():
    """Lazy-load the embedding model and ChromaDB collection."""
    global _model, _collection
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    if _collection is None:
        client = chromadb.PersistentClient(path=CHROMA_DIR)
        _collection = client.get_collection(COLLECTION_NAME)


def retrieve(query: str, top_k: int = TOP_K):
    """Return the top-k most relevant land records for the query."""
    _load()
    embedding = _model.encode(query).tolist()
    results = _collection.query(query_embeddings=[embedding], n_results=top_k)
    return results["documents"][0]


def ask(query: str) -> tuple[str, list[str]]:
    """Answer a free-text question using the dataset as context."""
    chunks = retrieve(query)
    context = "\n\n---\n\n".join(chunks)

    prompt = f"""You are an expert Indian legal land document analyst.
Use ONLY the land records provided below to answer the question.
If the answer is not in the records, say so clearly.

LAND RECORDS:
{context}

QUESTION: {query}

ANSWER:"""

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
    )
    return response["message"]["content"], chunks


def analyze_document(doc_texts: dict[str, str], state: str) -> tuple[str, list[str]]:
    """
    Analyze uploaded land documents against the dataset.

    doc_texts: dict of {document_label: extracted_text}
    state: Indian state selected by user
    Returns (llm_analysis, similar_records)
    """
    _load()

    # Combine all document texts for retrieval
    combined_text = "\n\n".join(
        f"[{label}]\n{text}" for label, text in doc_texts.items()
    )

    # Retrieve similar records from the dataset
    embedding = _model.encode(combined_text[:2000]).tolist()  # limit for embedding
    results = _collection.query(query_embeddings=[embedding], n_results=TOP_K)
    similar_records = results["documents"][0]
    context = "\n\n---\n\n".join(similar_records)

    # Build document section for prompt
    doc_section = "\n\n".join(
        f"### {label}\n{text[:1500]}" for label, text in doc_texts.items()
    )

    prompt = f"""You are an expert Indian legal land document analyst specializing in {state} property law.

A user has uploaded the following land ownership documents for verification:

{doc_section}

Here are similar verified land records from the database for reference:

{context}

IMPORTANT ANALYSIS RULES — follow these carefully:

--- NAME VARIATIONS (treat as SOFT WARNINGS, not red flags) ---
1. **Initials for surname/village**: "Geniets M" vs "Geniets Mukalayil" — the initial likely represents the surname or village. Extremely common in South India. Flag as: "Verify identity via Aadhaar/PAN."
2. **Initial prefix**: "M. Krishnan" vs "Murugan Krishnan" — initial before name is father's/village name. Not suspicious.
3. **Alias / pet names**: "Raju" vs "Rajendra", "Babu" vs "Balasubramanian" — common in Indian usage. Note as minor discrepancy.
4. **Married name change**: If a woman's surname changed between documents (e.g. "Priya Sharma" to "Priya Mehta"), flag as soft warning — ask for marriage certificate.
5. **Transliteration differences**: "Suresh" vs "Suresch", "Mohammed" vs "Mohammad" vs "Muhammad" — minor spelling variants of the same name. Note as minor discrepancy only.
6. **Title added/removed**: "Dr. Anand" vs "Anand", "Sri Ravi" vs "Ravi" — not suspicious.
7. **Caste/community suffix**: "Ravi Naidu" vs "Ravi" — suffix may be omitted in some documents. Not suspicious.

--- AREA / MEASUREMENT VARIATIONS (treat as SOFT WARNINGS) ---
8. **Unit conversions**: 1 acre = 4840 sq yd = 43560 sq ft = 40.47 guntha = 100 cents. If areas match after conversion, it is NOT a discrepancy.
9. **Minor measurement differences**: Up to ±3% difference in area between documents is acceptable due to survey rounding. Flag >5% as soft warning, >10% as hard red flag.
10. **Old vs new survey**: Re-survey may result in slightly different area figures. Note but do not flag as fraud.

--- ADDRESS / LOCATION VARIATIONS (treat as SOFT WARNINGS) ---
11. **Place name changes**: Many Indian cities/villages were renamed (e.g. "Mysore" → "Mysuru", "Bangalore" → "Bengaluru", "Bombay" → "Mumbai"). Treat old and new names as the same place.
12. **Abbreviated place names**: "K.R. Puram" vs "Krishnarajapuram", "T. Nagar" vs "Thyagaraya Nagar" — same place. Not suspicious.
13. **District boundary changes**: Districts are reorganized periodically. A property may show different district names in old vs new documents. Verify but do not flag as fraud.
14. **Survey number format**: "Sy.No. 639/14" vs "639-14" vs "Survey No. 639/14" — same number, different formatting. Not suspicious.
15. **Door number vs plot number**: Different numbering systems may be used. Note but verify.

--- DATE / REGISTRATION VARIATIONS ---
16. **Date format differences**: "02-05-2024" vs "02/May/2024" vs "2nd May 2024" — same date, different formats. Not suspicious.
17. **Execution date vs registration date**: A deed is typically executed (signed) before registration. A gap of days to weeks is normal.
18. **HARD RED FLAG — Registration after seller's death**: If the seller's death date (if mentioned) is before the registration date, this is a serious red flag.

--- HARD RED FLAGS (genuinely suspicious — flag clearly) ---
19. Completely different owner name with no explanation
20. Survey number mismatch between documents
21. Area differs by more than 10% with no explanation
22. EC shows active mortgage but sale deed claims property is free of encumbrances
23. Missing mandatory documents (Sale Deed, EC, State land record, Tax receipts)
24. Court attachment or litigation mentioned
25. Stamp duty appears significantly undervalued compared to market value
26. Mutation not done after purchase (soft warning if recent, hard flag if >2 years old)

Now analyze the uploaded documents and provide:

1. **Document Summary** — What property is described, who is the owner, survey number, area, location.
2. **Documents Verified** — List each uploaded document and whether it appears valid/complete.
3. **Issues & Red Flags** — Separate into: (a) Hard Red Flags, (b) Soft Warnings needing verification, (c) Minor discrepancies.
4. **Comparison with Database** — How does this property compare to similar verified records?
5. **Risk Level** — Critical / High / Medium / Low
6. **Recommended Action** — Proceed / Caution - Resolve Issues / Consult Lawyer / Do Not Proceed
7. **Confidence Score** — 0 to 100

Be specific and cite details from the uploaded documents in your analysis."""

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
    )
    return response["message"]["content"], similar_records


if __name__ == "__main__":
    test_query = "Which properties have a critical risk level and what are their red flags?"
    print(f"Query: {test_query}\n")
    answer, chunks = ask(test_query)
    print("Answer:\n", answer)


def extract_timeline(doc_texts: "dict[str, str]") -> "list[dict]":
    """
    Extract ownership mutation timeline from uploaded documents.
    Returns a list of dicts sorted by date:
    [
      {
        "year": "1999",
        "date": "03-Mar-1999",
        "from_owner": "Amit Shukla",
        "to_owner": "Mohan Thakur",
        "price": "8,50,000",
        "reg_number": "KA-1999-102341",
        "doc_type": "Sale Deed",
        "flag": ""
      },
      ...
    ]
    """
    combined = "\n\n".join(f"[{label}]\n{text[:2000]}" for label, text in doc_texts.items())

    prompt = f"""You are an expert Indian land records analyst.

Extract the complete ownership/mutation timeline from the documents below.
Look in Sale Deed, Encumbrance Certificate (EC), RTC/Pahani for owner chain data.

Return ONLY a valid JSON array. No explanation. No markdown. No code fences.
Each object must have these exact keys:
- "year": 4-digit year string e.g. "1999"
- "date": full date string e.g. "03-Mar-1999", or "" if unknown
- "from_owner": seller/previous owner name, or "Original Owner" for first entry
- "to_owner": buyer/new owner name
- "price": sale amount in INR as string with commas e.g. "8,50,000", or "" if unknown
- "reg_number": registration number string, or "" if unknown
- "doc_type": document type e.g. "Sale Deed", "Mutation", "Inheritance"
- "flag": any warning or issue with this transaction, or "" if clean

Sort entries oldest to newest.
If only one owner is found, return a single entry with from_owner as "First Recorded Owner".

DOCUMENTS:
{combined}

JSON ARRAY:"""

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response["message"]["content"].strip()

    # Strip markdown fences if model added them
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    import json
    try:
        timeline = json.loads(raw)
        if isinstance(timeline, list):
            return timeline
        return []
    except Exception:
        # Try to extract JSON array from anywhere in the response
        import re
        match = re.search(r'\[.*\]', raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except Exception:
                pass
        return []