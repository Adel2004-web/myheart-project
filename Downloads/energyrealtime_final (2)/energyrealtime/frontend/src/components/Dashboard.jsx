import { useEffect, useRef, useState } from "react";
import { connectRealtime, fetchAlertes, fetchKpis, fetchMesuresRecentes, logout } from "../api.js";
import TopBar from "./TopBar.jsx";
import KpiCards from "./KpiCards.jsx";
import TrendChart from "./TrendChart.jsx";
import AlertLog from "./AlertLog.jsx";
import styles from "../App.module.css";

const MAX_POINTS = 300;
const MAX_ALERTES = 50;
const KPI_REFRESH_MS = 15000;

export default function Dashboard({ onLogout }) {
  const [status, setStatus] = useState("disconnected");
  const [points, setPoints] = useState([]);
  const [alertes, setAlertes] = useState([]);
  const [kpis, setKpis] = useState(null);
  const [error, setError] = useState(null);
  const kpisIntervalRef = useRef(null);

  // Chargement initial de l'historique (REST) — le WebSocket ne diffuse que le futur.
  useEffect(() => {
    Promise.all([fetchMesuresRecentes(MAX_POINTS), fetchAlertes(MAX_ALERTES), fetchKpis()])
      .then(([mesures, alertesData, kpisData]) => {
        setPoints(mesures.points);
        setAlertes(alertesData.alertes);
        setKpis(kpisData);
        setError(null);
      })
      .catch((err) => setError(err.message));
  }, []);

  // Rafraîchit les KPIs périodiquement (indépendamment du flux temps réel,
  // pour rester juste même si le simulateur tourne sans clients connectés).
  useEffect(() => {
    kpisIntervalRef.current = setInterval(() => {
      fetchKpis().then(setKpis).catch(() => {});
    }, KPI_REFRESH_MS);
    return () => clearInterval(kpisIntervalRef.current);
  }, []);

  // Canal temps réel (PB-11)
  useEffect(() => {
    const disconnect = connectRealtime(
      (point) => {
        setPoints((prev) => [...prev.slice(-(MAX_POINTS - 1)), point]);

        if (point.niveau_alerte === "warning" || point.niveau_alerte === "critical") {
          setAlertes((prev) => [point, ...prev].slice(0, MAX_ALERTES));
        }

        setKpis((prev) => ({
          ...prev,
          derniere_valeur_kw: point.valeur_kw,
          dernier_score: point.score_anomalie,
          dernier_niveau: point.niveau_alerte,
          derniere_horodatage: point.horodatage,
        }));
      },
      setStatus
    );
    return disconnect;
  }, []);

  function handleLogout() {
    logout();
    onLogout();
  }

  return (
    <div className={styles.app}>
      <TopBar status={status} lastHorodatage={kpis?.derniere_horodatage} onLogout={handleLogout} />
      {error && <div className={styles.errorBanner}>Impossible de joindre l'API : {error}</div>}
      <KpiCards kpis={kpis} />
      <TrendChart points={points} />
      <AlertLog alertes={alertes} />
    </div>
  );
}
