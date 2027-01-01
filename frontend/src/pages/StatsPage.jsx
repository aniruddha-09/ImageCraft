import React, { useEffect } from 'react';
import { HiChartBar, HiPhoto, HiHeart, HiRectangleStack, HiClock, HiCircleStack } from 'react-icons/hi2';
import useStore from '../store/useStore';

function StatCard({ icon: Icon, label, value, sub, color = 'primary' }) {
  return (
    <div className="card p-4">
      <div className="flex items-center gap-3">
        <div className={`w-10 h-10 rounded-lg bg-${color}-500/10 flex items-center justify-center`}>
          <Icon className={`text-${color}-400 text-xl`} />
        </div>
        <div>
          <p className="text-2xl font-bold">{value}</p>
          <p className="text-sm text-surface-400">{label}</p>
        </div>
      </div>
      {sub && <p className="text-xs text-surface-500 mt-2">{sub}</p>}
    </div>
  );
}

export default function StatsPage() {
  const { stats, fetchStats } = useStore();

  useEffect(() => { fetchStats(); }, []);

  if (!stats) return <div className="p-6"><div className="w-full h-64 rounded-xl shimmer" /></div>;

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <h1 className="text-2xl font-bold mb-6 flex items-center gap-2">
        <HiChartBar className="text-primary-500" /> Statistics
      </h1>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard icon={HiPhoto} label="Total Images" value={stats.total_images} />
        <StatCard icon={HiHeart} label="Favorites" value={stats.favorites} color="red" />
        <StatCard icon={HiRectangleStack} label="Collections" value={stats.collections} color="blue" />
        <StatCard icon={HiClock} label="Avg Gen Time"
                  value={`${stats.avg_generation_time}s`} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Provider breakdown */}
        <div className="card p-5">
          <h3 className="text-sm font-medium text-surface-400 mb-4">By Provider</h3>
          {Object.entries(stats.providers || {}).length > 0 ? (
            <div className="space-y-3">
              {Object.entries(stats.providers).map(([prov, count]) => {
                const pct = Math.round((count / stats.total_images) * 100) || 0;
                return (
                  <div key={prov}>
                    <div className="flex justify-between text-sm mb-1">
                      <span className="text-surface-300">{prov}</span>
                      <span className="text-surface-500">{count} ({pct}%)</span>
                    </div>
                    <div className="h-2 bg-surface-800 rounded-full overflow-hidden">
                      <div className="h-full bg-primary-500 rounded-full transition-all" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          ) : <p className="text-surface-500 text-sm">No data yet</p>}
        </div>

        {/* Top styles */}
        <div className="card p-5">
          <h3 className="text-sm font-medium text-surface-400 mb-4">Top Styles</h3>
          {Object.entries(stats.top_styles || {}).length > 0 ? (
            <div className="space-y-2">
              {Object.entries(stats.top_styles).map(([style, count]) => (
                <div key={style} className="flex items-center justify-between bg-surface-800 rounded-lg p-3">
                  <span className="text-sm text-primary-400">{style}</span>
                  <span className="text-sm text-surface-400">{count} images</span>
                </div>
              ))}
            </div>
          ) : <p className="text-surface-500 text-sm">No styles used yet</p>}
        </div>

        {/* Storage */}
        <div className="card p-5 md:col-span-2">
          <h3 className="text-sm font-medium text-surface-400 mb-2">Storage</h3>
          <div className="flex items-baseline gap-2">
            <span className="text-3xl font-bold">{stats.total_storage_mb}</span>
            <span className="text-surface-400">MB used</span>
          </div>
        </div>
      </div>
    </div>
  );
}
