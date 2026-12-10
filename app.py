import pandas as pd
import plotly.express as px
import pycountry
import streamlit as st

st.set_page_config(page_title="Emploi et salaires en data", page_icon="📊", layout="wide")
px.defaults.template = "plotly_white"

PROBLEMATIQUE = "Qu'est-ce qui explique le plus les écarts de salaire en data : le métier, l'expérience, le pays ou le télétravail ?"
EXP_ORDER = ["Junior", "Intermédiaire", "Senior", "Direction"]
REMOTE_ORDER = ["Présentiel", "Hybride", "Télétravail"]
EXP_COLORS = {"Junior": "#85c1e9", "Intermédiaire": "#2e86c1", "Senior": "#1f4e79", "Direction": "#f39c12"}
MIN_N_COUNTRY = 200
MIN_N_GROUP = 50
MIN_N_CELL = 30
H = 330
FR = {"United States": "États-Unis", "United Kingdom": "Royaume-Uni", "Germany": "Allemagne", "Australia": "Australie",
      "Netherlands": "Pays-Bas", "Spain": "Espagne", "India": "Inde", "Ireland": "Irlande", "Poland": "Pologne",
      "Switzerland": "Suisse", "Brazil": "Brésil", "Italy": "Italie", "Lithuania": "Lituanie", "Slovakia": "Slovaquie",
      "Austria": "Autriche", "Belgium": "Belgique", "Sweden": "Suède", "Japan": "Japon", "Mexico": "Mexique",
      "South Africa": "Afrique du Sud", "Romania": "Roumanie", "Estonia": "Estonie", "Greece": "Grèce",
      "Türkiye": "Turquie", "Czechia": "Tchéquie", "Finland": "Finlande", "Norway": "Norvège", "Denmark": "Danemark",
      "United Arab Emirates": "Émirats arabes unis", "Egypt": "Égypte", "Morocco": "Maroc", "Latvia": "Lettonie",
      "Hungary": "Hongrie", "Croatia": "Croatie", "Bulgaria": "Bulgarie", "Argentina": "Argentine",
      "Colombia": "Colombie", "Chile": "Chili", "Israel": "Israël", "China": "Chine", "Thailand": "Thaïlande",
      "Indonesia": "Indonésie", "Malaysia": "Malaisie", "New Zealand": "Nouvelle-Zélande", "Saudi Arabia": "Arabie saoudite",
      "Cyprus": "Chypre", "Malta": "Malte", "Slovenia": "Slovénie", "Serbia": "Serbie", "Singapore": "Singapour",
      "Russian Federation": "Russie", "Korea, Republic of": "Corée du Sud", "Viet Nam": "Vietnam",
      "Taiwan, Province of China": "Taïwan", "Iran, Islamic Republic of": "Iran", "Luxembourg": "Luxembourg",
      "Philippines": "Philippines", "Pakistan": "Pakistan", "Nigeria": "Nigeria", "Kenya": "Kenya", "Ghana": "Ghana",
      "Ukraine": "Ukraine", "Portugal": "Portugal", "France": "France", "Canada": "Canada", "Qatar": "Qatar"}


# ---------------------------------------------------------------- données
@st.cache_data
def load():
    d = pd.read_csv("salaries_clean.csv")

    def iso3(code):
        c = pycountry.countries.get(alpha_2=code)
        return c.alpha_3 if c else None

    d["iso3"] = d["pays_iso"].map(iso3)
    d["pays_entreprise"] = d["pays_entreprise"].replace(FR)
    return d


df = load()


# ---------------------------------------------------------------- outils
def k(x):
    return f"${x / 1000:,.0f}k" if pd.notna(x) else "n/a"


def pct(a, b):
    return (a / b - 1) * 100 if (b and pd.notna(a) and pd.notna(b)) else float("nan")


def more_less(p):
    return f"{abs(p):.0f}% de plus" if p >= 0 else f"{abs(p):.0f}% de moins"


def eta_squared(d, col):
    """Part de la variance du salaire expliquée par un facteur (0 à 1)."""
    if d[col].nunique() < 2 or len(d) < 2:
        return 0.0
    grand = d["salaire_usd"].mean()
    g = d.groupby(col)["salaire_usd"].agg(["count", "mean"])
    ssb = (g["count"] * (g["mean"] - grand) ** 2).sum()
    sst = ((d["salaire_usd"] - grand) ** 2).sum()
    return float(ssb / sst) if sst else 0.0


# ---------------------------------------------------------------- filtres
st.sidebar.header("Filtres")
y_min, y_max = int(df["annee"].min()), int(df["annee"].max())
years = st.sidebar.slider("Année", y_min, y_max, (y_min, y_max))
exp_sel = st.sidebar.multiselect("Expérience", EXP_ORDER, default=EXP_ORDER)
fam_all = sorted(df["famille_metier"].unique())
fam_sel = st.sidebar.multiselect("Famille de métier", fam_all, default=fam_all)
remote_sel = st.sidebar.multiselect("Télétravail", REMOTE_ORDER, default=REMOTE_ORDER)
size_all = ["Petite", "Moyenne", "Grande"]
size_sel = st.sidebar.multiselect("Taille d'entreprise", size_all, default=size_all)
country_sel = st.sidebar.multiselect("Pays (vide = tous)", df["pays_entreprise"].value_counts().index.tolist(), default=[])
hide_outliers = st.sidebar.checkbox("Masquer les salaires extrêmes", value=False)

f = df[
    df["annee"].between(*years)
    & df["experience"].isin(exp_sel)
    & df["famille_metier"].isin(fam_sel)
    & df["teletravail"].isin(remote_sel)
    & df["taille_entreprise"].isin(size_sel)
]
if country_sel:
    f = f[f["pays_entreprise"].isin(country_sel)]
if hide_outliers:
    f = f[~f["outlier"]]


def scope():
    parts = []
    if years[0] == years[1]:
        parts.append(f"en {years[0]}")
    elif years != (y_min, y_max):
        parts.append(f"de {years[0]} à {years[1]}")
    if country_sel:
        parts.append("(" + ", ".join(country_sel) + ")" if len(country_sel) <= 2 else f"({len(country_sel)} pays)")
    return " ".join(parts)


def msg(base):
    """Titre-message dynamique : le texte change avec les filtres."""
    st.markdown(f"##### {(base + ' ' + scope()).strip()}")


def show(fig, height=H):
    fig.update_layout(height=height, margin=dict(t=10, b=10, l=10, r=10))
    st.plotly_chart(fig, width="stretch")


def footer():
    st.caption("Source : aijobs.net via Kaggle (2020-2025) · salaires annuels bruts en dollars · salaire typique = médiane (le salaire du milieu).")


# ---------------------------------------------------------------- PAGE 1
def accueil():
    st.title("📊 Emploi et salaires en data")
    st.caption("Projet Data Visualisation · Python · Streamlit + Plotly")

    with st.container(border=True):
        st.markdown("### Problématique")
        st.markdown(f"**{PROBLEMATIQUE}**")

    c1, c2 = st.columns(2)
    with c1.container(border=True):
        st.markdown("### 🎯 Objectif")
        st.markdown(
            "- Savoir **ce qui fait le plus varier un salaire** dans les métiers de la data\n"
            "- Comparer 4 choses : **l'expérience, le métier, le pays et le télétravail**\n"
            "- Donner des repères en chiffres pour **choisir sa voie**\n"
            "- Proposer un tableau de bord avec **des filtres** pour tout explorer"
        )
    with c2.container(border=True):
        st.markdown("### 👥 Population cible")
        st.markdown(
            "- **Étudiants et jeunes diplômés** qui veulent travailler dans la data\n"
            "- **Personnes qui cherchent un emploi** ou qui changent de métier\n"
            "- **Recruteurs et RH** qui veulent comparer une offre avec le marché"
        )

    st.markdown("### 🗂️ Les données")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Salaires dans la base", f"{len(df):,}", border=True)
    s2.metric("Années", f"{y_min} à {y_max}", border=True)
    s3.metric("Pays", df["pays_entreprise"].nunique(), border=True)
    s4.metric("Intitulés de poste", df["titre_poste"].nunique(), border=True)
    st.markdown(
        "Chaque ligne est **un salaire annuel brut** avec le niveau d'expérience, le métier, le pays de l'entreprise, "
        "le mode de travail (présentiel, hybride, télétravail) et la taille de l'entreprise. Tout est en dollars.  \n"
        "**Salaire typique** = le salaire du milieu : la moitié des gens gagne moins, l'autre moitié gagne plus (c'est la médiane)."
    )

    c3, c4 = st.columns(2)
    with c3.container(border=True):
        st.markdown("### 🧭 Comment lire le dashboard")
        st.markdown(
            "- **Expérience et évolution** : combien on gagne selon le niveau et les années\n"
            "- **Métier et télétravail** : quels métiers paient le plus, et le télétravail change-t-il le salaire ?\n"
            "- **Pays et verdict** : l'effet du pays, puis le classement final\n\n"
            "Les **filtres à gauche** marchent sur toutes les pages. Les titres des graphiques changent avec les filtres."
        )
    with c4.container(border=True):
        st.markdown("### ⚠️ À savoir")
        st.markdown(
            "- Environ **9 salaires sur 10 viennent des États-Unis**, et il n'y a pas le Maroc\n"
            "- Ces chiffres montrent des **liens**, pas des causes\n"
            "- Pas de numéro unique par personne : on a gardé toutes les lignes\n"
            "- Salaires bruts, convertis avec les taux de 2025"
        )
    footer()


# ---------------------------------------------------------------- PAGE 2
def page_experience():
    st.title("📈 Expérience et évolution des salaires")
    exp_med = f.groupby("experience")["salaire_usd"].median().reindex(EXP_ORDER).dropna()
    jr, sr = exp_med.get("Junior"), exp_med.get("Senior")
    gap = pct(sr, jr)

    k1, k2, k3 = st.columns(3)
    k1.metric("Salaire typique", k(f["salaire_usd"].median()), border=True)
    k2.metric("Salaires analysés", f"{len(f):,}", border=True)
    k3.metric("Senior par rapport à Junior", f"{gap:+.0f}%" if pd.notna(gap) else "n/a", border=True)

    a, b = st.columns(2)
    with a:
        if pd.notna(gap):
            msg(f"Un Senior gagne {more_less(gap)} qu'un Junior ({k(sr)} contre {k(jr)})")
        else:
            msg("Salaire typique selon le niveau")
        d = exp_med.reset_index()
        d.columns = ["experience", "median"]
        fig = px.bar(d, x="experience", y="median", color="experience", color_discrete_map=EXP_COLORS,
                     text=d["median"].map(k), labels={"experience": "", "median": "Salaire typique (USD)"})
        fig.update_layout(showlegend=False)
        fig.update_traces(textposition="outside", cliponaxis=False)
        show(fig)

    with b:
        yr = f.groupby("annee")["salaire_usd"].median().reset_index()
        if len(yr) >= 2:
            y0, y1 = yr["annee"].min(), yr["annee"].max()
            v0, v1 = yr.loc[yr["annee"] == y0, "salaire_usd"].iloc[0], yr.loc[yr["annee"] == y1, "salaire_usd"].iloc[0]
            msg(f"Le salaire typique passe de {k(v0)} en {y0} à {k(v1)} en {y1} ({pct(v1, v0):+.0f}%)")
        else:
            msg("Salaire typique par année (une seule année choisie)")
        fig = px.line(yr, x="annee", y="salaire_usd", markers=True, text=yr["salaire_usd"].map(k),
                      labels={"annee": "", "salaire_usd": "Salaire typique (USD)"})
        fig.update_traces(textposition="top center", line_color="#2e86c1")
        fig.update_xaxes(dtick=1)
        fig.update_yaxes(rangemode="tozero")
        show(fig)
        if years[0] <= 2021:
            st.caption("Avant 2022, il y a moins de 300 salaires par an : à lire avec prudence.")

    levels = list(exp_med.index)
    steps = pd.DataFrame(
        [{"etape": f"{levels[i]} → {levels[i + 1]}", "gain": exp_med.iloc[i + 1] - exp_med.iloc[i]} for i in range(len(levels) - 1)]
    )
    if not steps.empty:
        top = steps.loc[steps["gain"].idxmax()]
        msg(f"Le plus gros saut de salaire : {top['etape']} (+{k(top['gain'])})")
        fig = px.bar(steps, x="etape", y="gain", text=steps["gain"].map(lambda v: f"+{k(v)}"),
                     labels={"etape": "", "gain": "Gain de salaire (USD)"}, color_discrete_sequence=["#2e86c1"])
        fig.update_traces(textposition="outside", cliponaxis=False)
        show(fig, 280)
    else:
        msg("Gain de salaire à chaque niveau")
        st.info("Il faut au moins 2 niveaux d'expérience pour voir les gains.")
    footer()


# ---------------------------------------------------------------- PAGE 3
def page_metier():
    st.title("💼 Métier et télétravail")
    fam = f.groupby("famille_metier")["salaire_usd"].agg(median="median", n="count").reset_index()
    fam = fam[(fam["n"] >= MIN_N_GROUP) & (fam["famille_metier"] != "Autre")].sort_values("median")
    remote_share = (f["teletravail"] == "Télétravail").mean() * 100

    k1, k2, k3 = st.columns(3)
    if not fam.empty:
        top, bot = fam.iloc[-1], fam.iloc[0]
        k1.metric("Métier le mieux payé", top["famille_metier"], k(top["median"]), delta_color="off", delta_arrow="off", border=True)
        k2.metric("Métier le moins bien payé", bot["famille_metier"], k(bot["median"]), delta_color="off", delta_arrow="off", border=True)
    else:
        k1.metric("Métier le mieux payé", "n/a", border=True)
        k2.metric("Métier le moins bien payé", "n/a", border=True)
    k3.metric("Salaires en télétravail complet", f"{remote_share:.0f}%", border=True)

    a, b = st.columns(2)
    with a:
        if len(fam) >= 2:
            msg(f"{top['famille_metier']} paie le plus ({k(top['median'])}), {bot['famille_metier']} paie le moins ({k(bot['median'])})")
        else:
            msg("Salaire typique par métier")
        fig = px.bar(fam, x="median", y="famille_metier", orientation="h", hover_data={"n": True},
                     text=fam["median"].map(k), labels={"median": "Salaire typique (USD)", "famille_metier": ""},
                     color_discrete_sequence=["#2e86c1"])
        fig.update_traces(textposition="outside", cliponaxis=False)
        show(fig)

    with b:
        share = f[f["famille_metier"] != "Autre"]["famille_metier"].value_counts(normalize=True).mul(100).reset_index()
        share.columns = ["famille_metier", "part"]
        share = share.sort_values("part")
        if not share.empty:
            t = share.iloc[-1]
            msg(f"{t['famille_metier']} est le métier le plus courant ({t['part']:.0f} % des salaires)")
            fig = px.bar(share, x="part", y="famille_metier", orientation="h", text=share["part"].map(lambda v: f"{v:.0f} %"),
                         labels={"part": "Part des salaires (%)", "famille_metier": ""}, color_discrete_sequence=["#85c1e9"])
            fig.update_traces(textposition="outside", cliponaxis=False)
            show(fig)
        else:
            msg("Métiers les plus courants")
            st.info("Pas assez de données avec ces filtres.")

    rm = f.groupby("teletravail")["salaire_usd"].agg(median="median", n="count").reset_index()
    med_map = rm.set_index("teletravail")["median"]
    if "Télétravail" in med_map and "Présentiel" in med_map:
        p = pct(med_map["Télétravail"], med_map["Présentiel"])
        if abs(p) < 5:
            msg(f"Le télétravail ne change presque pas le salaire ({p:+.0f}% par rapport au présentiel)")
        else:
            msg(f"Le télétravail paie {more_less(p)} que le présentiel")
    else:
        msg("Salaire typique selon le mode de travail")
    fig = px.bar(rm, x="teletravail", y="median", hover_data={"n": True}, text=rm["median"].map(k),
                 category_orders={"teletravail": REMOTE_ORDER},
                 labels={"teletravail": "", "median": "Salaire typique (USD)"}, color_discrete_sequence=["#1f4e79"])
    fig.update_traces(textposition="outside", cliponaxis=False)
    show(fig, 280)
    st.caption("« Autre » (Associate, Consultant…) n'est pas dans les classements : le métier n'est pas clair. Hybride : très peu de salaires.")
    footer()


# ---------------------------------------------------------------- PAGE 4
def page_geo():
    st.title("🌍 Pays et verdict")
    cty = f.groupby(["pays_entreprise", "iso3"])["salaire_usd"].agg(median="median", n="count").reset_index()
    cty = cty[cty["n"] >= MIN_N_COUNTRY].sort_values("median")

    us_med = f.loc[f["is_us"], "salaire_usd"].median()
    non_us = f.loc[~f["is_us"], "salaire_usd"].median()
    gap_us = pct(us_med, non_us)

    levers = {"Expérience": "experience", "Métier": "famille_metier", "Pays": "pays_entreprise", "Télétravail": "teletravail"}
    ver = pd.DataFrame({"Facteur": list(levers), "Poids": [eta_squared(f, c) * 100 for c in levers.values()]})
    ver = ver.sort_values("Poids", ascending=False)

    k1, k2, k3 = st.columns(3)
    k1.metric("États-Unis par rapport au reste du monde", f"{gap_us:+.0f}%" if pd.notna(gap_us) else "n/a", border=True)
    k2.metric("Salaires venant des États-Unis", f"{f['is_us'].mean() * 100:.0f}%", border=True)
    k3.metric("Ce qui compte le plus", ver.iloc[0]["Facteur"], f"{ver.iloc[0]['Poids']:.1f} %", delta_color="off", delta_arrow="off", border=True)

    a, b = st.columns([3, 2])
    with a:
        if len(cty) >= 1:
            t = cty.iloc[-1]
            msg(f"Salaire typique le plus élevé : {t['pays_entreprise']} ({k(t['median'])}), parmi les pays avec au moins {MIN_N_COUNTRY} salaires")
            fig = px.choropleth(cty, locations="iso3", color="median", hover_name="pays_entreprise",
                                hover_data={"n": True, "iso3": False}, color_continuous_scale="Blues",
                                labels={"median": "Salaire typique (USD)", "n": "Nombre de salaires"})
            fig.update_geos(showframe=False, projection_type="natural earth")
            show(fig)
        else:
            msg("Salaire typique par pays")
            st.info(f"Aucun pays avec au moins {MIN_N_COUNTRY} salaires avec ces filtres.")
    with b:
        if len(cty) >= 2:
            hi, lo = cty.iloc[-1], cty.iloc[0]
            msg(f"Le salaire typique est {hi['median'] / lo['median']:.1f} fois plus élevé : {hi['pays_entreprise']} contre {lo['pays_entreprise']}".replace(".", ",", 1))
            fig = px.bar(cty.tail(10), x="median", y="pays_entreprise", orientation="h", hover_data={"n": True, "iso3": False},
                         text=cty.tail(10)["median"].map(k), labels={"median": "Salaire typique (USD)", "pays_entreprise": ""},
                         color_discrete_sequence=["#2e86c1"])
            fig.update_traces(textposition="outside", cliponaxis=False)
            show(fig)
        else:
            msg("Classement des pays")
            st.info("Pas assez de pays pour comparer.")

    best, worst = ver.iloc[0], ver.iloc[-1]
    msg(f"{best['Facteur']} pèse le plus sur le salaire ({best['Poids']:.1f} %), {worst['Facteur']} le moins ({worst['Poids']:.1f} %)")
    fig = px.bar(ver, x="Poids", y="Facteur", orientation="h", text=ver["Poids"].map(lambda v: f"{v:.1f} %"),
                 labels={"Poids": "Poids sur le salaire (%)", "Facteur": ""}, color_discrete_sequence=["#1f4e79"])
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    fig.update_traces(textposition="outside", cliponaxis=False)
    show(fig, 260)
    st.caption("Plus la barre est longue, plus ce facteur explique les écarts de salaire. Ce sont des liens, pas des causes. "
               "Environ 9 salaires sur 10 viennent des États-Unis, et il n'y a pas le Maroc.")
    footer()


# ---------------------------------------------------------------- navigation
if f.empty:
    st.warning("Aucune donnée avec ces filtres.")
    st.stop()

pages = [
    st.Page(accueil, title="Accueil", icon="🏠", default=True),
    st.Page(page_experience, title="Expérience et évolution", icon="📈", url_path="experience"),
    st.Page(page_metier, title="Métier et télétravail", icon="💼", url_path="metier"),
    st.Page(page_geo, title="Pays et verdict", icon="🌍", url_path="geo"),
]
pg = st.navigation(pages)
pg.run()
