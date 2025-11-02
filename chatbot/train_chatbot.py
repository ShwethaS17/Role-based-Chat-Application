import json
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import os

# ===========================================
# 1. Load intents (make sure file name is correct)
# ===========================================
# Change this to your actual intents file:
with open("dataset/intents1.json") as f:   # ✅ updated file path
    data = json.load(f)

# ===========================================
# 2. Prepare training data
# ===========================================
X = []
y = []

for intent in data["intents"]:
    for pattern in intent["patterns"]:
        X.append(pattern)
        y.append(intent["tag"])

# ===========================================
# 3. Convert text to features
# ===========================================
vectorizer = TfidfVectorizer()
X_features = vectorizer.fit_transform(X)

# ===========================================
# 4. Train ML model
# ===========================================
model = LogisticRegression(max_iter=1000)
model.fit(X_features, y)

# ===========================================
# 5. Save vectorizer and model
# ===========================================
# (make sure 'model' folder exists)
if not os.path.exists("model"):
    os.makedirs("model")

with open("model/vectorizer.pkl", "wb") as f:
    pickle.dump(vectorizer, f)

with open("model/chatbot_model.pkl", "wb") as f:
    pickle.dump(model, f)

print("✅ Training complete. Model and vectorizer saved successfully!")
