import React, { useState } from 'react'
import axios from 'axios'

const GCC = [
  { code: 'BH', name: 'Bahrain' },
  { code: 'AE', name: 'UAE' },
  { code: 'SA', name: 'Saudi Arabia' },
  { code: 'KW', name: 'Kuwait' },
  { code: 'QA', name: 'Qatar' },
  { code: 'OM', name: 'Oman' },
]

export default function FetchAds() {
  const [searchTerms, setSearchTerms] = useState('')
  const [selectedCountries, setSelectedCountries] = useState(['BH'])
  const [limit, setLimit] = useState(100)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)

  const toggleCountry = (code) => {
    setSelectedCountries(prev =>
      prev.includes(code)
        ? prev.filter(c => c !== code)
        : [...prev, code]
    )
  }

  const selectAll = () => setSelectedCountries(GCC.map(c => c.code))

  const handleFetch = async () => {
    const terms = searchTerms.split(',').map(t => t.trim()).filter(Boolean)
    if (terms.length === 0) return

    setLoading(true)
    setResult(null)
    try {
      const res = await axios.post('/api/ads/fetch', {
        search_terms: terms,
        country_codes: selectedCountries.length > 0 ? selectedCountries : null,
        limit,
      })
      setResult(res.data)
    } catch (err) {
      setResult({
        error: err.response?.data?.detail || err.message || 'Fetch failed',
      })
    }
    setLoading(false)
  }

  return (
    <div>
      <div className="fetch-form">
        <h3 style={{ marginBottom: 16 }}>Fetch Ads from Meta Ad Library</h3>

        <div className="form-group">
          <label>Search Terms</label>
          <input
            value={searchTerms}
            onChange={e => setSearchTerms(e.target.value)}
            placeholder="e.g. banking, real estate, insurance"
          />
          <div className="hint">Comma-separated keywords to search for in ad content</div>
        </div>

        <div className="form-group">
          <label>GCC Countries</label>
          <div className="country-chips">
            {GCC.map(c => (
              <button
                key={c.code}
                className={`chip ${selectedCountries.includes(c.code) ? 'selected' : ''}`}
                onClick={() => toggleCountry(c.code)}
              >
                {c.name}
              </button>
            ))}
            <button className="chip" onClick={selectAll} style={{ borderStyle: 'dashed' }}>
              Select All
            </button>
          </div>
        </div>

        <div className="form-group">
          <label>Limit per term/country</label>
          <input
            type="number"
            value={limit}
            onChange={e => setLimit(Number(e.target.value))}
            min={1}
            max={500}
          />
        </div>

        <button
          className="btn btn-primary"
          onClick={handleFetch}
          disabled={loading || !searchTerms.trim()}
        >
          {loading ? 'Fetching...' : 'Fetch Ads'}
        </button>

        {result && (
          <div className="result-box">
            {result.error ? (
              <span style={{ color: '#ef4444' }}>Error: {result.error}</span>
            ) : (
              <>
                Fetched: {result.total_fetched} ads{'\n'}
                New stored: {result.total_stored}{'\n'}
                Terms: {result.search_terms?.join(', ')}{'\n'}
                Countries: {result.country_codes?.join(', ')}
                {result.errors?.length > 0 && (
                  <>{'\n\n'}Errors:{'\n'}{result.errors.join('\n')}</>
                )}
              </>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
