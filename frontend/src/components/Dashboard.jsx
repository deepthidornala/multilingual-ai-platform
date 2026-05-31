import React, { useState, useEffect, useCallback } from 'react';
import { Routes, Route, NavLink, useNavigate, useLocation } from 'react-router-dom';
import axios from 'axios';
import TranslationModule from './TranslationModule';
import SpeechModule from './SpeechModule';
import SignLanguageModule from './SignLanguageModule';
import { TRANSLATION_API, TTS_API, STT_API } from '../utils/api';
import { LANGUAGES } from './LanguageSelector';

const SERVICE_ENDPOINTS = [
  { name: 'Translation', url: TRANSLATION_API, key: 'translation' },
  { name: 'TTS', url: TTS_API, key: 'tts' },
  { name: 'STT', url: STT_API, key: 'stt' },
];

const NAV_ITEMS = [
  { path: '/translation', label: 'Translation', icon: 'T' },
  { path: '/speech', label: 'Speech', icon: 'S' },
  { path: '/sign-language', label: 'Sign Language', icon: 'H' },
];

export default function Dashboard() {
  const [serviceStatus, setServiceStatus] = useState({
    translation: null,
    tts: null,
    stt: null,
  });
  const navigate = useNavigate();
  const location = useLocation();

  const checkServices = useCallback(async () => {
    const results = {};
    await Promise.all(
      SERVICE_ENDPOINTS.map(async (service) => {
        try {
          await axios.get(`${service.url}/languages/`, { timeout: 5000 });
          results[service.key] = true;
        } catch {
          try {
            await axios.get(service.url, { timeout: 5000 });
            results[service.key] = true;
          } catch {
            results[service.key] = false;
          }
        }
      })
    );
    setServiceStatus(results);
  }, []);

  useEffect(() => {
    checkServices();
  }, [checkServices]);

  const allOnline = Object.values(serviceStatus).every((s) => s === true);
  const anyChecking = Object.values(serviceStatus).some((s) => s === null);

  return (
    <div className="app-container">
      {/* Top Navigation */}
      <nav className="top-nav">
        <div className="nav-brand" style={{ cursor: 'pointer' }} onClick={() => navigate('/')}>
          <div className="nav-brand-icon">M</div>
          <span className="nav-brand-text">Multilingual AI Platform</span>
        </div>

        <ul className="nav-links">
          {NAV_ITEMS.map((item) => (
            <li key={item.path}>
              <NavLink
                to={item.path}
                className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
              >
                {item.label}
              </NavLink>
            </li>
          ))}
        </ul>

        <div className="nav-status">
          {SERVICE_ENDPOINTS.map((service) => {
            const status = serviceStatus[service.key];
            const statusClass = status === null ? 'warning' : status ? 'online' : 'offline';
            return (
              <span key={service.key} className={`status-badge ${statusClass}`}>
                <span className={`status-dot ${statusClass}`}></span>
                {service.name}
              </span>
            );
          })}
        </div>
      </nav>

      {/* Main content area with sidebar */}
      <div className="flex" style={{ flex: 1 }}>
        {/* Sidebar with language stats */}
        <aside
          style={{
            width: '220px',
            padding: '1.5rem 1rem',
            borderRight: '1px solid var(--border)',
            background: 'rgba(15, 23, 42, 0.5)',
            flexShrink: 0,
          }}
        >
          <h4 className="mb-md" style={{ fontSize: '0.8125rem', textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--text-dim)' }}>
            Supported Languages
          </h4>
          <div className="flex flex-col gap-sm">
            {LANGUAGES.map((lang) => (
              <div
                key={lang.code}
                className="flex items-center justify-between"
                style={{
                  padding: '0.5rem 0.75rem',
                  borderRadius: 'var(--radius-sm)',
                  background: 'var(--surface)',
                  border: '1px solid var(--border)',
                }}
              >
                <span className="text-sm">{lang.name}</span>
                <span className="badge badge-primary">{lang.code.toUpperCase()}</span>
              </div>
            ))}
          </div>

          <div className="divider"></div>

          <h4 className="mb-md" style={{ fontSize: '0.8125rem', textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--text-dim)' }}>
            Service Health
          </h4>
          <div className="flex flex-col gap-sm">
            {SERVICE_ENDPOINTS.map((service) => {
              const status = serviceStatus[service.key];
              const statusClass = status === null ? 'warning' : status ? 'online' : 'offline';
              const statusText = status === null ? 'Checking...' : status ? 'Online' : 'Offline';
              return (
                <div key={service.key} className="flex items-center justify-between text-sm">
                  <span className="text-muted">{service.name}</span>
                  <span className={`status-badge ${statusClass}`}>
                    <span className={`status-dot ${statusClass}`}></span>
                    {statusText}
                  </span>
                </div>
              );
            })}
          </div>
        </aside>

        {/* Main content */}
        <main className="main-content">
          <Routes>
            <Route path="/" element={<DashboardHome serviceStatus={serviceStatus} />} />
            <Route path="/translation" element={<TranslationModule />} />
            <Route path="/speech/*" element={<SpeechModule />} />
            <Route path="/sign-language/*" element={<SignLanguageModule />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

function DashboardHome({ serviceStatus }) {
  const navigate = useNavigate();

  const modules = [
    {
      title: 'Translation',
      icon: 'T',
      iconClass: 'translate',
      description: 'Translate text between 6 Indian languages with AI-powered accuracy.',
      path: '/translation',
      badge: 'AI',
      badgeClass: 'badge-primary',
    },
    {
      title: 'Speech',
      icon: 'S',
      iconClass: 'speech',
      description: 'Text-to-speech, speech-to-text, and real-time speech translation.',
      path: '/speech',
      badge: 'Live',
      badgeClass: 'badge-accent',
    },
    {
      title: 'Sign Language',
      icon: 'H',
      iconClass: 'sign',
      description: 'Convert between text, speech, and sign language animations.',
      path: '/sign-language',
      badge: 'Beta',
      badgeClass: 'badge-primary',
    },
  ];

  return (
    <div className="fade-in">
      <div className="page-header">
        <h1>Communication Dashboard</h1>
        <p>Translate, speak, and sign across languages with AI</p>
      </div>
      <div className="dashboard-grid">
        {modules.map((mod) => (
          <div
            key={mod.path}
            className="card"
            style={{ cursor: 'pointer' }}
            onClick={() => navigate(mod.path)}
          >
            <div className="card-header">
              <div className="card-title">
                <div className={`card-title-icon ${mod.iconClass}`}>{mod.icon}</div>
                {mod.title}
              </div>
              <span className={`badge ${mod.badgeClass}`}>{mod.badge}</span>
            </div>
            <div className="card-body">
              <p className="text-muted text-sm">{mod.description}</p>
            </div>
            <div className="card-footer">
              <span className="text-xs text-dim">Click to open</span>
              <span className="text-sm" style={{ color: 'var(--primary-light)' }}>&#8594;</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
