DEGREE_ORDER = {
    "کاردانی": 1,         # associate
    "کارشناسی": 2,        # bachelor
    "کارشناسی ارشد": 3,   # master
    "دکترا": 4,           # doctorate
}

def encode_degrees(degrees):
    """From a list of degree strings, return (min_level, max_level). NaN if none."""
    codes = [DEGREE_ORDER[d] for d in degrees if d in DEGREE_ORDER]
    if not codes:
        return float("nan"), float("nan")
    return min(codes), max(codes)



FIELD_GROUP_MAP = {
    # Management / Business
    "مدیریت - بازرگانی - کسب و کار": "Management & Business",
    "مدیریت توریسم و هتلداری": "Management & Business",
    # Finance / Economics
    "مالی و حسابداری": "Finance & Economics",
    "اقتصاد": "Finance & Economics",
    # IT
    "کامپیوتر - فناوری اطلاعات": "IT & Computer",
    # Engineering
    "مهندسی صنایع": "Engineering",
    "مهندسی مکانیک": "Engineering",
    "مهندسی برق": "Engineering",
    "مهندسی عمران - مهندسی راه آهن": "Engineering",
    "مهندسی شیمی - پلیمر": "Engineering",
    "مهندسی مواد و متالورژی": "Engineering",
    "مهندسی نفت - مهندسی انرژی": "Engineering",
    "مهندسی معدن - زمین شناسی": "Engineering",
    "مهندسی نساجی": "Engineering",
    "مهندسی هوافضا": "Engineering",
    "مهندسی تاسیسات دریایی": "Engineering",
    "مهندسی پزشکی": "Engineering",
    "ایمنی- محیط زیست": "Engineering",
    # Technical / Technician
    "کاردانی فنی - تکنسین": "Technical & Technician",
    # Science
    "شیمی": "Science",
    "ریاضی و آمار": "Science",
    "فیزیک": "Science",
    "زیست شناسی - علوم زیستی - علوم آزمایشگاهی": "Science",
    "بیوتکنولوژی": "Science",
    # Health
    "پزشکی - دامپزشکی - پرستاری - تغذیه": "Health & Medical",
    "داروسازی": "Health & Medical",
    "تربیت بدنی": "Health & Medical",
    # Social Sciences / Humanities / Law
    "علوم اجتماعی و جامعه شناسی - روانشناسی- آموزش- علوم تربیتی": "Social Sciences & Humanities",
    "علوم سیاسی": "Social Sciences & Humanities",
    "حقوق": "Social Sciences & Humanities",
    "زبان و ادبیات": "Social Sciences & Humanities",
    "فلسفه - الهیات و معارف": "Social Sciences & Humanities",
    "تاریخ - جغرافیا - باستان شناسی": "Social Sciences & Humanities",
    # Arts / Media / Architecture
    "هنر": "Arts, Media & Architecture",
    "معماری و شهرسازی": "Arts, Media & Architecture",
    "ارتباطات - رسانه - روابط عمومی - کتابداری": "Arts, Media & Architecture",
    # Agriculture / Food
    "صنایع غذایی - کشاورزی": "Agriculture & Food",
}


def field_group_first(fields):
    """Group of the first listed field. NaN if none or unmapped."""
    if not fields:
        return float("nan")
    return FIELD_GROUP_MAP.get(fields[0], float("nan"))

def n_distinct_groups(fields):
    groups = {FIELD_GROUP_MAP[f] for f in fields if f in FIELD_GROUP_MAP}
    return len(groups) if groups else float("nan")

def fields_as_text(fields):
    """All unique FieldType values joined with ' | ' (NaN if none)."""
    if not fields:
        return float("nan")
    unique = list(dict.fromkeys(fields))   # remove duplicates, keep order
    return " | ".join(unique)