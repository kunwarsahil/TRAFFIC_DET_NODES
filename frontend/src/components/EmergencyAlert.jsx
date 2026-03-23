export default function EmergencyAlert({ emergencyStatus }) {
  const isActive = emergencyStatus?.active;
  const route = emergencyStatus?.route || [];

  return (
    <div className="glass rounded-2xl p-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="card-title">Emergency Channel</p>
          <h3 className="text-lg font-semibold text-white">Priority Alerts</h3>
        </div>
        <span className={`badge ${isActive ? 'badge-danger' : 'badge-success'}`}>
          {isActive ? 'Emergency Active' : 'All Clear'}
        </span>
      </div>

      <div className="mt-5 space-y-4">
        <div className="rounded-xl border border-white/10 bg-white/5 p-4">
          <p className="text-xs uppercase tracking-[0.3em] text-white/50">Status</p>
          <h4 className="mt-2 text-lg font-semibold text-white">
            {isActive ? '🚑 Emergency vehicle detected' : 'No emergency vehicle detected'}
          </h4>
          <p className="mt-2 text-sm text-white/70">
            {emergencyStatus?.message || 'Awaiting emergency scan...'}
          </p>
        </div>

        {isActive && (
          <div className="rounded-xl border border-white/10 bg-abyss/70 p-4">
            <p className="card-title">Green Corridor Route</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {route.map((node) => (
                <span
                  key={node}
                  className="rounded-full border border-neon-cyan/40 bg-neon-cyan/10 px-3 py-1 text-xs font-semibold uppercase tracking-widest text-neon-cyan"
                >
                  {node}
                </span>
              ))}
            </div>
            <p className="mt-3 text-sm text-white/60">
              Corridor intersections are highlighted on the map in cyan.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
