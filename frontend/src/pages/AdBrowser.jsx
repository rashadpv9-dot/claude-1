import React, { useState, useEffect } from 'react'
import axios from 'axios'

const GCC_COUNTRIES = {
  BH: 'Bahrain', AE: 'UAE', SA: 'Saudi Arabia',
  KW: 'Kuwait', QA: 'Qatar', OM: 'Oman',
}

export default function AdBrowser() {
  const [ads, setAds] = useState([])
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState({
    country_code: '',
    page_name: '',
    status: '',
    search_term: '',
  })
  const [page, setPage] = useState(0)
  const LIMIT = 25

  useEffect(() => {
    fetchAds()
  }, [filters, page])

  const fetchAds = async () => {
    setLoading(true)
    try {
      const params = { skip: page * LIMIT, limit: LIMIT }
      Object.entries(filters).forEach(([k, v]) => { if (v) params[k] = v })
      const res = await axios.get('/api/ads/', { params })
      setAds(res.data)
    } catch (err) {
      console.error('Failed to fetch ads:', err)
    }
    setLoading(false)
  }

  const updateFilter = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value }))
    setPage(0)
  }

  return (
    <div>
      <div className="filters">
        <select value={filters.country_code} onChange={e => updateFilter('country_code', e.target.value)}>
          <option value="">All Countries</option>
          {Object.entries(GCC_COUNTRIES).map(([code, name]) => (
            <option key={code} value={code}>{name}</option>
          ))}
        </select>
        <select value={filters.status} onChange={e => updateFilter('status', e.target.value)}>
          <option value="">All Status</option>
          <option value="ACTIVE">Active</option>
          <option value="INACTIVE">Inactive</option>
        </select>
        <input
          placeholder="Search advertiser..."
          value={filters.page_name}
          onChange={e => updateFilter('page_name', e.target.value)}
        />
        <input
          placeholder="Search term..."
          value={filters.search_term}
          onChange={e => updateFilter('search_term', e.target.value)}
        />
      </div>

      {loading ? (
        <div className="loading">Loading ads...</div>
      ) : ads.length === 0 ? (
        <div className="loading">No ads found. Try different filters or fetch new ads.</div>
      ) : (
        <>
          <table className="data-table">
            <thead>
              <tr>
                <th>Advertiser</th>
                <th>Ad Content</th>
                <th>Country</th>
                <th>Status</th>
                <th>Spend</th>
                <th>Started</th>
                <th>Link</th>
              </tr>
            </thead>
            <tbody>
              {ads.map(ad => (
                <tr key={ad.ad_id}>
                  <td style={{ fontWeight: 500, maxWidth: 150, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {ad.page_name || 'Unknown'}
                  </td>
                  <td style={{ maxWidth: 300, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {ad.ad_creative_body || ad.ad_creative_link_title || '-'}
                  </td>
                  <td>{GCC_COUNTRIES[ad.country_code] || ad.country_code}</td>
                  <td>
                    <span className={`badge ${ad.status?.toLowerCase()}`}>
                      {ad.status || '-'}
                    </span>
                  </td>
                  <td>
                    {ad.spend_lower != null
                      ? `$${ad.spend_lower.toLocaleString()} - $${ad.spend_upper?.toLocaleString()}`
                      : '-'}
                  </td>
                  <td>{ad.ad_delivery_start_time ? new Date(ad.ad_delivery_start_time).toLocaleDateString() : '-'}</td>
                  <td>
                    {ad.ad_snapshot_url && (
                      <a href={ad.ad_snapshot_url} target="_blank" rel="noopener noreferrer" style={{ color: '#3b82f6' }}>
                        View
                      </a>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          <div style={{ display: 'flex', gap: 12, marginTop: 16, justifyContent: 'center' }}>
            <button className="btn btn-primary" disabled={page === 0} onClick={() => setPage(p => p - 1)}>
              Previous
            </button>
            <span style={{ padding: '10px 0', color: '#94a3b8' }}>Page {page + 1}</span>
            <button className="btn btn-primary" disabled={ads.length < LIMIT} onClick={() => setPage(p => p + 1)}>
              Next
            </button>
          </div>
        </>
      )}
    </div>
  )
}
