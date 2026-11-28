import { Link, useLocation } from 'react-router-dom'

export default function Navbar() {
  const { pathname } = useLocation()

  return (
    <header style={{
      background: 'rgba(15,23,42,0.85)',
      backdropFilter: 'blur(12px)',
      borderBottom: '1px solid rgba(99,102,241,0.15)',
      position: 'sticky',
      top: 0,
      zIndex: 50,
    }}>
      <div style={{
        maxWidth: 1200,
        margin: '0 auto',
        padding: '0 24px',
        height: 60,
        display: 'flex',
        alignItems: 'center',
        gap: 32,
      }}>
        {/* Logo */}
        <Link to="/" style={{ textDecoration: 'none', display: 'flex', alignItems: 'center', gap: 10 }}>
          <span style={{
            width: 32, height: 32,
            background: 'linear-gradient(135deg, #7c3aed, #a78bfa)',
            borderRadius: 8,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 16, fontWeight: 800, color: '#fff',
            boxShadow: '0 0 16px rgba(124,58,237,0.4)',
          }}>P</span>
          <span style={{
            fontSize: 18, fontWeight: 800,
            background: 'linear-gradient(90deg, #c4b5fd, #a78bfa)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            letterSpacing: '-0.02em',
          }}>PersonaX</span>
          <span style={{
            fontSize: 10, fontWeight: 600,
            background: 'rgba(124,58,237,0.2)',
            color: '#a78bfa',
            border: '1px solid rgba(124,58,237,0.3)',
            borderRadius: 4,
            padding: '1px 6px',
            letterSpacing: '0.08em',
          }}>BETA</span>
        </Link>

        {/* Nav links */}
        <nav style={{ display: 'flex', gap: 8, marginLeft: 'auto' }}>
          {[
            { label: 'New Run', to: '/' },
          ].map(({ label, to }) => (
            <Link key={to} to={to} style={{
              textDecoration: 'none',
              padding: '6px 14px',
              borderRadius: 8,
              fontSize: 14,
              fontWeight: 500,
              color: pathname === to ? '#c4b5fd' : '#94a3b8',
              background: pathname === to ? 'rgba(124,58,237,0.15)' : 'transparent',
              border: `1px solid ${pathname === to ? 'rgba(124,58,237,0.3)' : 'transparent'}`,
              transition: 'all 0.15s',
            }}>{label}</Link>
          ))}
        </nav>
      </div>
    </header>
  )
}
