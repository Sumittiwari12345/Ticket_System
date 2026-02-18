import { useState, useEffect, useCallback } from 'react'

const API_BASE = import.meta.env.VITE_API_URL || ''

const CATEGORIES = ['billing', 'technical', 'account', 'general']
const PRIORITIES = ['low', 'medium', 'high', 'critical']
const STATUSES = ['open', 'in_progress', 'resolved', 'closed']

function useTickets(filters) {
  const [tickets, setTickets] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const params = new URLSearchParams()
  if (filters.category) params.set('category', filters.category)
  if (filters.priority) params.set('priority', filters.priority)
  if (filters.status) params.set('status', filters.status)
  if (filters.search) params.set('search', filters.search)
  const query = params.toString()

  const fetchTickets = useCallback(() => {
    setLoading(true)
    fetch(`${API_BASE}/api/tickets/${query ? '?' + query : ''}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error('Failed to fetch'))))
      .then(setTickets)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [query])

  useEffect(() => {
    fetchTickets()
  }, [fetchTickets])
  return { tickets, loading, error, refetch: fetchTickets }
}

function useStats() {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const fetchStats = useCallback(() => {
    fetch(`${API_BASE}/api/tickets/stats/`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then(setStats)
      .catch(() => setStats(null))
      .finally(() => setLoading(false))
  }, [])
  useEffect(() => {
    fetchStats()
  }, [fetchStats])
  return { stats, loading, refetch: fetchStats }
}

function SubmitForm({ onSuccess, onClassify }) {
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [category, setCategory] = useState('general')
  const [priority, setPriority] = useState('medium')
  const [classifyLoading, setClassifyLoading] = useState(false)
  const [submitLoading, setSubmitLoading] = useState(false)
  const [message, setMessage] = useState(null)

  const runClassify = useCallback(() => {
    if (!description.trim()) return
    setClassifyLoading(true)
    fetch(`${API_BASE}/api/tickets/classify/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ description: description.trim() }),
    })
      .then((r) => r.json())
      .then((data) => {
        if (data.suggested_category && CATEGORIES.includes(data.suggested_category))
          setCategory(data.suggested_category)
        if (data.suggested_priority && PRIORITIES.includes(data.suggested_priority))
          setPriority(data.suggested_priority)
      })
      .catch(() => {})
      .finally(() => setClassifyLoading(false))
  }, [description])

  useEffect(() => {
    const t = setTimeout(() => {
      if (description.trim().length > 20) runClassify()
    }, 500)
    return () => clearTimeout(t)
  }, [description, runClassify])

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!title.trim() || !description.trim()) {
      setMessage({ type: 'error', text: 'Title and description are required.' })
      return
    }
    setSubmitLoading(true)
    setMessage(null)
    fetch(`${API_BASE}/api/tickets/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: title.trim(),
        description: description.trim(),
        category,
        priority,
        status: 'open',
      }),
    })
      .then((r) => {
        if (!r.ok) return r.json().then((err) => Promise.reject(err))
        return r.json()
      })
      .then((ticket) => {
        setTitle('')
        setDescription('')
        setCategory('general')
        setPriority('medium')
        setMessage({ type: 'success', text: 'Ticket created.' })
        onSuccess && onSuccess(ticket)
      })
      .catch((err) => setMessage({ type: 'error', text: err.detail || err.title?.[0] || 'Submit failed.' }))
      .finally(() => setSubmitLoading(false))
  }

  return (
    <section className="form-section">
      <h2>Submit a Ticket</h2>
      <form onSubmit={handleSubmit}>
        <div className="form-row">
          <label>Title (required, max 200)</label>
          <input
            type="text"
            maxLength={200}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Brief title"
          />
        </div>
        <div className="form-row">
          <label>Description (required)</label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe your issue..."
          />
        </div>
        {classifyLoading && <div className="classify-loading">Getting suggestion...</div>}
        <div className="form-row">
          <label>Category</label>
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
        <div className="form-row">
          <label>Priority</label>
          <select value={priority} onChange={(e) => setPriority(e.target.value)}>
            {PRIORITIES.map((p) => (
              <option key={p} value={p}>{p}</option>
            ))}
          </select>
        </div>
        <div className="form-actions">
          <button type="submit" disabled={submitLoading}>
            {submitLoading ? 'Submitting...' : 'Submit'}
          </button>
          {message && (
            <span className={message.type === 'error' ? 'error-msg' : 'success-msg'}>
              {message.text}
            </span>
          )}
        </div>
      </form>
    </section>
  )
}

function TicketList({ tickets, loading, error, filters, setFilters, onSelect }) {
  return (
    <section className="list-section">
      <h2>Tickets</h2>
      <div className="filters">
        <input
          type="search"
          placeholder="Search title & description"
          value={filters.search}
          onChange={(e) => setFilters((f) => ({ ...f, search: e.target.value }))}
        />
        <select
          value={filters.category}
          onChange={(e) => setFilters((f) => ({ ...f, category: e.target.value }))}
        >
          <option value="">All categories</option>
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <select
          value={filters.priority}
          onChange={(e) => setFilters((f) => ({ ...f, priority: e.target.value }))}
        >
          <option value="">All priorities</option>
          {PRIORITIES.map((p) => (
            <option key={p} value={p}>{p}</option>
          ))}
        </select>
        <select
          value={filters.status}
          onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))}
        >
          <option value="">All statuses</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>{s.replace('_', ' ')}</option>
          ))}
        </select>
      </div>
      {error && <p className="error-msg">{error}</p>}
      {loading && <p>Loading...</p>}
      {!loading && !error && (
        <ul className="ticket-list">
          {tickets.length === 0 && <li>No tickets found.</li>}
          {tickets.map((t) => (
            <li
              key={t.id}
              className="ticket-item"
              onClick={() => onSelect && onSelect(t)}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => e.key === 'Enter' && onSelect && onSelect(t)}
            >
              <h3>{t.title}</h3>
              <div className="ticket-desc" title={t.description}>{t.description}</div>
              <div className="ticket-meta">
                <span className={`badge badge-${t.priority}`}>{t.priority}</span>
                <span>{t.category}</span>
                <span>{t.status}</span>
                <span>{new Date(t.created_at).toLocaleString()}</span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function TicketModal({ ticket, onClose, onSaved }) {
  const [status, setStatus] = useState(ticket?.status || 'open')
  const [saving, setSaving] = useState(false)
  if (!ticket) return null
  const handleSave = () => {
    setSaving(true)
    fetch(`${API_BASE}/api/tickets/${ticket.id}/`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status }),
    })
      .then((r) => r.ok ? r.json() : Promise.reject())
      .then(() => { onSaved(); onClose(); })
      .finally(() => setSaving(false))
  }
  return (
    <div className="modal-overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal">
        <button type="button" className="modal-close" onClick={onClose} aria-label="Close">×</button>
        <h2>{ticket.title}</h2>
        <p style={{ whiteSpace: 'pre-wrap', marginBottom: '1rem' }}>{ticket.description}</p>
        <p><strong>Category:</strong> {ticket.category} &nbsp; <strong>Priority:</strong> {ticket.priority}</p>
        <div style={{ marginTop: '0.5rem' }}>
          <label>Status </label>
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            {STATUSES.map((s) => (
              <option key={s} value={s}>{s.replace('_', ' ')}</option>
            ))}
          </select>
        </div>
        <div className="modal-actions">
          <button onClick={handleSave} disabled={saving}>{saving ? 'Saving...' : 'Save status'}</button>
          <button onClick={onClose}>Cancel</button>
        </div>
      </div>
    </div>
  )
}

function StatsDashboard({ stats, loading, refetch }) {
  if (loading || !stats) return <section className="stats-section"><h2>Stats</h2><p>Loading...</p></section>
  const { total_tickets, open_tickets, avg_tickets_per_day, priority_breakdown, category_breakdown } = stats
  return (
    <section className="stats-section">
      <h2>Stats</h2>
      <div className="stats-grid">
        <div className="stat-card">
          <div className="value">{total_tickets}</div>
          <div className="label">Total tickets</div>
        </div>
        <div className="stat-card">
          <div className="value">{open_tickets}</div>
          <div className="label">Open</div>
        </div>
        <div className="stat-card">
          <div className="value">{avg_tickets_per_day}</div>
          <div className="label">Avg per day</div>
        </div>
      </div>
      <div className="breakdown">
        <h4>Priority</h4>
        <ul>
          {Object.entries(priority_breakdown || {}).map(([k, v]) => (
            <li key={k}>{k}: {v}</li>
          ))}
        </ul>
      </div>
      <div className="breakdown">
        <h4>Category</h4>
        <ul>
          {Object.entries(category_breakdown || {}).map(([k, v]) => (
            <li key={k}>{k}: {v}</li>
          ))}
        </ul>
      </div>
    </section>
  )
}

export default function App() {
  const [selectedTicket, setSelectedTicket] = useState(null)
  const [filters, setFilters] = useState({ category: '', priority: '', status: '', search: '' })
  const { tickets, loading, error, refetch: refetchTickets } = useTickets(filters)
  const { stats, loading: statsLoading, refetch: refetchStats } = useStats()

  const handleNewTicket = () => {
    refetchTickets()
    refetchStats()
  }

  const handleTicketSaved = () => {
    refetchTickets()
    refetchStats()
  }

  return (
    <div className="app">
      <h1>Support Ticket System</h1>
      <SubmitForm onSuccess={handleNewTicket} />
      <StatsDashboard stats={stats} loading={statsLoading} refetch={refetchStats} />
      <TicketList
        tickets={tickets}
        loading={loading}
        error={error}
        filters={filters}
        setFilters={setFilters}
        onSelect={setSelectedTicket}
      />
      {selectedTicket && (
        <TicketModal
          ticket={selectedTicket}
          onClose={() => setSelectedTicket(null)}
          onSaved={handleTicketSaved}
        />
      )}
    </div>
  )
}
