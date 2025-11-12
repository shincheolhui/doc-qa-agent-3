# 📘 Doc-QA-Agent-3  
**Gradio 기반 문서 업로드 → 청킹 → 임베딩 → FAISS 인덱스 → 검색**

---

## 🧭 프로젝트 개요

이 프로젝트는 PDF 문서를 업로드하면 다음 과정을 자동으로 수행합니다.

1. **PDF 업로드**
2. **텍스트 추출**  
   - PyMuPDF → pdfminer.six
3. **청킹 (LangChain Text Splitter)**
4. **임베딩 (OpenAI Embeddings)**
5. **FAISS 벡터 인덱스 생성 및 저장**
6. **Gradio UI에서 문서/벡터DB 관리 및 검색**

---

## 🏗️ 폴더 구조

```text
C:\Users\clush\ai-agent-hackathon\doc-qa-agent-3
│  app.py                   # Gradio UI (메인 실행)
│  ingest.py                # 업로드 → 임베딩 생성 파이프라인
│  storage_manager.py       # 문서 메타데이터 관리
│  embeddings_provider.py   # OpenAI 임베딩 공급자
│  pdf_text.py              # PDF 텍스트 추출
│  config.py                # 환경 설정
│  requirements.txt         # 의존 패키지 목록
│  .env.example             # 환경변수 예시
│  .gitignore               # 저장소 제외 설정
│
└─storage/                  # 내부 데이터 저장소
    ├─docs/                 # 업로드된 원본 PDF
    ├─indexes/              # FAISS 인덱스 저장 폴더
    └─metadata.json         # 문서 메타데이터 (자동 생성)
```

---

## 🧩 Python 환경 설정

### 1️⃣ 가상환경 생성

```powershell
cd doc-qa-agent-3

# Python 3.11 기준
py -3.11 -m venv .venv
```

### 2️⃣ PowerShell에서 가상환경 활성화 시 오류 해결

PowerShell에서 아래와 같은 오류가 발생할 수 있습니다.

> `이 시스템에서 스크립트를 실행할 수 없으므로 ... Activate.ps1 파일을 로드할 수 없습니다.`
> `PSSecurityException` / `about_Execution_Policies` 안내

이건 **PowerShell 실행 정책(Execution Policy)** 때문에 발생하는 보안 경고입니다.

#### ✅ 방법 A: 현재 PowerShell 세션에만 허용 (추천)

```powershell
# 1) 현재 세션에서만 스크립트 실행 허용
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# 2) 가상환경 활성화
.\.venv\Scripts\activate
```

* 이 창(PowerShell 세션)을 닫으면 원래 정책으로 돌아갑니다.
* 회사 보안 정책에 영향을 거의 주지 않는 가장 안전한 방법입니다.

#### ✅ 방법 B: 사용자 계정 전체에 허용 (자주 쓸 경우)

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned

# 이후부터는 바로
.\.venv\Scripts\activate
```

* 로컬에서 만든 스크립트(`.venv` 포함)는 실행 가능,
  인터넷에서 받은 서명 없는 스크립트는 계속 차단합니다.

#### 🔁 방법 C: PowerShell 정책 변경이 안 될 때 (대안)

회사 정책상 `Set-ExecutionPolicy`가 막힌 경우:

1. **CMD(명령 프롬프트) 사용**

   ```bat
   cd C:\Users\clush\ai-agent-hackathon\doc-qa-agent-3
   .venv\Scripts\activate.bat
   ```

2. **Git Bash 사용**

   ```bash
   cd /c/Users/clush/ai-agent-hackathon/doc-qa-agent-3
   source .venv/Scripts/activate
   ```

---

### 3️⃣ 패키지 설치

가상환경이 활성화된 상태에서:

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

> Windows 인코딩 문제 등으로 `UnicodeDecodeError`가 발생하면:
>
> ```powershell
> python -X utf8 -m pip install -r requirements.txt
> ```

---

## 🔑 환경 변수 설정 (.env)

루트 폴더(`doc-qa-agent-3`)에 `.env.example`를 복사해서 `.env` 파일을 만들고, 값을 채웁니다.

```ini
# OpenAI
OPENAI_API_KEY=sk-xxxxx
OPENAI_BASE_URL=              # (옵션) 내부 프록시/게이트웨이 주소
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

# Chunking
CHUNK_SIZE=1200
CHUNK_OVERLAP=150
```

> ⚠️ `OPENAI_API_KEY`는 절대 Git에 올라가면 안 됩니다.
> `TESSERACT_PATH`는 Tesseract 설치 경로에 맞게 수정하세요.

---

## 📦 .gitignore

> 원본 PDF, 인덱스, 환경변수 파일은 절대 깃에 올리지 않습니다.

```gitignore
# Python venv
.venv/

# Python cache
__pycache__/
*.py[cod]

# 환경변수
.env
.env.*

# 앱 데이터
storage/docs/
storage/indexes/
storage/metadata.json

# OS
.DS_Store
Thumbs.db
```

---

## ⚙️ SSH 및 GitHub 연결 (회사망 22번 차단 시 443포트 이용)

### 1️⃣ SSH 키 생성

```bash
ssh-keygen -t ed25519 -C "your_email@example.com"
```

### 2️⃣ 공개키 확인 및 GitHub 등록

```bash
cat ~/.ssh/id_ed25519.pub
```

출력된 내용을 GitHub → **Settings → SSH and GPG keys**에 등록합니다.

### 3️⃣ SSH 443포트 설정

`~/.ssh/config` 파일 생성 후 다음 내용 추가:

```text
Host github.com
  HostName ssh.github.com
  User git
  Port 443
```

### 4️⃣ 연결 테스트

```bash
ssh -T git@github.com
```

---

## 🧑‍💻 Git 사용자 정보 설정

```bash
git config --global user.name "your_name"
git config --global user.email "your_email@example.com"

git config --list
```

---

## 🚀 애플리케이션 실행

가상환경 활성화 후:

```powershell
python app.py
```

성공하면 콘솔에 예를 들어 다음과 같은 로그가 출력됩니다.

```text
Running on local URL:  http://127.0.0.1:7860
```

브라우저에서 [http://127.0.0.1:7860](http://127.0.0.1:7860) 접속.

---

## 🖥️ Gradio UI 사용 방법

### ① **업로드 & 인덱싱 탭**

* PDF 파일 선택 후 업로드
* 제목을 입력(선택)하고 “인덱스 생성” 클릭
* 내부적으로:

  * PyMuPDF → pdfminer.six
  * 청킹 후 OpenAI Embeddings로 임베딩
  * FAISS 인덱스로 생성 → `storage/indexes/<doc_id>/`에 저장
  * 메타데이터는 `storage/metadata.json`에 기록

### ② **문서/인덱스 관리 탭**

* 업로드된 문서 목록 확인 (`doc_id`, 파일명, 상태, 청킹 개수 등)
* `doc_id` 입력 후:

  * **재인덱싱(기존 doc_id 유지)**: 원본 PDF를 다시 읽어 인덱스만 새로 생성
  * **문서 + 인덱스 삭제**: `docs/`, `indexes/`, `metadata`에서 모두 제거

### ③ **간단 검색 탭**

* **검색 범위 선택**

  * “선택한 문서만” 혹은 “모든 문서”
* 질의어 입력 후 검색

  * FAISS `similarity_search_with_score` 사용
  * 결과:

    * `[similarity=0.xxx] p페이지번호 :: 내용 일부`
    * 검색어 하이라이트(굵게 표시)

---

## 📚 주요 코드 구성

| 파일명                      | 역할                                                     |
| ------------------------ | --------------------------------------------------------  |
| `app.py`                 | Gradio UI, 업로드/관리/검색 화면 및 이벤트 핸들러               |
| `ingest.py`              | 업로드된 PDF → 텍스트 → 청킹 → 임베딩 → FAISS 인덱스 생성       |
| `storage_manager.py`     | 문서 메타데이터(JSON) CRUD, 파일/인덱스 삭제 처리               |
| `embeddings_provider.py` | OpenAI Embeddings 클라이언트 생성 (향후 내부 LLM으로 교체 가능) |
| `pdf_text.py`            | PyMuPDF / pdfminer.six를 이용한 텍스트 추출 및 정규화          |
| `config.py`              | 디렉토리, 청킹 설정, OCR 설정, OpenAI 설정 등 공통 상수 정의     |

---

## 🧠 임베딩 & 검색 스택

| 기술                                       | 설명                             |
| ---------------------------------------- | ------------------------------ |
| **LangChain**                            | 문서 처리, 청킹, 임베딩, 벡터스토어 파이프라인    |
| **FAISS**                                | 로컬 벡터 DB (고속 유사도 검색)           |
| **OpenAI Embeddings**                    | `text-embedding-3-small` 모델 사용 |
| **Gradio**                               | 웹 UI 프레임워크                     |
| **PyMuPDF / pdfminer.six / pytesseract** | PDF 텍스트 추출 + OCR 폴백            |

---

## 🗂️ GitHub 최초 업로드

```bash
git init
git add .
git commit -m "init: doc-qa-agent-3"
git branch -M master
git remote add origin git@github.com:<username>/<repo>.git
git push -u origin master
```

---

## 💡 향후 확장 아이디어

* `metadata.json` → SQLite DB로 마이그레이션
* FastAPI 백엔드 추가 (Gradio와 분리)
* 검색 결과 + LLM을 이용한 자연어 Q&A API 제공
* 사내 LLM/Embeddings로 교체 (OpenAI 비의존 구조화)
* 문서 태그/폴더 개념 추가, 권한 관리

---

## 👨‍🔬 테스트 환경

* **OS**: Windows 11 Pro
* **Python**: 3.11
* **주요 라이브러리**: LangChain 1.0.4, LangGraph 1.0.2, FAISS 1.12.0, Gradio 5.49.1
* **Embeddings**: OpenAI `text-embedding-3-small`
