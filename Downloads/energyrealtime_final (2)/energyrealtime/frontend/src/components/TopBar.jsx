import styles from "./TopBar.module.css";

function formatHorodatage(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString("fr-FR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function TopBar({ status, lastHorodatage, onLogout }) {
  return (
    <header className={styles.bar}>
      <div>
        <h1 className={styles.title}>EnergyRealtime</h1>
        <p className={styles.subtitle}>Canal 1 · Bâtiment tertiaire</p>
      </div>
      <div className={styles.right}>
        <span className={styles.time}>
          Dernier point : <span className="mono">{formatHorodatage(lastHorodatage)}</span>
        </span>
        <span className={`${styles.status} ${styles[status]}`}>
          <span className={styles.dot} />
          {status === "connected" ? "Connecté" : "Déconnecté"}
        </span>
        <button className={styles.logout} onClick={onLogout}>
          Déconnexion
        </button>
      </div>
    </header>
  );
}
