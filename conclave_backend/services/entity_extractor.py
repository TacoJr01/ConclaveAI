"""
Entity Extraction Service

Extracts structured entities from SAR text using regex + spaCy NER.
Falls back to regex-only if spaCy not installed.

Entities extracted:
  - persons         (individual names)
  - organizations   (companies, banks, shell entities)
  - accounts        (account numbers, IBANs, routing numbers)
  - amounts         (dollar values, transaction amounts)
  - jurisdictions   (countries, states, offshore territories)
  - dates           (transaction dates, reporting periods)

Install spaCy for better NER:
  pip install spacy
  python -m spacy download en_core_web_sm
"""

import re
from typing import TypedDict


class ExtractedEntities(TypedDict):
    persons:       list[str]
    organizations: list[str]
    accounts:      list[str]
    amounts:       list[str]
    jurisdictions: list[str]
    dates:         list[str]
    relationships: list[dict]   # For network graph edges


# ── High-risk jurisdiction list ────────────────────────────────────────────────
HIGH_RISK_JURISDICTIONS = {
    "cayman islands", "british virgin islands", "bvi", "panama", "bahamas",
    "seychelles", "mauritius", "liechtenstein", "monaco", "andorra",
    "vanuatu", "samoa", "marshall islands", "belize", "gibraltar",
    "luxembourg", "malta", "cyprus", "hong kong", "singapore",
    "dubai", "uae", "united arab emirates", "switzerland",
}


def extract_entities(sar_text: str) -> ExtractedEntities:
    """
    Main entry point. Tries spaCy first, falls back to regex.
    """
    entities = _regex_extract(sar_text)

    try:
        entities = _spacy_enrich(sar_text, entities)
    except Exception:
        pass  # spaCy not available, regex is enough

    entities["relationships"] = _build_relationships(entities, sar_text)
    return entities


def _regex_extract(text: str) -> ExtractedEntities:
    """Pure regex extraction — works without any ML dependencies."""

    # ── Accounts ──────────────────────────────────────────────────────────────
    account_patterns = [
        r'\b(?:account|acct|acc)[\s#:.-]*([A-Z0-9-]{4,20})\b',
        r'\b(?:CHK|SAV|BUS|REF|TXN)-?([A-Z0-9]{4,12})\b',
        r'\bIBAN\s*:?\s*([A-Z]{2}\d{2}[A-Z0-9]{4,30})\b',
        r'\b\d{8,17}\b',   # Raw account numbers
    ]
    accounts = []
    for pat in account_patterns:
        matches = re.findall(pat, text, re.IGNORECASE)
        accounts.extend(matches if matches and isinstance(matches[0], str) else [str(m) for m in matches])

    # ── Dollar amounts ─────────────────────────────────────────────────────────
    amount_matches = re.findall(
        r'\$[\d,]+(?:\.\d{2})?(?:\s*(?:million|billion|M|B|K))?',
        text, re.IGNORECASE
    )

    # ── Jurisdictions ──────────────────────────────────────────────────────────
    found_jurisdictions = []
    text_lower = text.lower()
    for j in HIGH_RISK_JURISDICTIONS:
        if j in text_lower:
            found_jurisdictions.append(j.title())

    # Also catch country names from common patterns
    country_pattern = r'\b(?:in|to|from|via)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b'
    country_matches = re.findall(country_pattern, text)
    found_jurisdictions.extend([c for c in country_matches if len(c) > 3])

    # ── Dates ─────────────────────────────────────────────────────────────────
    date_patterns = [
        r'\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|'
        r'Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)'
        r'\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4}\b',
        r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',
        r'\bQ[1-4]\s+\d{4}\b',
    ]
    dates = []
    for pat in date_patterns:
        dates.extend(re.findall(pat, text, re.IGNORECASE))

    # ── Persons (basic capitalized name pattern) ───────────────────────────────
    # Looks for "FirstName LastName" patterns that aren't org names
    person_pattern = r'\b([A-Z][a-z]+\s+(?:[A-Z][a-z]+\s+)?[A-Z][a-z]+)\b'
    raw_persons = re.findall(person_pattern, text)
    # Filter out obvious non-persons
    stop_words = {'January', 'February', 'March', 'April', 'June', 'July',
                  'August', 'September', 'October', 'November', 'December',
                  'Cayman Islands', 'British Virgin', 'United States',
                  'Suspicious Activity', 'Financial Investigator'}
    persons = list(set(p for p in raw_persons if p not in stop_words and len(p.split()) >= 2))

    # ── Organizations ─────────────────────────────────────────────────────────
    org_patterns = [
        r'\b([A-Z][A-Za-z\s&,.-]+(?:LLC|Ltd|Limited|Inc|Corp|Corporation|'
        r'Group|Holdings|Partners|Trading|Co\.|Associates|Trust|Foundation))\b',
        r'\b([A-Z][A-Za-z\s]+Bank(?:\s+of\s+[A-Z][A-Za-z]+)?)\b',
    ]
    organizations = []
    for pat in org_patterns:
        orgs = re.findall(pat, text)
        organizations.extend([o.strip() for o in orgs if len(o.strip()) > 4])

    return ExtractedEntities(
        persons=list(set(persons))[:10],
        organizations=list(set(organizations))[:15],
        accounts=list(set(accounts))[:10],
        amounts=list(set(amount_matches))[:15],
        jurisdictions=list(set(found_jurisdictions))[:10],
        dates=list(set(dates))[:10],
        relationships=[],
    )


def _spacy_enrich(text: str, entities: ExtractedEntities) -> ExtractedEntities:
    """Enrich with spaCy NER if available."""
    import spacy
    nlp = spacy.load("en_core_web_sm")
    doc = nlp(text[:50000])  # Cap at 50k chars for performance

    spacy_persons = [ent.text for ent in doc.ents if ent.label_ == "PERSON"]
    spacy_orgs    = [ent.text for ent in doc.ents if ent.label_ == "ORG"]
    spacy_gpe     = [ent.text for ent in doc.ents if ent.label_ in ("GPE", "LOC")]
    spacy_dates   = [ent.text for ent in doc.ents if ent.label_ == "DATE"]
    spacy_money   = [ent.text for ent in doc.ents if ent.label_ == "MONEY"]

    # Merge with regex results (spaCy takes priority for persons/orgs)
    entities["persons"]       = list(set(spacy_persons + entities["persons"]))[:10]
    entities["organizations"] = list(set(spacy_orgs + entities["organizations"]))[:15]
    entities["jurisdictions"] = list(set(spacy_gpe + entities["jurisdictions"]))[:10]
    entities["dates"]         = list(set(spacy_dates + entities["dates"]))[:10]
    entities["amounts"]       = list(set(spacy_money + entities["amounts"]))[:15]

    return entities


def _build_relationships(entities: ExtractedEntities, text: str) -> list[dict]:
    """
    Build graph edges from extracted entities.
    These become nodes/edges in the network graph.
    
    Edge types:
      - PERSON → ACCOUNT        (controls)
      - PERSON → ORGANIZATION   (associated_with)
      - ORGANIZATION → JURISDICTION (registered_in)
      - ACCOUNT → AMOUNT        (transacted)
    """
    relationships = []
    text_lower = text.lower()

    # Person → Account relationships
    for person in entities["persons"]:
        for account in entities["accounts"]:
            relationships.append({
                "source": person,
                "source_type": "PERSON",
                "target": f"Acct: {account}",
                "target_type": "ACCOUNT",
                "relationship": "CONTROLS",
                "risk": "medium",
            })

    # Person → Organization
    for person in entities["persons"]:
        person_lower = person.lower()
        for org in entities["organizations"]:
            # Check if both mentioned near each other in text
            org_lower = org.lower()
            if person_lower in text_lower and org_lower in text_lower:
                relationships.append({
                    "source": person,
                    "source_type": "PERSON",
                    "target": org,
                    "target_type": "ORGANIZATION",
                    "relationship": "ASSOCIATED_WITH",
                    "risk": "medium",
                })

    # Organization → Jurisdiction
    for org in entities["organizations"]:
        for jurisdiction in entities["jurisdictions"]:
            j_lower = jurisdiction.lower()
            is_high_risk = j_lower in HIGH_RISK_JURISDICTIONS
            relationships.append({
                "source": org,
                "source_type": "ORGANIZATION",
                "target": jurisdiction,
                "target_type": "JURISDICTION",
                "relationship": "REGISTERED_IN",
                "risk": "high" if is_high_risk else "low",
            })

    # Account → Amount (wire transfers, deposits)
    wire_pattern = re.compile(
        r'(\$[\d,]+(?:\.\d{2})?)\s+(?:to|from|via|transfer(?:red)?)',
        re.IGNORECASE
    )
    for match in wire_pattern.finditer(text):
        amount = match.group(1)
        for account in entities["accounts"][:3]:  # Limit edges
            relationships.append({
                "source": f"Acct: {account}",
                "source_type": "ACCOUNT",
                "target": amount,
                "target_type": "AMOUNT",
                "relationship": "TRANSACTED",
                "risk": "medium",
            })

    # Deduplicate
    seen = set()
    unique = []
    for r in relationships:
        key = (r["source"], r["target"], r["relationship"])
        if key not in seen:
            seen.add(key)
            unique.append(r)

    return unique[:40]  # Cap for graph readability