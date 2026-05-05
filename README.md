# AI Financial Surveillance Demo

Shows how AI reveals personal information from credit card transactions.

## Setup (3 steps)

### 1. Install Python packages
```
pip install -r requirements.txt
```

### 2. Run the app
```
python app.py
```

### 3. Open browser
```
http://localhost:5000
```

## Usage
1. Get a free Gemini API key from https://aistudio.google.com
2. Paste your API key in the app
3. Upload the CSV file (User0_credit_card_transactions.csv)
4. Click Analyze — Gemini builds a full surveillance profile

## CSV Format Required
Your CSV must have these columns:
- Year, Month, Day, Time
- Amount (e.g. $134.09)
- Merchant City, Merchant State
- MCC (merchant category code)
- Errors?
- Is Fraud?
