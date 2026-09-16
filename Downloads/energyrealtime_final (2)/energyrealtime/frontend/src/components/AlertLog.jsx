import styles from "./AlertLog.module.css";

function formatHeure(iso) {
  const d = new Date(iso);
  return d.toLocaleString("fr-FR", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

const RULE_LABEL = {
  pic: "Pic ponctuel",
  derive: "Dérive progressive",
  nuit_anormale: "Activité nocturne anormale",
  capteur_fige: "Capteur figé",
  capteur_mort: "Capteur mort / coupure",
};

export default function AlertLog({ alertes }) {
  return (
    <div className={styles.wrap}>
      <h2 className={styles.title}>Journal des alertes</h2>
      {!alertes?.length ? (
        <div className={styles.empty}>Aucune alerte pour l'instant.</div>
      ) : (
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Heure</th>
                <th>Valeur</th>
                <th>Score</th>
                <th>Niveau</th>
                <th>Règle</th>
              </tr>
            </thead>
            <tbody>
              {alertes.map((a, i) => (
                <tr key={`${a.horodatage}-${i}`}>
                  <td className="mono">{formatHeure(a.horodatage)}</td>
                  <td className="mono">{a.valeur_kw.toFixed(1)} kW</td>
                  <td className="mono">{a.score_anomalie != null ? a.score_anomalie.toFixed(3) : "—"}</td>
                  <td>
                    <span className={`${styles.badge} ${styles[a.niveau_alerte]}`}>{a.niveau_alerte}</span>
                  </td>
                  <td className={styles.rule}>{RULE_LABEL[a.regle_declenchee] || a.regle_declenchee || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
