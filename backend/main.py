# 메인 파이썬
import re

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)

CAPITALS = {
"한국": "서울",
"대한민국": "서울",
"미국": "워싱턴 D.C.",
"일본": "도쿄",
"중국": "베이징",
}

PLANETS = {
"수성": "1번째",
"금성": "2번째",
"지구": "3번째",
"화성": "4번째",
"목성": "5번째",
"토성": "6번째",
"천왕성": "7번째",
"해왕성": "8번째",
}
# '한국 수도는 어디야?'와 같은 짧은 질문 형식만 받습니다.
CAPITAL_QUESTION = re.compile(
r"(대한민국|한국|미국|일본|중국)(?:\s*의)?\s*수도"
r"(?:\s*[는가])?\s*(?:어디(?:야|예요|인가요|입니까|인지\s*알려\s*줘)?|"
r"뭐(?:야|예요|죠)?|알려\s*줘)?\s*[?!.]*"
)
# '수성은 어디야?'와 같은 짧은 질문 형식만 받습니다.
PLANET_QUESTION = re.compile(
r"(수성|금성|지구|화성|목성|토성|천왕성|해왕성)(?:\s*는|은)?\s*(?:어디(?:야|예요|인가요|입니까|인지\s*알려\s*줘)?|"
r"뭐(?:야|예요|죠)?|알려\s*줘)?\s*[?!.]*"
)

class Question(BaseModel):
    question: str


@app.post("/chat")
def chat(data: Question):
    match = PLANET_QUESTION.fullmatch(data.question.strip())
    if match:
        country = match.group(1)
        return {"answer": f"{PLANETS[country]}입니다."}

    return {"answer": "해당 정보가 없습니다."}