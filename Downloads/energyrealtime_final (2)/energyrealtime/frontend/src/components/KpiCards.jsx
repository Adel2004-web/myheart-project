import styles from "./KpiCards.module.css";

function Card({ label, value, unit, tone }) {
  return (
    <div className={styles.card}>
      <div className={styles.label}>{label}</div>
      <div className={`${styles.value} mono ${tone ? styles[tone] : ""}`}>
        {value}
        {unit && <span className={styles.unit}>{unit}</span>}
      </div>
    </div>
  );
}

export default function KpiCards({ kpis }) {
  if (!kpis) {
    return (
      <div className={styles.row}>
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className={styles.card}>
            <div className={styles.label}>—</div>
            <div className={`${styles.value} mono`}>—</div>
          </div>
        ))}
      </div>
    );
  }

  const niveauTone =
    kpis.dernier_niveau === "critical" ? "critical" : kpis.dernier_niveau === "warning" ? "warning" : "normal";

  return (
    <div className={styles.row}>
      <Card label="Puissance actuelle" value={kpis.derniere_valeur_kw?.toFixed(1) ?? "—"} unit=" kW" />
      <Card
        label="Score d'anomalie"
        value={kpis.dernier_score != null ? kpis.dernier_score.toFixed(3) : "—"}
        tone={niveauTone}
      />
      <Card
        label="Alertes (24h)"
        value={`${kpis.alertes_critical_24h ?? 0} / ${kpis.alertes_warning_24h ?? 0}`}
        tone={kpis.alertes_critical_24h > 0 ? "critical" : kpis.alertes_warning_24h > 0 ? "warning" : "normal"}
      />
      <Card
        label="Modèle actif"
        value={kpis.modele_version ? `F1=${kpis.modele_f1_critical?.toFixed(2) ?? "—"}` : "aucun"}
      />
    </div>
  );
}
