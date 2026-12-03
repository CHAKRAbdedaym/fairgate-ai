import React, { useState } from 'react';
import { NavLink, Routes, Route, Navigate, Link, useLocation } from 'react-router-dom';
import {
  ShieldCheck,
  LayoutDashboard,
  Megaphone,
  ScanLine,
  WandSparkles,
  Scale,
  History,
  Plug,
  Bot,
  Files,
  Settings as SettingsIcon,
  Play,
  Menu,
  LockKeyhole,
  Activity,
} from 'lucide-react';
import { useWorkspace } from './context/WorkspaceContext';
import GovernanceWorkspace from './pages/GovernanceWorkspace';
import Overview from './pages/Overview';
import Integrations from './pages/Integrations';
import Agentforce from './pages/Agentforce';
import Reports from './pages/Reports';
import Settings from './pages/Settings';
import { Loading, Alert } from './components/UI';
const links = [
  ['/', 'Overview', LayoutDashboard],
  ['/campaigns', 'Campaigns', Megaphone],
  ['/audit', 'AI Audit Center', ScanLine],
  ['/remediation', 'Remediation', WandSparkles],
  ['/governance', 'Governance', Scale],
  ['/history', 'Audit History', History],
  ['/integrations', 'Integrations', Plug],
  ['/agentforce', 'Agentforce', Bot],
  ['/reports', 'Reports & Evidence', Files],
  ['/settings', 'Settings', SettingsIcon],
  ['/demo', 'Live Demo', Play],
] as const;
export default function App() {
  const { identity, settings, error, reloadIdentity } = useWorkspace();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const title =
    links.find(([path]) => path === location.pathname)?.[1] ||
    (location.pathname.startsWith('/campaigns/') ? 'Campaign detail' : 'Workspace');
  const permitted = settings?.mode === 'demo' || identity.authenticated;
  const protectedPage = (node: React.ReactNode) =>
    permitted ? (
      node
    ) : (
      <section className="panel sign-in-wall">
        <LockKeyhole size={38} />
        <h1>Sign in to your Salesforce workspace</h1>
        <p>
          Campaign data, governance decisions and Agentforce conversations require an authorized
          Salesforce identity.
        </p>
        <a className="btn" href="/api/auth/login">
          Continue with Salesforce
        </a>
      </section>
    );
  return (
    <div className="enterprise-shell">
      <aside className={'enterprise-sidebar ' + (open ? 'is-open' : '')}>
        <Link to="/" className="enterprise-brand" onClick={() => setOpen(false)}>
          <div>
            <ShieldCheck size={26} />
          </div>
          <span>
            FAIRGATE <b>AI</b>
            <small>Campaign governance</small>
          </span>
        </Link>
        <div className="org-switcher">
          <div>IM</div>
          <span>
            IT-Minds Workspace
            <small>
              {settings?.mode === 'connected'
                ? 'Salesforce connected environment'
                : 'Local development environment'}
            </small>
          </span>
        </div>
        <div className="nav-caption">GOVERNANCE WORKSPACE</div>
        <nav aria-label="Main navigation">
          {links
            .filter(([path]) => path !== '/demo' || settings?.mode !== 'connected')
            .map(([path, label, Icon]) => (
              <NavLink
                key={path}
                to={path}
                end={path === '/'}
                onClick={() => setOpen(false)}
                className={({ isActive }) => (isActive ? 'active' : '')}
              >
                <Icon size={19} />
                <span>{label}</span>
              </NavLink>
            ))}
        </nav>
        <div className="enterprise-sidebar-foot">
          <ShieldCheck size={20} />
          <span>
            Human review, always.<small>No automatic sending or activation.</small>
          </span>
        </div>
      </aside>
      {open && (
        <button
          className="nav-scrim"
          aria-label="Close navigation"
          onClick={() => setOpen(false)}
        />
      )}
      <div className="enterprise-body">
        <header className="enterprise-topbar">
          <button
            className="icon-btn enterprise-menu"
            aria-label="Toggle navigation"
            onClick={() => setOpen(!open)}
          >
            <Menu size={22} />
          </button>
          <span className="enterprise-breadcrumb">
            Workspace <span>/</span> <strong>{title}</strong>
          </span>
          <div className="enterprise-user">
            <span className="environment-label">
              {settings?.mode === 'connected' ? 'Connected mode' : 'Demo Mode — Synthetic Data'}
            </span>
            <span className="user-label">{identity.name || 'Not signed in'}</span>
            <div className="user-avatar">
              {identity.simulated ? 'IM' : identity.authenticated ? 'SF' : '?'}
            </div>
          </div>
        </header>
        <main className="enterprise-main">
          {!settings ? (
            error ? (
              <section className="panel sign-in-wall">
                <h1>Workspace unavailable</h1>
                <Alert error={error} />
                <button className="btn" onClick={() => reloadIdentity().catch(() => {})}>
                  Retry connection
                </button>
              </section>
            ) : (
              <Loading />
            )
          ) : (
            <Routes>
              <Route path="/" element={protectedPage(<Overview />)} />
              <Route
                path="/campaigns"
                element={protectedPage(<GovernanceWorkspace view="/campaigns" />)}
              />
              <Route
                path="/campaigns/:id"
                element={protectedPage(<GovernanceWorkspace view="/audit" />)}
              />
              <Route path="/audit" element={protectedPage(<GovernanceWorkspace view="/audit" />)} />
              <Route
                path="/remediation"
                element={protectedPage(<GovernanceWorkspace view="/remediation" />)}
              />
              <Route
                path="/governance"
                element={protectedPage(<GovernanceWorkspace view="/governance" />)}
              />
              <Route
                path="/history"
                element={protectedPage(<GovernanceWorkspace view="/history" />)}
              />
              <Route path="/integrations" element={<Integrations />} />
              <Route path="/agentforce" element={protectedPage(<Agentforce />)} />
              <Route path="/reports" element={protectedPage(<Reports />)} />
              <Route path="/settings" element={<Settings />} />
              <Route
                path="/demo"
                element={
                  settings.mode === 'demo' ? (
                    <GovernanceWorkspace view="/demo" />
                  ) : (
                    <Navigate to="/" replace />
                  )
                }
              />
              <Route
                path="*"
                element={
                  <div className="empty">
                    <h1>Page not found</h1>
                    <Link className="btn" to="/">
                      Open overview
                    </Link>
                  </div>
                }
              />
            </Routes>
          )}
          <footer className="enterprise-footer">
            <span>FAIRGATE AI · When AI Audits AI</span>
            <span>Internal policy indicator · Human accountability · No messages sent</span>
          </footer>
        </main>
      </div>
    </div>
  );
}
