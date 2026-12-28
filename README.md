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

Final deliverables: a PDF report, a 15-minute presentation (PDF), and this repository.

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
├── notebooks/              # 00 to 15 (plus 02b), the story of the analysis
├── src/                    # reusable code: config, parsers, encoders, working-hours parser, cleaning, plots, date tools
├── tests/                  # unit tests (python -m unittest discover -s tests -t .)
├── outputs/
│   ├── figures/
│   └── tables/
├── docs/                   # data dictionary and project notes
├── report/
└── presentation/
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
| 6 | `05_seasonality` | feature table | monthly and seasonal patterns |
| 7 | `06_wage_dynamics_inflation` | feature table, price index | real-wage analysis |
| 8 | `07_geography` | `data/processed/jobposts_features.parquet`, `data/interim/jobposts_base.parquet` (duplicate check) | ads per province, ads per 100,000 people (2016 census), provinces with very few ads, job vs company province; 7 `province_*.csv` tables and 3 figures |
| 9 | `08_industry_job_sectors` | feature table | industry by job-category tables |
| 10 | `09_salary_modeling` | feature table | salary models, variable ranking |
| 11 | `10_gender` | feature table | gender tests and regression |
| 12 | `11_sector_share_change` | feature table | growing and shrinking sectors |
| 13 | `12_education_vs_experience` | feature table | degree vs experience value |
| 14 | `13_peak_income_age` | feature table | peak-pay age curves |
| 15 | `14_job_clustering` | feature table | job-title clusters |
| 16 | `15_employer_clustering_optional` | feature table | employer types |


> `data/interim/` is ignored by git, so run `download_data.py` and then `00_data_inspection` to create `jobposts_base.parquet` before the other notebooks.

*(Update the "Needs" and "Produces" columns as the notebooks are finished.)*

## 7. Main findings

*To be filled in when the analysis is finished.*

- Part A: Only 33.1% of ads (120,808 of 364,838) show a salary, and the rest hide it completely. Hiding is **not random**: it depends mainly on company size (disclosure falls from 43.5% for 11-50 employees to 16.6% for 1001-5000), then on job category and industry (banking 12.1% and telecom 13.6% hide most, healthcare 53.5% hides least). Salary results therefore describe only the ads that show their salary. Salaries are in millions of Toman per month.
- Part A (features): We built 27 new columns plus 7 separate multi-hot and one-hot tables, with no parsing failures in any JSON column. About 53% of ads state no education, 46% no software skills and 64% no language requirement, and these stay missing (not 0). A bachelor's degree is the lowest accepted level in about 82% of ads that state education, Excel, Word and PowerPoint are the most requested skills, and English is 98.7% of language requirements. Full-time jobs are 87.3% of ads, and 55.7% state no gender preference (among ads with a preference, 59.4% ask for men).
- Part B (geography): Tehran has 64.6% of the ads with 16.6% of the population, and 5 provinces hold 80% of the ads. Per 100,000 people, Tehran (1,775) and Alborz (700) lead, and Sistan & Baluchestan (49) is last. Twelve provinces have less than 0.5% of the ads each, and about 90% of their ads come from companies based in another province. Population is from the 2016 census of the Statistical Centre of Iran.
- Part B (other topics): ...
- Part C: ...
- Part D: ...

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

## 9. Team workflow

- One branch per issue, named like `issue-3-missing-values`.
- Changes go into `main` through a Pull Request, reviewed by at least one teammate.
- Never commit raw data or large files.

## 10. Credits

Dataset by **JobVision**, released under CC BY-NC 4.0.