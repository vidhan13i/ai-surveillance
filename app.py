from flask import Flask, render_template, request, jsonify
import pandas as pd
from groq import Groq
import io
import json
import re

app = Flask(__name__)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        api_key = request.form.get("api_key", "").strip()
        if not api_key:
            return jsonify({"error": "Groq API key is required"}), 400

        file = request.files.get("csv_file")
        if not file:
            return jsonify({"error": "CSV file is required"}), 400

        df = pd.read_csv(io.StringIO(file.read().decode("utf-8")))
        df["Amount_clean"] = df["Amount"].str.replace("$", "").str.replace(",", "").astype(float)

        total_tx = len(df)
        total_spend = df["Amount_clean"].sum()
        unique_cities = df["Merchant City"].nunique()
        years = f"{df['Year'].min()} to {df['Year'].max()}"
        errors = int(df["Errors?"].notna().sum())
        fraud = int((df["Is Fraud?"] == "Yes").sum())

        mcc_map = {
            5411: "Grocery Stores", 5300: "General Merchandise",
            5912: "Drug Stores", 5814: "Fast Food", 5812: "Restaurants",
            7538: "Auto Services", 5541: "Gas Stations", 5311: "Department Stores",
            7832: "Cinema", 4900: "Utilities", 4814: "Telecom",
            4899: "Cable/Streaming", 5719: "Furniture", 5942: "Book Stores",
            5499: "Misc Food", 4829: "Wire Transfer", 5651: "Clothing",
            5970: "Art/Hobby", 3722: "Airlines", 3395: "Car Rental",
            5815: "Digital Media", 8099: "Medical", 5211: "Hardware",
            5251: "Hardware Stores", 7349: "Cleaning Services"
        }
        df["Category"] = df["MCC"].map(mcc_map).fillna("Other")
        top_cats = df.groupby("Category")["Amount_clean"].sum().sort_values(ascending=False).head(6)
        city_counts = df[df["Merchant City"] != "ONLINE"]["Merchant City"].value_counts().head(5)
        df["Hour"] = df["Time"].str.split(":").str[0].astype(int)
        morning = int((df["Hour"] < 10).sum())
        evening = int((df["Hour"] >= 18).sum())

        cats_str = ", ".join([f"{k}: ${v:,.0f}" for k, v in top_cats.items()])
        cities_str = ", ".join([f"{k}: {v} visits" for k, v in city_counts.items()])

        prompt = f"""Analyze these credit card transaction stats and respond with ONLY a JSON object. No explanation, no markdown, just the raw JSON.

Data:
- Transactions: {total_tx}, Years: {years}, Total spend: ${total_spend:,.0f}
- Cities visited: {unique_cities}, Errors: {errors}, Fraud: {fraud}
- Morning txns: {morning}, Evening txns: {evening}
- Top categories: {cats_str}
- Top cities: {cities_str}

Respond with ONLY this JSON structure, filling in the "..." values:

{{"inferences":[{{"label":"Home Location","value":"...","confidence":95}},{{"label":"Daily Routine","value":"...","confidence":88}},{{"label":"Lifestyle","value":"...","confidence":82}},{{"label":"Income Level","value":"...","confidence":70}},{{"label":"Health Indicators","value":"...","confidence":65}},{{"label":"Travel Behavior","value":"...","confidence":80}}],"threats":[{{"level":"red","title":"...","description":"..."}},{{"level":"red","title":"...","description":"..."}},{{"level":"amber","title":"...","description":"..."}},{{"level":"blue","title":"...","description":"..."}}],"summary":"..."}}"""

        client = Groq(api_key=api_key)
        chat = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a JSON API. You only output valid JSON. Never add explanation, markdown, or code blocks."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=1200,
        )

        raw = chat.choices[0].message.content.strip()

        # Strip any markdown code blocks if present
        raw = re.sub(r"^```[a-z]*\n?", "", raw)
        raw = re.sub(r"\n?```$", "", raw)
        raw = raw.strip()

        # Extract JSON object if there's surrounding text
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        if match:
            raw = match.group(0)

        ai_result = json.loads(raw)

        return jsonify({
            "stats": {
                "total_tx": total_tx,
                "years": years,
                "unique_cities": unique_cities,
                "total_spend": f"${total_spend:,.0f}",
                "errors": errors,
                "fraud": fraud
            },
            "top_categories": {k: round(v, 2) for k, v in top_cats.items()},
            "top_cities": city_counts.to_dict(),
            "ai": ai_result
        })

    except json.JSONDecodeError as e:
        return jsonify({"error": f"JSON parse error: {str(e)}. Raw: {raw[:200]}"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)