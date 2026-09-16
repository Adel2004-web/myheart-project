import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid } from "recharts";
import styles from "./TrendChart.module.css";

const ALERT_COLOR = {
  critical: "#ef4444",
  warning: "#f5a623",
};

function formatTick(iso) {
  const d = new Date(iso);
  return d.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
}

function AnomalyDot(props) {
  const { cx, cy, payload } = props;
  const color = ALERT_COLOR[payload.niveau_alerte];
  if (!color || cx == null || cy == null) return null;
  return <circle cx={cx} cy={cy} r={4} fill={color} stroke="var(--bg)" strokeWidth={1.5} />;
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  const point = payload[0].payload;
  return (
    <div className={styles.tooltip}>
      <div className="mono">{formatTick(label)}</div>
      <div className={`mono ${styles.tooltipValue}`}>{point.valeur_kw.toFixed(1)} kW</div>
      {point.niveau_alerte && point.niveau_alerte !== "normal" && (
        <div className={styles[point.niveau_alerte]}>{point.niveau_alerte}</div>
      )}
    </div>
  );
}

export default function TrendChart({ points }) {
  return (
    <div className={styles.wrap}>
      <div className={styles.header}>
        <h2 className={styles.title}>Courbe de charge</h2>
        <div className={styles.legend}>
          <span>
            <i className={styles.swatchWarning} /> warning
          </span>
          <span>
            <i className={styles.swatchCritical} /> critical
          </span>
        </div>
      </div>
      {!points?.length ? (
        <div className={styles.empty}>En attente des premières mesures…</div>
      ) : (
        <ResponsiveContainer width="100%" height={320}>
          <LineChart data={points} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
            <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="horodatage"
              tickFormatter={formatTick}
              stroke="var(--text-muted)"
              fontSize={11}
              tickLine={false}
              minTickGap={40}
            />
            <YAxis
              stroke="var(--text-muted)"
              fontSize={11}
              tickLine={false}
              width={50}
              label={{ value: "kW", angle: -90, position: "insideLeft", fill: "var(--text-muted)", fontSize: 11 }}
            />
            <Tooltip content={<CustomTooltip />} />
            <Line
              type="monotone"
              dataKey="valeur_kw"
              stroke="var(--accent)"
              strokeWidth={1.75}
              dot={<AnomalyDot />}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
