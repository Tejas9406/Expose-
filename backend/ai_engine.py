import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
client = Groq(api_key=GROQ_API_KEY)

def analyze_issue_with_ai(text: str):
    """
    Passes the news summary to Groq (Llama-3) to extract structured problem points.
    """
    prompt = f"""
    You are an AI analyst for a public grievance platform in India.
    Analyze the following news text and extract the core public issue.
    Provide the response STRICTLY as a valid JSON object with the following keys:
    - "core_topic": (string) A 1-3 word category like "Water Scarcity", "Potholes", "Crime".
    - "problem_rate": (integer 0-100) How severe or widespread is this problem based on the text. 100 being catastrophic, 0 being negligible.
    - "ai_reasoning": (string) Briefly explain why you gave this problem_rate score based on facts in the text.
    - "confidence_score": (integer 0-100) How confident are you that this is a factual public issue and not an opinion? 100 means highly factual based on sources.
    - "government_body": (string) Which specific government department (e.g. PWD, Municipal Corporation, Police) is responsible for fixing this?
    - "specific_location": (string) Extracted area, taluka, or district if mentioned. Else "Unknown".
    - "ai_suggested_solution": (string) A brief 1-sentence recommendation for the local government.
    
    News Text:
    {text}
    """
    
    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant that outputs only JSON."
                },
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            model="llama-3.3-70b-versatile",
            response_format={"type": "json_object"}
        )
        
        raw_text = chat_completion.choices[0].message.content
        data = json.loads(raw_text)
        return data
    except Exception as e:
        print(f"AI Analysis Failed: {e}")
        return None

if __name__ == "__main__":
    test_text = "Residents of Karvir taluka in Kolhapur have been facing severe drinking water shortage for 5 days due to pipeline bursting."
    print("Testing Groq...")
    res = analyze_issue_with_ai(test_text)
    print(res)
