# 내 저장함 (Saved Vault)

인스타그램·스레드 저장 게시물을 카테고리별로 정리하고 검색·완료·마감/삭제 관리하는 웹 앱.

- `index.html` 단일 페이지 프론트엔드 (상태는 localStorage)
- `app.py` 선택적 Flask 백엔드 (`/api/fetch-meta`, `/api/check-links`)
- `seed_items.js` 초기 데이터 (`window.__SEED_ITEMS__`). 개인 저장 목록이라 저장소에는 올리지 않습니다(.gitignore). `seed_items.example.js`를 복사해 사용하세요.

## 실행
정적 서버만으로 동작합니다: `python3 -m http.server 8000` → http://localhost:8000
메타 불러오기·원본 확인(`api/*`)은 `pip install flask requests` 후 `app.py`가 필요합니다. 없어도 나머지 기능은 정상 동작합니다.
