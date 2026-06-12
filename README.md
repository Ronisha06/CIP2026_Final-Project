# SymptomLens — Disease Pattern Explorer
### Code in Place 2026 · Final Project

A Flask web app that lets you enter symptoms and discover which conditions
they may indicate — ranked by pattern match, enriched with NIH clinical data.

---

## How to Run

```bash
# 1. Install dependencies
pip install flask requests

# 2. Start the app
python app.py

# 3. Open your browser
# → http://127.0.0.1:5000
```

---

## Project Structure

```
symptom_explorer/
├── app.py              ← Flask app + all Python logic
├── requirements.txt    ← Dependencies
├── templates/
│   └── index.html      ← Full frontend (HTML/CSS/JS)
└── README.md
```

---

## CIP Concepts Demonstrated

| Concept              | Where used                                           |
|----------------------|------------------------------------------------------|
| **Classes & objects**| `Disease` class with methods (`match_score`, etc.)  |
| **Functions**        | `find_matches()`, `fetch_nih_condition()`, helpers   |
| **Lists & dicts**    | `DISEASE_DB` list, JSON results dict, symptom sets  |
| **APIs / web data**  | NIH Clinical Tables API (conditions + autocomplete) |
| **Decomposition**    | Separate data layer, matching engine, Flask routes  |

---

## How It Works

1. User types symptoms one-by-one; the app adds them as chips
2. Autocomplete queries the NIH Clinical Tables API live
3. On "Analyse", Flask receives the symptom list via POST
4. Each `Disease` object scores itself: matched symptoms ÷ total entered
5. Top 5 diseases are sorted by score, enriched with ICD-10 codes from NIH
6. Results render with a visual score ring, urgency badge, and NIH info links

---

## Data Sources

- **Disease knowledge base**: Curated 16-disease database in `app.py`
- **NIH Clinical Tables API**: Free, no auth required
  → https://clinicaltables.nlm.nih.gov/apidoc/conditions/v3/doc.html

---

⚠️ **Disclaimer**: Educational tool only. Not a medical diagnosis.
Always consult a qualified healthcare professional.
