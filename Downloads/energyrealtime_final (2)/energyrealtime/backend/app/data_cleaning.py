"""
PB-05 — Nettoyage de la courbe de charge brute.

Le fichier source (export compteur communicant) a un format "cellules fusionnées" :
la date n'est renseignée que sur la première ligne de chaque journée. Ce module :
  1. reconstruit un horodatage complet (date + heure) pour chaque mesure ;
  2. détecte les points manquants par rapport au calendrier théorique (pas 10 min)
     et les matérialise avec un flag `donnee_absente` — SANS combler la valeur
     (choix retenu : ne jamais fabriquer de valeur pour un point non mesuré) ;
  3. qualifie les valeurs à 0 kW en croisant avec le journal d'événements
     ("Perte d'alimentation") pour distinguer coupure documentée / à vérifier.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

RAW_VALUE_COL = "Canal 1 (kW)"
RAW_DATE_COL = "Unnamed: 0"
RAW_TIME_COL = "Fin de période"
RAW_EVENT_COL = "Evénements"

SAMPLING_FREQ = "10min"
EVENT_MATCH_WINDOW_MINUTES = 15  # tolérance pour rapprocher un 0 kW d'un événement journalisé


@dataclass
class CleaningReport:
    n_points_bruts: int
    n_points_calendrier_theorique: int
    n_points_manquants: int
    n_valeurs_zero: int
    n_zero_coupure_documentee: int
    n_zero_a_verifier: int
    periode_debut: pd.Timestamp
    periode_fin: pd.Timestamp

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["periode_debut"] = str(self.periode_debut)
        d["periode_fin"] = str(self.periode_fin)
        return d


def load_raw_courbe_charge(path: str, sheet_name: str = "Données des Courbes de Charge") -> pd.DataFrame:
    """Charge la feuille brute et reconstruit l'horodatage complet."""
    df = pd.read_excel(path, sheet_name=sheet_name)

    df[RAW_DATE_COL] = df[RAW_DATE_COL].ffill()
    date = pd.to_datetime(df[RAW_DATE_COL], format="%d/%m/%Y")
    horodatage = pd.to_datetime(date.dt.strftime("%Y-%m-%d") + " " + df[RAW_TIME_COL].astype(str))

    clean = pd.DataFrame({
        "horodatage": horodatage,
        "valeur_kw": df[RAW_VALUE_COL].astype(float),
        "evenement_brut": df[RAW_EVENT_COL],
    }).sort_values("horodatage").reset_index(drop=True)

    if clean["horodatage"].duplicated().any():
        clean = clean.drop_duplicates(subset="horodatage", keep="first")

    return clean


def _extract_event_timestamps(clean: pd.DataFrame) -> pd.DatetimeIndex:
    """Extrait les horodatages des lignes qui portent un événement journalisé."""
    mask = clean["evenement_brut"].notna()
    return pd.DatetimeIndex(clean.loc[mask, "horodatage"])


def reindex_to_full_calendar(clean: pd.DataFrame) -> pd.DataFrame:
    """
    Réindexe sur le calendrier théorique complet (pas 10 min).
    Les points manquants obtiennent valeur_kw = NaN + flag_donnee_absente = True.
    Aucune valeur n'est jamais interpolée ou fabriquée.
    """
    full_index = pd.date_range(clean["horodatage"].min(), clean["horodatage"].max(), freq=SAMPLING_FREQ)
    indexed = clean.set_index("horodatage").reindex(full_index)
    indexed.index.name = "horodatage"
    indexed["flag_donnee_absente"] = indexed["valeur_kw"].isna()
    return indexed.reset_index()


def qualify_zero_values(df: pd.DataFrame, event_timestamps: pd.DatetimeIndex) -> pd.DataFrame:
    """
    Ajoute une colonne `type_zero` :
      - None                    : valeur non nulle
      - 'coupure_documentee'    : valeur à 0 kW proche (< 15 min) d'un événement journalisé
      - 'a_verifier'            : valeur à 0 kW SANS événement journalisé associé
                                   (candidat anomalie "capteur mort" / arrêt non documenté, cf. PB-06)
    """
    df = df.copy()
    df["type_zero"] = None

    zero_mask = df["valeur_kw"] == 0
    if not zero_mask.any() or len(event_timestamps) == 0:
        df.loc[zero_mask, "type_zero"] = "a_verifier"
        return df

    tolerance = pd.Timedelta(minutes=EVENT_MATCH_WINDOW_MINUTES)
    zero_times = df.loc[zero_mask, "horodatage"]

    def _is_near_event(ts: pd.Timestamp) -> bool:
        return bool(((event_timestamps >= ts - tolerance) & (event_timestamps <= ts + tolerance)).any())

    is_documented = zero_times.apply(_is_near_event)
    df.loc[zero_mask, "type_zero"] = np.where(is_documented, "coupure_documentee", "a_verifier")
    return df


def clean_courbe_charge(path: str) -> tuple[pd.DataFrame, CleaningReport]:
    """Pipeline complet de nettoyage : charge -> réindexe -> qualifie les zéros -> rapport."""
    raw = load_raw_courbe_charge(path)
    event_timestamps = _extract_event_timestamps(raw)

    full = reindex_to_full_calendar(raw)
    full = qualify_zero_values(full, event_timestamps)

    n_zero = int((full["valeur_kw"] == 0).sum())
    n_doc = int((full["type_zero"] == "coupure_documentee").sum())
    n_verif = int((full["type_zero"] == "a_verifier").sum())

    report = CleaningReport(
        n_points_bruts=len(raw),
        n_points_calendrier_theorique=len(full),
        n_points_manquants=int(full["flag_donnee_absente"].sum()),
        n_valeurs_zero=n_zero,
        n_zero_coupure_documentee=n_doc,
        n_zero_a_verifier=n_verif,
        periode_debut=full["horodatage"].min(),
        periode_fin=full["horodatage"].max(),
    )
    return full, report
