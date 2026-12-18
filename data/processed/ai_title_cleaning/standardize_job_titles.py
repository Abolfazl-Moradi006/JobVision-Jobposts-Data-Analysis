#!/usr/bin/env python3
"""
Job Title Standardization and Semantic Deduplication Pipeline
Processes job_titles_catalog.csv (directly or inside ai_title_cleaning.zip)
and produces standardized_job_titles.csv with exact columns:
    title_id, canonical_title, decision, confidence, reason

Design principles:
  - Precision over aggressive deduplication.
  - Strict guardrails prevent merging across seniority, professional level,
    technical specialization, or distinct domain responsibilities.
  - Unambiguous orthography, spacing, punctuation, gender-suffix, word-order,
    and bilingual equivalents are merged with HIGH/MEDIUM confidence.
  - Borderline / near-duplicate titles are flagged as REVIEW instead of merged.
"""

import os
import re
import zipfile
from collections import defaultdict
from difflib import SequenceMatcher
import pandas as pd


# =============================================================================
# 1. CONFIGURATION & DICTIONARIES
# =============================================================================

INPUT_ZIP = "ai_title_cleaning.zip"
INPUT_CSV = "job_titles_catalog.csv"
OUTPUT_CSV = "standardized_job_titles.csv"

# Gender tokens to remove when they do NOT define a distinct occupation
GENDER_COMPOUND_RE = re.compile(
    r"(?:[\(\[\s\-–—ـ_/،,]+|^)"
    r"(?:آقا\s*(?:و|یا|/)\s*خانم|خانم\s*(?:و|یا|/)\s*آقا|"
    r"اقا\s*(?:و|یا|/)\s*خانم|خانم\s*(?:و|یا|/)\s*اقا|"
    r"آقایان\s*(?:و|یا|/)\s*بانوان|بانوان\s*(?:و|یا|/)\s*آقایان|"
    r"آقا|اقا|خانم|خانوم|"
    r"male\s*(?:/|or|and)\s*female|female\s*(?:/|or|and)\s*male|"
    r"male|female)"
    r"(?=[\)\]\s\-–—ـ_/،,]+|$)",
    flags=re.IGNORECASE | re.UNICODE,
)

# Occupations where gender/sex words are intrinsic to the role or domain
GENDER_OCCUPATION_EXCEPTIONS = re.compile(
    r"(?:لباس\s+زنانه|پوشاک\s+زنانه|لباس\s+مردانه|پوشاک\s+مردانه|"
    r"مزون\s+لباس\s+زنانه|آرایشگاه\s+زنانه|آرایشگاه\s+مردانه|"
    r"سالن\s+بانوان|باشگاه\s+بانوان|رختکن\s+بانوان|رختکن\s+آقایان|"
    r"لابی\s*من|lobby\s*man|service\s*man|dcc\s*man|material\s*man)",
    flags=re.IGNORECASE | re.UNICODE,
)

# Protected dimensions: two titles with DIFFERENT protected signatures MUST NOT merge
SENIORITY_MAP = {
    "senior": "senior", "sr": "senior", "ارشد": "senior", "سینیور": "senior", "خبره": "senior",
    "junior": "junior", "jr": "junior", "جونیور": "junior", "مبتدی": "junior",
    "mid": "mid", "mid-level": "mid", "midlevel": "mid", "میدلول": "mid",
    "intern": "intern", "internship": "intern", "trainee": "intern",
    "کارآموز": "intern", "کاراموز": "intern",
    "lead": "lead", "principal": "principal", "staff": "staff",
    "ساده": "basic", "ماهر": "skilled", "نیمه ماهر": "semi-skilled",
}

LEVEL_MAP = {
    "ceo": "c-level", "cto": "c-level", "coo": "c-level", "cfo": "c-level",
    "cmo": "c-level", "cio": "c-level", "مدیرعامل": "c-level", "مدیر عامل": "c-level",
    "director": "director", "vp": "vp",
    "head": "head", "رئیس": "head", "رییس": "head",
    "manager": "manager", "مدیر": "manager", "منیجر": "manager",
    "supervisor": "supervisor", "سرپرست": "supervisor", "سوپروایزر": "supervisor",
    "specialist": "specialist", "expert": "specialist", "کارشناس": "specialist",
    "engineer": "engineer", "مهندس": "engineer",
    "technician": "technician", "تکنسین": "technician", "تکنیسین": "technician",
    "assistant": "assistant", "دستیار": "assistant", "کمک": "assistant",
    "operator": "operator", "اپراتور": "operator", "اوپراتور": "operator",
    "worker": "worker", "کارگر": "worker",
    "officer": "officer", "clerk": "clerk", "کارمند": "clerk",
    "coordinator": "coordinator", "هماهنگ کننده": "coordinator",
    "analyst": "analyst", "تحلیلگر": "analyst", "آنالیست": "analyst",
    "consultant": "consultant", "مشاور": "consultant",
    "representative": "rep", "نماینده": "rep",
    "admin": "admin", "administrator": "admin", "ادمین": "admin",
    "مسئول": "in-charge", "مسوول": "in-charge",
}

SPECIALIZATION_TOKENS = {
    "front-end", "back-end", "full-stack", "devops", "sre", "qa", "qc",
    "ui/ux", "ui", "ux", "android", "ios", "flutter", "react", "react native",
    "angular", "vue.js", "next.js", "node.js", "python", "django", "java",
    "php", "laravel", "c#", "c++", ".net", "asp.net", "wordpress", "sql",
    "bi", "erp", "crm", "seo", "hse", "hr", "it", "b2b", "b2c", "pmo",
    "dcc", "smd", "cnc", "fpga", "linux", "embedded", "soc", "help desk",
    "call center", "data", "ai", "ml", "blockchain", "unity", "game",
    "تلفنی", "حضوری", "داخلی", "خارجی", "صنعتی", "ساختمانی", "مکانیک",
    "برق", "الکترونیک", "عمران", "معماری", "شیمی", "صنایع", "مواد",
    "کشاورزی", "پزشکی", "دارویی", "غذایی", "خودرو", "پوشاک", "نساجی",
    "بیمه", "بانکی", "املاک", "گردشگری", "هواپیمایی", "رستوران", "هتل",
    "شب", "عصر", "صبح", "دورکاری", "پاره وقت", "شیفت",
}

# Unambiguous Persian orthographic / spelling variants -> canonical Persian form
PERSIAN_SPELLING_SUBS = [
    (r"\bتکنیسین\b", "تکنسین"),
    (r"\bمسوول\b", "مسئول"),
    (r"\bرییس\b", "رئیس"),
    (r"\bاوپراتور\b", "اپراتور"),
    (r"\bکاراموز\b", "کارآموز"),
    (r"\bتایپست\b", "تایپیست"),
    (r"\bوبسایت\b", "وب سایت"),
    (r"\bانبار\s+دار\b", "انباردار"),
    (r"\bتحصیل\s+دار\b", "تحصیلدار"),
    (r"\bحساب\s+دار\b", "حسابدار"),
    (r"\bبرق\s+کار\b", "برقکار"),
    (r"\bتراش\s+کار\b", "تراشکار"),
    (r"\bجوش\s+کار\b", "جوشکار"),
    (r"\bنگه\s+بان\b", "نگهبان"),
    (r"\bالگو\s+ساز\b", "الگوساز"),
    (r"\bآتش\s+نشان\b", "آتشنشان"),
    (r"\bبازار\s+یاب\b", "بازاریاب"),
    (r"\bنظافت\s+چی\b", "نظافتچی"),
    (r"\bآبدار\s+چی\b", "آبدارچی"),
    (r"\bبار\s+تندر\b", "بارتندر"),
    (r"\bموتور\s+سیکلت\b", "موتورسیکلت"),
    (r"\bکد\s+نمایندگی\b", "کدنمایندگی"),
    (r"\bطراح\s+سایت\b", "طراحی سایت"),
    (r"\bطراح\s+وب\b", "طراحی وب"),
    (r"\bفرانت\s*اند\b", "front-end"),
    (r"\bبک\s*اند\b", "back-end"),
    (r"\bفول\s*استک\b", "full-stack"),
    (r"\bدواپس\b", "devops"),
    (r"\bوردپرس\b", "wordpress"),
    (r"\bپایتون\b", "python"),
    (r"\bجاوا\b", "java"),
    (r"\bاندروید\b", "android"),
    (r"\bسئو\b", "seo"),
    (r"\bآی\s*تی\b", "it"),
    (r"\bتوسعه\s+دهنده\b", "برنامه نویس"),
    (r"\bدیجیتال\s+مارکتینگ\b", "بازاریابی دیجیتال"),
    (r"\bسوشال\s+مدیا\b", "شبکه های اجتماعی"),
    (r"\bکال\s+سنتر\b", "مرکز تماس"),
]

# Unambiguous English / compound tech term normalizations
ENGLISH_NORM_SUBS = [
    (r"\bfront\s*[-–]?\s*end\b", "front-end"),
    (r"\bfrontend\b", "front-end"),
    (r"\bback\s*[-–]?\s*end\b", "back-end"),
    (r"\bbackend\b", "back-end"),
    (r"\bfull\s*[-–]?\s*stack\b", "full-stack"),
    (r"\bfullstack\b", "full-stack"),
    (r"\bhelp\s*[-–]?\s*desk\b", "help desk"),
    (r"\bhelpdesk\b", "help desk"),
    (r"\bcall\s*[-–]?\s*center\b", "call center"),
    (r"\bcallcenter\b", "call center"),
    (r"\b(?:ui\s*/\s*ux|ux\s*/\s*ui|ui\s*-\s*ux|ux\s*-\s*ui|ui\s+ux|ux\s+ui)\b", "ui/ux"),
    (r"\bnode\s*\.?\s*js\b", "node.js"),
    (r"\breact\s*\.?\s*js\b", "react"),
    (r"\bvue\s*\.?\s*js\b", "vue.js"),
    (r"\bnext\s*\.?\s*js\b", "next.js"),
    (r"\basp\s*\.\s*net\b", "asp.net"),
    (r"(?:^|\s)dot\s*net\b", " .net"),
    (r"\bdotnet\b", ".net"),
    (r"\bword\s*press\b", "wordpress"),
    (r"\bdev\s*ops\b", "devops"),
    (r"\be\s*-\s*commerce\b", "e-commerce"),
    (r"\becommerce\b", "e-commerce"),
    (r"\br\s*&\s*d\b", "r&d"),
    (r"\bb\s*2\s*b\b", "b2b"),
]

# Unambiguous full-title Persian <-> English semantic equivalents
# Keys are normalized lowercase strings (after gender stripping & orthography norm).
EXACT_BILINGUAL_EQUIV = {
    # Accounting & Finance
    "accountant": "حسابدار",
    "senior accountant": "حسابدار ارشد",
    "financial manager": "مدیر مالی",
    "finance manager": "مدیر مالی",
    "finance specialist": "کارشناس مالی",
    # Office & Admin
    "secretary": "منشی",
    "office manager": "مسئول دفتر",
    "receptionist": "مسئول پذیرش",
    "administrative officer": "کارمند اداری",
    "executive assistant": "دستیار اجرایی",
    # Sales & Marketing
    "sales manager": "مدیر فروش",
    "marketing manager": "مدیر بازاریابی",
    "sales expert": "کارشناس فروش",
    "sales specialist": "کارشناس فروش",
    "commercial expert": "کارشناس بازرگانی",
    "commercial specialist": "کارشناس بازرگانی",
    "digital marketing specialist": "کارشناس بازاریابی دیجیتال",
    "seo specialist": "کارشناس seo",
    "senior seo specialist": "کارشناس ارشد seo",
    "social media specialist": "کارشناس شبکه های اجتماعی",
    "social media manager": "مدیر شبکه های اجتماعی",
    "content manager": "مدیر محتوا",
    "medical representative": "نماینده علمی مدرپ",
    "account manager": "اکانت منیجر",
    # HR & Management
    "hr specialist": "کارشناس منابع انسانی",
    "human resources specialist": "کارشناس منابع انسانی",
    "hr manager": "مدیر منابع انسانی",
    "human resources manager": "مدیر منابع انسانی",
    "product manager": "مدیر محصول",
    "project manager": "مدیر پروژه",
    "technical manager": "مدیر فنی",
    "planning manager": "مدیر برنامه ریزی",
    "it manager": "مدیر it",
    # Design
    "graphic designer": "طراح گرافیک",
    "گرافیست": "طراح گرافیک",
    "senior graphic designer": "طراح گرافیک ارشد",
    "گرافیست ارشد": "طراح گرافیک ارشد",
    "ui/ux designer": "طراح ui/ux",
    "senior ui/ux designer": "طراح ارشد ui/ux",
    "product designer": "طراح محصول",
    # Software & IT (exact role + specialization match)
    "front-end developer": "برنامه نویس front-end",
    "senior front-end developer": "برنامه نویس ارشد front-end",
    "junior front-end developer": "برنامه نویس جونیور front-end",
    "back-end developer": "برنامه نویس back-end",
    "senior back-end developer": "برنامه نویس ارشد back-end",
    "junior back-end developer": "برنامه نویس جونیور back-end",
    "full-stack developer": "برنامه نویس full-stack",
    "senior full-stack developer": "برنامه نویس ارشد full-stack",
    "python developer": "برنامه نویس python",
    "senior python developer": "برنامه نویس ارشد python",
    "java developer": "برنامه نویس java",
    "senior java developer": "برنامه نویس ارشد java",
    "php developer": "برنامه نویس php",
    "senior php developer": "برنامه نویس ارشد php",
    "laravel developer": "برنامه نویس laravel",
    "senior laravel developer": "برنامه نویس ارشد laravel",
    "android developer": "برنامه نویس android",
    "ios developer": "برنامه نویس ios",
    "wordpress developer": "برنامه نویس wordpress",
    "react developer": "برنامه نویس react",
    "senior react developer": "برنامه نویس ارشد react",
    "react native developer": "برنامه نویس react native",
    "senior react native developer": "برنامه نویس ارشد react native",
    "devops engineer": "مهندس devops",
    "senior devops engineer": "مهندس ارشد devops",
    # Bilingual redundant parenthetical equivalents
    "کارشناس فناوری اطلاعات it": "کارشناس it",
    "کارشناس فناوری اطلاعات": "کارشناس it",
    "کارشناس seo seo": "کارشناس seo",
    "کارشناس تضمین کیفیت qa": "کارشناس تضمین کیفیت",
    "کارشناس qa": "کارشناس تضمین کیفیت",
    "کارشناس هوش تجاری bi": "کارشناس هوش تجاری",
    "کارشناس bi": "کارشناس هوش تجاری",
    "کارشناس ایمنی hse": "کارشناس hse",
    "کارشناس ارتباط با مشتریان crm": "کارشناس crm",
    "کارشناس مرکز تماس call center": "کارشناس مرکز تماس",
    "کارشناس شبکه های اجتماعی social media": "کارشناس شبکه های اجتماعی",
    "نماینده علمی": "نماینده علمی مدرپ",
}

# Known borderline / overlapping occupation pairs -> flag for REVIEW instead of merging
REVIEW_EQUIV_GROUPS = [
    {"حسابدار", "کارشناس حسابداری"},
    {"منشی", "مسئول دفتر"},
    {"ویزیتور", "بازاریاب"},
    {"آبدارچی", "نظافتچی", "نیروی خدماتی"},
    {"حراست", "نگهبان"},
    {"کارشناس فروش تلفنی", "کارشناس فروش تلفنی مرکز تماس"},
    {"مهندس devops", "کارشناس devops"},
    {"کارشناس خرید", "کارشناس تدارکات"},
]


# =============================================================================
# 2. TEXT CLEANING & FEATURE EXTRACTION
# =============================================================================

def fix_rtl_csharp(text: str) -> str:
    """Fix RTL-scrambled C# tokens like '#C' or '#Back-End - C'."""
    text = re.sub(r"#Back-End\s*[-–]\s*C\b", "Back-End C#", text, flags=re.IGNORECASE)
    text = re.sub(r"\(#Back-End\s*\(C\b", "Back-End (C#)", text, flags=re.IGNORECASE)
    text = re.sub(r"(?:^|(?<=[\s\(\-\/]))#[cC]\b", "C#", text)
    return text


def normalize_unicode(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = (
        text.replace("ي", "ی")
        .replace("ك", "ک")
        .replace("ة", "ه")
        .replace("ۀ", "ه")
        .replace("ـ", "")
        .replace("\u200c", " ")
        .replace("\u200d", "")
        .replace("\u200e", "")
        .replace("\u200f", "")
        .replace("\ufeff", "")
    )
    text = fix_rtl_csharp(text)
    return re.sub(r"\s+", " ", text).strip()


def strip_gender_suffix(text: str) -> tuple[str, bool]:
    """Remove gender qualifiers unless they are intrinsic to the occupation."""
    if GENDER_OCCUPATION_EXCEPTIONS.search(text):
        # Still strip an explicit trailing '- آقا' / '- خانم' if appended after an exception
        trailing = re.sub(
            r"[\s\-–—_/]+\s*(?:آقا|اقا|خانم|خانوم|male|female)\s*$",
            "",
            text,
            flags=re.IGNORECASE,
        ).strip()
        return trailing, (trailing != text)

    cleaned = GENDER_COMPOUND_RE.sub(" ", text)
    # Clean leftover empty parentheses or trailing/leading dashes
    cleaned = re.sub(r"\(\s*\)", "", cleaned)
    cleaned = re.sub(r"[\-–—_/،,]+$", "", cleaned)
    cleaned = re.sub(r"^[\-–—_/،,]+", "", cleaned)
    cleaned = re.sub(r"\s*[-–—]\s*[-–—]\s*", " - ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return text, False
    return cleaned, (cleaned != text)


def balance_and_clean_punct(text: str) -> str:
    """Strip parentheses and normalize punctuation in the semantic key (canonical_title keeps original)."""
    t = text.strip()
    t = t.replace("(", " ").replace(")", " ").replace("[", " ").replace("]", " ")
    t = re.sub(r"\s*[-–—]\s*", " ", t)
    t = re.sub(r"\s*/\s*", "/", t)
    t = re.sub(r"\s+&\s+", " and ", t)
    t = re.sub(r"[،,;:|]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def build_semantic_key(raw_title: str) -> tuple[str, str, list[str]]:
    """
    Returns:
      - clean_display: raw title with only unicode + gender suffix cleaned (for fallback canonical)
      - sem_key: normalized semantic grouping key
      - flags: list of transformations applied
    """
    flags = []
    u = normalize_unicode(raw_title)
    no_gen, had_gender = strip_gender_suffix(u)
    if had_gender:
        flags.append("gender_removed")

    # Clean display form (keeps original casing/language, only gender removed & whitespace tidied)
    clean_display = re.sub(r"\s+", " ", no_gen).strip()

    # Lowercase & punctuation cleanup
    t = balance_and_clean_punct(no_gen).lower()
    if t != no_gen.lower():
        flags.append("punct_normalized")

    # English compound normalizations
    t_eng = t
    for pat, repl in ENGLISH_NORM_SUBS:
        t_eng = re.sub(pat, repl, t_eng, flags=re.IGNORECASE)
    t_eng = re.sub(r"\s+", " ", t_eng).strip()
    if t_eng != t:
        flags.append("english_variant")

    # Persian spelling / spacing normalizations
    t_fa = t_eng
    for pat, repl in PERSIAN_SPELLING_SUBS:
        t_fa = re.sub(pat, repl, t_fa, flags=re.IGNORECASE)
    t_fa = re.sub(r"\s+", " ", t_fa).strip()
    if t_fa != t_eng:
        flags.append("persian_spelling_or_spacing")

    # Canonicalize coordinated Persian pairs: "<prefix> A و B" == "<prefix> B و A"
    m = re.match(r"^(.+?)\s+([^\s\(\)]+)\s+و\s+([^\s\(\)]+)$", t_fa)
    if m:
        prefix, a, b = m.groups()
        # Only reorder if neither A nor B is a seniority/level token
        if a not in SENIORITY_MAP and b not in SENIORITY_MAP and a not in LEVEL_MAP and b not in LEVEL_MAP:
            ordered = " و ".join(sorted([a, b]))
            t_swap = f"{prefix} {ordered}"
            if t_swap != t_fa:
                t_fa = t_swap
                flags.append("coordinated_order")

    # Exact bilingual / synonym lookup
    t_bi = EXACT_BILINGUAL_EQUIV.get(t_fa, t_fa)
    if t_bi != t_fa:
        flags.append("bilingual_or_synonym")

    return clean_display, t_bi, flags


def extract_guardrail_signature(sem_key: str) -> tuple[frozenset, frozenset, frozenset]:
    """
    Extract (seniority, level, specialization) signature.
    Two titles with different signatures are NEVER merged.
    """
    tokens = set(re.findall(r"[\u0600-\u06FF]+|[a-z0-9\.\+#/]+", sem_key.lower()))
    sen = frozenset(SENIORITY_MAP[t] for t in tokens if t in SENIORITY_MAP)
    lvl = frozenset(LEVEL_MAP[t] for t in tokens if t in LEVEL_MAP)
    spec = frozenset(s for s in SPECIALIZATION_TOKENS if (s in tokens or (" " in s and s in sem_key)))
    return sen, lvl, spec


# =============================================================================
# 3. MAIN PIPELINE
# =============================================================================

def load_catalog() -> pd.DataFrame:
    if os.path.exists(INPUT_CSV):
        return pd.read_csv(INPUT_CSV)
    if os.path.exists(INPUT_ZIP):
        with zipfile.ZipFile(INPUT_ZIP, "r") as z:
            with z.open(INPUT_CSV) as f:
                return pd.read_csv(f)
    raise FileNotFoundError(f"Could not find {INPUT_CSV} or {INPUT_ZIP}")


def run_pipeline() -> pd.DataFrame:
    df = load_catalog()
    required = {"title_id", "Jobpost_RawTitle", "normalized_title", "posting_count"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    clean_displays, sem_keys, flag_lists, signatures = [], [], [], []
    for raw in df["Jobpost_RawTitle"].fillna(""):
        cd, sk, fl = build_semantic_key(raw)
        clean_displays.append(cd)
        sem_keys.append(sk)
        flag_lists.append(fl)
        signatures.append(extract_guardrail_signature(sk))

    df["_clean_display"] = clean_displays
    df["_sem_key"] = sem_keys
    df["_flags"] = flag_lists
    df["_sig"] = signatures
    df["_had_gender"] = df["_flags"].apply(lambda f: "gender_removed" in f)
    df["_unbalanced_paren"] = df["Jobpost_RawTitle"].apply(lambda s: s.count("(") != s.count(")"))

    # Final merge group key = (semantic_key, guardrail_signature)
    # Also collapse pure whitespace-only differences within the exact same guardrail signature
    df["_nospace_key"] = df["_sem_key"].str.replace(r"\s+", "", regex=True)
    df["_group_key"] = list(zip(df["_nospace_key"], df["_sig"]))

    # Select canonical_title per group:
    # Prefer: (1) gender-free raw title, (2) balanced parentheses, (3) highest posting_count.
    # If every row in the group had a gender suffix, use the cleaned gender-free display title
    # of the highest-frequency row (never inventing a title, only stripping gender suffix).
    canonical_for_group = {}
    canonical_is_raw = {}
    for gkey, grp in df.groupby("_group_key", sort=False):
        grp_sorted = grp.sort_values(
            by=["_had_gender", "_unbalanced_paren", "posting_count", "title_id"],
            ascending=[True, True, False, True],
        )
        best = grp_sorted.iloc[0]
        if not best["_had_gender"]:
            canonical_for_group[gkey] = best["Jobpost_RawTitle"]
            canonical_is_raw[gkey] = True
        else:
            canonical_for_group[gkey] = best["_clean_display"]
            canonical_is_raw[gkey] = False

    group_sizes = df["_group_key"].value_counts().to_dict()

    # Identify REVIEW candidates:
    # 1. Known borderline occupation pairs (e.g., حسابدار vs کارشناس حسابداری)
    review_key_to_note = {}
    existing_sem_keys = set(df["_sem_key"])
    for rset in REVIEW_EQUIV_GROUPS:
        present = rset & existing_sem_keys
        if len(present) > 1:
            for k in present:
                others = sorted(present - {k})
                review_key_to_note[k] = f"possible_overlap_with:{' | '.join(others)}"

    # 2. High-similarity near-duplicates within the EXACT same guardrail signature
    #    (edit similarity >= 0.90 and <= 2 chars different, not already merged)
    sig_to_unique_groups = defaultdict(list)
    for gkey, grp in df.groupby("_group_key", sort=False):
        sem_k = grp["_sem_key"].iloc[0]
        total_cnt = int(grp["posting_count"].sum())
        sig_to_unique_groups[gkey[1]].append((gkey, sem_k, total_cnt, canonical_for_group[gkey]))

    near_dup_review = {}
    for sig, items in sig_to_unique_groups.items():
        if len(items) < 2 or len(items) > 1500:
            # Bucket by first 3 chars to keep O(N) fast and accurate
            buckets = defaultdict(list)
            for it in items:
                buckets[it[1][:3]].append(it)
            bucket_list = buckets.values()
        else:
            bucket_list = [items]

        for b_items in bucket_list:
            b_items_sorted = sorted(b_items, key=lambda x: -x[2])
            for i in range(len(b_items_sorted)):
                gk_i, sk_i, cnt_i, can_i = b_items_sorted[i]
                if len(sk_i) < 6:
                    continue
                for j in range(i + 1, len(b_items_sorted)):
                    gk_j, sk_j, cnt_j, can_j = b_items_sorted[j]
                    if abs(len(sk_i) - len(sk_j)) > 2:
                        continue
                    if sk_i[:2] != sk_j[:2]:
                        continue
                    ratio = SequenceMatcher(None, sk_i, sk_j).ratio()
                    if ratio >= 0.91:
                        # Mark the lower-frequency one for REVIEW (do NOT merge automatically)
                        if gk_j not in near_dup_review:
                            near_dup_review[gk_j] = (can_i, round(ratio, 3))

    # Build final output rows
    out_rows = []
    for title_id, raw_title, gkey, flags, sem_key, had_gender in zip(
        df["title_id"],
        df["Jobpost_RawTitle"],
        df["_group_key"],
        df["_flags"],
        df["_sem_key"],
        df["_had_gender"],
    ):
        canonical = canonical_for_group[gkey]
        gsize = group_sizes[gkey]

        if raw_title == canonical:
            # Canonical representative of its group
            if sem_key in review_key_to_note:
                decision = "REVIEW"
                confidence = "MEDIUM"
                reason = review_key_to_note[sem_key]
            elif gkey in near_dup_review:
                cand_title, sim = near_dup_review[gkey]
                decision = "REVIEW"
                confidence = "LOW"
                reason = f"near_duplicate_candidate_sim_{sim}_with:{cand_title}"
            else:
                decision = "KEEP"
                confidence = "HIGH"
                reason = "canonical_title"
        else:
            # Title differs from its group's canonical_title
            if gsize == 1 and had_gender:
                # Standalone title whose only change was stripping a gender suffix
                decision = "KEEP"
                confidence = "HIGH"
                reason = "gender_suffix_removed_standalone"
            else:
                decision = "MERGE"
                if "bilingual_or_synonym" in flags:
                    confidence = "HIGH"
                    reason = "unambiguous_bilingual_or_synonym_equivalent"
                elif "coordinated_order" in flags:
                    confidence = "HIGH"
                    reason = "coordinated_word_order_equivalent"
                elif "gender_removed" in flags and len(flags) == 1:
                    confidence = "HIGH"
                    reason = "gender_suffix_removed"
                elif "gender_removed" in flags:
                    confidence = "HIGH"
                    reason = "gender_suffix_and_orthography_normalized"
                elif "persian_spelling_or_spacing" in flags:
                    confidence = "HIGH"
                    reason = "persian_spelling_or_spacing_variant"
                elif "english_variant" in flags:
                    confidence = "HIGH"
                    reason = "english_spelling_or_compound_variant"
                else:
                    confidence = "HIGH"
                    reason = "case_punctuation_or_whitespace_variant"

        out_rows.append(
            {
                "title_id": title_id,
                "canonical_title": canonical,
                "decision": decision,
                "confidence": confidence,
                "reason": reason,
            }
        )

    out_df = pd.DataFrame(out_rows)
    assert len(out_df) == len(df), f"Row count mismatch: {len(out_df)} vs {len(df)}"
    assert set(out_df["title_id"]) == set(df["title_id"]), "title_id mismatch!"
    out_df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
    return df, out_df


if __name__ == "__main__":
    raw_df, res_df = run_pipeline()
    print(f"Processed {len(res_df):,} titles ({raw_df['posting_count'].sum():,} postings)")
    print(f"Unique canonical titles: {res_df['canonical_title'].nunique():,}")
    print("\nDecision breakdown:")
    print(res_df["decision"].value_counts().to_string())
    print("\nConfidence breakdown:")
    print(res_df["confidence"].value_counts().to_string())
    print("\nTop 15 reasons:")
    print(res_df["reason"].value_counts().head(15).to_string())
    print(f"\nSaved to {OUTPUT_CSV}")
