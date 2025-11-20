
# 1) Python 3.11 이미지 사용
FROM python:3.11-slim

# 2) 작업 폴더 설정
WORKDIR /app

# 3) 프로젝트 파일 복사
COPY . /app

# 4) 필요한 패키지 설치
RUN pip install --no-cache-dir -r requirements.txt

# 5) 환경변수 설정 (Uvicorn 실행)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
