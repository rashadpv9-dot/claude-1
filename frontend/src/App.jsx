import React, { useState, useEffect } from 'react'
import axios from 'axios'
import Dashboard from './pages/Dashboard'
import AdBrowser from './pages/AdBrowser'
import FetchAds from './pages/FetchAds'
import './styles.css'

const TABS = [
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'ads', label: 'Ad Browser' },
  { id: 'fetch', label: 'Fetch Ads' },
]

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard')

  return (
    <div className="app">
      <header className="header">
        <h1>GCC Ad Intelligence</h1>
        <p>Competitor ad analysis for Bahrain & GCC markets</p>
      </header>
      <nav className="nav">
        {TABS.map(tab => (
          <button
            key={tab.id}
            className={`nav-btn ${activeTab === tab.id ? 'active' : ''}`}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </nav>
      <main className="main">
        {activeTab === 'dashboard' && <Dashboard />}
        {activeTab === 'ads' && <AdBrowser />}
        {activeTab === 'fetch' && <FetchAds />}
      </main>
    </div>
  )
}
