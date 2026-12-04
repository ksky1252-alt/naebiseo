# 메인 파이썬
from datetime import datetime
import os
from pathlib import Path
import re

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import httpx
from pydantic import BaseModel

ENV_PATH = Path(__file__).with_name(".env")


def _supabase_config() -> tuple[str, str]:
    load_dotenv(ENV_PATH, override=True)
    url = (os.getenv("SUPABASE_URL") or os.getenv("SUPABASE_URl") or "").strip().rstrip("/")
    key = (
        os.getenv("SUPABASE_KEY")
        or os.getenv("SUPABASE_PUBLISHABLE_KEY")
        or os.getenv("SUPABASE_ANON_KEY")
        or ""
    ).strip()
    return url, key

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
    "영국": "런던",
}

CITY_TO_COUNTRY = {
    "서울": ("서울은", "대한민국"),
    "워싱턴": ("워싱턴 D.C.는", "미국"),
    "워싱턴 D.C.": ("워싱턴 D.C.는", "미국"),
    "워싱턴DC": ("워싱턴 D.C.는", "미국"),
    "도쿄": ("도쿄는", "일본"),
    "베이징": ("베이징은", "중국"),
    "런던": ("런던은", "영국"),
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

CURRENCIES = {
    "한국": "원",
    "대한민국": "원",
    "미국": "달러",
    "일본": "엔",
    "중국": "위안",
    "영국": "파운드",
}

_QUESTION_TAIL = (
    r"(?:\s*(?:가|는|은|이))?\s*"
    r"(?:(?:어디|뭐|무엇)(?:야|예요|에요|이예요|인가요|입니까|죠|지요|인지)|"
    r"뭔가요|뭔가)?"
    r"\s*(?:알려\s*(?:줘|주세요))?"
    r"\s*[?!.]*"
)

# 수도 질문
CAPITAL_QUESTION = re.compile(
    r"(대한민국|한국|미국|일본|중국|영국|서울|워싱턴(?:\s*D\.?C\.?)?|도쿄|베이징|런던)"
    r"(?:\s*의)?\s*수도"
    + _QUESTION_TAIL
)

# 행성 질문
PLANET_QUESTION = re.compile(
    r"(수성|금성|지구|화성|목성|토성|천왕성|해왕성)"
    r"\s*(?:은|는)?\s*"
    r"몇\s*번째\s*행성"
    r"(?:이야|이에요|예요|인가요|입니까|이죠|이어요|인지)?"
    r"\s*(?:알려\s*(?:줘|주세요))?"
    r"\s*[?!.]*"
)

# 화폐단위 질문
CURRENCY_QUESTION = re.compile(
    r"(대한민국|한국|미국|일본|중국|영국)(?:\s*의)?\s*"
    r"화폐\s*단위"
    + _QUESTION_TAIL
)

class Question(BaseModel):
    question: str


class LoginRequest(BaseModel):
    email: str
    password: str


def _supabase_error_message(payload: dict) -> str:
    message = str(
        payload.get("error_description")
        or payload.get("msg")
        or payload.get("message")
        or payload.get("error")
        or ""
    ).lower()
    if "invalid login credentials" in message:
        return "이메일 또는 비밀번호가 올바르지 않습니다."
    if "email not confirmed" in message:
        return "이메일 인증이 완료되지 않아 로그인할 수 없습니다."
    if "banned" in message:
        return "차단된 계정으로 로그인할 수 없습니다."
    return "로그인에 실패했습니다. 아이디와 비밀번호를 확인해 주세요."


@app.post("/login")
async def login(data: LoginRequest):
    email = data.email.strip()
    if not email or not data.password:
        raise HTTPException(status_code=400, detail="이메일과 비밀번호를 입력해 주세요.")


    # 프론트에서 넘어온 이메일과 진입시간을 작성하는 로그
    entered_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[LOGIN] email={email}, entered_at={entered_at}")
    supabase_url, supabase_key = _supabase_config()
    if not supabase_url or not supabase_key:
        raise HTTPException(status_code=500, detail="Supabase 설정이 누락되었습니다.")

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{supabase_url}/auth/v1/token",
                params={"grant_type": "password"},
                headers={
                    "apikey": supabase_key,
                    "Content-Type": "application/json",
                },
                json={"email": email, "password": data.password},
            )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail="Supabase 인증 서버에 연결할 수 없습니다.",
        ) from exc

    try:
        payload = response.json()
    except ValueError:
        payload = {}

    if (
        response.status_code != 200
        or not isinstance(payload, dict)
        or not payload.get("access_token")
        or not isinstance(payload.get("user"), dict)
    ):
        raise HTTPException(
            status_code=401,
            detail=_supabase_error_message(payload if isinstance(payload, dict) else {}),
        )

    user = payload["user"]
    return {
        "ok": True,
        "access_token": payload["access_token"],
        "user": {
            "id": user.get("id"),
            "email": user.get("email"),
        },
    }


@app.post("/chat")
def chat(data: Question):
    question = data.question.strip()

    # 1. 수도 질문
    match = CAPITAL_QUESTION.fullmatch(question)
    if match:
        target = re.sub(r"\s+", " ", match.group(1)).strip()
        if target in CAPITALS:
            return {"answer": f"{CAPITALS[target]}입니다."}
        normalized = re.sub(r"[\s.]+", "", target)
        city_info = CITY_TO_COUNTRY.get(target) or CITY_TO_COUNTRY.get(normalized)
        if city_info:
            city_subject, country = city_info
            return {"answer": f"{city_subject} {country}의 수도입니다."}

    # 2. 행성 질문
    match = PLANET_QUESTION.fullmatch(question)
    if match:
        planet = match.group(1)
        return {"answer": f"{PLANETS[planet]} 행성입니다."}

    # 3. 화폐단위 질문
    match = CURRENCY_QUESTION.fullmatch(question)
    if match:
        country = match.group(1)
        return {"answer": f"{CURRENCIES[country]}입니다."}

    return {"answer": "해당 정보가 없습니다."}
