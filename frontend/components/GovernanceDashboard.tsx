'use client';

import { useState, useEffect } from 'react';

interface PolicyCheck {
  timestamp: string;
  command: string;
  allowed: boolean;
  reason: string;
  policy: string;
  hash: string;
}

export default function GovernanceDashboard() {
  const [checks, setChecks] = useState<PolicyCheck[]>([]);
  
  useEffect(() => {
    const ws = new WebSocket('ws://localhost:8000/api/v1/governance/ws');
    
    ws.onmessage = (event) => {
      const check = JSON.parse(event.data);
      setChecks(prev => [check, ...prev].slice(0, 50));
    };
    
    return () => ws.close();
  }, []);
  
  return (
    <div className="governance-dashboard">
      <h2>🔒 Live Governance Monitoring</h2>
      
      <div className="stats">
        <div className="stat">
          <span className="label">Allowed</span>
          <span className="value green">
            {checks.filter(c => c.allowed).length}
          </span>
        </div>
        <div className="stat">
          <span className="label">Blocked</span>
          <span className="value red">
            {checks.filter(c => !c.allowed).length}
          </span>
        </div>
      </div>
      
      <div className="checks-log">
        {checks.map((check, i) => (
          <div 
            key={i} 
            className={`check ${check.allowed ? 'allowed' : 'blocked'}`}
          >
            <div className="status">
              {check.allowed ? '✅' : '❌'}
            </div>
            <div className="details">
              <div className="command">{check.command}</div>
              <div className="reason">{check.reason}</div>
              <div className="meta">
                <span>{check.policy}</span>
                <span className="hash">{check.hash}</span>
              </div>
            </div>
            <div className="timestamp">
              {new Date(check.timestamp).toLocaleTimeString()}
            </div>
          </div>
        ))}
      </div>
      
      <style jsx>{`
        .governance-dashboard {
          padding: 20px;
          background: #0a0e27;
          color: white;
          border-radius: 8px;
        }
        .stats {
          display: flex;
          gap: 20px;
          margin: 20px 0;
        }
        .stat {
          padding: 15px;
          background: #1a1f3a;
          border-radius: 6px;
          flex: 1;
        }
        .value {
          font-size: 32px;
          font-weight: bold;
          display: block;
        }
        .green { color: #4ade80; }
        .red { color: #ef4444; }
        .checks-log {
          max-height: 500px;
          overflow-y: auto;
        }
        .check {
          display: flex;
          gap: 15px;
          padding: 12px;
          margin: 8px 0;
          border-radius: 6px;
          border-left: 4px solid;
        }
        .check.allowed {
          background: rgba(74, 222, 128, 0.1);
          border-color: #4ade80;
        }
        .check.blocked {
          background: rgba(239, 68, 68, 0.1);
          border-color: #ef4444;
        }
        .command {
          font-weight: 600;
          font-size: 14px;
        }
        .reason {
          color: #94a3b8;
          font-size: 12px;
        }
        .meta {
          display: flex;
          gap: 10px;
          font-size: 11px;
          color: #64748b;
          margin-top: 4px;
        }
        .hash {
          font-family: monospace;
        }
      `}</style>
    </div>
  );
}
