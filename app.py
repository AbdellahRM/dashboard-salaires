import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Emploi et salaires en data", page_icon="📊", layout="wide")
px.defaults.template = "plotly_white"

PROBLEMATIQUE = "Qu'est-ce qui explique le plus les écarts de salaire en data : le métier, l'expérience, le pays ou le télétravail ?"
EXP_ORDER = ["Junior", "Intermédiaire", "Senior", "Directeur"]
REMOTE_ORDER = ["Présentiel", "Hybride", "Télétravail"]
# palette identique à la présentation : teal profond + gris ardoise sur fond clair (voir .streamlit/config.toml)
GREY = "#94A3B8"
HI = "#0F766E"
SIZE_ORDER = ["Petite", "Moyenne", "Grande"]
SIZE_TXT = {"Petite": "petites entreprises", "Moyenne": "entreprises moyennes", "Grande": "grandes entreprises"}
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
    d = pd.read_csv("salaries_clean.csv", encoding="utf-8-sig")

    d["entreprise_aux_usa"] = d["pays_entreprise"].eq("United States")  # calculé ici, pas besoin d'une colonne en plus
    d["pays_entreprise"] = d["pays_entreprise"].replace(FR)
    return d


df = load()


# ---------------------------------------------------------------- outils
def k(x):
    return f"${x / 1000:,.0f}k" if pd.notna(x) else "n/a"


def pct(a, b):
    return (a / b - 1) * 100 if (b and pd.notna(a) and pd.notna(b)) else float("nan")


def pc(x):
    return f"{x:.1f}".replace(".", ",") + " %"


def hl(fig, values):
    """Barre la plus haute en orange, les autres en gris."""
    m = max(values)
    fig.update_traces(marker_color=[HI if v == m else GREY for v in values], selector=dict(type="bar"))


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

f = df[
    df["annee"].between(*years)
    & df["experience"].isin(exp_sel)
    & df["famille_metier"].isin(fam_sel)
    & df["teletravail"].isin(remote_sel)
    & df["taille_entreprise"].isin(size_sel)
]
if country_sel:
    f = f[f["pays_entreprise"].isin(country_sel)]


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
    st.markdown(f"<h5 style='text-align:center'>{(base + ' ' + scope()).strip()}</h5>", unsafe_allow_html=True)


def show(fig, height=H):
    fig.update_layout(height=height, margin=dict(t=10, b=10, l=10, r=10))
    # theme="streamlit" (défaut) : les couleurs du texte et de la grille suivent le thème clair/sombre de la page
    st.plotly_chart(fig, width="stretch")


def footer():
    st.caption("Source : aijobs.net via Kaggle (2020-2025) · salaires annuels bruts en dollars · salaire typique = médiane (le salaire du milieu).")


def cible(who, why):
    """Encadré « Population cible » affiché en haut de chaque page."""
    with st.container(border=True):
        st.markdown(f"👥 **Population cible :** {who}  \n🎯 **Ce qu'elle cherche ici :** {why}")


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
            "- Comparer : **l'expérience, le métier, le pays, le télétravail et la taille de l'entreprise**\n"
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
        "Chaque ligne est **un salaire annuel brut** (en dollars) avec le niveau, le métier, le pays de l'entreprise, "
        "le mode de travail et la taille de l'entreprise.  \n"
        "**Niveaux :** Junior (débutant) · Intermédiaire · Senior (expérimenté) · Directeur (poste de direction).  \n"
        "**Salaire typique** = le salaire du milieu : la moitié des gens gagne moins, l'autre moitié gagne plus (c'est la médiane)."
    )

    c3, c4 = st.columns(2)
    with c3.container(border=True):
        st.markdown("### 🧭 Comment lire le dashboard")
        st.markdown(
            "- **Expérience et évolution** : combien on gagne selon le niveau et les années\n"
            "- **Métier, télétravail, entreprise** : quels métiers paient le plus, et est-ce que le télétravail ou la taille de l'entreprise changent le salaire ?\n"
            "- **Pays et verdict** : l'effet du pays, puis le classement final\n\n"
            "Les **filtres à gauche** marchent sur toutes les pages. Les titres des graphiques changent avec les filtres. "
            "Dans chaque graphique, la **barre orange** est la plus haute."
        )
    with c4.container(border=True):
        st.markdown("### ⚠️ À savoir")
        st.markdown(
            "- **9 salaires sur 10 viennent des États-Unis**, et il n'y a pas le Maroc\n"
            "- Il y a très peu de petites entreprises (217 salaires), de salaires en hybride (329) et avant 2022\n"
            "- Ces chiffres montrent des **liens**, pas des causes\n"
            "- Salaires bruts, convertis avec les taux de 2025\n"
            "- « Autre » (Associate, Consultant…) n'est pas dans les classements de métiers : le métier n'est pas clair"
        )
    st.caption("Source : aijobs.net via Kaggle (2020-2025).")


# ---------------------------------------------------------------- PAGE 2
def page_experience():
    st.title("📈 Expérience et évolution des salaires")
    cible("étudiants, jeunes diplômés et personnes qui débutent dans la data.",
          "savoir combien gagner au début, de combien le salaire monte avec l'expérience, et à quel niveau le saut est le plus grand.")
    exp_med = f.groupby("experience")["salaire_usd"].median().reindex(EXP_ORDER).dropna()

    k1, k2, k3 = st.columns(3)
    k1.metric("Salaire typique (tous niveaux)", k(f["salaire_usd"].median()), border=True)
    k2.metric("Salaire typique d'un Junior", k(exp_med.get("Junior")), border=True)
    k3.metric("Salaire typique d'un Senior", k(exp_med.get("Senior")), border=True)

    a, b = st.columns(2)
    with a:
        if len(exp_med) >= 2:
            lo, hi = exp_med.idxmin(), exp_med.idxmax()
            msg(f"Le niveau {hi} est le mieux payé ({k(exp_med[hi])}), le niveau {lo} le moins bien payé ({k(exp_med[lo])})")
        else:
            msg("Salaire typique selon le niveau")
        d = exp_med.reset_index()
        d.columns = ["experience", "median"]
        fig = px.bar(d, x="experience", y="median", text=d["median"].map(k),
                     labels={"experience": "", "median": "Salaire typique (USD)"})
        hl(fig, d["median"].tolist())
        fig.update_traces(textposition="outside", cliponaxis=False)
        show(fig)

    with b:
        yr = f.groupby("annee")["salaire_usd"].median().reset_index().sort_values("annee")
        chg = yr.set_index("annee")["salaire_usd"].pct_change().dropna()
        seg = None
        if len(chg) >= 1 and chg.max() > 0:
            yb = chg.idxmax()
            ya = yr["annee"][yr["annee"] < yb].max()
            v0 = yr.loc[yr["annee"] == ya, "salaire_usd"].iloc[0]
            v1 = yr.loc[yr["annee"] == yb, "salaire_usd"].iloc[0]
            seg = (ya, yb, v0, v1)
            msg(f"Gros bond du salaire typique entre {ya} et {yb} : de {k(v0)} à {k(v1)} (+{chg.max() * 100:.0f}%)")
        elif len(yr) >= 2:
            msg(f"Le salaire typique ne monte pas : {k(yr['salaire_usd'].iloc[0])} en {yr['annee'].iloc[0]}, {k(yr['salaire_usd'].iloc[-1])} en {yr['annee'].iloc[-1]}")
        else:
            msg("Salaire typique par année (une seule année choisie)")
        fig = px.line(yr, x="annee", y="salaire_usd", markers=True, text=yr["salaire_usd"].map(k),
                      labels={"annee": "", "salaire_usd": "Salaire typique (USD)"})
        fig.update_traces(textposition="top center", line_color=GREY, marker_color=GREY)
        if seg:
            fig.add_scatter(x=[seg[0], seg[1]], y=[seg[2], seg[3]], mode="lines+markers",
                            line=dict(color=HI, width=5), marker=dict(color=HI, size=10), showlegend=False)
        fig.update_xaxes(dtick=1)
        fig.update_yaxes(rangemode="tozero")
        show(fig)

    levels = list(exp_med.index)
    steps = pd.DataFrame(
        [{"etape": f"{levels[i]} → {levels[i + 1]}", "gain": exp_med.iloc[i + 1] - exp_med.iloc[i]} for i in range(len(levels) - 1)]
    )
    if not steps.empty:
        top = steps.loc[steps["gain"].idxmax()]
        msg(f"Le plus gros saut de salaire se fait de {top['etape'].replace(' → ', ' à ')} (+{k(top['gain'])})")
        fig = px.bar(steps, x="etape", y="gain", text=steps["gain"].map(lambda v: f"+{k(v)}"),
                     labels={"etape": "", "gain": "Gain de salaire (USD)"})
        hl(fig, steps["gain"].tolist())
        fig.update_traces(textposition="outside", cliponaxis=False)
        show(fig, 280)
    else:
        msg("Gain de salaire à chaque niveau")
        st.info("Il faut au moins 2 niveaux d'expérience pour voir les gains.")


# ---------------------------------------------------------------- PAGE 3
def page_metier():
    st.title("💼 Métier, télétravail et entreprise")
    cible("personnes qui choisissent une spécialité ou changent de métier, et recruteurs / RH qui préparent une offre.",
          "comparer les métiers de la data, et voir si le télétravail ou la taille de l'entreprise changent vraiment le salaire.")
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
    k3.metric("Travaillent 100 % à distance", f"{remote_share:.0f}%", border=True)

    a, b = st.columns(2)
    with a:
        if len(fam) >= 2:
            msg(f"{top['famille_metier']} est le métier le mieux payé ({k(top['median'])}), {bot['famille_metier']} le moins bien payé ({k(bot['median'])})")
        else:
            msg("Salaire typique par métier")
        fig = px.bar(fam, x="median", y="famille_metier", orientation="h", hover_data={"n": True},
                     text=fam["median"].map(k), labels={"median": "Salaire typique (USD)", "famille_metier": ""})
        hl(fig, fam["median"].tolist())
        fig.update_traces(textposition="outside", cliponaxis=False)
        show(fig)

    with b:
        sz = f.groupby("taille_entreprise")["salaire_usd"].agg(median="median", n="count").reset_index()
        sz = sz[sz["n"] >= MIN_N_GROUP]
        sz["taille_entreprise"] = pd.Categorical(sz["taille_entreprise"], SIZE_ORDER, ordered=True)
        sz = sz.sort_values("taille_entreprise")
        if len(sz) >= 2:
            hi, lo = sz.loc[sz["median"].idxmax()], sz.loc[sz["median"].idxmin()]
            msg(f"Les {SIZE_TXT[hi['taille_entreprise']]} paient le plus ({k(hi['median'])}), les {SIZE_TXT[lo['taille_entreprise']]} le moins ({k(lo['median'])})")
        else:
            msg("Salaire typique selon la taille de l'entreprise")
        sz_lab = sz["taille_entreprise"].astype(str).map({"Petite": "Petite (1-50)", "Moyenne": "Moyenne (51-500)", "Grande": "Grande (501+)"})
        fig = px.bar(sz, x=sz_lab, y="median", hover_data={"n": True}, text=sz["median"].map(k),
                     labels={"x": "", "median": "Salaire typique (USD)"})
        hl(fig, sz["median"].tolist())
        fig.update_traces(textposition="outside", cliponaxis=False)
        show(fig)

    rm = f.groupby("teletravail")["salaire_usd"].agg(median="median", n="count").reset_index()
    rm = rm[rm["n"] >= MIN_N_GROUP]
    med_map = rm.set_index("teletravail")["median"]
    similar = False
    if "Télétravail" in med_map and "Présentiel" in med_map:
        p = pct(med_map["Télétravail"], med_map["Présentiel"])
        similar = abs(p) < 5
        if similar:
            msg(f"Le télétravail ne change presque pas le salaire ({p:+.0f}% par rapport au présentiel)")
        else:
            msg(f"Le télétravail paie {more_less(p)} que le présentiel")
    else:
        msg("Salaire typique selon le mode de travail")
    rm["label"] = rm["teletravail"] + " (" + rm["n"].map(lambda v: f"{v:,}".replace(",", " ")) + " salaires)"
    order = [f"{r} ({n:,} salaires)".replace(",", " ") for r in REMOTE_ORDER for n in rm.loc[rm["teletravail"] == r, "n"]]
    fig = px.bar(rm, x="label", y="median", text=rm["median"].map(k),
                 category_orders={"label": order}, labels={"label": "", "median": "Salaire typique (USD)"})
    # même règle de couleur partout : gris = normal, orange = le plus haut ; rien en orange si les écarts sont faibles
    if similar:
        fig.update_traces(marker_color=GREY)
    else:
        hl(fig, rm["median"].tolist())
    fig.update_traces(textposition="outside", cliponaxis=False)
    show(fig, 280)
    small = rm[rm["n"] < 1000]
    if not small.empty:
        st.caption("⚠️ Peu de salaires pour : " + ", ".join(f"{r.teletravail} ({r.n})" for r in small.itertuples()) + " — à lire avec prudence.")


# ---------------------------------------------------------------- PAGE 4
def page_geo():
    st.title("🌍 Pays et verdict")
    cible("personnes qui pensent travailler à l'étranger, et recruteurs / RH qui comparent une offre avec le marché international.",
          "voir où l'on gagne le plus, et savoir ce qui compte le plus pour le salaire : le métier, l'expérience, le pays ou le télétravail.")
    cty = f.groupby("pays_entreprise")["salaire_usd"].agg(median="median", n="count").reset_index()
    cty = cty[cty["n"] >= MIN_N_COUNTRY].sort_values("median")

    us_med = f.loc[f["entreprise_aux_usa"], "salaire_usd"].median()
    non_us = f.loc[~f["entreprise_aux_usa"], "salaire_usd"].median()

    levers = {"Expérience": "experience", "Métier": "famille_metier", "Pays": "pays_entreprise", "Télétravail": "teletravail"}
    ver = pd.DataFrame({"Facteur": list(levers), "Poids": [eta_squared(f, c) * 100 for c in levers.values()]})
    ver = ver.sort_values("Poids", ascending=False)
    best, worst = ver.iloc[0], ver.iloc[-1]

    k1, k2, k3 = st.columns(3)
    k1.metric("Salaire typique aux États-Unis", k(us_med), border=True)
    k2.metric("Salaire typique dans le reste du monde", k(non_us), border=True)
    k3.metric("Ce qui explique le plus les salaires", best["Facteur"], f"explique {pc(best['Poids'])} des écarts",
              delta_color="off", delta_arrow="off", border=True)

    a, b = st.columns(2)
    with a:
        if len(cty) >= 1:
            t = cty.iloc[-1]
            msg(f"Salaires les plus élevés : {t['pays_entreprise']} ({k(t['median'])})")
            top10 = cty.tail(10)
            fig = px.bar(top10, x="median", y="pays_entreprise", orientation="h", hover_data={"n": True},
                         text=top10["median"].map(k), labels={"median": "Salaire typique (USD)", "pays_entreprise": ""})
            hl(fig, top10["median"].tolist())
            fig.update_traces(textposition="outside", cliponaxis=False)
            fig.update_xaxes(range=[0, top10["median"].max() * 1.18])
            show(fig)
        else:
            msg("Salaire typique par pays")
            st.info(f"Aucun pays avec au moins {MIN_N_COUNTRY} salaires avec ces filtres.")
    with b:
        ex = f.groupby(["experience", "entreprise_aux_usa"])["salaire_usd"].agg(median="median", n="count").reset_index()
        ex = ex[ex["n"] >= MIN_N_CELL]
        ok = [e for e in EXP_ORDER if set(ex.loc[ex["experience"] == e, "entreprise_aux_usa"]) == {True, False}]
        ex = ex[ex["experience"].isin(ok)].copy()
        if ok:
            ex["groupe"] = ex["entreprise_aux_usa"].map({True: "États-Unis", False: "Reste du monde"})
            piv = ex.pivot(index="experience", columns="entreprise_aux_usa", values="median").reindex(ok)
            gap = (piv[True] / piv[False] - 1) * 100
            if gap.min() > 0 and len(ok) > 1:
                msg(f"Les États-Unis paient plus à chaque niveau d'expérience (de +{gap.min():.0f}% à +{gap.max():.0f}%)")
            elif gap.min() > 0:
                msg(f"Les États-Unis paient {gap.iloc[0]:.0f}% de plus que le reste du monde")
            else:
                msg("Salaire typique : États-Unis et reste du monde, selon le niveau")
            fig = px.bar(ex, x="experience", y="median", color="groupe", barmode="group",
                         color_discrete_map={"États-Unis": HI, "Reste du monde": GREY},
                         category_orders={"experience": EXP_ORDER, "groupe": ["États-Unis", "Reste du monde"]},
                         text=ex["median"].map(k), hover_data={"n": True},
                         labels={"experience": "", "median": "Salaire typique (USD)", "groupe": ""})
            fig.update_traces(textposition="outside", cliponaxis=False)
            fig.update_yaxes(range=[0, ex["median"].max() * 1.15])
            fig.update_layout(legend=dict(orientation="v", x=0.01, y=0.99, xanchor="left", yanchor="top", bgcolor="rgba(0,0,0,0)"))
            show(fig)
            st.caption(f"Les États-Unis représentent {f['entreprise_aux_usa'].mean() * 100:.0f} % des salaires de la base : le reste du monde est peu représenté.")
        else:
            msg("États-Unis et reste du monde, selon le niveau")
            st.info("Il faut des salaires américains et non américains avec ces filtres pour comparer.")

    worst_txt = "presque rien" if worst["Poids"] < 1 else pc(worst["Poids"])
    msg(f"{best['Facteur']} explique le plus les écarts de salaire ({pc(best['Poids'])}), {worst['Facteur']} le moins ({worst_txt})")
    fig = px.bar(ver, x="Poids", y="Facteur", orientation="h", text=ver["Poids"].map(pc),
                 labels={"Poids": "Part des écarts de salaire expliquée (%)", "Facteur": ""})
    hl(fig, ver["Poids"].tolist())
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    fig.update_traces(textposition="outside", cliponaxis=False)
    show(fig, 260)
    with st.expander("ℹ️ Comment ce classement est calculé ?"):
        st.markdown(
            "Pour chaque facteur, on regarde **à quel point il explique les différences de salaire** entre les gens.  \n"
            f"Exemple : si on connaît seulement « {best['Facteur']} », on explique environ **{pc(best['Poids'])}** des différences de salaire.  \n"
            "Plus le pourcentage est grand, plus le facteur compte. Les facteurs se mélangent un peu, donc les pourcentages ne s'additionnent pas.  \n"
            "*(Nom technique : part de variance expliquée, ou eta².)*"
        )
        st.markdown("**La formule :**")
        st.latex(r"\eta^2 \;=\; \frac{\sum_{g} n_g \, (\bar{y}_g - \bar{y})^2}{\sum_{i} (y_i - \bar{y})^2}")
        st.markdown(
            "- **y<sub>i</sub>** : le salaire d'une ligne  \n"
            "- **ȳ** : le salaire moyen de tout le monde  \n"
            "- **ȳ<sub>g</sub>** : le salaire moyen du groupe *g* (ex : les Data Scientists)  \n"
            "- **n<sub>g</sub>** : le nombre de salaires dans le groupe *g*  \n\n"
            "**En haut** : à quel point les groupes sont différents entre eux. **En bas** : à quel point tous les salaires sont différents. "
            "Le résultat va de 0 % (le facteur n'explique rien) à 100 % (il explique tout).",
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------- navigation
if f.empty:
    st.warning("Aucune donnée avec ces filtres.")
    st.stop()

pages = [
    st.Page(accueil, title="Accueil", icon="🏠", default=True),
    st.Page(page_experience, title="Expérience et évolution", icon="📈", url_path="experience"),
    st.Page(page_metier, title="Métier, télétravail, entreprise", icon="💼", url_path="metier"),
    st.Page(page_geo, title="Pays et verdict", icon="🌍", url_path="geo"),
]
pg = st.navigation(pages)
pg.run()