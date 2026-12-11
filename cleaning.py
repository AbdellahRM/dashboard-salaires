import pandas as pd
import pycountry

SRC = "salaries.csv"
OUT = "salaries_clean.csv"

EXP = {"EN": "Junior", "MI": "Intermédiaire", "SE": "Senior", "EX": "Directeur"}
EMP = {"FT": "Temps plein", "PT": "Temps partiel", "CT": "Contrat", "FL": "Freelance"}
REMOTE = {0: "Présentiel", 50: "Hybride", 100: "Télétravail"}
SIZE = {"S": "Petite", "M": "Moyenne", "L": "Grande"}

# ordre important : la première règle qui matche gagne
FAMILY_RULES = [
    ("Manager / Chef d'équipe", ["manager", "director", "head", "lead", "chief", "vp", "principal"]),
    ("Architecte", ["architect"]),
    ("ML / IA", ["machine learning", "ml ", "mlops", "ai ", "ai-", "deep learning", "computer vision",
                 "nlp", "applied scientist", "research scientist", "research engineer", "llm"]),
    ("Data Scientist", ["data scientist", "data science", "scientist"]),
    ("Data Engineer", ["data engineer", "analytics engineer", "etl", "big data", "data developer",
                       "database", "dba", "data modeler", "data infrastructure"]),
    ("Data Analyst / BI", ["analyst", "business intelligence", "bi ", "bi developer", "analytics",
                           "data specialist", "data governance", "data quality", "data management"]),
    ("Software / DevOps", ["software", "developer", "backend", "full stack", "frontend", "devops",
                           "sre", "site reliability", "platform", "cloud", "engineer"]),
]


def job_family(title: str) -> str:
    t = f" {title.lower()} "
    for family, keys in FAMILY_RULES:
        if any(k in t for k in keys):
            return family
    return "Autre"


def country_name(code: str) -> str:
    c = pycountry.countries.get(alpha_2=code)
    return c.name if c else code


def main():
    df = pd.read_csv(SRC)
    log = [("Lignes brutes", len(df))]

    # pas d'identifiant : on ne peut pas prouver que les lignes identiques sont des doublons -> on garde tout, on signale
    df["ligne_identique"] = df.duplicated(keep=False)
    log.append(("Lignes appartenant à un groupe de lignes identiques", int(df["ligne_identique"].sum())))
    log.append(("Lignes dont la monnaie d'origine n'est pas l'USD", int((df["salary_currency"] != "USD").sum())))

    # salary est en monnaie locale (non comparable) -> on garde uniquement salary_in_usd
    df = df.drop(columns=["salary", "salary_currency"])

    df["experience"] = df["experience_level"].map(EXP)
    df["contrat"] = df["employment_type"].map(EMP)
    df["teletravail"] = df["remote_ratio"].map(REMOTE)
    df["taille_entreprise"] = df["company_size"].map(SIZE)
    df["famille_metier"] = df["job_title"].apply(job_family)
    df["pays_entreprise"] = df["company_location"].apply(country_name)
    df["pays_employe"] = df["employee_residence"].apply(country_name)
    df["pays_iso"] = df["company_location"]
    df["is_us"] = df["company_location"].eq("US")

    q1, q3 = df["salary_in_usd"].quantile([0.25, 0.75])
    iqr = q3 - q1
    df["outlier"] = (df["salary_in_usd"] > q3 + 1.5 * iqr) | (df["salary_in_usd"] < q1 - 1.5 * iqr)

    df = df.rename(columns={"work_year": "annee", "job_title": "titre_poste", "salary_in_usd": "salaire_usd"})
    df = df[["annee", "titre_poste", "famille_metier", "experience", "contrat", "teletravail",
             "taille_entreprise", "pays_entreprise", "pays_employe", "pays_iso", "is_us",
             "salaire_usd", "outlier", "ligne_identique"]]
    log.append(("Lignes finales", len(df)))

    df.to_csv(OUT, index=False)
    for k, v in log:
        print(f"{k}: {v}")
    print("\nFamilles de métier:\n", df["famille_metier"].value_counts().to_string())
    print("\nOutliers (conservés, signalés):", int(df["outlier"].sum()))


if __name__ == "__main__":
    main()
