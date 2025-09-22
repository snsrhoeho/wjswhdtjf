from openai import OpenAI
from dotenv import load_dotenv
import os

# 🔑 .env 파일 로드
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=api_key)

# 프롬프트 설정
base_prompt = "너는 유치원 아이와 대화하는 한국어 AI 선생님이야."

def run_prompt(user_input):
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": base_prompt},
            {"role": "user", "content": user_input}
        ]
    )
    return response.choices[0].message.content

if __name__ == "__main__":
    print("프롬프트 튜닝 시작!")

    while True:
        user_text = input("\n👦 아이 입력(quit 입력시 종료): ")

        if user_text.lower() == "quit":
            print("프롬프트 튜닝 종료!")
            break

        reply = run_prompt(user_text)
        print(f" AI: {reply}")
