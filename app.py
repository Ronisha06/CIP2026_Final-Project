"""
Symptom & Disease Pattern Explorer
Code in Place 2026 - Final Project
Author: Ro

A Flask web app that takes user-entered symptoms, matches them against
a curated disease database, ranks results by likelihood, and enriches
each result with data from the NIH Clinical Tables API.
"""

from flask import Flask, render_template, request, jsonify
import requests
import json

app = Flask(__name__)

# ─────────────────────────────────────────────
# DATA LAYER — Disease & Symptom Knowledge Base
# ─────────────────────────────────────────────

class Disease:
    """Represents a disease with its associated symptoms and metadata."""

    def __init__(self, name, symptoms, category, description, see_doctor):
        self.name = name
        self.symptoms = symptoms          # list of symptom strings
        self.category = category          # e.g. "Respiratory", "Viral"
        self.description = description    # short plain-English summary
        self.see_doctor = see_doctor      # urgency: "routine" | "soon" | "urgent"

    def match_score(self, entered_symptoms):
        """
        Returns a match score (0.0 to 1.0) based on how many of the
        entered symptoms appear in this disease's symptom list.
        Partial string matching is used so 'headache' matches 'severe headache'.
        """
        if not entered_symptoms:
            return 0.0

        matches = 0
        for entered in entered_symptoms:
            entered_lower = entered.strip().lower()
            for known in self.symptoms:
                if entered_lower in known.lower() or known.lower() in entered_lower:
                    matches += 1
                    break  # count each entered symptom only once

        return matches / len(entered_symptoms)

    def matched_symptoms(self, entered_symptoms):
        """Returns which entered symptoms matched this disease."""
        matched = []
        for entered in entered_symptoms:
            entered_lower = entered.strip().lower()
            for known in self.symptoms:
                if entered_lower in known.lower() or known.lower() in entered_lower:
                    matched.append(entered)
                    break
        return matched

    def to_dict(self, entered_symptoms):
        score = self.match_score(entered_symptoms)
        return {
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "see_doctor": self.see_doctor,
            "score": round(score * 100),
            "matched": self.matched_symptoms(entered_symptoms),
            "all_symptoms": self.symptoms,
        }


# ── The Knowledge Base ──────────────────────────────────────────────────────
DISEASE_DB = [
    Disease(
        name="Common Cold",
        symptoms=["runny nose", "sneezing", "sore throat", "mild fever", "cough",
                  "congestion", "headache", "mild fatigue", "watery eyes"],
        category="Respiratory / Viral",
        description="A mild viral infection of the upper respiratory tract, usually caused by rhinoviruses. Self-limiting; typically resolves within 7–10 days.",
        see_doctor="routine"
    ),
    Disease(
        name="Influenza (Flu)",
        symptoms=["high fever", "chills", "body aches", "muscle pain", "severe fatigue",
                  "headache", "dry cough", "sore throat", "runny nose", "vomiting", "diarrhoea"],
        category="Respiratory / Viral",
        description="A contagious respiratory illness caused by influenza viruses. Distinguished from a cold by sudden onset and more severe systemic symptoms.",
        see_doctor="soon"
    ),
    Disease(
        name="COVID-19",
        symptoms=["fever", "dry cough", "fatigue", "loss of taste", "loss of smell",
                  "shortness of breath", "body aches", "headache", "sore throat",
                  "diarrhoea", "chest pain", "difficulty breathing"],
        category="Respiratory / Viral",
        description="Caused by SARS-CoV-2. Ranges from mild upper respiratory illness to severe pneumonia. Loss of taste/smell is a distinguishing feature.",
        see_doctor="soon"
    ),
    Disease(
        name="Strep Throat",
        symptoms=["severe sore throat", "pain swallowing", "fever", "swollen lymph nodes",
                  "red tonsils", "white patches throat", "headache", "stomach pain", "nausea"],
        category="Bacterial Infection",
        description="Bacterial infection of the throat caused by Group A Streptococcus. Requires antibiotic treatment to prevent complications like rheumatic fever.",
        see_doctor="soon"
    ),
    Disease(
        name="Migraine",
        symptoms=["severe headache", "throbbing pain", "nausea", "vomiting",
                  "light sensitivity", "sound sensitivity", "visual aura", "dizziness",
                  "neck stiffness"],
        category="Neurological",
        description="A neurological condition causing intense, debilitating headaches often accompanied by sensory disturbances. Attacks can last 4–72 hours.",
        see_doctor="routine"
    ),
    Disease(
        name="Gastroenteritis (Stomach Flu)",
        symptoms=["nausea", "vomiting", "diarrhoea", "stomach cramps", "abdominal pain",
                  "fever", "muscle aches", "loss of appetite", "dehydration"],
        category="Gastrointestinal / Viral",
        description="Inflammation of the stomach and intestines, usually from a viral or bacterial infection. Oral rehydration is the key treatment.",
        see_doctor="routine"
    ),
    Disease(
        name="Urinary Tract Infection (UTI)",
        symptoms=["burning urination", "frequent urination", "cloudy urine", "blood in urine",
                  "pelvic pain", "strong urine odour", "lower abdominal pain", "fever",
                  "back pain"],
        category="Urological / Bacterial",
        description="Infection in any part of the urinary system. More common in women. Requires antibiotic treatment; untreated UTIs can progress to kidney infections.",
        see_doctor="soon"
    ),
    Disease(
        name="Asthma",
        symptoms=["shortness of breath", "wheezing", "chest tightness", "coughing",
                  "difficulty breathing", "breathlessness at night", "cough after exercise"],
        category="Respiratory / Chronic",
        description="A chronic condition where airways become inflamed and narrowed, causing recurrent episodes of breathlessness and wheezing. Managed with inhalers.",
        see_doctor="soon"
    ),
    Disease(
        name="Allergic Rhinitis (Hay Fever)",
        symptoms=["sneezing", "runny nose", "itchy eyes", "watery eyes", "nasal congestion",
                  "itchy nose", "itchy throat", "postnasal drip", "fatigue"],
        category="Allergy / Immunological",
        description="An allergic response causing cold-like symptoms triggered by pollen, dust mites, pet dander, or mould. Seasonal or year-round.",
        see_doctor="routine"
    ),
    Disease(
        name="Type 2 Diabetes",
        symptoms=["increased thirst", "frequent urination", "fatigue", "blurred vision",
                  "slow healing wounds", "frequent infections", "tingling hands feet",
                  "unexplained weight loss", "darkened skin"],
        category="Metabolic / Endocrine",
        description="A chronic condition affecting how the body processes blood sugar. Often develops gradually and can be managed with lifestyle changes and medication.",
        see_doctor="soon"
    ),
    Disease(
        name="Hypertension (High Blood Pressure)",
        symptoms=["headache", "dizziness", "blurred vision", "chest pain",
                  "shortness of breath", "nosebleed", "flushing", "fatigue"],
        category="Cardiovascular",
        description="Persistently elevated blood pressure that strains the heart and blood vessels. Often asymptomatic ('the silent killer') until severe.",
        see_doctor="soon"
    ),
    Disease(
        name="Anxiety Disorder",
        symptoms=["excessive worry", "restlessness", "fatigue", "difficulty concentrating",
                  "irritability", "muscle tension", "sleep problems", "racing heart",
                  "sweating", "shortness of breath", "chest tightness"],
        category="Mental Health",
        description="A group of conditions characterised by persistent, excessive fear or worry that interferes with daily life. Highly treatable with therapy and medication.",
        see_doctor="routine"
    ),
    Disease(
        name="Pneumonia",
        symptoms=["cough with phlegm", "fever", "chills", "shortness of breath",
                  "chest pain", "fatigue", "nausea", "vomiting", "rapid breathing",
                  "sweating", "confusion"],
        category="Respiratory / Infection",
        description="Infection that inflames air sacs in one or both lungs, which may fill with fluid. Can be bacterial, viral, or fungal. Severity varies widely.",
        see_doctor="urgent"
    ),
    Disease(
        name="Dengue Fever",
        symptoms=["high fever", "severe headache", "pain behind eyes", "joint pain",
                  "muscle pain", "rash", "mild bleeding", "nausea", "vomiting", "fatigue"],
        category="Tropical / Viral",
        description="A mosquito-borne viral disease prevalent in tropical regions including India. Severe cases (dengue haemorrhagic fever) require hospitalisation.",
        see_doctor="urgent"
    ),
    Disease(
        name="Typhoid Fever",
        symptoms=["prolonged fever", "abdominal pain", "headache", "loss of appetite",
                  "constipation", "diarrhoea", "rash", "weakness", "fatigue", "chills"],
        category="Bacterial Infection",
        description="A systemic bacterial infection caused by Salmonella typhi, spread through contaminated food and water. Common in South Asia. Requires antibiotics.",
        see_doctor="urgent"
    ),
    Disease(
        name="Iron-Deficiency Anaemia",
        symptoms=["fatigue", "weakness", "pale skin", "shortness of breath",
                  "dizziness", "cold hands feet", "brittle nails", "headache",
                  "chest pain", "rapid heartbeat"],
        category="Haematological",
        description="The most common type of anaemia, caused by insufficient iron to produce haemoglobin. Treatable with iron supplementation and dietary changes.",
        see_doctor="routine"
    ),
]


# ─────────────────────────────────────────────
# NIH API INTEGRATION
# ─────────────────────────────────────────────

NIH_API_BASE = "https://clinicaltables.nlm.nih.gov/api/conditions/v3/search"

def fetch_nih_condition(disease_name):
    """
    Queries the NIH Clinical Tables API for a disease name.
    Returns a dict with ICD-10 code and info links, or empty dict on failure.
    """
    try:
        params = {
            "terms": disease_name,
            "maxList": 1,
            "ef": "icd10cm_codes,info_link_data",
        }
        response = requests.get(NIH_API_BASE, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()

        # NIH API returns: [total, codes, extra_fields_dict, display_names]
        if data and data[0] > 0 and data[2]:
            extra = data[2]
            icd_codes = extra.get("icd10cm_codes", [[]])[0] or []
            info_links = extra.get("info_link_data", [[]])[0] or []

            return {
                "icd10": icd_codes[0].replace("?", "") if icd_codes else None,
                "info_url": info_links[0][0] if info_links else None,
                "info_title": info_links[0][1] if info_links else None,
            }
    except Exception:
        pass  # Gracefully degrade if API is unavailable

    return {}


# ─────────────────────────────────────────────
# MATCHING ENGINE
# ─────────────────────────────────────────────

def find_matches(entered_symptoms, top_n=5):
    """
    Scores all diseases against entered symptoms, returns top N matches
    with NIH enrichment data. Only returns diseases with score > 0.
    """
    results = []
    for disease in DISEASE_DB:
        score = disease.match_score(entered_symptoms)
        if score > 0:
            result = disease.to_dict(entered_symptoms)
            nih_data = fetch_nih_condition(disease.name)
            result.update(nih_data)
            results.append(result)

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_n]


# ─────────────────────────────────────────────
# FLASK ROUTES
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyse", methods=["POST"])
def analyse():
    """
    Receives a JSON list of symptoms, runs the matching engine,
    and returns ranked results as JSON.
    """
    data = request.get_json()
    symptoms = data.get("symptoms", [])

    if not symptoms:
        return jsonify({"error": "No symptoms provided."}), 400

    matches = find_matches(symptoms)

    if not matches:
        return jsonify({"results": [], "message": "No conditions matched your symptoms."})

    return jsonify({"results": matches, "symptom_count": len(symptoms)})


@app.route("/autocomplete")
def autocomplete():
    """
    Proxies the NIH Clinical Tables API for symptom autocomplete.
    Returns a flat list of condition name suggestions.
    """
    query = request.args.get("q", "")
    if not query:
        return jsonify([])

    try:
        params = {"terms": query, "maxList": 8}
        response = requests.get(NIH_API_BASE, params=params, timeout=4)
        response.raise_for_status()
        data = response.json()
        suggestions = data[3] if data and len(data) > 3 else []
        return jsonify(suggestions)
    except Exception:
        return jsonify([])


if __name__ == "__main__":
    print("Starting Symptom & Disease Pattern Explorer...")
    print("Open your browser at http://127.0.0.1:5000")
    app.run(debug=True)
