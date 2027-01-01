# JobVision Job Market Analysis

## 1. Project description

This project analyzes about **364,838 job ads (43 columns)** published by JobVision, one of Iran's largest job websites. We act as a data team and turn the ads into decisions for business owners, HR managers, job seekers and policymakers: how much to pay, when to post, and what to ask for in an ad.

The analysis has four parts:

| Part | Topic |
|---|---|
| A | Cleaning, feature building and first exploration (EDA) |
| B | Time, location and industry analysis |
| C | Salary modeling and what drives pay |
| D | Clustering job titles and employers |

Final deliverables: a management report in Persian ([web page](reports/index.html), [PDF](reports/management_report.pdf)), a 13-page version of it ([PDF](reports/management_report_short.pdf)), a 15-minute presentation ([speaking guide](presentation/presentation_guide.pdf)), and this repository.

### Team

| Member | GitHub | LinkedIn |
|---|---|---|
| Amirreza Shirkavand (امیررضا شیرکوند) | [ShirkavandDev](https://github.com/ShirkavandDev) | [shirkavnd](https://www.linkedin.com/in/shirkavnd/) |
| Abolfazl Moradi (ابوالفضل مرادی) | [Abolfazl-Moradi006](https://github.com/Abolfazl-Moradi006) | [abolfazl-moradi006](https://www.linkedin.com/in/abolfazl-moradi006) |
| Ashkan Minaeipour (اشکان مینایی‌پور) | [Amirsalar1o](https://github.com/Amirsalar1o) | [ashkan-minaiepour07](https://www.linkedin.com/in/ashkan-minaiepour07) |

This is the project of the course "Data Analysis with Python", held by the Daghigheh school of data processing and analysis (مدرسهٔ پردازش و تحلیل داده دقیقه) and Sharif University of Technology.

## 2. Dataset source and license

- **Source:** [JobVision/JobVision_Jobposts_Dataset](https://huggingface.co/datasets/JobVision/JobVision_Jobposts_Dataset) on Hugging Face
- **Publisher:** JobVision
- **Period:** March 2022 to March 2024 (month-level only)
- **License:** **CC BY-NC 4.0**. Non-commercial use is allowed, and **attribution to JobVision is required**.

The raw data is **not** stored in this repository. See section 5 for how to get it.

## 3. Folder structure

```
JobVision-Jobposts-Data-Analysis/
├── README.md
├── requirements.txt
├── pyproject.toml          # makes src/ importable in notebooks
├── download_data.py        # downloads the raw data and converts it to parquet
├── data/
│   ├── raw/                # original CSV (ignored by git)
│   ├── interim/            # raw parquet and temporary files (ignored by git)
│   └── processed/          # feature table, multi-hot and one-hot tables
├── notebooks/              # 00 to 16 (plus 02b), the story of the analysis
├── src/                    # reusable code: config, parsers, encoders, working-hours parser, cleaning, plots, date tools
├── tests/                  # unit tests (python -m unittest discover -s tests -t .)
├── outputs/
│   ├── figures/
│   └── tables/
├── docs/                   # data dictionary and project notes
├── reports/                # full and short management report (web page and PDF), and the script that builds them
└── presentation/           # speaking guide for the 15-minute presentation (Persian, PDF)
```

## 4. Environment setup

**Python version:** `3.12`
```bash
# 1. Clone the repository
git clone https://github.com/Abolfazl-Moradi006/JobVision-Jobposts-Data-Analysis.git
cd JobVision-Jobposts-Data-Analysis

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install the exact library versions
pip install -r requirements.txt

# 4. Install the project code (makes `src/` importable from every notebook)
pip install -e .
```

Everyone must use the versions in `requirements.txt`. When you add a library, pin its version and update the file in your Pull Request.

**Troubleshooting:** if a notebook shows `ModuleNotFoundError: No module named 'src'`, run `pip install -e .` from the project root in the same environment your Jupyter kernel uses, then restart the kernel.

## 5. How to download the data

From the project root, run:

```bash
python download_data.py
```

The script:
1. Uses a CSV already in `data/raw/` if there is one, otherwise downloads from Hugging Face.
2. Converts it to parquet in `data/interim/jobposts_raw.parquet`.
3. Checks that the data has about 364,838 rows and 43 columns.

It is safe to run twice: steps that are already done are skipped.

**If the download fails:** get the CSV from the Hugging Face page, place it in `data/raw/`, and run the script again.

## 6. How to run the notebooks

Make sure you ran `pip install -e .` (section 4), then run `download_data.py` and open the notebooks in order. Shared settings (paths, `RANDOM_STATE = 42`) come from `src/config.py`.

| Step | Notebook | Needs | Produces |
|---|---|---|---|
| 0 | `download_data.py` | internet or CSV in `data/raw/` | `data/interim/jobposts_raw.parquet` |
| 1 | `00_data_inspection` | raw parquet | `data/interim/jobposts_base.parquet`, dataset findings |
| 2 | `01_missing_values` | `jobposts_base.parquet` | missing-value table, salary-hiding tests, `outputs/tables/weak_groups.csv`, disclosure-rate figures |
| 3 | `02_feature_engineering` | `data/interim/jobposts_base.parquet` | `data/processed/jobposts_features.parquet` (76 columns), 7 separate tables in `data/processed/` (see below), mapping dictionary in `outputs/tables/` |
| 3b | `02b_working_hours_parser` | `data/processed/jobposts_features.parquet` | 11 working-hours columns added to the same file (same rows), validation and parse-rate tables in `outputs/tables/` (see `docs/Working_Hours_Parser.md`) |
| 4 | `03_income_per_hour` | `data/processed/jobposts_features.parquet`, the saved title files in `data/processed/ai_title_cleaning/` | `data/processed/jobposts_features_with_income_per_hour.parquet` (hourly income in million Toman), the same index in Toman added to the feature table, updated title files in `data/processed/ai_title_cleaning/`, income tables in `outputs/tables/` |
| 5 | `04_distributions_relationships` | `data/processed/jobposts_features_with_income_per_hour.parquet` (from notebook 03) | distributions, outliers, correlations (hourly income in thousand Toman) |
| 6 | `05_seasonality` | `data/processed/jobposts_features.parquet` | monthly and seasonal index, seasonality by industry; `season_*` tables and figures |
| 7 | `06_wage_dynamics_inflation` | `data/processed/jobposts_features.parquet`, prices are typed in the notebook with their source | offered salary vs consumer prices, growth by job and industry; `wage_*` tables, `cpi_monthly_sci.csv` |
| 8 | `07_geography` | `data/processed/jobposts_features.parquet`, `data/interim/jobposts_base.parquet` (duplicate check) | ads per province, ads per 100,000 people (2016 census), provinces with very few ads, job vs company province; 7 `province_*.csv` tables and 3 figures |
| 9 | `08_industry_job_sectors` | `data/processed/jobposts_features.parquet` | industry by job category tables, top titles and skills; `industry_*` tables |
| 10 | `09_salary_modeling` | `data/processed/jobposts_features.parquet` | salary models of two periods, variable ranking; `salary_model_*` tables |
| 11 | `10_gender` | `data/processed/jobposts_features.parquet` | gender conditions, tests and regression; `gender_*` tables |
| 12 | `11_sector_share_change` | `data/processed/jobposts_features.parquet` | growing and shrinking job categories and industries; `sector_share_*` tables |
| 13 | `12_education_vs_experience` | `data/processed/jobposts_features.parquet` | value of a degree and of a year of experience; `edu_experience_*` tables |
| 14 | `13_peak_income_age` | `data/processed/jobposts_features.parquet` | salary by requested age; `age_*` tables |
| 15 | `14_job_clustering` | `data/processed/jobposts_features.parquet` | 12 families of job titles; `cluster_*` tables, `data/processed/job_clusters.parquet` |
| 16 | `15_employer_clustering_optional` | | optional, not done |
| 17 | `16_extra_analysis` | `data/processed/jobposts_features.parquet` | skill premium, remote work, salary guide; `extra_*` tables |
| 18 | `python reports/build_report.py` | feature table and `outputs/tables/` | `reports/index.html`, `reports/short_report.html` |


> `data/interim/` is ignored by git, so run `download_data.py` and then `00_data_inspection` to create `jobposts_base.parquet` before the other notebooks.

To make the PDFs, open `reports/index.html` and `reports/short_report.html` in Chrome or Edge and print it to PDF (A4, background graphics on).

## 7. Main findings

- Part A: Only 33.1% of ads (120,808 of 364,838) show a salary, and the rest hide it completely. Hiding is **not random**: it depends mainly on company size (disclosure falls from 43.5% for 11-50 employees to 16.6% for 1001-5000), then on job category and industry (banking 12.1% and telecom 13.6% hide most, healthcare 53.5% hides least, or 43.5% without its repeated phone sales ads). Salary results therefore describe only the ads that show their salary. Salaries are in millions of Toman per month.
- Part A (features): We built 27 new columns plus 7 separate multi-hot and one-hot tables, with no parsing failures in any JSON column. About 53% of ads state no education, 46% no software skills and 64% no language requirement, and these stay missing (not 0). A bachelor's degree is the lowest accepted level in about 82% of ads that state education, Excel, Word and PowerPoint are the most requested skills, and English is 98.7% of language requirements. Full-time jobs are 87.3% of ads, and 55.7% state no gender preference (among ads with a preference, 59.4% ask for men).
- Part B (geography): Tehran has 64.6% of the ads with 16.6% of the population, and 5 provinces hold 80% of the ads. Per 100,000 people, Tehran (1,775) and Alborz (700) lead, and Sistan & Baluchestan (49) is last. Twelve provinces have less than 0.5% of the ads each, and about 90% of their ads come from companies based in another province. Population is from the 2016 census of the Statistical Centre of Iran.
- Part B (time): Dey, Mehr and Aban have the most ads and Esfand has one third of a normal month. The pattern is similar in both years (correlation 0.88).
- Part B (wages): in 11 equal months, the typical offered salary grew 52% and prices grew 42%, so the real gain is about 7%. 36 of 38 job categories grew faster than prices when repeated ads count once.
- Part B (industries): finance, sales and office jobs are needed in all 33 compared industries. Insurance is the most concentrated one (45% of its ads are one job category).
- Part C (salary model): job category and experience are far ahead of all other factors (R² 0.52 and 0.47 in the two periods).
- Part C (gender): 44% of the ads state a gender. Ads for women offer 18% less than ads for men, and 8% less in similar jobs.
- Part C (share change): professional sales fell from 12.4% to 9.4% of the ads and software from 5.2% to 3.6%. Digital marketing grew from 2.6% to 4.1%.
- Part C (degree and age): one year of experience goes with 10.4% more salary and one degree level with 8.1%. There is no salary peak up to age 45, and 79% of the ads with an age range do not accept people over 40.
- Part D: 808 job titles form 12 families by skills. Three office families hold 70% of these ads.

## 8. Limitations

- **No hiring outcomes.** The data has no information about who was hired, how long hiring took, or how many people applied. We describe market practice, not what "works".
- **Offered ranges, not actual pay.** Salaries are what employers advertise.
- **Hidden salaries are not random.** Only 33% of ads show a salary, and hiding is linked to company size, job category and industry. Large companies, banks, telecom firms and office or tech roles are under-represented in every salary result. We use this as a warning, and no salaries were imputed.
- **Thin groups.** Some job categories have fewer than 30 shown salaries and are listed in `outputs/tables/weak_groups.csv`. Salary averages and rankings are not reported for them.
- **Employer requirements, not worker facts.** Gender and age columns show what employers ask for, not who gets the job.
- **Short period.** About 25 months is too short to claim long-term trends or formal seasonality.
- **No company ID.** Employers cannot be grouped, so employer clustering is done on ad rows.
- **Calendar mismatch.** The data uses Gregorian months, so the match with Jalali months is approximate.
- **Missing means "not specified".** Empty education, skills, language and benefit fields stay missing, not 0, because the data cannot tell "no requirement" from "not stated". Results about them describe only the ads that state them. The disability-support column is 95% missing and should be used with care.
- **Hand-made groupings.** The 10 field-of-study groups and the English spellings of 25 Persian-only software names were made by hand and are documented in the mapping dictionary.
- **Ordered codes give order, not distance.** Company size and age buckets have unequal widths.

**Outside data:** consumer prices ([Statistical Centre of Iran](https://amar.org.ir/Portals/0/Articles/shg0212.pdf), used in notebook 06) and province population (2016 census, used in notebook 07).

## 9. Team workflow

- One branch per issue, named like `issue-3-missing-values`.
- Changes go into `main` through a Pull Request, reviewed by at least one teammate.
- Never commit raw data or large files.

## 10. Credits

Dataset by **JobVision**, released under CC BY-NC 4.0.