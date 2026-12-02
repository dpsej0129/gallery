#!/usr/bin/env python3
"""노션 HTML 내보내기 → 독립 정적 포트폴리오 사이트 빌더.

사용법:
    python3 tools/build.py <노션_내보내기_폴더>

결과물은 저장소 루트(index.html, gallery.html, pages/, assets/img/)에 생성됩니다.
필요 패키지: beautifulsoup4, Pillow
"""
from __future__ import annotations

import html
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote

from bs4 import BeautifulSoup, Comment, NavigableString, Tag
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OUT_PAGES = ROOT / "pages"
OUT_IMG = ROOT / "assets" / "img"

SITE_TITLE = "김태빈 · 로봇 소프트웨어 포트폴리오"
OWNER = "김태빈"
ROOT_PAGE_ID = "31933418eb2d806f97e9f25861d4f0a5"

# ── 페이지 메타데이터 (노션 루트 페이지 순서 그대로) ──────────────────────────
# id, slug, category
PAGES = [
    ("31933418eb2d8090a313f92acf438070", "01-link-practice", "practice"),
    ("31933418eb2d80dbbd2ffe7bf3b05ce6", "02-travel-plan", "practice"),
    ("31933418eb2d80c7b93ef48f813a2e9e", "03-day1-arduino", "notes"),
    ("32033418eb2d803588c7d78b60b2ac54", "04-day2-python-basics", "notes"),
    ("32733418eb2d8053ace5c9fb5f537707", "05-day3-python-data", "notes"),
    ("33533418eb2d804a8a7bc55eecccbab5", "06-day5-sensors", "notes"),
    ("34333418eb2d8095a390d861afefae73", "06b-canva-lighting", "practice"),
    ("34333418eb2d809c815bca2e42c49e49", "07-day6-light-robot", "notes"),
    ("35833418eb2d8092b142c9b8e3d0262a", "08-gear-ratio", "practice"),
    ("35833418eb2d803f9abcc70799e50050", "08b-0506-ev3-gears", "notes"),
    ("35f33418eb2d801e956ce9562b050f76", "09-0513-ev3-line", "notes"),
    ("36633418eb2d80329083dac092b9ddf9", "10-0520-auto-light", "notes"),
    ("36d33418eb2d80ed8facd81d52521c5e", "11-0527-auto-light", "notes"),
    ("3c133418eb2d80fba1bbd3a5ba3a302b", "12-semester1-record", "record"),
    ("3c133418eb2d805689f3d528d0f52f4b", "13-0819-web-basics", "notes"),
    ("3c833418eb2d802489dfc96e9339a156", "13b-0826-vibe-coding", "notes"),
    ("3d133418eb2d804ba650dfc4da7230e2", "14-0902-html-qr", "notes"),
    ("3d633418eb2d8049871cd5cc3ef4728f", "15-0909-meal-app", "notes"),
    ("3df33418eb2d80c69ab4dd7b9828f968", "16-assessment-template", "practice"),
    ("3df33418eb2d80ff9f0df12083e0ae7c", "17-0918-meal-webapp", "notes"),
    ("40033418eb2d807da4f6e328c450977e", "18-0922-pmi", "notes"),
    ("40033418eb2d801d8f7bfb95dbe7f34c", "19-0930-planner-deploy", "notes"),
    ("40033418eb2d808d81c0e9f1c40a97ac", "20-1007-report-video", "notes"),
    ("3e333418eb2d808d9873d2c66dc7ba93", "21-assessment-report", "project"),
    ("3fb33418eb2d8013958ed8fe48f396ea", "22-1016-teachable-machine", "notes"),
    ("40033418eb2d805691bdcf8acff25fbe", "23-1021-posture-idea", "notes"),
    ("40033418eb2d8005b1f8fb037699030f", "24-assessment-posture", "project"),
    ("40733418eb2d80fb9157fe26e3510b6e", "25-research-reverse-engineering", "project"),
    ("40733418eb2d80c5a22df9fe161cce9b", "26-1028-research", "notes"),
    ("41233418eb2d80da9870f56e2465f20c", "27-1104-security-audit", "notes"),
    ("41c33418eb2d80cabcb4ec92e2daf4a0", "28-final-parking", "project"),
    ("42533418eb2d8099b23cee9a4cae1ed1", "29-semester2-record", "record"),
]
SEMESTER2_START = "3c133418eb2d805689f3d528d0f52f4b"  # 13. 8/19일 정리부터 2학기

CATEGORIES = {
    "project": "프로젝트",
    "notes": "수업 기록",
    "practice": "실습·자료",
    "record": "생활기록부",
}

# 대표 프로젝트 (카드). 설명은 각 페이지 본문 내용을 요약한 것.
FEATURED = [
    {
        "title": "AI 자세 교정 시스템",
        "page": "40033418eb2d8005b1f8fb037699030f",
        "summary": "허리·목 통증을 호소하는 친구들을 보고 시작한 프로젝트. 실시간 자세 분석과 기록 비교, 마이크로비트 경고 기능을 구현했습니다.",
        "tags": ["AI", "micro:bit", "PMI"],
        "related": ["40033418eb2d805691bdcf8acff25fbe"],
        "emoji": "🧍",
    },
    {
        "title": "틈 — 나를 위한 시간 플래너",
        "page": "3e333418eb2d808d9873d2c66dc7ba93",
        "summary": "“우리 학교 학생들은 시간 관리를 잘할까?”에서 출발한 학습 플래너 웹앱. 수면·학습·낭비 시간 기록과 보상 기반 동기부여 기능.",
        "tags": ["Web App", "GitHub Pages", "바이브 코딩"],
        "related": ["40033418eb2d801d8f7bfb95dbe7f34c", "40033418eb2d808d81c0e9f1c40a97ac"],
        "link": "https://dpsej0129.github.io/schoolproblemsolving/",
        "emoji": "⏳",
    },
    {
        "title": "주차 칸 표시 시스템",
        "page": "41c33418eb2d80cabcb4ec92e2daf4a0",
        "summary": "초음파 센서로 차량을 감지해 LCD 문구와 LED 색으로 멀리서도 빈 주차 칸을 알 수 있게 만든 마무리 과제.",
        "tags": ["Arduino", "초음파 센서", "LCD"],
        "emoji": "🅿️",
    },
    {
        "title": "리버스 엔지니어링 & 보안 점검 연구",
        "page": "40733418eb2d80fb9157fe26e3510b6e",
        "summary": "AI 역공학 도구(rea)로 웹사이트를 분석·재구현하고, security-audit-skill로 취약점을 점검한 개인 연구.",
        "tags": ["Research", "Security", "AI Agent"],
        "related": ["40733418eb2d80c5a22df9fe161cce9b", "41233418eb2d80da9870f56e2465f20c"],
        "emoji": "🔐",
    },
    {
        "title": "교실 자동 소등 로봇",
        "page": "36d33418eb2d80ed8facd81d52521c5e",
        "summary": "적외선 센서 두 개로 출입 방향을 구분해 교실 인원을 세고, 인원이 0이 되면 자동으로 불을 끄는 로봇.",
        "tags": ["Robot", "적외선 센서", "알고리즘"],
        "related": ["36633418eb2d80329083dac092b9ddf9"],
        "emoji": "💡",
    },
    {
        "title": "다기능 급식 웹앱",
        "page": "3df33418eb2d80ff9f0df12083e0ae7c",
        "summary": "목적별 식단 추천, 질문·답변, 보상 재화 ‘식단석’과 꾸미기 기능을 기획하고 구현한 학교 문제 해결 프로젝트.",
        "tags": ["Web App", "기획", "공공데이터 API"],
        "related": ["3d633418eb2d8049871cd5cc3ef4728f"],
        "link": "https://dpsej0129.github.io/mealrecommend/",
        "emoji": "🍱",
    },
    {
        "title": "색이 바뀌는 조명 로봇",
        "page": "34333418eb2d809c815bca2e42c49e49",
        "summary": "버튼으로 빛의 색을 바꾸는 조명 로봇. 버튼 중복 인식 문제를 상태 변수로 해결했습니다.",
        "tags": ["Arduino", "RGB LED", "디버깅"],
        "related": ["34333418eb2d8095a390d861afefae73"],
        "emoji": "🌈",
    },
    {
        "title": "EV3 라인트레이서 & 로봇 팔",
        "page": "35f33418eb2d801e956ce9562b050f76",
        "summary": "EV3로 버튼 조종, 장애물 감지, 검은 선 추적, 로봇 팔 제어를 구현한 수업 프로젝트.",
        "tags": ["LEGO EV3", "센서", "조건문"],
        "related": ["35833418eb2d803f9abcc70799e50050", "35833418eb2d8092b142c9b8e3d0262a"],
        "emoji": "🤖",
    },
]

SKILLS = [
    ("하드웨어 · 로봇", ["Arduino", "LEGO EV3", "micro:bit", "초음파·적외선·조도 센서", "LCD / RGB LED"]),
    ("프로그래밍", ["Python", "Pygame", "HTML / CSS", "JavaScript", "Arduino C"]),
    ("AI · 도구", ["Teachable Machine", "AI 바이브 코딩", "GitHub Pages", "Canva", "PMI 기법"]),
]

# ── 유틸 ─────────────────────────────────────────────────────────────────
ID_RE = re.compile(r"([0-9a-f]{32})\.html$")


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def page_id_from_href(href: str) -> str | None:
    m = ID_RE.search(unquote(href.split("#")[0]))
    return m.group(1) if m else None


def clean_title(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip()


def display_title(t: str) -> str:
    """'13. 8/19일 정리' → '8/19일 정리' (노션의 번호 접두어 제거)."""
    return re.sub(r"^\d+\.\s*", "", t)


def date_label(t: str) -> str | None:
    m = re.search(r"(\d{1,2})/(\d{1,2})일", t)
    if m:
        return f"{int(m.group(1))}월 {int(m.group(2))}일"
    m = re.search(r"(\d+)일차", t)
    if m:
        return f"{m.group(1)}일차"
    return None


def guess_lang(code: str, declared: str | None) -> str:
    s = code.lstrip()
    if s.startswith("<") or declared == "html":
        return "markup"
    if re.search(r"^\s*(import |from \w+ import|def |print\(|while True:|for \w+ in )", code, re.M) or re.search(
        r"\b(print|input|int|float)\(", code
    ):
        if not re.search(r"[;{}]\s*$", code, re.M) or "print(" in code:
            return "python"
    if re.search(r"\b(void setup|void loop|digitalWrite|pinMode)\b", code):
        return "arduino"
    if re.search(r"\b(const|let|function|document\.|=>)\b|=>", code):
        return "javascript"
    return "none"


LANG_LABEL = {"markup": "HTML", "python": "Python", "javascript": "JavaScript", "arduino": "Arduino", "none": "Text"}


# ── 이미지 변환 ───────────────────────────────────────────────────────────
class ImageStore:
    FULL_MAX = 1920
    THUMB_MAX = 720

    def __init__(self, src_dir: Path):
        self.src_dir = src_dir
        self.cache: dict[str, dict] = {}
        self.stats = {"in": 0, "out": 0}

    @staticmethod
    def slug(name: str) -> str:
        stem = Path(name).stem
        stem = re.sub(r"[^0-9A-Za-z]+", "-", stem).strip("-").lower() or "img"
        return stem

    def get(self, filename: str) -> dict | None:
        filename = unquote(filename)
        if filename in self.cache:
            return self.cache[filename]
        src = self.src_dir / filename
        if not src.is_file():
            print(f"  ! 이미지 없음: {filename}")
            return None
        base = self.slug(filename)
        im = Image.open(src)
        im = ImageOps.exif_transpose(im)
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGBA" if "transparency" in im.info or im.mode in ("LA", "P") else "RGB")
        w, h = im.size
        full_name, thumb_name = f"{base}.webp", f"{base}-thumb.webp"

        def save(img: Image.Image, max_side: int, path: Path, q: int):
            img = img.copy()
            if max(img.size) > max_side:
                img.thumbnail((max_side, max_side), Image.LANCZOS)
            img.save(path, "WEBP", quality=q, method=6)
            return img.size

        fw, fh = save(im, self.FULL_MAX, OUT_IMG / full_name, 82)
        tw, th = save(im, self.THUMB_MAX, OUT_IMG / thumb_name, 74)
        self.stats["in"] += src.stat().st_size
        self.stats["out"] += (OUT_IMG / full_name).stat().st_size + (OUT_IMG / thumb_name).stat().st_size
        info = {
            "full": f"assets/img/{full_name}",
            "thumb": f"assets/img/{thumb_name}",
            "w": fw,
            "h": fh,
            "tw": tw,
            "th": th,
            "orig_w": w,
        }
        self.cache[filename] = info
        return info


# ── 노션 본문 변환 ────────────────────────────────────────────────────────
class Converter:
    def __init__(self, src_dir: Path):
        self.src_dir = src_dir
        self.images = ImageStore(src_dir)
        self.pages: dict[str, dict] = {}
        self.slug_of = {pid: slug for pid, slug, _ in PAGES}
        self.gallery: list[dict] = []
        self.missing_links: list[str] = []

    def load(self):
        files = {page_id_from_href(p.name): p for p in self.src_dir.glob("*.html")}
        for pid, slug, cat in PAGES:
            p = files.get(pid)
            if not p:
                raise SystemExit(f"페이지 파일 없음: {pid}")
            soup = BeautifulSoup(p.read_text("utf-8"), "html.parser")
            title = clean_title(soup.find("h1", class_="page-title").get_text())
            icon = soup.find("meta", attrs={"name": "data-notion-page-icon"})
            self.pages[pid] = {
                "id": pid,
                "slug": slug,
                "cat": cat,
                "title": title,
                "short": display_title(title),
                "icon": icon["content"] if icon else "📄",
                "date": date_label(title),
                "semester": None,
                "soup": soup,
            }
        sem = 1
        for pid, _, _ in PAGES:
            if pid == SEMESTER2_START:
                sem = 2
            self.pages[pid]["semester"] = sem
        extra = set(files) - set(self.pages) - {ROOT_PAGE_ID}
        if extra:
            print("  ! 목록에 없는 페이지:", extra)
        self.root_soup = BeautifulSoup(files[ROOT_PAGE_ID].read_text("utf-8"), "html.parser")

    # 내부 링크 → 새 경로
    def rewrite_href(self, href: str, prefix: str) -> str:
        if not href or href.startswith(("http://", "https://", "mailto:", "#", "data:", "../")):
            return href
        pid = page_id_from_href(href)
        if pid:
            if pid == ROOT_PAGE_ID:
                return f"{prefix}index.html"
            if pid in self.slug_of:
                frag = "#" + href.split("#", 1)[1] if "#" in href else ""
                return f"{prefix}pages/{self.slug_of[pid]}.html{frag}"
            self.missing_links.append(href)
            return href
        name = unquote(href)
        if re.search(r"\.(png|jpe?g|gif|webp)$", name, re.I):
            info = self.images.get(name)
            return f"{prefix}{info['full']}" if info else href
        # 기타 첨부파일 → assets/files 로 복사
        src = self.src_dir / name
        if src.is_file():
            dst = ROOT / "assets" / "files" / src.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            return f"{prefix}assets/files/{src.name}"
        self.missing_links.append(href)
        return href

    def convert_body(self, page: dict) -> tuple[str, str]:
        soup: BeautifulSoup = page["soup"]
        body: Tag = soup.find("div", class_="page-body")
        prefix = "../"

        for c in body.find_all(string=lambda s: isinstance(s, Comment)):
            c.extract()

        # 제목 레벨 한 단계씩 낮춤 (페이지 제목이 h1)
        for lvl in (4, 3, 2, 1):
            for h in body.find_all(f"h{lvl}"):
                h.name = f"h{min(lvl + 1, 6)}"

        # 이미지 블록
        thumb = None
        for fig in body.find_all("figure", class_="image"):
            img = fig.find("img")
            src = img.get("src", "") if img else ""
            if src.startswith("http"):
                img["loading"] = "lazy"
                continue
            info = self.images.get(src)
            if not info:
                continue
            cap_tag = fig.find("figcaption")
            caption = cap_tag.get_text(" ", strip=True) if cap_tag else ""
            alt = caption or f"{page['short']} 이미지"
            notion_w = re.search(r"width:\s*([\d.]+)px", img.get("style", "") or "")
            maxw = f' style="max-width:{round(float(notion_w.group(1)))}px"' if notion_w else ""
            new = BeautifulSoup(
                f'<figure class="n-image"{maxw}><a class="zoom" href="{prefix}{info["full"]}" '
                f'data-lightbox data-w="{info["w"]}" data-h="{info["h"]}" data-caption="{esc(caption)}" '
                f'aria-label="이미지 크게 보기">'
                f'<img src="{prefix}{info["full"]}" srcset="{prefix}{info["thumb"]} {info["tw"]}w, {prefix}{info["full"]} {info["w"]}w" '
                f'sizes="(max-width: 760px) 100vw, 720px" width="{info["w"]}" height="{info["h"]}" '
                f'alt="{esc(alt)}" loading="lazy" decoding="async"></a>'
                + (f"<figcaption>{esc(caption)}</figcaption>" if caption else "")
                + "</figure>",
                "html.parser",
            )
            fig.replace_with(new)
            thumb = thumb or info
            self.gallery.append({"page": page["id"], "info": info, "caption": caption})

        # 하위 페이지 링크 블록 → 카드
        for fig in body.find_all("figure", class_="link-to-page"):
            a = fig.find("a")
            pid = page_id_from_href(a["href"])
            tgt = self.pages.get(pid)
            if tgt:
                card = BeautifulSoup(
                    f'<a class="page-link" href="{prefix}pages/{tgt["slug"]}.html">'
                    f'<span class="pl-icon">{tgt["icon"]}</span><span class="pl-title">{esc(tgt["title"])}</span>'
                    f'<span class="pl-arrow" aria-hidden="true">→</span></a>',
                    "html.parser",
                )
                fig.replace_with(card)

        # 북마크
        for a in body.find_all("a", class_="bookmark"):
            a["class"] = ["bookmark"]
            a["target"] = "_blank"
            a["rel"] = "noopener"
            for img in a.find_all("img"):
                img["loading"] = "lazy"
                img["referrerpolicy"] = "no-referrer"
                img["alt"] = ""
        for fig in body.find_all("figure"):
            if fig.find("a", class_="bookmark"):
                fig["class"] = ["n-bookmark"]

        # 임베드(유튜브, 캔바 등) → 링크 카드 / 유튜브 플레이어
        for div in body.find_all("div", class_="source"):
            a = div.find("a")
            if not a:
                continue
            url = a.get("href", "")
            yt = re.search(r"(?:youtu\.be/|youtube\.com/watch\?v=|youtube\.com/embed/)([\w-]{11})", url)
            if yt:
                vid = yt.group(1)
                new = BeautifulSoup(
                    f'<div class="embed-yt" data-yt="{vid}"><button type="button" class="yt-play" aria-label="YouTube 영상 재생">'
                    f'<img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="YouTube 영상 썸네일" loading="lazy" referrerpolicy="no-referrer">'
                    f'<span class="yt-btn" aria-hidden="true"></span></button>'
                    f'<a class="embed-src" href="{esc(url)}" target="_blank" rel="noopener">YouTube에서 보기 ↗</a></div>',
                    "html.parser",
                )
            else:
                host = re.sub(r"^https?://([^/]+).*$", r"\1", url)
                new = BeautifulSoup(
                    f'<a class="embed-link" href="{esc(url)}" target="_blank" rel="noopener">'
                    f'<span class="el-host">{esc(host)}</span><span class="el-url">{esc(url)}</span>'
                    f'<span class="el-go" aria-hidden="true">↗</span></a>',
                    "html.parser",
                )
            div.replace_with(new)

        # 코드 블록
        for pre in body.find_all("pre"):
            code = pre.find("code") or pre
            text = code.get_text()
            declared = None
            m = re.search(r"language-(\w+)", " ".join(code.get("class", [])))
            if m:
                declared = m.group(1)
            lang = guess_lang(text, declared)
            lines = text.count("\n") + 1
            long = lines > 40
            wrapper = BeautifulSoup(
                f'<div class="code-block{" is-collapsed" if long else ""}" data-lines="{lines}">'
                f'<div class="code-head"><span class="code-lang">{LANG_LABEL[lang]}</span>'
                f'<span class="code-meta">{lines}줄</span>'
                f'<button type="button" class="code-copy">복사</button></div>'
                f'<pre class="language-{lang}"><code class="language-{lang}">{esc(text)}</code></pre>'
                + (f'<button type="button" class="code-toggle" aria-expanded="false">전체 코드 펼치기 ({lines}줄)</button>' if long else "")
                + "</div>",
                "html.parser",
            )
            target = pre.parent if pre.parent.name == "figure" else pre
            target.replace_with(wrapper)

        # 기타 링크 수정
        for a in body.find_all("a", href=True):
            if "data-lightbox" in a.attrs:
                continue
            new = self.rewrite_href(a["href"], prefix)
            a["href"] = new
            if new.startswith("http"):
                a["target"] = "_blank"
                a["rel"] = "noopener"
            for k in ("data-notion-page-id", "data-notion-space-id"):
                a.attrs.pop(k, None)
        for img in body.find_all("img", src=True):
            s = img["src"]
            if not s.startswith(("http", "../", "data:")):
                info = self.images.get(s)
                if info:
                    img["src"] = prefix + info["full"]
                    img["loading"] = "lazy"
        for t in body.find_all("span", class_="icon"):
            if t.get("data-emoji"):
                t.string = t["data-emoji"]

        # 노션 속성 정리
        for t in body.find_all(True):
            for k in ("dir", "data-notion-highlight", "data-notion-image"):
                t.attrs.pop(k, None)
            if t.get("class") == [""] or t.get("class") == []:
                t.attrs.pop("class", None)
            if t.name == "li" and t.get("style", "").startswith("list-style-type"):
                t.attrs.pop("style", None)
        for d in body.find_all("details"):
            d["class"] = ["n-toggle"]

        # 연속된 빈 문단은 하나로
        prev_blank = False
        for p in list(body.find_all("p")):
            blank = not p.get_text(strip=True) and not p.find(["img", "a", "code"])
            if blank and prev_blank:
                p.decompose()
                continue
            if blank:
                p["class"] = ["spacer"]
            prev_blank = blank and p.parent is body
        # 앞뒤 공백 문단 제거
        children = [c for c in body.children if isinstance(c, Tag)]
        while children and "spacer" in (children[-1].get("class") or []):
            children.pop().decompose()
        while children and "spacer" in (children[0].get("class") or []):
            children.pop(0).decompose()

        page["thumb"] = thumb
        text = re.sub(r"\s+", " ", body.get_text(" ", strip=True))
        page["excerpt"] = text[:110] + ("…" if len(text) > 110 else "")
        page["text_len"] = len(text)
        return body.decode_contents(), text


# ── 템플릿 ────────────────────────────────────────────────────────────────
def head(title: str, desc: str, prefix: str, extra: str = "") -> str:
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#0f172a">
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="{prefix}assets/css/style.css">
<script>try{{var t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
{extra}</head>
"""


def nav(prefix: str, active: str) -> str:
    def item(href, label, key):
        cur = ' aria-current="page"' if key == active else ""
        return f'<a href="{prefix}{href}"{cur}>{label}</a>'

    return f"""<header class="site-header">
  <div class="wrap nav">
    <a class="brand" href="{prefix}index.html"><span class="brand-mark">TB</span><span class="brand-name">{OWNER}</span></a>
    <nav class="nav-links" aria-label="주요 메뉴">
      {item("index.html#projects", "프로젝트", "projects")}
      {item("index.html#archive", "전체 기록", "archive")}
      {item("gallery.html", "갤러리", "gallery")}
    </nav>
    <button class="theme-toggle" type="button" aria-label="다크 모드 전환"><span class="ti-sun">☀︎</span><span class="ti-moon">☾</span></button>
  </div>
</header>
"""


def footer(prefix: str) -> str:
    return f"""<footer class="site-footer">
  <div class="wrap">
    <p>© {OWNER} · 경안고등학교 공동교육과정 「로봇 소프트웨어개발」 디지털 포트폴리오</p>
    <p class="muted">노션 기록을 바탕으로 만든 정적 웹사이트 · <a href="{prefix}index.html#archive">전체 기록 보기</a></p>
  </div>
</footer>
<div class="lightbox" role="dialog" aria-modal="true" aria-label="이미지 크게 보기" hidden>
  <div class="lb-stage"><img class="lb-img" alt=""></div>
  <div class="lb-bar">
    <span class="lb-count"></span><span class="lb-caption"></span>
    <a class="lb-open" target="_blank" rel="noopener" aria-label="원본 새 탭에서 열기">↗</a>
  </div>
  <button class="lb-btn lb-close" type="button" aria-label="닫기">✕</button>
  <button class="lb-btn lb-prev" type="button" aria-label="이전 이미지">‹</button>
  <button class="lb-btn lb-next" type="button" aria-label="다음 이미지">›</button>
</div>
<script src="{prefix}assets/js/main.js" defer></script>
"""


def thumb_html(p: dict, prefix: str, cls: str = "card-thumb") -> str:
    info = p.get("thumb")
    if info:
        return (
            f'<div class="{cls}"><img src="{prefix}{info["thumb"]}" width="{info["tw"]}" height="{info["th"]}" '
            f'alt="" loading="lazy" decoding="async"></div>'
        )
    return f'<div class="{cls} is-emoji" data-cat="{p["cat"]}"><span>{p["icon"]}</span></div>'


def render_page(conv: Converter, p: dict, body_html: str, prev_p, next_p) -> str:
    prefix = "../"
    meta = [f'<span class="chip chip-{p["cat"]}">{CATEGORIES[p["cat"]]}</span>', f'<span class="meta-item">{p["semester"]}학기</span>']
    if p["date"]:
        meta.append(f'<span class="meta-item">{p["date"]}</span>')
    imgs = sum(1 for g in conv.gallery if g["page"] == p["id"])
    if imgs:
        meta.append(f'<span class="meta-item">이미지 {imgs}장</span>')

    def pn(q, label, cls):
        if not q:
            return f'<span class="pn {cls} is-empty"></span>'
        return (
            f'<a class="pn {cls}" href="{q["slug"]}.html"><span class="pn-label">{label}</span>'
            f'<span class="pn-title">{q["icon"]} {esc(q["short"])}</span></a>'
        )

    desc = p["excerpt"] or p["title"]
    return (
        head(f'{p["short"]} · {OWNER} 포트폴리오', desc, prefix,
             f'<link rel="stylesheet" href="{prefix}assets/vendor/prism/prism-theme.css">\n')
        + "<body class=\"page-doc\">\n"
        + nav(prefix, "")
        + f"""<main id="main">
  <div class="doc-hero" data-cat="{p["cat"]}">
    <div class="wrap-narrow">
      <nav class="crumbs" aria-label="경로"><a href="{prefix}index.html">홈</a><span>/</span><a href="{prefix}index.html#archive">전체 기록</a><span>/</span><span aria-current="page">{esc(p["short"])}</span></nav>
      <div class="doc-icon" aria-hidden="true">{p["icon"]}</div>
      <h1 class="doc-title">{esc(p["title"])}</h1>
      <div class="doc-meta">{"".join(meta)}</div>
    </div>
  </div>
  <article class="wrap-narrow doc-body notion">
{body_html}
  </article>
  <nav class="wrap-narrow prev-next" aria-label="이전·다음 기록">
    {pn(prev_p, "← 이전 기록", "pn-prev")}
    {pn(next_p, "다음 기록 →", "pn-next")}
  </nav>
</main>
"""
        + footer(prefix)
        + f'<script src="{prefix}assets/vendor/prism/prism.min.js" defer></script>\n</body>\n</html>\n'
    )


def render_index(conv: Converter) -> str:
    prefix = ""
    pages = [conv.pages[pid] for pid, _, _ in PAGES]
    n_proj = len(FEATURED)
    n_img = len({g["info"]["full"] for g in conv.gallery})

    cards = []
    for f in FEATURED:
        p = conv.pages[f["page"]]
        thumb_src = p
        if not p.get("thumb"):
            for r in f.get("related", []):
                if conv.pages[r].get("thumb"):
                    thumb_src = conv.pages[r]
                    break
        th = thumb_html({**thumb_src, "icon": f["emoji"], "cat": "project"}, prefix)
        tags = "".join(f'<li>{esc(t)}</li>' for t in f["tags"])
        related = "".join(
            f'<a href="pages/{conv.pages[r]["slug"]}.html">{conv.pages[r]["icon"]} {esc(conv.pages[r]["short"])}</a>'
            for r in f.get("related", [])
        )
        live = (
            f'<a class="btn btn-ghost" href="{esc(f["link"])}" target="_blank" rel="noopener">결과물 보기 ↗</a>'
            if f.get("link") else ""
        )
        cards.append(
            f"""<article class="project-card">
  <a class="pc-media" href="pages/{p["slug"]}.html" tabindex="-1" aria-hidden="true">{th}</a>
  <div class="pc-body">
    <div class="pc-top"><span class="chip chip-sem">{p["semester"]}학기</span></div>
    <h3><a href="pages/{p["slug"]}.html">{esc(f["title"])}</a></h3>
    <p>{esc(f["summary"])}</p>
    <ul class="tags">{tags}</ul>
    {f'<div class="pc-related"><span>관련 기록</span>{related}</div>' if related else ""}
    <div class="pc-actions"><a class="btn" href="pages/{p["slug"]}.html">자세히 보기</a>{live}</div>
  </div>
</article>"""
        )

    rows = []
    for sem in (1, 2):
        items = []
        for p in pages:
            if p["semester"] != sem:
                continue
            items.append(
                f"""<li class="arch-item" data-cat="{p["cat"]}" data-search="{esc((p["title"] + " " + p["excerpt"]).lower())}">
  <a href="pages/{p["slug"]}.html" class="arch-card">
    {thumb_html(p, prefix, "arch-thumb")}
    <div class="arch-text">
      <div class="arch-meta"><span class="chip chip-{p["cat"]}">{CATEGORIES[p["cat"]]}</span>{f'<span>{p["date"]}</span>' if p["date"] else ""}</div>
      <h3>{esc(p["title"])}</h3>
      <p>{esc(p["excerpt"])}</p>
    </div>
  </a>
</li>"""
            )
        rows.append(
            f'<section class="arch-sem"><h3 class="sem-title"><span>{sem}학기</span></h3><ol class="arch-list">{"".join(items)}</ol></section>'
        )

    filters = '<button type="button" class="filter is-active" data-filter="all" aria-pressed="true">전체 <b>{}</b></button>'.format(len(pages))
    for k, v in CATEGORIES.items():
        n = sum(1 for p in pages if p["cat"] == k)
        filters += f'<button type="button" class="filter" data-filter="{k}" aria-pressed="false">{v} <b>{n}</b></button>'

    # 갤러리 미리보기 (최대 8장)
    seen, gal = set(), []
    for g in conv.gallery:
        if g["info"]["full"] in seen:
            continue
        seen.add(g["info"]["full"])
        gal.append(g)
    preview_pick = [g for g in gal if g["info"]["orig_w"] >= 600][:8]
    preview = "".join(
        f'<a class="gp-item" href="{g["info"]["full"]}" data-lightbox data-caption="{esc(conv.pages[g["page"]]["short"])}">'
        f'<img src="{g["info"]["thumb"]}" width="{g["info"]["tw"]}" height="{g["info"]["th"]}" alt="{esc(conv.pages[g["page"]]["short"])} 이미지" loading="lazy"></a>'
        for g in preview_pick
    )

    skills = "".join(
        f'<div class="skill-group"><h3>{esc(t)}</h3><ul class="tags tags-lg">{"".join(f"<li>{esc(s)}</li>" for s in items)}</ul></div>'
        for t, items in SKILLS
    )

    # 루트 노션 페이지의 하위 링크 외 내용은 '2학기' 구분선(hr + 제목)뿐이며,
    # 이는 아래 전체 기록의 1학기/2학기 구분으로 그대로 반영됩니다.
    root_extra_html = ""

    desc = "일상의 문제를 발견하고 로봇·AI·웹 기술로 해결해 온 과정을 담은 김태빈의 로봇 소프트웨어 포트폴리오."
    return (
        head(SITE_TITLE, desc, prefix)
        + '<body class="page-home">\n'
        + nav(prefix, "")
        + f"""<main id="main">
<section class="hero">
  <div class="wrap hero-grid">
    <div class="hero-text">
      <p class="eyebrow">경안고등학교 · 20207 · 공동교육과정 로봇 소프트웨어개발</p>
      <h1>문제를 발견하고,<br><span class="grad">코드와 로봇으로</span> 해결합니다.</h1>
      <p class="lead">안녕하세요, <strong>{OWNER}</strong>입니다. 아두이노와 EV3로 시작해 파이썬, 웹앱, AI까지 — 한 학기씩 배우고 만든 과정을 모두 기록했습니다.</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="#projects">프로젝트 보기</a>
        <a class="btn btn-ghost" href="#archive">전체 기록 {len(pages)}편</a>
      </div>
    </div>
    <dl class="stats">
      <div><dt>대표 프로젝트</dt><dd>{n_proj}</dd></div>
      <div><dt>학습 기록</dt><dd>{len(pages)}</dd></div>
      <div><dt>이미지</dt><dd>{n_img}</dd></div>
      <div><dt>학기</dt><dd>2</dd></div>
    </dl>
  </div>
  {root_extra_html}
</section>

<section id="projects" class="section">
  <div class="wrap">
    <div class="section-head"><p class="eyebrow">Projects</p><h2>대표 프로젝트</h2><p class="muted">기록 중 완성된 결과물이 있는 프로젝트를 모았습니다.</p></div>
    <div class="project-grid">
      {"".join(cards)}
    </div>
  </div>
</section>

<section id="skills" class="section section-alt">
  <div class="wrap">
    <div class="section-head"><p class="eyebrow">Skills</p><h2>사용해 본 기술</h2></div>
    <div class="skills">{skills}</div>
  </div>
</section>

<section id="archive" class="section">
  <div class="wrap">
    <div class="section-head"><p class="eyebrow">Archive</p><h2>전체 기록</h2><p class="muted">노션에 기록한 모든 페이지를 원래 순서대로 담았습니다.</p></div>
    <div class="archive-tools">
      <div class="filters" role="group" aria-label="분류 필터">{filters}</div>
      <label class="search"><span class="sr-only">기록 검색</span><input type="search" placeholder="기록 검색…" autocomplete="off"></label>
    </div>
    {"".join(rows)}
    <p class="arch-empty" hidden>검색 결과가 없습니다.</p>
  </div>
</section>

<section id="gallery" class="section section-alt">
  <div class="wrap">
    <div class="section-head row"><div><p class="eyebrow">Gallery</p><h2>갤러리</h2></div><a class="btn btn-ghost" href="gallery.html">전체 {n_img}장 보기 →</a></div>
    <div class="gallery-preview">{preview}</div>
  </div>
</section>
</main>
"""
        + footer(prefix)
        + "</body>\n</html>\n"
    )


def render_gallery(conv: Converter) -> str:
    prefix = ""
    groups = []
    seen = set()
    total = 0
    for pid, _, _ in PAGES:
        p = conv.pages[pid]
        items = []
        for g in conv.gallery:
            if g["page"] != pid or g["info"]["full"] in seen:
                continue
            seen.add(g["info"]["full"])
            i = g["info"]
            cap = g["caption"] or p["short"]
            items.append(
                f'<a class="g-item" href="{i["full"]}" data-lightbox data-caption="{esc(cap)}" style="--ar:{i["tw"]}/{i["th"]}">'
                f'<img src="{i["thumb"]}" width="{i["tw"]}" height="{i["th"]}" alt="{esc(cap)}" loading="lazy" decoding="async"></a>'
            )
        if items:
            total += len(items)
            groups.append(
                f'<section class="g-group" data-cat="{p["cat"]}"><div class="g-head"><h2>{p["icon"]} {esc(p["title"])}</h2>'
                f'<a href="pages/{p["slug"]}.html">기록 보기 →</a></div><div class="g-grid">{"".join(items)}</div></section>'
            )
    return (
        head(f"갤러리 · {OWNER} 포트폴리오", "프로젝트와 수업 기록의 모든 이미지 모음", prefix)
        + '<body class="page-gallery">\n'
        + nav(prefix, "gallery")
        + f"""<main id="main">
<section class="section">
  <div class="wrap">
    <div class="section-head"><p class="eyebrow">Gallery</p><h1 class="h2">갤러리</h1><p class="muted">모든 기록의 이미지 {total}장 · 이미지를 누르면 크게 볼 수 있습니다.</p></div>
    {"".join(groups)}
  </div>
</section>
</main>
"""
        + footer(prefix)
        + "</body>\n</html>\n"
    )


def render_404() -> str:
    prefix = "/gallery/"  # GitHub Pages 프로젝트 경로
    return (
        head(f"페이지를 찾을 수 없습니다 · {OWNER}", "404", prefix)
        + '<body>\n<main class="wrap notfound"><p class="eyebrow">404</p><h1>페이지를 찾을 수 없습니다</h1>'
        + f'<p class="muted">주소가 바뀌었거나 삭제된 페이지입니다.</p><a class="btn btn-primary" href="{prefix}index.html">홈으로</a></main>\n</body>\n</html>\n'
    )


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    src = Path(sys.argv[1]).resolve()
    for d in (OUT_PAGES, OUT_IMG):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    conv = Converter(src)
    conv.load()
    bodies = {}
    for pid, _, _ in PAGES:
        bodies[pid], _ = conv.convert_body(conv.pages[pid])

    order = [conv.pages[pid] for pid, _, _ in PAGES]
    for i, p in enumerate(order):
        prev_p = order[i - 1] if i > 0 else None
        next_p = order[i + 1] if i + 1 < len(order) else None
        (OUT_PAGES / f'{p["slug"]}.html').write_text(render_page(conv, p, bodies[p["id"]], prev_p, next_p), "utf-8")

    (ROOT / "index.html").write_text(render_index(conv), "utf-8")
    (ROOT / "gallery.html").write_text(render_gallery(conv), "utf-8")
    (ROOT / "404.html").write_text(render_404(), "utf-8")
    (ROOT / ".nojekyll").write_text("", "utf-8")

    used = set(conv.images.cache)
    all_imgs = {p.name for p in src.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".webp")}
    unused = all_imgs - used
    for name in sorted(unused):  # 본문에서 참조되지 않은 이미지도 누락 없이 변환해 갤러리에 포함
        print("  · 참조되지 않은 이미지도 변환:", name)
        conv.images.get(name)

    st = conv.images.stats
    print(f"페이지 {len(order)}개, 이미지 {len(conv.images.cache)}개 변환")
    print(f"이미지 용량 {st['in']/1e6:.1f}MB → {st['out']/1e6:.1f}MB (WebP 원본+썸네일)")
    if conv.missing_links:
        print("  ! 해결되지 않은 링크:", conv.missing_links)
    json.dump(
        {"pages": [{"slug": p["slug"], "title": p["title"]} for p in order]},
        open(ROOT / "assets" / "site-index.json", "w", encoding="utf-8"),
        ensure_ascii=False,
        indent=1,
    )


if __name__ == "__main__":
    main()
