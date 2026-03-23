const detections = [
  { id: 1, label: 'Car', x: '12%', y: '18%', w: '24%', h: '32%' },
  { id: 2, label: 'Bus', x: '58%', y: '30%', w: '30%', h: '38%' },
  { id: 3, label: 'Bike', x: '42%', y: '62%', w: '14%', h: '20%' }
];

export default function CameraFeed() {
  return (
    <div className="glass rounded-2xl p-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="card-title">Camera Feed</p>
          <h3 className="text-lg font-semibold text-white">Intersection Vision</h3>
        </div>
        <span className="badge badge-success">Live AI Detection</span>
      </div>

      <div className="relative mt-4 h-64 overflow-hidden rounded-xl border border-white/10 bg-abyss">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,rgba(45,226,230,0.2),transparent_55%)]" />
        <div className="absolute inset-0 bg-[linear-gradient(135deg,rgba(255,255,255,0.04)_25%,transparent_25%,transparent_50%,rgba(255,255,255,0.04)_50%,rgba(255,255,255,0.04)_75%,transparent_75%,transparent)] bg-[length:18px_18px] opacity-20" />
        <div className="absolute left-6 top-5 rounded-full border border-neon-cyan/40 bg-neon-cyan/10 px-3 py-1 text-xs uppercase tracking-[0.3em] text-neon-cyan">
          Cam 07 · Sector B
        </div>

        {detections.map((box) => (
          <div
            key={box.id}
            className="absolute rounded-lg border-2 border-neon-lime/80 bg-neon-lime/10"
            style={{ left: box.x, top: box.y, width: box.w, height: box.h }}
          >
            <span className="absolute -top-6 left-0 rounded-full bg-neon-lime px-2 py-1 text-[10px] font-semibold uppercase tracking-widest text-midnight">
              {box.label}
            </span>
          </div>
        ))}

        <div className="absolute bottom-5 right-6 rounded-full bg-white/10 px-3 py-1 text-xs uppercase tracking-[0.3em] text-white/70">
          YOLOv8 Vision
        </div>
      </div>

      <p className="mt-4 text-sm text-white/60">
        Overlays reflect the most recent detection pass. Connect RTSP cameras, a USB
        webcam, or upload recorded clips to refresh the vision stream in real time.
      </p>
    </div>
  );
}
