import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import type { RunRecord, RunStatus } from '../types'

const STATUS_CONFIG: Record<RunStatus, { label: string; color: string; icon: string }> = {
  queued:  { label: 'Queued',  color: '#94a3b8', icon: '⏳' },
  running: { label: 'Running', color: '#fbbf24', icon: '⚡' },
  done:    { label: 'Done',    color: '#10b981', icon: '✅' },
  error:   { label: 'Error',   color: '#f43f5e', icon: '❌' },
}

export default function RunDetail() {
  const { id } = useParams<{ id: string }>()
  const [run, setRun] = useState<RunRecord | null>(null)
  const [notFound, setNotFound] = useState(false)

  useEffect(() => {
    if (!id) return
    let alive = true

    const poll = async () => {
      try {
        const res = await fetch(`/api/runs/${id}`)
        if (res.status === 404) { setNotFound(true); return }
        const data: RunRecord = await res.json()
        if (alive) setRun(data)
        // Keep polling while not terminal
        if (alive && data.status !== 'done' && data.status !== 'error') {
          setTimeout(poll, 1500)
        }
      } catch {
        if (alive) setTimeout(poll, 3000)
      }
    }

    poll()
    return () => { alive = false }
  }, [id])

  if (notFound) return (
    <div style={{ padding: '80px 24px', textAlign: 'center', color: '#475569' }}>
      <div style={{ fontSize: 48, marginBottom: 16 }}>🔍</div>
      <p style={{ fontSize: 18, fontWeight: 600 }}>Run not found</p>
      <Link to="/" style={{ color: '#a78bfa', fontSize: 14 }}>← Start a new run</Link>
    </div>
  )

  if (!run) return (
    <div style={{ padding: '80px 24px', textAlign: 'center', color: '#475569' }}>
      <div style={{
        width: 40, height: 40,
        border: '3px solid rgba(124,58,237,0.2)',
        borderTopColor: '#7c3aed',
        borderRadius: '50%',
        margin: '0 auto 16px',
        animation: 'spin 1s linear infinite',
      }} />
      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
      <p>Loading run…</p>
    </div>
  )

  const cfg = STATUS_CONFIG[run.status]

  return (
    <div style={{ maxWidth: 900, margin: '0 auto', padding: '48px 24px' }} className="animate-fade-up">
      {/* Back */}
      <Link to="/" style={{ fontSize: 13, color: '#475569', textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 4, marginBottom: 24 }}>
        ← New run
      </Link>

      {/* Header card */}
      <div style={{
        background: 'rgba(15,23,42,0.8)',
        border: '1px solid rgba(99,102,241,0.15)',
        borderRadius: 20,
        padding: '28px 36px',
        marginBottom: 24,
      }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 16, flexWrap: 'wrap' }}>
          <div>
            <h1 style={{ fontSize: 22, fontWeight: 800, color: '#f1f5f9', marginBottom: 6 }}>
              Run Details
            </h1>
            <div style={{ fontSize: 13, color: '#475569', fontFamily: 'monospace', background: 'rgba(30,41,59,0.6)', padding: '4px 10px', borderRadius: 6, display: 'inline-block' }}>
              {run.id}
            </div>
          </div>

          {/* Status badge */}
          <div style={{
            display: 'flex', alignItems: 'center', gap: 8,
            background: `${cfg.color}18`,
            border: `1px solid ${cfg.color}40`,
            borderRadius: 10,
            padding: '8px 16px',
            ...(run.status === 'running' ? { animation: 'pulse-glow 2s ease-in-out infinite' } : {})
          }}>
            <span style={{ fontSize: 16 }}>{cfg.icon}</span>
            <span style={{ fontWeight: 700, fontSize: 14, color: cfg.color }}>{cfg.label}</span>
          </div>
        </div>

        <div style={{ marginTop: 20, display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 16 }}>
          <MetaField label="Target URL" value={run.url} mono />
          <MetaField label="Personas" value={run.persona_ids.join(', ')} />
          <MetaField label="Started" value={new Date(run.created_at).toLocaleString()} />
          <MetaField label="Findings" value={String(run.results.length)} />
        </div>
      </div>

      {/* Findings / status area */}
      {run.status === 'queued' && (
        <StatusPlaceholder
          icon="⏳"
          title="Run is queued"
          subtitle="The AI agent will start shortly. This page polls every 1.5 s automatically."
          color="#94a3b8"
        />
      )}

      {run.status === 'running' && (
        <StatusPlaceholder
          icon="⚡"
          title="Personas are navigating your app…"
          subtitle="The agent is simulating user journeys. Findings will appear here as they are discovered."
          color="#fbbf24"
          spinner
        />
      )}

      {run.status === 'error' && (
        <StatusPlaceholder
          icon="❌"
          title="Run failed"
          subtitle={run.error ?? 'An unknown error occurred.'}
          color="#f43f5e"
        />
      )}

      {run.status === 'done' && run.results.length === 0 && (
        <StatusPlaceholder
          icon="🎉"
          title="No findings — looking great!"
          subtitle="The personas completed the journey without reporting any issues."
          color="#10b981"
        />
      )}

      {run.status === 'done' && run.results.length > 0 && (
        <div style={{ color: '#94a3b8', textAlign: 'center', padding: 32 }}>
          {/* Phase 5 will render findings here */}
          <p style={{ fontSize: 14 }}>
            📊 Report rendering arrives in Phase 5. Got <strong style={{ color: '#a78bfa' }}>{run.results.length}</strong> findings.
          </p>
        </div>
      )}
    </div>
  )
}

function MetaField({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div>
      <div style={{ fontSize: 11, fontWeight: 600, color: '#475569', letterSpacing: '0.06em', marginBottom: 4 }}>{label.toUpperCase()}</div>
      <div style={{ fontSize: 13, color: '#cbd5e1', fontFamily: mono ? 'monospace' : 'inherit', wordBreak: 'break-all' }}>{value}</div>
    </div>
  )
}

function StatusPlaceholder({ icon, title, subtitle, color, spinner }: {
  icon: string; title: string; subtitle: string; color: string; spinner?: boolean
}) {
  return (
    <div style={{
      background: 'rgba(15,23,42,0.6)',
      border: `1px solid ${color}25`,
      borderRadius: 16,
      padding: '48px 32px',
      textAlign: 'center',
    }}>
      {spinner ? (
        <div style={{ position: 'relative', width: 56, height: 56, margin: '0 auto 20px' }}>
          <div style={{
            position: 'absolute', inset: 0,
            border: `3px solid ${color}20`,
            borderTopColor: color,
            borderRadius: '50%',
            animation: 'spin 1s linear infinite',
          }} />
          <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
          <span style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 22 }}>{icon}</span>
        </div>
      ) : (
        <div style={{ fontSize: 48, marginBottom: 20 }}>{icon}</div>
      )}
      <h2 style={{ fontSize: 18, fontWeight: 700, color: '#f1f5f9', marginBottom: 8 }}>{title}</h2>
      <p style={{ fontSize: 14, color: '#475569', maxWidth: 400, margin: '0 auto' }}>{subtitle}</p>
    </div>
  )
}
