"""Build the two reports (index.html and short_report.html) from their templates and the tables in outputs/tables.

Run from the project root:  python reports/build_report.py
Every chart is drawn from a saved table, so the report always shows the numbers of the notebooks.
"""
import base64
import json
import sys
from html import escape
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TABLES = ROOT / "outputs" / "tables"
sys.path.insert(0, str(ROOT))
from reports.names_fa import AGE, CLUSTER, FACTOR, INDUSTRY, JOB, MONTHS, PROVINCE, SKILL  # noqa: E402


# ---------- numbers and small helpers ----------
def fa(value, digits=0, sign=False):
    """Number with Persian digits, for example 1234.5 -> ۱٬۲۳۴٫۵"""
    text = f"{value:+,.{digits}f}" if sign else f"{value:,.{digits}f}"
    if float(text.replace(",", "")) == 0:
        text = text.lstrip("+-")
    text = text.translate(str.maketrans("0123456789,.-", "۰۱۲۳۴۵۶۷۸۹٬٫−"))
    return f'<bdi dir="ltr">{text}</bdi>' if text[0] in "+−" else text


def pct(value, digits=0, sign=False):
    text = fa(value, digits, sign)
    return text.replace("</bdi>", "٪</bdi>") if text.startswith("<bdi") else text + "٪"


def plain(text):
    return text.replace('<bdi dir="ltr">', "").replace("</bdi>", "")


def read(name):
    return pd.read_csv(TABLES / f"{name}.csv")


def table(head, rows, numeric_from=1):
    """Plain HTML table: the 'data of this chart' view."""
    cells = lambda row, tag: "".join(
        f'<{tag}{" class=num" if i >= numeric_from else ""}>{c}</{tag}>' for i, c in enumerate(row))
    body = "".join(f"<tr>{cells(r, 'td')}</tr>" for r in rows)
    return f'<div class="scroll"><table><thead><tr>{cells(head, "th")}</tr></thead><tbody>{body}</tbody></table></div>'


counter = {"n": 0}


def figure(title, sub, chart, data, source, note=""):
    """Chart with a message title, a subtitle that names the measure, its source and its table."""
    counter["n"] += 1
    n = fa(counter["n"])
    note = f"<br>{note}" if note else ""
    return f"""<figure class="chart" id="chart-{counter['n']}">
<figcaption><strong>نمودار {n}. {title}</strong><span>{sub}</span></figcaption>
{chart}
<p class="source">منبع: محاسبهٔ گزارش از داده‌های جاب‌ویژن، دفترچهٔ {source}.{note}</p>
<details><summary>جدول داده‌های نمودار</summary>{data}</details>
</figure>"""


# ---------- chart types ----------
def hbars(rows, fmt, top=None, ref=None, ref_text="", low=0):
    """Horizontal bars. rows: (label, value, color class, tooltip) or None for a gap between groups."""
    values = [r[1] for r in rows if r]
    top = top or max(values)
    line = f'<i class="ref" style="inset-inline-start:{(ref - low) / (top - low) * 100:.2f}%"></i>' if ref is not None else ""
    out = []
    for r in rows:
        if r is None:
            out.append('<div class="gap"></div>')
            continue
        label, v, color, tip = r
        out.append(f'<div class="row" data-tip="{escape(plain(tip), quote=True)}"><span class="lab">{label}</span>'
                   f'<span class="track">{line}<b class="{color}" style="inline-size:{(v - low) / (top - low) * 100:.2f}%"></b>'
                   f'<em>{fmt(v)}</em></span></div>')
    key = f'<p class="key"><i class="dash"></i>{ref_text}</p>' if ref_text else ""
    return f'<div class="hbars">{key}{"".join(out)}</div>'


def diverging(rows, fmt, limit, names):
    """Bars on both sides of zero. Positive to the left (reading direction), negative to the right."""
    out = []
    for label, v, tip in rows:
        size = abs(v) / limit * 50
        side = "pos" if v >= 0 else "neg"
        out.append(f'<div class="row div" data-tip="{escape(plain(tip), quote=True)}"><span class="lab">{label}</span>'
                   f'<span class="track"><b class="{side}" style="inline-size:{size:.2f}%"></b>'
                   f'<em class="{side}" style="--s:{size:.2f}%">{fmt(v)}</em></span></div>')
    key = f'<p class="key"><i class="sw o"></i>{names[0]}<i class="sw b"></i>{names[1]}</p>'
    return f'<div class="hbars">{key}{"".join(out)}</div>'


def columns(rows, fmt, top, ref=None, ref_text=""):
    """Vertical bars; time or order runs from left to right."""
    line = f'<i class="href" style="bottom:{ref / top * 100:.2f}%"></i>' if ref is not None else ""
    bars = "".join(
        f'<div class="col" data-tip="{escape(plain(tip), quote=True)}"><div class="plot">{line}<em style="bottom:{v / top * 100:.2f}%">{fmt(v)}</em>'
        f'<b class="{c}" style="block-size:{v / top * 100:.2f}%"></b></div><span>{label}</span></div>'
        for label, v, c, tip in rows)
    key = f'<p class="key"><i class="dash"></i>{ref_text}</p>' if ref_text else ""
    return f'{key}<div class="cols" dir="ltr">{bars}</div>'


def lines(x, series, low, high, ticks, x_ticks):
    """Line chart: SVG for the lines, HTML for the text, so text never shrinks on a phone."""
    px = lambda i: i / (len(x) - 1) * 100
    py = lambda v: (v - low) / (high - low) * 100
    grid = "".join(f'<i class="grid" style="bottom:{py(t):.2f}%"></i><span class="yt" style="bottom:{py(t):.2f}%">{fa(t)}</span>'
                   for t in ticks)
    paths = "".join(
        f'<polyline class="{c}" points="{" ".join(f"{px(i):.2f},{100 - py(v):.2f}" for i, v in enumerate(vals))}"/>'
        for _, vals, c in series)
    ends = "".join(f'<span class="end {c}" style="bottom:{py(vals[-1]):.2f}%">{name} {fa(vals[-1])}</span>' for name, vals, c in series)
    xt = "".join(f'<span class="xt" style="left:{px(i):.2f}%">{x[i]}</span>' for i in x_ticks)
    hits = "".join(
        f'<i class="hit" style="left:{px(i):.2f}%" data-tip="{x[i]}: ' + "، ".join(f"{n} {plain(fa(v[i]))}" for n, v, _ in series) + '"></i>'
        for i in range(len(x)))
    return (f'<div class="line" dir="ltr">{grid}<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">{paths}</svg>'
            f'{hits}{ends}{xt}</div>')


def stacked(rows, names):
    """100% bars with three parts."""
    out = []
    for label, parts in rows:
        segs = "".join(f'<b class="s{i}" style="inline-size:{p:.2f}%">{pct(p) if p >= 9 else ""}</b>' for i, p in enumerate(parts))
        tip = f"{label}: " + "، ".join(f"{n} {pct(p)}" for n, p in zip(names, parts))
        out.append(f'<div class="row" data-tip="{escape(tip, quote=True)}"><span class="lab">{label}</span><span class="track stack">{segs}</span></div>')
    key = '<p class="key">' + "".join(f'<i class="sw s{i}"></i>{n}' for i, n in enumerate(names)) + "</p>"
    return f'<div class="hbars">{key}{"".join(out)}</div>'


# ---------- charts ----------
def chart_disclosure_size():
    d = read("disclosure_by_company_size") if (TABLES / "disclosure_by_company_size.csv").exists() else None
    if d is None:
        f = pd.read_parquet(ROOT / "data/processed/jobposts_features.parquet", columns=["company_size_ord", "salary_disclosed"])
        d = f.groupby("company_size_ord")["salary_disclosed"].agg(["size", "mean"]).reset_index()
    names = ["کمتر از ۱۰ نفر", "۱۱ تا ۵۰ نفر", "۵۱ تا ۲۰۰ نفر", "۲۰۱ تا ۵۰۰ نفر", "۵۰۱ تا ۱٬۰۰۰ نفر", "۱٬۰۰۱ تا ۵٬۰۰۰ نفر", "بیش از ۵٬۰۰۰ نفر"]
    rows = [(n, r["mean"] * 100, "b" if r["mean"] >= 0.331 else "g", f"{n}: {pct(r['mean'] * 100, 1)} از {fa(r['size'])} آگهی")
            for n, (_, r) in zip(names, d.iterrows())]
    return figure("شرکت‌های بزرگ‌تر کمتر حقوق را اعلام می‌کنند", "سهم آگهی‌های دارای حقوق به تفکیک اندازهٔ شرکت، درصد",
                  hbars(rows, lambda v: pct(v, 1), top=56, ref=33.1, ref_text="میانگین همهٔ آگهی‌ها: ۳۳٫۱٪"),
                  table(["اندازهٔ شرکت", "سهم آگهی‌های دارای حقوق", "تعداد آگهی"],
                        [(n, pct(r["mean"] * 100, 1), fa(r["size"])) for n, (_, r) in zip(names, d.iterrows())]), "۰۱")


def chart_disclosure_industry():
    f = pd.read_parquet(ROOT / "data/processed/jobposts_features.parquet", columns=["Jobpost_IndustryEn", "salary_disclosed"])
    d = f.groupby("Jobpost_IndustryEn")["salary_disclosed"].agg(["size", "mean"])
    d = d[d["size"] >= 500].sort_values("mean")
    pick = pd.concat([d.head(6), d.tail(6)])
    rows = [(INDUSTRY[i], r["mean"] * 100, "g" if k < 6 else "b", f"{INDUSTRY[i]}: {pct(r['mean'] * 100, 1)} از {fa(r['size'])} آگهی")
            for k, (i, r) in enumerate(pick.iterrows())]
    rows.insert(6, None)
    return figure("بانک و مخابرات کمترین شفافیت حقوق را دارند", "شش صنعت با کمترین و شش صنعت با بیشترین سهم آگهی دارای حقوق، درصد",
                  hbars(rows, lambda v: pct(v, 1), top=69, ref=33.1, ref_text="میانگین همهٔ آگهی‌ها: ۳۳٫۱٪"),
                  table(["صنعت", "سهم آگهی‌های دارای حقوق", "تعداد آگهی"],
                        [(INDUSTRY[i], pct(r["mean"] * 100, 1), fa(r["size"])) for i, r in pick.iterrows()]),
                  "۰۱", "صنعت‌هایی که دست‌کم ۵۰۰ آگهی دارند. رقم خدمات درمانی را آگهی‌های پرتکرار فروش تلفنی بالا برده‌اند؛ بدون آن‌ها ۴۳٫۵٪ است.")


def chart_season():
    d = read("season_month_index")
    names = [MONTHS[m] for m in d["jalali_month"]]
    rows = [(n, r.average, "b" if r.average >= 110 else ("o" if r.average < 50 else "g"), f"{n}: ۱۴۰۱ {fa(r._1)}، ۱۴۰۲ {fa(r._2)}")
            for n, r in zip(names, d.itertuples(index=False))]
    return figure("دی و پاییز پررونق‌ترین ماه‌ها هستند و اسفند کم‌رونق‌ترین ماه است",
                  "شاخص تعداد آگهی هر ماه، میانگین ۱۴۰۱ و ۱۴۰۲ (۱۰۰ = ماه معمولی همان سال)",
                  columns(rows, fa, 150, ref=100, ref_text="ماه معمولی = ۱۰۰"),
                  table(["ماه", "۱۴۰۱", "۱۴۰۲", "میانگین"], [(n, fa(a), fa(b), fa(c)) for n, a, b, c in
                        zip(names, d["1401"], d["1402"], d["average"])]), "۰۵")


def chart_wage():
    d = read("wage_vs_inflation")
    order = list(MONTHS.values())
    x = [f"{order[i % 12]} {fa(1401 + i // 12).replace('٬', '')}" for i in range(24)]
    return figure("از اردیبهشت ۱۴۰۲ به بعد، حقوق پیشنهادی از تورم جلو افتاد", "شاخص، فروردین ۱۴۰۱ = ۱۰۰؛ ترکیب شغل‌ها و سابقهٔ کار ثابت نگه داشته شده است",
                  lines(x, [("حقوق پیشنهادی", d["salary_fixed_mix"].tolist(), "b"), ("قیمت‌ها", d["prices"].tolist(), "o")], 90, 225, [100, 125, 150, 175, 200], [0, 6, 12, 18, 23]),
                  table(["ماه", "حقوق پیشنهادی", "قیمت‌ها", "حقوق واقعی"],
                        [(x[i], fa(r.salary_fixed_mix, 1), fa(r.prices, 1), fa(r.real_salary, 1)) for i, r in enumerate(d.itertuples())]),
                  "۰۶", "شاخص قیمت: مرکز آمار ایران.")


def chart_growth():
    d = read("wage_growth_by_category").sort_values("growth_no_repeats_pct", ascending=False)
    pick = pd.concat([d.head(6), d.tail(6)])
    rows = [(JOB[r.category], r.growth_no_repeats_pct, "b" if k < 6 else ("o" if r.growth_no_repeats_pct < 41.6 else "g"),
             f"{JOB[r.category]}: {pct(r.growth_no_repeats_pct)} ({fa(r.ads_P1)} و {fa(r.ads_P2)} آگهی دارای حقوق)")
            for k, r in enumerate(pick.itertuples())]
    rows.insert(6, None)
    return figure("رشد حقوق در همهٔ شغل‌ها یکسان نبود", "رشد حقوق معمول در یک سال، شش دستهٔ بالا و شش دستهٔ پایین از میان ۳۸ دسته، درصد",
                  hbars(rows, pct, top=132, ref=41.6, ref_text="رشد قیمت‌ها در همین بازه: ۴۲٪"),
                  table(["دستهٔ شغلی", "رشد حقوق", "آگهی دورهٔ اول", "آگهی دورهٔ دوم"],
                        [(JOB[r.category], pct(r.growth_no_repeats_pct), fa(r.ads_P1), fa(r.ads_P2)) for r in d.itertuples()]),
                  "۰۶", "یازده ماه سال ۱۴۰۲ در برابر همان ماه‌های ۱۴۰۱؛ آگهی تکراری در هر دوره یک بار شمرده شده است.")


def table_provinces():
    d = read("province_reach").sort_values("ads", ascending=False).head(12)
    rows = "".join(
        f'<tr><td>{PROVINCE[r.province]}</td><td class=num>{fa(r.ads)}</td><td class="bar"><b style="inline-size:{r.share_pct / 64.6 * 58:.1f}%"></b>{pct(r.share_pct, 1)}</td>'
        f'<td class=num>{pct(r.population_share_pct, 1)}</td><td class=num>{fa(r.ads_per_100k)}</td></tr>' for r in d.itertuples())
    return ('<div class="scroll"><table class="big"><caption>جدول ۲. دوازده استان با بیشترین تعداد آگهی</caption><thead><tr><th>استان</th><th class=num>آگهی</th><th>سهم از آگهی‌ها</th>'
            f'<th class=num>سهم از جمعیت</th><th class=num>آگهی به ازای ۱۰۰ هزار نفر</th></tr></thead><tbody>{rows}</tbody></table></div>'
            '<p class="source">منبع: محاسبهٔ گزارش، دفترچهٔ ۰۷. جمعیت از سرشماری ۱۳۹۵ مرکز آمار ایران است.</p>')


def chart_remote():
    d = read("extra_remote_by_place")
    names = ["شغل در تهران", "شغل در استان دیگر، شرکت از بیرون استان", "شغل در استان دیگر، شرکت محلی"]
    rows = [(n, r.remote_pct, "b" if i == 1 else "g", f"{n}: {fa(r.remote_ads)} آگهی دورکاری از {fa(r.ads)}") for i, (n, r) in enumerate(zip(names, d.itertuples()))]
    return figure("دورکاری راه شرکت‌ها به نیروی استان‌های دیگر است", "سهم آگهی‌های دورکاری، درصد", hbars(rows, lambda v: pct(v, 1), top=26),
                  table(["گروه", "سهم دورکاری", "آگهی دورکاری", "همهٔ آگهی‌ها"], [(n, pct(r.remote_pct, 1), fa(r.remote_ads), fa(r.ads)) for n, r in zip(names, d.itertuples())]), "۱۶")


def chart_factors():
    d = read("salary_model_group_importance").pivot(index="group", columns="period", values="r2_drop").sort_values("P2", ascending=False)
    rows = [(FACTOR[g], r.P2 * 100, "b" if i < 2 else "g", f"{FACTOR[g]}: دورهٔ اول {fa(r.P1 * 100, 1)}، دورهٔ دوم {fa(r.P2 * 100, 1)}") for i, (g, r) in enumerate(d.iterrows())]
    return figure("نوع شغل و سابقهٔ کار بیش از هر عامل دیگری با حقوق رابطه دارند", "افت توان توضیح مدل با کنار گذاشتن هر گروه از عوامل، واحد درصد، اسفند ۱۴۰۱ تا بهمن ۱۴۰۲",
                  hbars(rows, lambda v: fa(v, 1), top=11),
                  table(["عامل", "دورهٔ اول", "دورهٔ دوم"], [(FACTOR[g], fa(r.P1 * 100, 1), fa(r.P2 * 100, 1)) for g, r in d.iterrows()]), "۰۹")


def chart_experience():
    d = read("experience_steps")
    rows = [("۰", 0, "g", "بدون سابقه: مبنای مقایسه")]
    rows += [(fa(r.years) if r.years < 10 else "۱۰+", r.effect_pct, "b" if r.years in (5, 10) else "g",
              f"{fa(r.years)} سال: {pct(r.effect_pct, 0)}، بازهٔ اطمینان {pct(r.ci_low)} تا {pct(r.ci_high)}") for r in d.itertuples()]
    return figure("پنج سال سابقه با ۶۷٪ حقوق بیشتر همراه است", "اختلاف حقوق با شغل مشابهِ بدون سابقه، درصد، بر حسب سال سابقهٔ درخواستی",
                  columns(rows, pct, 150),
                  table(["سابقه (سال)", "اختلاف حقوق", "حد پایین", "حد بالا"], [(fa(r.years), pct(r.effect_pct), pct(r.ci_low), pct(r.ci_high)) for r in d.itertuples()]),
                  "۱۲", "عدد ۹ سال بر آگهی‌های کمی تکیه دارد.")


def chart_degree():
    d = read("edu_experience_by_category").sort_values("degree_step_pct", ascending=False)
    keep = ["Pharmacy and chemistry", "Legal", "Electrical engineering", "Network, DevOps and IT support", "Finance and accounting", "Civil engineering",
            "Software development", "Digital marketing and SEO", "Sales and marketing (professional)", "Sellers, visitors and cashiers"]
    p = d[d["category"].isin(keep)]
    clear = p[p["degree_low"] > 0]
    unclear = p[p["degree_low"] <= 0]
    row = lambda r, c: (JOB[r.category], max(r.degree_step_pct, 0), c, f"{JOB[r.category]}: {pct(r.degree_step_pct, 1)}، بازهٔ اطمینان {pct(r.degree_low)} تا {pct(r.degree_high)}")
    rows = [row(r, "b") for r in clear.itertuples()] + [None] + [row(r, "g") for r in unclear.itertuples()]
    real = {JOB[r.category]: r.degree_step_pct for r in p.itertuples()}
    html = hbars(rows, lambda v: "", top=36)
    for name, v in real.items():  # the label shows the real value, also when it is below zero
        mark = f'<span class="lab">{name}</span>'
        start = html.index(mark)
        html = html[:start] + html[start:].replace("<em></em>", f"<em>{pct(v)}</em>", 1)
    return figure("ارزش مدرک به رشته بستگی دارد", "تغییر حقوق با یک مقطع تحصیلی بالاتر در شغل و سابقهٔ مشابه، درصد",
                  html.replace('<div class="hbars">', '<div class="hbars"><p class="key"><i class="sw b"></i>اثر روشن<i class="sw g"></i>اثر نامشخص</p>'),
                  table(["دستهٔ شغلی", "یک مقطع بالاتر", "حد پایین", "حد بالا", "یک سال سابقه"],
                        [(JOB[r.category], pct(r.degree_step_pct, 1), pct(r.degree_low, 1), pct(r.degree_high, 1), pct(r.year_pct, 1)) for r in d.itertuples()]), "۱۲")


def chart_share():
    d = read("sector_share_by_category").sort_values("change_points", ascending=False)
    p = pd.concat([d.head(5), d.tail(5)])
    tip = lambda r: f"{JOB[r.category]}: از {pct(r.share_P1, 1)} به {pct(r.share_P2, 1)}؛ تعداد آگهی {pct(r.growth_ads_pct, 0, True)}"
    return figure("سهم فروش تخصصی و نرم‌افزار کم شد و سهم دیجیتال مارکتینگ بالا رفت", "تغییر سهم هر دسته از کل آگهی‌ها میان دو دوره، واحد درصد",
                  diverging([(JOB[r.category], r.change_points, tip(r)) for r in p.itertuples()], lambda v: fa(v, 1, True), 4.2, ("سهم کمتر", "سهم بیشتر")),
                  table(["دستهٔ شغلی", "دورهٔ اول", "دورهٔ دوم", "تغییر سهم", "رشد تعداد آگهی"],
                        [(JOB[r.category], pct(r.share_P1, 1), pct(r.share_P2, 1), fa(r.change_points, 1, True), pct(r.growth_ads_pct, 0, True)) for r in d.itertuples()]), "۱۱")


def chart_gender():
    d = read("gender_by_category").set_index("category")
    keep = ["Drivers and couriers", "Technicians and skilled workers", "Civil engineering", "Labour and service staff", "Sales and marketing (professional)",
            "Finance and accounting", "Software development", "UI/UX design", "Nurses and medical assistants", "Office and admin"]
    return figure("ترجیح جنسیتی در کارهای فنی و دفتری شدید و در شغل‌های دیجیتال کم‌رنگ است", "سهم آگهی‌ها بر اساس ترجیح جنسیتی کارفرما، ده دستهٔ منتخب، درصد",
                  stacked([(JOB[c], d.loc[c, ["male", "any", "female"]].tolist()) for c in keep], ["مرد", "بدون ترجیح", "زن"]),
                  table(["دستهٔ شغلی", "مرد", "بدون ترجیح", "زن", "تعداد آگهی"], [(JOB[c], pct(r.male, 1), pct(r["any"], 1), pct(r.female, 1), fa(r.ads)) for c, r in d.iterrows()]), "۱۰")


def chart_skills():
    d = read("extra_skill_premium")
    d = d[d["clear"]].sort_values("premium_pct", ascending=False)
    keep = ["linux", "git", "server_virtualization_esx_vmware_and", "altium_designer", "google_tag_manager", "python", "holoo", "microsoft_word", "microsoft_excel", "adobe_photoshop"]
    p = d[d["skill"].isin(keep)]
    tip = lambda r: f"{SKILL[r.skill]}: {pct(r.premium_pct, 1, True)}، {fa(r.salary_ads)} آگهی دارای حقوق"
    strip = lambda s: s.replace("<bdi>", "").replace("</bdi>", "")
    return figure("مهارت‌های فنی با حقوق بالاتر و نرم‌افزارهای دفتری با حقوق پایین‌تر همراه‌اند", "اختلاف حقوق آگهی‌هایی که مهارت را نام برده‌اند با شغل مشابه، درصد",
                  diverging([(SKILL[r.skill], r.premium_pct, strip(tip(r))) for r in p.itertuples()], lambda v: pct(v, 1, True), 14, ("حقوق کمتر", "حقوق بیشتر")),
                  table(["مهارت", "اختلاف حقوق", "حد پایین", "حد بالا", "آگهی"],
                        [(SKILL[r.skill], pct(r.premium_pct, 1, True), pct(r.ci_low, 1, True), pct(r.ci_high, 1, True), fa(r.salary_ads)) for r in d.itertuples()]), "۱۶")


def chart_age():
    d = read("age_band_effects")
    d = d[d["age_band"] != "over 45"]
    a = d[d["model"] == "month only"].set_index("age_band")["difference_pct"]
    b = d[d["model"] == "all controls"].set_index("age_band")["difference_pct"]
    names = [AGE[i] for i in a.index]
    x = [n for n in names]
    return figure("بیشترِ رشد حقوق با سن، در واقع رشد با سابقه و نوع شغل است", "اختلاف حقوق با گروه ۲۸ تا ۳۰ سال بر حسب میانهٔ سنِ خواسته‌شده در آگهی، درصد",
                  lines(x, [("همهٔ آگهی‌ها", a.tolist(), "g"), ("شغل‌های مشابه", b.tolist(), "b")], -35, 105, [0, 25, 50, 75, 100], range(0, 9, 2)),
                  table(["میانهٔ سن", "همهٔ آگهی‌ها", "شغل‌های مشابه"], [(n, pct(p, 1, True), pct(q, 1, True)) for n, p, q in zip(names, a, b)]), "۱۳")


def table_clusters():
    d = read("cluster_summary")
    total = d["ads"].sum()
    rows = "".join(
        f'<tr><td>{CLUSTER[r.name]}</td><td class="bar"><b style="inline-size:{r.ads / total * 100 * 1.6:.1f}%"></b>{pct(r.ads / total * 100)}</td>'
        f'<td class=num>{fa(r.titles)}</td><td class=num>{fa(r.mean_experience, 1)}</td><td class=num>{pct(r.degree_stated_pct)}</td><td class=num>{fa(r.median_salary, 1 if r.median_salary % 1 else 0)}</td></tr>'
        for r in d.sort_values("ads", ascending=False).rename(columns={"name": "name"}).itertuples(index=False))
    return ('<div class="scroll"><table class="big"><caption>جدول ۳. دوازده خانوادهٔ شغلی بر پایهٔ مهارت‌ها</caption><thead><tr><th>خانوادهٔ شغلی</th><th>سهم از آگهی‌ها</th>'
            '<th class=num>عنوان شغلی</th><th class=num>میانگین سابقه (سال)</th><th class=num>ذکر مدرک</th><th class=num>میانهٔ حقوق (میلیون تومان)</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div><p class="source">منبع: محاسبهٔ گزارش، دفترچهٔ ۱۴. سهم‌ها از ۲۱۲٬۴۲۰ آگهی خوشه‌بندی‌شده حساب شده است.</p>')


def salary_guide():
    """Data for the only interactive part: the salary range of one job category."""
    d = read("extra_salary_guide")
    exp = {"No experience": "بدون سابقه", "1-2 years": "۱ تا ۲ سال", "3-5 years": "۳ تا ۵ سال", "6-10 years": "۶ تا ۱۰ سال", "6+ years": "۶ سال و بیشتر", "Over 10 years": "بیش از ۱۰ سال"}
    d["job"] = d["category"].map(JOB)
    d["exp"] = d["exp_group"].map(exp)
    assert d[["job", "exp"]].notna().all().all(), d[d[["job", "exp"]].isna().any(axis=1)]
    order = d.groupby("job")["ads"].sum().sort_values(ascending=False).index
    guide = {j: d.loc[d["job"] == j, ["exp", "ads", "p25", "median", "p75"]].values.tolist() for j in order}
    one = lambda v: fa(v, 1 if round(v, 1) % 1 else 0)
    rows = [(j, e, f"{one(a)} تا {one(b)}", one(m), fa(n)) for j in order for e, n, a, m, b in guide[j]]
    options = "".join(f"<option>{j}</option>" for j in order)
    return options, json.dumps(guide, ensure_ascii=False), table(["دستهٔ شغلی", "سابقه", "نیمهٔ میانی (میلیون تومان)", "میانه", "آگهی"], rows, 2)


# ---------- text shared by the two reports ----------
UNIT_NOTE = ("<li>در معرفی داده، واحد حقوق «تومان» نوشته شده است. چون رقم‌ها میان ۲ و ۱۰۰ هستند، "
             "آن‌ها را میلیون تومان در ماه در نظر گرفته‌ایم.</li>")


AI_STATEMENT = (
    "<p>در انجام این پروژه از ابزارهای هوش مصنوعی <bdi>Gemini Neon (Google)</bdi> و <bdi>Claude Opus 5.6 (Anthropic)</bdi> "
    "برای کدنویسی و رفع خطا، پیشنهادهای تحلیلی، نگارش بخشی از متن دفترچه‌ها و گزارش، ترجمه، گردآوری داده‌های تورم و جمعیت "
    "و بازبینی نهایی کمک گرفته شده است. اعضای گروه همهٔ تحلیل‌ها، کدها، نمودارها و متن نهایی را بازبینی، اصلاح و تأیید کرده‌اند "
    "و مسئولیت صحت و اصالت این اثر بر عهدهٔ آن‌هاست.</p>")


def logos():
    """The two organisers of the course on the cover, with their logos."""
    out = []
    for name, title in [("daqiqe", "مدرسهٔ پردازش و تحلیل داده دقیقه"), ("sharif", "دانشگاه صنعتی شریف")]:
        for kind, mime in [("svg", "svg+xml"), ("png", "png")]:
            file = HERE / f"assets/logos/{name}.{kind}"
            if file.exists():
                data = base64.b64encode(file.read_bytes()).decode()
                out.append(f'<div><span><img src="data:image/{mime};base64,{data}" alt="نشان {title}"></span><strong>{title}</strong></div>')
    return f'<div class="orgs"><p>برگزارکنندگان دوره</p>{"".join(out)}</div>'


# contents of the short report: section id, title, page in the PDF
TOC = [("s1", "۱. چکیده", 3), ("s2", "۲. مقدمه", 4), ("s3", "۳. مجموعه‌داده و روش پژوهش", 4), ("s31", "۳-۱. معرفی مجموعه‌داده", 4),
       ("s32", "۳-۲. پاک‌سازی و آماده‌سازی داده‌ها", 4), ("s33", "۳-۳. تعریف شاخص‌ها", 5), ("s34", "۳-۴. ابزارها و محیط اجرا", 5),
       ("s4", "۴. مرور کلی بازار", 6), ("s41", "۴-۱. زمان انتشار آگهی", 6), ("s42", "۴-۲. جغرافیا و دورکاری", 6), ("s43", "۴-۳. ترکیب شغل‌ها", 6),
       ("s44", "۴-۴. سطح حقوق", 7), ("s5", "۵. یافته‌های کلیدی", 8), ("s51", "۵-۱. دو آگهی از هر سه آگهی، حقوق را اعلام نمی‌کنند", 8),
       ("s52", "۵-۲. حقوق پیشنهادی ۷٪ بیش از تورم رشد کرد", 8), ("s53", "۵-۳. نوع شغل و سابقه مهم‌ترین عوامل حقوق‌اند", 9),
       ("s54", "۵-۴. یک مقطع تحصیلی بالاتر کمتر از یک سال سابقه می‌ارزد", 10), ("s55", "۵-۵. جنسیت و سن بخشی از بازار را می‌بندند", 10),
       ("s6", "۶. پیشنهادها", 11), ("s61", "۶-۱. جدول حقوق بر پایهٔ شغل و سابقه", 11), ("s62", "۶-۲. اعلام بازهٔ حقوق و ساعت کار", 11),
       ("s63", "۶-۳. حذف شرط‌های غیرضروری", 11), ("s7", "۷. پاسخ به پرسش‌های پژوهش", 12), ("s8", "۸. محدودیت‌های پژوهش", 12),
       ("s9", "۹. نتیجه‌گیری", 12), ("s10", "۱۰. بیانیهٔ استفاده از ابزارهای هوش مصنوعی", 13), ("s11", "۱۱. منابع", 13), ("s12", "۱۲. واژگان", 13)]


def build(template, output, parts):
    page = (HERE / template).read_text(encoding="utf-8")
    counter["n"] = 0
    charts = {n[len("chart_"):]: f for n, f in globals().items() if n.startswith("chart_")}
    # charts are numbered in the order they appear on the page
    for name in sorted((c for c in charts if "{{" + c + "}}" in page), key=lambda c: page.index("{{" + c + "}}")):
        page = page.replace("{{" + name + "}}", charts[name]())
    for key, value in parts.items():
        page = page.replace("{{" + key + "}}", value)
    assert "{{" not in page, page[page.index("{{"):][:60]
    # one self-contained file: styles, script, logos and font go inside the page, so it can be sent by email
    font = base64.b64encode((HERE / "assets/fonts/Vazirmatn.woff2").read_bytes()).decode()
    for name in ["style", "short"]:
        style = (HERE / f"assets/{name}.css").read_text(encoding="utf-8").replace("fonts/Vazirmatn.woff2", "data:font/woff2;base64," + font)
        page = page.replace(f'<link rel="stylesheet" href="assets/{name}.css">', f"<style>\n{style}</style>")
    script = (HERE / "assets/report.js").read_text(encoding="utf-8")
    page = page.replace('<script src="assets/report.js"></script>', f"<script>\n{script}</script>")
    (HERE / output).write_text(page, encoding="utf-8", newline="\n")
    print(f"reports/{output} written,", counter["n"], "charts")


def main():
    options, guide, guide_table = salary_guide()
    shared = {"logos": logos(), "unit_note": UNIT_NOTE}
    build("template.html", "index.html", {**shared, "provinces": table_provinces(), "clusters": table_clusters(), "guide_options": options,
                                          "guide_data": guide, "guide_table": guide_table, "ai": AI_STATEMENT})
    toc = "".join(f'<li data-p="{fa(p)}"{"" if title.split(".")[0].count("-") else " class=ch"}><a href="#{i}">{title}</a></li>' for i, title, p in TOC)
    build("template_short.html", "short_report.html", {**shared, "toc": toc, "ai": AI_STATEMENT})


if __name__ == "__main__":
    main()
