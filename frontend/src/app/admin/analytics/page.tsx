import Link from 'next/link';

export default function Analytics() {
  return (
    <div className="min-h-screen bg-canvas text-chalk font-text">
      <header className="border-b border-gold/20 bg-canvas/80 backdrop-blur sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-8 py-4">
          <Link href="/admin" className="text-chalk/70 hover:text-gold">
            ← Admin Dashboard
          </Link>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-8 py-8">
        <h1 className="font-display text-2xl font-bold text-chalk mb-8">Analytics</h1>

        {/* Overview — Informed beat */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-10">
          {[
            { label: 'Total Campaigns', value: '45' },
            { label: 'Active Students', value: '2,840' },
            { label: 'Total Submissions', value: '15,620' },
            { label: 'Overall Avg Score', value: '74%' },
          ].map((stat, i) => (
            <div key={i} className="bg-parchment/20 border border-gold/20 rounded-xl p-6">
              <div className="text-gold text-sm font-medium mb-1">{stat.label}</div>
              <div className="text-3xl font-display font-bold text-chalk">{stat.value}</div>
            </div>
          ))}
        </div>

        {/* Analytical — Depth beat */}
        <div className="bg-parchment/20 border border-gold/20 rounded-xl p-8 mb-10">
          <h2 className="font-display font-bold text-chalk mb-6">Score Distribution</h2>
          <div className="h-64 bg-chalk/10 rounded-lg flex items-end gap-2 p-4">
            {[15, 45, 78, 92, 65, 88, 55, 70, 82, 60].map((h, i) => (
              <div
                key={i}
                className="w-full bg-gold rounded-t-sm transition-all duration-500"
                style={{ height: `${h}%` }}
              />
            ))}
          </div>
          <div className="flex justify-between text-xs text-chalk/70 mt-4">
            <span>0-20%</span>
            <span>20-40%</span>
            <span>40-60%</span>
            <span>60-80%</span>
            <span>80-100%</span>
          </div>
        </div>

        {/* Revelation — Peak beat */}
        <div className="bg-parchment/20 border border-gold/20 rounded-xl p-8">
          <h2 className="font-display font-bold text-chalk mb-6">Question Analysis</h2>
          <div className="bg-gold text-canvas rounded-lg p-6">
            <h3 className="font-display text-lg font-bold mb-2">
              Question 3: &quot;Rama&rsquo;s chariot travels at 60 km/h...&quot;
            </h3>
            <p className="text-sm mb-4">
              68% of students got this wrong. The common error was multiplying
              instead of dividing when converting units.
            </p>
            <div className="flex items-center gap-4">
              <span className="text-green-700 font-medium">✓ Correct rate: 32%</span>
              <span className="text-red-600 font-medium">✗ Error rate: 68%</span>
            </div>
          </div>
        </div>

        {/* Practical — Export beat */}
        <div className="mt-10 flex justify-end">
          <div className="flex gap-3">
            <button className="btn-secondary">Export CSV</button>
            <button className="btn-secondary">Export Excel</button>
            <button className="btn-primary">Export PDF Report</button>
          </div>
        </div>
      </div>
    </div>
  );
}
