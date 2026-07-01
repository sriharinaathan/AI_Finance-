import pandas as pd
import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from sklearn.preprocessing import LabelEncoder
import joblib
import nltk
nltk.download('stopwords')
print("Generating loan dataset...")
np.random.seed(42)
# Sample loan purposes with risk labels
purposes = [
    "I need a loan to start a small business selling handmade crafts",
    "Looking to consolidate my credit card debts into one payment",
    "Need funds urgently to pay medical bills for my family",
    "Want to invest in stocks and crypto with borrowed money",
    "Loan required for home renovation and kitchen remodeling",
    "Need money to buy a second car for daily commute",
    "Requesting loan for my child college education fees",
    "Need funds to cover gambling losses and personal expenses",
    "Looking for loan to expand my retail store business",
    "Loan for buying new equipment for my manufacturing unit",
    "Need personal loan for wedding expenses and celebrations",
    "Loan to pay off existing debts with no stable income",
    "Business expansion loan for my 5 year old profitable company",
    "Need emergency loan with no job and bad credit history",
    "Loan for purchasing commercial property for business use",
]

risk_labels = [
    "Low", "Medium", "Medium", "High", "Low",
    "Low", "Low", "High", "Low", "Low",
    "Medium", "High", "Low", "High", "Low",
]

# Generate 1500 samples
texts, labels = [], []
for i in range(1500):
    idx = np.random.randint(0, len(purposes))
    noise = np.random.choice([
        "stable income", "good credit score", "collateral available",
        "no credit history", "previous defaults", "urgent need",
        "long term employee", "owns property", ""
    ], p=[0.15, 0.15, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1])
    texts.append(purposes[idx] + " " + noise)
    labels.append(risk_labels[idx])

df = pd.DataFrame({"text": texts, "risk": labels})

# Encode labels
le = LabelEncoder()
df["risk_encoded"] = le.fit_transform(df["risk"])

print(f"Dataset size: {len(df)}")
print(f"Risk distribution:\n{df['risk'].value_counts()}")

# Train / test split
X_train, X_test, y_train, y_test = train_test_split(
    df["text"], df["risk_encoded"],
    test_size=0.2, random_state=42
)

# Build pipeline
pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(
        stop_words="english",
        max_features=1000,
        ngram_range=(1, 2)
    )),
    ("clf", RandomForestClassifier(
        n_estimators=200,
        max_depth=10,
        random_state=42
    ))
])
# Train
print("\nTraining AI model...")
pipeline.fit(X_train, y_train)
# Evaluate
y_pred = pipeline.predict(X_test)
print("\nClassification Report:")
print(classification_report(y_test, y_pred, target_names=le.classes_))
# Save model and encoder
joblib.dump(pipeline, "backend/models/loan_model.pkl")
joblib.dump(le, "backend/models/loan_encoder.pkl")
print("\nModel saved successfully!")
print("Files created: loan_model.pkl, loan_encoder.pkl")