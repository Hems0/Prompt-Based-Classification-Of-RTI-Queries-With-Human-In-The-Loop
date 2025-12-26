import pandas as pd
import random

def generate_data():
    data = []
    
    # Education samples
    education_queries = [
        "How do I apply for the new scholarship program?",
        "When are the board exam results declared?",
        "Is there any funding for phd research?",
        "What is the syllabus for class 10 mathematics?",
        "Where can I find the list of government colleges?",
        "My school is not providing mid-day meals properly.",
        "How to get admission in kendriya vidyalaya?",
        "Are there any free online courses for teachers?",
        "Complaint regarding lack of teachers in primary school.",
        "Scholarship application status check.",
        "When will schools reopen after summer break?",
        "Fee structure for engineering colleges.",
        "Right to Education act details.",
        "How to correct name in mark sheet?",
        "University entrance exam dates.",
        "Vocational training centers near me.",
        "Girl child education schemes.",
        "Library facilities in government schools.",
        "Teacher transfer policy.",
        "Student loan application process."
    ]
    
    # Healthcare samples
    healthcare_queries = [
        "Where can I get free vaccination for my child?",
        "Hospital staff was rude and denied treatment.",
        "Availability of beds in the district hospital.",
        "How to apply for health insurance card?",
        "Medicine shortage in the local dispensary.",
        "Ambulance service number for emergency.",
        "Doctor not available during duty hours.",
        "Cost of MRI scan in government hospital.",
        "Maternity benefits scheme details.",
        "Report sanitation issue in hospital ward.",
        "Blood bank contact details.",
        "Free eye checkup camp schedule.",
        "Mental health counseling centers.",
        "Dengue prevention measures in my area.",
        "Covid-19 booster dose availability.",
        "Complaint against private hospital overcharging.",
        "Jan Aushadhi Kendra location.",
        "Disability certificate application process.",
        "Health checkup for senior citizens.",
        "Water borne diseases reporting."
    ]
    
    # Infrastructure samples
    infrastructure_queries = [
        "The road in front of my house is full of potholes.",
        "Street lights are not working in sector 4.",
        "Water supply is irregular for the past week.",
        "Garbage is not being collected regularly.",
        "Drainage pipe is blocked and overflowing.",
        "Request for speed breaker near school.",
        "Public park is not maintained properly.",
        "Illegal construction in the neighborhood.",
        "Bridge repair work is delayed.",
        "Metro station construction timeline.",
        "Bus shelter needs repair.",
        "Traffic signal not working at the junction.",
        "Pipeline leakage wasting water.",
        "Sidewalk is encroached by vendors.",
        "No parking space in the market area.",
        "Building collapse risk reporting.",
        "Electricity fluctuations damaging appliances.",
        "Request for new water connection.",
        "Sewage smell in the residential area.",
        "Road widening project status."
    ]
    
    # Generate 500 samples with some variation
    categories = {
        "Education": education_queries,
        "Healthcare": healthcare_queries,
        "Infrastructure": infrastructure_queries
    }
    
    for _ in range(167): # Approx 500 total (3 * 167 = 501)
        for cat, queries in categories.items():
            query = random.choice(queries)
            # Add some random noise or variations if needed, but for now simple repetition with shuffle is okay for basic TF-IDF
            # To make it slightly better, we could have a larger base list. 
            # For this prototype, we'll stick to the base list but maybe add some generic prefixes/suffixes to ensure uniqueness if needed,
            # but TF-IDF handles duplicates fine (just reinforces weights).
            # Let's just append.
            data.append({
                "query_text": query,
                "category": cat,
                "source": "synthetic"
            })
            
    df = pd.DataFrame(data)
    # Shuffle
    df = df.sample(frac=1).reset_index(drop=True)
    
    # Save
    df.to_csv("dataset.csv", index=False)
    print(f"Generated {len(df)} samples in dataset.csv")

if __name__ == "__main__":
    generate_data()
