"""
PB-10 — Évaluation du modèle : precision / recall / F1-score.

Vérité terrain disponible : la colonne `type_zero` (PB-05), qui distingue déjà
les irrégularités réelles de la série (`a_verifier` = non documentée,
`coupure_documentee` = documentée par le compteur) des valeurs normales.
Deux définitions de "vraie anomalie" sont évaluées, car le choix impacte
directement le recall :

  - stricte : seules les irrégularités NON documentées (`a_verifier`) comptent
    comme anomalie à détecter — c'est le cas d'usage principal du système
    (détecter ce qui n'est pas déjà su).
  - large   : toute irrégularité (documentée ou non) compte comme anomalie —
    utile pour vérifier que le système ne "rate" jamais un événement réel,
    même déjà connu par ailleurs.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class ConfusionMetrics:
    tp: int
    fp: int
    fn: int
    tn: int

    @property
    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if (self.tp + self.fp) > 0 else 0.0

    @property
    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if (self.tp + self.fn) > 0 else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if (p + r) > 0 else 0.0

    def to_dict(self) -> dict:
        return {
            "tp": self.tp, "fp": self.fp, "fn": self.fn, "tn": self.tn,
            "precision": round(self.precision, 4),
            "recall": round(self.recall, 4),
            "f1": round(self.f1, 4),
        }


def build_ground_truth(df: pd.DataFrame, mode: str = "large") -> pd.Series:
    """
    mode='stricte' : anomalie réelle = type_zero == 'a_verifier'
    mode='large'   : anomalie réelle = type_zero in ('a_verifier', 'coupure_documentee')
    """
    if mode == "stricte":
        return df["type_zero"] == "a_verifier"
    if mode == "large":
        return df["type_zero"].isin(["a_verifier", "coupure_documentee"])
    raise ValueError(f"mode inconnu: {mode}")


def compute_metrics(y_true: pd.Series, y_pred: pd.Series) -> ConfusionMetrics:
    """y_true / y_pred : Series booléennes de même index (déjà restreintes aux points évaluables)."""
    tp = int((y_true & y_pred).sum())
    fp = int((~y_true & y_pred).sum())
    fn = int((y_true & ~y_pred).sum())
    tn = int((~y_true & ~y_pred).sum())
    return ConfusionMetrics(tp=tp, fp=fp, fn=fn, tn=tn)


def _to_episodes(mask: pd.Series, horodatage: pd.Series) -> list[tuple]:
    """Regroupe une Series booléenne en épisodes contigus (début, fin)."""
    groups = (mask != mask.shift()).cumsum()
    episodes = []
    for _, idx in mask[mask].groupby(groups[mask]).groups.items():
        episodes.append((horodatage.loc[idx].min(), horodatage.loc[idx].max()))
    return episodes


def _episodes_overlap(a: tuple, b: tuple) -> bool:
    return a[0] <= b[1] and b[0] <= a[1]


def evaluate_episodes(df_test_scored: pd.DataFrame, gt_mode: str = "large") -> dict:
    """
    Évaluation "par épisode" (pratique standard en détection d'anomalies temporelles,
    cf. benchmark NAB) : un vrai épisode est considéré détecté si au moins un point
    d'alerte le recoupe ; un épisode d'alerte est considéré pertinent s'il recoupe
    au moins un vrai épisode. Complète l'évaluation point par point, plus sévère
    mais aussi plus sensible au bruit ponctuel.
    """
    evaluable = df_test_scored[df_test_scored["valeur_kw"].notna()].copy()
    y_true = build_ground_truth(evaluable, gt_mode)
    y_pred = evaluable["niveau_alerte"].isin(["warning", "critical"])

    true_episodes = _to_episodes(y_true, evaluable["horodatage"])
    pred_episodes = _to_episodes(y_pred, evaluable["horodatage"])

    detected = sum(1 for te in true_episodes if any(_episodes_overlap(te, pe) for pe in pred_episodes))
    pertinents = sum(1 for pe in pred_episodes if any(_episodes_overlap(te, pe) for te in true_episodes))

    recall_ep = detected / len(true_episodes) if true_episodes else 0.0
    precision_ep = pertinents / len(pred_episodes) if pred_episodes else 0.0
    f1_ep = 2 * precision_ep * recall_ep / (precision_ep + recall_ep) if (precision_ep + recall_ep) > 0 else 0.0

    return {
        "n_vrais_episodes": len(true_episodes),
        "n_vrais_episodes_detectes": detected,
        "n_episodes_alerte": len(pred_episodes),
        "n_episodes_alerte_pertinents": pertinents,
        "recall_episode": round(recall_ep, 4),
        "precision_episode": round(precision_ep, 4),
        "f1_episode": round(f1_ep, 4),
    }


def evaluate(df_test_scored: pd.DataFrame) -> dict:
    """
    Calcule les métriques pour les 2 définitions de vérité terrain x 2 seuils d'alerte
    (>= warning, >= critical uniquement), sur les points effectivement mesurés (hors trous).
    Retourne un dict prêt à être stocké dans model_registry.metriques.
    """
    evaluable = df_test_scored[df_test_scored["valeur_kw"].notna()].copy()
    n_gaps_ignored = len(df_test_scored) - len(evaluable)

    pred_warning_plus = evaluable["niveau_alerte"].isin(["warning", "critical"])
    pred_critical_only = evaluable["niveau_alerte"] == "critical"

    results = {}
    for gt_mode in ["stricte", "large"]:
        y_true = build_ground_truth(evaluable, gt_mode)
        results[gt_mode] = {
            "seuil_warning_ou_plus": compute_metrics(y_true, pred_warning_plus).to_dict(),
            "seuil_critical_uniquement": compute_metrics(y_true, pred_critical_only).to_dict(),
            "n_anomalies_reelles": int(y_true.sum()),
            "episodes": evaluate_episodes(df_test_scored, gt_mode),
        }

    return {
        "n_points_test": len(df_test_scored),
        "n_points_evaluables": len(evaluable),
        "n_points_ignores_trou_donnees": n_gaps_ignored,
        "resultats": results,
    }
