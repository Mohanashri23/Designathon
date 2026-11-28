import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import type { Persona } from '../types'

function PersonaCard({ persona, selected, onToggle }: {
  persona: Persona
  selected: boolean
  onToggle: () => void
}) {
  return (
    <button
      onClick={onToggle}
      style={{
        background: selected
          ? 'linear-gradient(135deg, rgba(124,58,237,0.25), rgba(139,92,246,0.1))'
          : 'rgba(30,41,59,0.6)',
        border: `1.5px solid ${selected ? '#7c3aed' : 'rgba(71,85,105,0.5)'}`,
        borderRadius: 12,
        padding: '16px 18px',
        cursor: 'pointer',
        textAlign: 'left',
        transition: 'all 0.2s ease',
        transform: selected ? 'scale(1.02)' : 'scale(1)',
        boxShadow: selected ? '0 0 20px rgba(124,58,237,0.2)' : 'none',
        width: '100%',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 }}>
        <span style={{ fontSize: 22 }}>{persona.emoji}</span>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: 14, color: selected ? '#c4b5fd' : '#e2e8f0' }}>
            {persona.name}
          </div>
          <div style={{ fontSize: 11, color: '#64748b', marginTop: 1 }}>
            {persona.age_range} · {persona.tech_literacy.replace('_', ' ')} tech
          </div>
        </div>
        <div style={{
          width: 20, height: 20,
          borderRadius: 6,
          border: `2px solid ${selected ? '#7c3aed' : '#475569'}`,
          background: selected ? '#7c3aed' : 'transparent',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: 12, color: '#fff',
          transition: 'all 0.15s',
          flexShrink: 0,
        }}>
          {selected && '✓'}
        </div>
      </div>
      <div style={{ fontSize: 11, color: '#94a3b8', lineHeight: 1.5 }}>
        {persona.frustrations.slice(0, 2).map(f => `• ${f}`).join('  ')}
      </div>
    </button>
  )
}

export default function Home() {
  const navigate = useNavigate()
  const [url, setUrl] = useState('http://localhost:5001/v1')
  const [personas, setPersonas] = useState<Persona[]>([])
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set(['first_time_user', 'low_vision_user']))
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [loadingPersonas, setLoadingPersonas] = useState(true)

  useEffect(() => {
    fetch('/api/personas')
      .then(r => r.json())
      .then(data => { setPersonas(data); setLoadingPersonas(false) })
      .catch(() => { setError('Could not load personas — is the backend running?'); setLoadingPersonas(false) })
  }, [])

  const toggle = (id: string) => {
    setSelectedIds(prev => {
      const next = new Set(prev)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!url.trim()) return setError('Please enter a URL.')
    if (selectedIds.size === 0) return setError('Select at least one persona.')
    setError(null)
    setSubmitting(true)
    try {
      const res = await fetch('/api/runs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: url.trim(), persona_ids: Array.from(selectedIds) }),
      })
      if (!res.ok) throw new Error(await res.text())
      const run = await res.json()
      navigate(`/runs/${run.id}`)
    } catch (err: any) {
      setError(err.message ?? 'Failed to start run.')
      setSubmitting(false)
    }
  }

  return (
    <div style={{ maxWidth: 900, margin: '0 auto', padding: '48px 24px' }} className="animate-fade-up">
      {/* Hero */}
      <div style={{ textAlign: 'center', marginBottom: 56 }}>
        <div style={{
          display: 'inline-flex', alignItems: 'center', gap: 8,
          background: 'rgba(124,58,237,0.12)',
          border: '1px solid rgba(124,58,237,0.25)',
          borderRadius: 20, padding: '5px 14px',
          fontSize: 12, fontWeight: 600, color: '#a78bfa',
          letterSpacing: '0.06em',
          marginBottom: 20,
        }}>
          <span style={{ width: 6, height: 6, background: '#a78bfa', borderRadius: '50%' }} />
          AI-POWERED UX TESTING
        </div>
        <h1 style={{
          fontSize: 'clamp(2rem, 5vw, 3.2rem)',
          fontWeight: 800,
          letterSpacing: '-0.03em',
          lineHeight: 1.1,
          background: 'linear-gradient(135deg, #f1f5f9 30%, #a78bfa)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          marginBottom: 16,
        }}>
          Test your UX through<br />every user's eyes
        </h1>
        <p style={{ fontSize: 17, color: '#64748b', maxWidth: 480, margin: '0 auto' }}>
          AI personas simulate real users navigating your app — finding friction,
          accessibility issues, and UX gaps before your users do.
        </p>
      </div>

      {/* Form card */}
      <div style={{
        background: 'rgba(15,23,42,0.8)',
        border: '1px solid rgba(99,102,241,0.15)',
        borderRadius: 20,
        padding: '36px 40px',
        boxShadow: '0 20px 60px rgba(0,0,0,0.4)',
      }}>
        <form onSubmit={handleSubmit}>
          {/* URL input */}
          <div style={{ marginBottom: 36 }}>
            <label style={{ display: 'block', fontWeight: 700, fontSize: 14, color: '#94a3b8', letterSpacing: '0.06em', marginBottom: 10 }}>
              TARGET URL
            </label>
            <div style={{ position: 'relative' }}>
              <span style={{
                position: 'absolute', left: 16, top: '50%', transform: 'translateY(-50%)',
                fontSize: 16, opacity: 0.4,
              }}>🔗</span>
              <input
                id="target-url"
                type="text"
                value={url}
                onChange={e => setUrl(e.target.value)}
                placeholder="https://your-app.com or http://localhost:5001/v1"
                style={{
                  width: '100%',
                  background: 'rgba(30,41,59,0.8)',
                  border: '1.5px solid rgba(71,85,105,0.6)',
                  borderRadius: 10,
                  padding: '14px 16px 14px 44px',
                  fontSize: 15,
                  color: '#e2e8f0',
                  outline: 'none',
                  transition: 'border-color 0.15s',
                  boxSizing: 'border-box',
                }}
                onFocus={e => { e.currentTarget.style.borderColor = '#7c3aed' }}
                onBlur={e => { e.currentTarget.style.borderColor = 'rgba(71,85,105,0.6)' }}
              />
            </div>
            <p style={{ fontSize: 12, color: '#475569', marginTop: 8 }}>
              Accepts any public URL or localhost address.
            </p>
          </div>

          {/* Persona picker */}
          <div style={{ marginBottom: 36 }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 14 }}>
              <label style={{ fontWeight: 700, fontSize: 14, color: '#94a3b8', letterSpacing: '0.06em' }}>
                SELECT PERSONAS
              </label>
              <span style={{ fontSize: 12, color: '#475569' }}>
                {selectedIds.size} of {personas.length} selected
              </span>
            </div>

            {loadingPersonas ? (
              <div style={{ textAlign: 'center', padding: '32px', color: '#475569' }}>
                Loading personas…
              </div>
            ) : (
              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))',
                gap: 12,
              }}>
                {personas.map(p => (
                  <PersonaCard
                    key={p.id}
                    persona={p}
                    selected={selectedIds.has(p.id)}
                    onToggle={() => toggle(p.id)}
                  />
                ))}
              </div>
            )}
          </div>

          {/* Error */}
          {error && (
            <div style={{
              background: 'rgba(244,63,94,0.1)',
              border: '1px solid rgba(244,63,94,0.3)',
              borderRadius: 8,
              padding: '12px 16px',
              fontSize: 13,
              color: '#fb7185',
              marginBottom: 20,
            }}>
              ⚠️ {error}
            </div>
          )}

          {/* Submit */}
          <button
            id="btn-run-test"
            type="submit"
            disabled={submitting || selectedIds.size === 0}
            style={{
              width: '100%',
              padding: '16px',
              background: submitting || selectedIds.size === 0
                ? 'rgba(124,58,237,0.3)'
                : 'linear-gradient(135deg, #7c3aed, #6d28d9)',
              color: submitting || selectedIds.size === 0 ? 'rgba(255,255,255,0.4)' : '#fff',
              border: 'none',
              borderRadius: 12,
              fontSize: 16,
              fontWeight: 700,
              cursor: submitting || selectedIds.size === 0 ? 'not-allowed' : 'pointer',
              transition: 'all 0.2s',
              letterSpacing: '-0.01em',
              boxShadow: submitting ? 'none' : '0 4px 20px rgba(124,58,237,0.4)',
            }}
          >
            {submitting ? '⏳ Starting run…' : `🚀 Run Test with ${selectedIds.size} Persona${selectedIds.size !== 1 ? 's' : ''}`}
          </button>
        </form>
      </div>
    </div>
  )
}
