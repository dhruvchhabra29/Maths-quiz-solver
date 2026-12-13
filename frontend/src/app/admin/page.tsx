import Link from 'next/link';

export default function AdminDashboard() {
  const stats = [
    { label: 'Active Campaigns', value: '12', change: '+3 this week' },
    { label: 'Student Submissions', value: '1,247', change: '+89 today' },
    { label: 'Average Score', value: '72%', change: '+5 pts' },
    { label: 'Questions Generated', value: '340', change: '+42 this week' },
  ];

  const recentCampaigns = [
    { id: 1, title: 'Diwali Calculus Challenge', theme: 'Diwali Festival', students: 127, avgScore: 72, status: 'published' },
    { id: 2, title: 'Space Mission Algebra', theme: 'Space Exploration', students: 89, avgScore: 68, status: 'draft' },
    { id: 3, title: 'Cricket Statistics Quiz', theme: 'Cricket Match', students: 156, avgScore: 78, status: 'published' },
  ];

  return (
    <div className="min-h-screen bg-canvas text-chalk font-text">
      {/* Command Header */}
      <header className="border-b border-gold/20 bg-canvas/80 backdrop-blur sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-8 py-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 bg-gold rounded flex items-center justify-center">
                <span className="text-canvas font-bold text-sm">TM</span>
              </div>
              <span className="font-display font-bold text-xl text-chalk">ThemeMath Admin</span>
            </div>
            <div className="flex gap-3">
              <Link href="/admin/campaigns/new" className="btn-primary">
                New Campaign
              </Link>
              <button className="text-chalk/70 hover:text-gold transition-colors">
                Settings
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Stats Overview — Command beat */}
      <div className="max-w-7xl mx-auto px-8 py-8">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-10">
          {stats.map((stat) => (
            <div key={stat.label} className="bg-parchment/20 border border-gold/20 rounded-xl p-6">
              <div className="text-gold text-sm font-medium mb-1">{stat.label}</div>
              <div className="text-3xl font-display font-bold text-chalk">{stat.value}</div>
              <div className="text-xs text-gold mt-1">{stat.change}</div>
            </div>
          ))}
        </div>

        {/* Recent Campaigns — Clarity beat */}
        <div className="bg-parchment/20 border border-gold/20 rounded-xl p-8 mb-10">
          <div className="flex justify-between items-center mb-6">
            <h2 className="font-display text-xl font-bold text-chalk">Recent Campaigns</h2>
            <Link href="/admin" className="text-gold text-sm hover:underline">View all</Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-gold/30">
                  <th className="pb-3 text-xs font-medium text-chalk/70">Campaign</th>
                  <th className="pb-3 text-xs font-medium text-chalk/70">Theme</th>
                  <th className="pb-3 text-xs font-medium text-chalk/70">Students</th>
                  <th className="pb-3 text-xs font-medium text-chalk/70">Avg Score</th>
                  <th className="pb-3 text-xs font-medium text-chalk/70">Status</th>
                  <th className="pb-3 text-xs font-medium text-chalk/70">Actions</th>
                </tr>
              </thead>
              <tbody>
                {recentCampaigns.map((campaign) => (
                  <tr key={campaign.id} className="border-b border-gold/10 hover:bg-gold/5 transition-colors">
                    <td className="py-4 text-chalk font-medium">{campaign.title}</td>
                    <td className="py-4 text-chalk/70">{campaign.theme}</td>
                    <td className="py-4 text-chalk">{campaign.students}</td>
                    <td className="py-4 text-chalk">{campaign.avgScore}</td>
                    <td className="py-4">
                      <span className={`px-2 py-1 rounded text-xs font-medium ${
                        campaign.status === 'published'
                          ? 'bg-green-100 text-green-800'
                          : 'bg-yellow-100 text-yellow-800'
                      }`}>
                        {campaign.status}
                      </span>
                    </td>
                    <td className="py-4">
                      <div className="flex gap-2">
                        <Link href={`/admin/campaigns/${campaign.id}`} className="text-gold hover:underline">
                          View
                        </Link>
                        <button className="text-gold/70 hover:text-gold">
                          Export
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Control — Quick actions */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-parchment/20 border border-gold/20 rounded-xl p-6">
            <h3 className="font-display font-bold text-chalk mb-4">Publish Campaign</h3>
            <p className="text-chalk/70 text-sm mb-4">Make a draft campaign live and generate QR codes.</p>
            <Link href="/admin" className="btn-primary w-full">Publish Now</Link>
          </div>
          <div className="bg-parchment/20 border border-gold/20 rounded-xl p-6">
            <h3 className="font-display font-bold text-chalk mb-4">Export Results</h3>
            <p className="text-chalk/70 text-sm mb-4">Download CSV, Excel, or PDF reports for accreditation.</p>
            <Link href="/admin/analytics" className="btn-primary w-full">Export</Link>
          </div>
          <div className="bg-parchment/20 border border-gold/20 rounded-xl p-6">
            <h3 className="font-display font-bold text-chalk mb-4">Manage Students</h3>
            <p className="text-chalk/70 text-sm mb-4">View student participation and reset attempts.</p>
            <Link href="/admin" className="btn-primary w-full">Manage</Link>
          </div>
        </div>

        {/* Calm — Settings */}
        <div className="bg-parchment/20 border border-gold/20 rounded-xl p-8 mt-10">
          <h2 className="font-display font-bold text-chalk mb-6">System Settings</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-chalk/70 mb-2">SMTP Host</label>
              <input className="input-field" defaultValue="smtp.university.edu.in" />
            </div>
            <div>
              <label className="block text-sm font-medium text-chalk/70 mb-2">AI Provider</label>
              <select className="input-field">
                <option>OpenRouter (Primary)</option>
                <option>Anthropic Claude (Fallback)</option>
              </select>
            </div>
            <div className="col-span-2">
              <label className="block text-sm font-medium text-chalk/70 mb-2">Allowed Email Domains</label>
              <input className="input-field" defaultValue="university.edu.in,college.edu.in" />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
