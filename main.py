import pandas as pd
import requests
from bs4 import BeautifulSoup
import ollama
import json

def get_website_text(url):
    try:
        res = requests.get(url, timeout=5)
        soup = BeautifulSoup(res.text, "html.parser")
        return soup.get_text()[:2000]
    except:
        return ""

def generate_message(company, website_text, linkedin):
    prompt = f"""You must return ONLY valid JSON, nothing else. No extra text before or after.

{{
  "linkedin_message": "Write a personalized LinkedIn message for contacting this company",
  "email": "Write a personalized email subject line for this company"
}}

Company: {company}
Website Info: {website_text}
LinkedIn URL: {linkedin}

Generate personalized outreach messages. Return ONLY the JSON object with both fields filled."""

    response = ollama.chat(
        model="llama3",
        messages=[{"role": "user", "content": prompt}]
    )

    return response['message']['content']

df = pd.read_excel("companies.xlsx")

linkedin_msgs = []
emails = []

for _, row in df.iterrows():
    company = row["Company Name"]
    website = row["Website"]
    linkedin = row["LinkedIn"]

    print(f"\n{'='*50}")
    print(f"Processing {company}...")
    print(f"{'='*50}")

    text = get_website_text(website)
    output = generate_message(company, text, linkedin)
    
    print(f"RAW RESPONSE:\n{output}\n")

    linkedin_msg = "Error"
    email_msg = "Error"
    
    try:
        # Try to extract JSON from response (model might add extra text)
        json_str = output
        if "```json" in output:
            json_str = output.split("```json")[1].split("```")[0]
        elif "```" in output:
            json_str = output.split("```")[1].split("```")[0]
        
        result = json.loads(json_str)
        
        # Ensure both fields exist
        linkedin_msg = result.get("linkedin_message", "Error - missing field")
        email_msg = result.get("email", "Error - missing field")
        
        print(f"✓ LinkedIn: {linkedin_msg[:50]}...")
        print(f"✓ Email: {email_msg[:50]}...")
        
    except json.JSONDecodeError as e:
        print(f"✗ JSON Parse Error: {e}")
        print(f"Attempted to parse: {output[:100]}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    linkedin_msgs.append(linkedin_msg)
    emails.append(email_msg)

df["LinkedIn Message"] = linkedin_msgs
df["Email"] = emails

df.to_excel("output.xlsx", index=False)

print("\n" + "="*50)
print("✓ Done! Results saved to output.xlsx")
print(f"Total rows processed: {len(df)}")
print("="*50)