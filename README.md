# 김태빈 · 로봇 소프트웨어 포트폴리오

경안고등학교 공동교육과정 「로봇 소프트웨어개발」 노션 기록을 바탕으로 만든 **독립 정적 웹사이트**입니다.
노션 없이 GitHub Pages에서 그대로 동작합니다.

- 홈: 대표 프로젝트 카드 · 사용 기술 · 전체 기록(분류 필터/검색) · 갤러리 미리보기
- `pages/` : 노션 하위 페이지 32개 (원래 순서, 1학기/2학기 구분, 이전/다음 이동)
- `gallery.html` : 모든 이미지 모음
- 이미지 클릭 시 확대 보기(키보드 ←/→/Esc, 모바일 스와이프, 원본 확대)
- 이미지 58장 WebP 변환 (33.3MB → 5.5MB, 원본 + 썸네일)
- 다크 모드, 모바일 반응형, 코드 하이라이트/복사/접기

## GitHub Pages 설정

저장소 **Settings → Pages → Build and deployment**에서
Source: `Deploy from a branch`, Branch: `main` / `/ (root)` 선택 후 저장.
주소: https://dpsej0129.github.io/gallery/

## 다시 빌드하기

노션에서 새로 내보낸 HTML 폴더가 있다면:

```bash
pip install beautifulsoup4 pillow
python3 tools/build.py <노션_내보내기_폴더>
```

페이지 순서·분류·대표 프로젝트 설명은 `tools/build.py` 상단의 `PAGES`, `FEATURED`에서 수정합니다.
