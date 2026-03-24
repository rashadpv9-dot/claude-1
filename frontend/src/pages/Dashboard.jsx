import React, { useState, useEffect } from 'react'
import axios from 'axios'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, LineChart, Line, Legend,
} from 'recharts'

const COLORS = ['#3b82f6', '#8b5cf6', '#22c55e', '#f59e0b', '#ef4444', '#06b6d4']

const GCC_COUNTRIES = {
  BH: 'Bahrain', AE: 'UAE', SA: 'Saudi Arabia',
  KW: 'Kuwait', QA: 'Qatar', OM: 'Oman',
}

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [country, setCountry] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchDashboard()
  }, [country])

  const fetchDashboard = async () => {
    setLoading(true)
    try {
      const params = country ? { country_code: country } : {}
      const res = await axios.get('/api/analytics/dashboard', { params })
      setData(res.data)
    } catch (err) {
      console.error('Failed to fetch dashboard:', err)
    }
    setLoading(false)
  }

  if (loading) return <div className="loading">Loading dashboard...</div>
  if (!data) return <div className="loading">No data available. Fetch some ads first.</div>

  return (
    <div>
      <div className="filters">
        <select value={country} onChange={e => setCountry(e.target.value)}>
          <option value="">All GCC Countries</option>
          {Object.entries(GCC_COUNTRIES).map(([code, name]) => (
            <option key={code} value={code}>{name}</option>
          ))}
        </select>
      </div>

      {/* Stats Cards */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="label">Total Ads</div>
          <div className="value blue">{data.total_ads.toLocaleString()}</div>
        </div>
        <div className="stat-card">
          <div className="label">Active Ads</div>
          <div className="value green">{data.active_ads.toLocaleString()}</div>
        </div>
        <div className="stat-card">
          <div className="label">Advertisers</div>
          <div className="value purple">{data.total_advertisers.toLocaleString()}</div>
        </div>
        <div className="stat-card">
          <div className="label">Est. Total Spend</div>
          <div className="value amber">
            ${data.total_spend_lower.toLocaleString()} - ${data.total_spend_upper.toLocaleString()}
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="charts-grid">
        {/* Ads by Country */}
        <div className="chart-card">
          <h3>Ads by Country</h3>
          {data.ads_by_country.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={data.ads_by_country}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="country_name" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} />
                <Tooltip
                  contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8 }}
                  labelStyle={{ color: '#e2e8f0' }}
                />
                <Bar dataKey="ad_count" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="loading">No country data</div>
          )}
        </div>

        {/* Spend Distribution */}
        <div className="chart-card">
          <h3>Spend Distribution</h3>
          {data.ads_by_country.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <PieChart>
                <Pie
                  data={data.ads_by_country}
                  dataKey="total_spend_upper"
                  nameKey="country_name"
                  cx="50%" cy="50%"
                  outerRadius={100}
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                >
                  {data.ads_by_country.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8 }}
                  formatter={(val) => `$${Number(val).toLocaleString()}`}
                />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="loading">No spend data</div>
          )}
        </div>

        {/* Ad Trends */}
        <div className="chart-card" style={{ gridColumn: 'span 2' }}>
          <h3>Ad Launch Trends</h3>
          {data.ad_trends.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <LineChart data={data.ad_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={12} />
                <Tooltip
                  contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8 }}
                  labelStyle={{ color: '#e2e8f0' }}
                />
                <Legend />
                <Line type="monotone" dataKey="ad_count" stroke="#3b82f6" name="New Ads" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="loading">No trend data yet</div>
          )}
        </div>
      </div>

      {/* Top Advertisers Table */}
      {data.top_advertisers.length > 0 && (
        <>
          <h3 style={{ marginBottom: 12, fontSize: 16 }}>Top Advertisers</h3>
          <table className="data-table">
            <thead>
              <tr>
                <th>Advertiser</th>
                <th>Ads</th>
                <th>Est. Spend (Low)</th>
                <th>Est. Spend (High)</th>
              </tr>
            </thead>
            <tbody>
              {data.top_advertisers.map((adv, i) => (
                <tr key={adv.page_id || i}>
                  <td>{adv.page_name}</td>
                  <td>{adv.ad_count}</td>
                  <td>${adv.total_spend_lower.toLocaleString()}</td>
                  <td>${adv.total_spend_upper.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  )
}
