from __future__ import annotations


from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from app.metrics.prometheus import metrics

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

_DASHBOARD_HTML = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CacheMind Dashboard</title>
<link rel="icon" href="/favicon.ico" type="image/x-icon">
<style>
  :root {
    --bg: #0f172a;
    --card: #1e293b;
    --card-hover: #283548;
    --accent: #38bdf8;
    --success: #4ade80;
    --warning: #fbbf24;
    --error: #f87171;
    --text: #e2e8f0;
    --muted: #94a3b8;
    --border: #334155;
    --shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  }
  *, *::before, *::after { box-sizing: border-box; }
  body {
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    background: var(--bg);
    color: var(--text);
    margin: 0;
    min-height: 100vh;
    line-height: 1.6;
  }
  /* Skip link for screen readers */
  .skip-link {
    position: absolute;
    top: -40px;
    left: 0;
    background: #000;
    color: #fff;
    padding: 8px;
    z-index: 100;
  }
  .skip-link:focus {
    top: 0;
  }
  /* Loading state */
  .loading-overlay {
    position: fixed;
    inset: 0;
    background: var(--bg);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-direction: column;
    gap: 1rem;
    z-index: 100;
    opacity: 1;
    transition: opacity 0.3s ease;
  }
  .loading-overlay.hidden {
    opacity: 0;
    pointer-events: none;
  }
  .spinner {
    width: 40px;
    height: 40px;
    border: 3px solid var(--border);
    border-top-color: var(--accent);
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
  }
  @keyframes spin { to { transform: rotate(360deg); } }
  .loading-label {
    color: var(--muted);
    font-size: 0.9rem;
  }
  /* Header */
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 1.5rem;
    flex-wrap: wrap;
    gap: 0.75rem;
    padding: 0 1rem;
  }
  h1 {
    font-size: 1.5rem;
    font-weight: 700;
    margin: 0;
  }
  .refresh-info {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    color: var(--muted);
    font-size: 0.8rem;
    flex-wrap: wrap;
  }
  .status-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--success);
    animation: pulse 2s ease-in-out infinite;
  }
  .status-dot.error {
    background: var(--error);
    animation: none;
  }
  @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }
  /* Stats grid */
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 1rem;
    margin-bottom: 1.5rem;
    padding: 0 1rem;
  }
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.25rem;
    transition: background 0.15s, transform 0.15s, box-shadow 0.15s;
  }
  .card:hover {
    background: var(--card-hover);
    transform: translateY(-2px);
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
  }
  .card:focus-within {
    outline: 2px solid var(--accent);
    outline-offset: -2px;
  }
  .card h3 {
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--muted);
    margin: 0 0 0.4rem;
    font-weight: 600;
  }
  .card .value {
    font-size: 1.75rem;
    font-weight: 700;
    line-height: 1;
    word-break: break-word;
  }
  .card .value.success { color: var(--success); }
  .card .value.blue { color: var(--accent); }
  .card .value.warning { color: var(--warning); }
  .card .value.error { color: var(--error); }
  /* Chart section */
  .chart-section {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.5rem;
    margin: 0 1rem;
  }
  .chart-title {
    font-size: 1.1rem;
    font-weight: 600;
    margin-bottom: 1rem;
    color: var(--text);
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }
  .chart-placeholder {
    text-align: center;
    color: var(--muted);
    font-style: italic;
    padding: 2rem;
  }
  /* Responsive design */
  @media (max-width: 768px) {
    .grid {
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    }
    header {
      flex-direction: column;
      align-items: stretch;
    }
    h1 {
      text-align: center;
      margin-bottom: 1rem;
    }
  }
  /* Focus visible */
  :focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: -2px;
  }
  /* Reduce motion preference */
  @media (prefers-reduced-motion: reduce) {
    .spinner {
      animation: none;
    }
    .status-dot {
      animation: none;
    }
  }
  /* Dark mode preference */
  @media (prefers-color-scheme: light) {
    :root {
      --bg: #f8fafc;
      --card: #ffffff;
      --card-hover: #f1f5f9;
      --accent: #0284c7;
      --success: #16a34a;
      --warning: #d97706;
      --error: #dc2626;
      --text: #1e293b;
      --muted: #64748b;
      --border: #e2e8f0;
    }
  }
</style>
</head>
<body>
  <!-- Skip to content link -->
  <a href="#main-content" class="skip-link">Skip to main content</a>

  <!-- Loading overlay -->
  <div id="loading-overlay" class="loading-overlay" aria-live="polite" aria-label="Loading dashboard">
    <div class="spinner" aria-label="Loading"></div>
    <div class="loading-label">Loading dashboard data...</div>
  </div>

  <main id="main-content">
    <!-- Header -->
    <header>
      <h1>CacheMind Dashboard</h1>
      <div class="refresh-info">
        <span>Last updated: <span id="last-updated" aria-live="polite">--</span></span>
        <span class="status-dot" id="status-dot" aria-label="System status: healthy"></span>
        <span id="status-text" class="sr-only">System status: healthy</span>
        <button id="refresh-btn" aria-label="Refresh dashboard data">
          ↻ Refresh
        </button>
      </div>
    </header>

    <!-- Stats cards -->
    <div class="grid" id="stats-container" aria-label="Cache statistics">
      <!-- Stats will be injected here -->
    </div>

    <!-- Charts section -->
    <section class="chart-section" aria-labelledby="charts-heading">
      <h2 class="chart-title" id="charts-heading">
        <span aria-hidden="true">📊</span> Activity Over Time
      </h2>
      <div id="charts-container">
        <!-- Charts will be rendered here -->
        <div class="chart-placeholder" id="no-data-message">
          No data available yet. Make some requests to see activity.
        </div>
        <div id="charts-content" aria-live="polite" aria-atomic="true"></div>
      </div>
    </section>
  </main>

  <!-- Footer with attribution -->
  <footer>
    <div style="text-align: center; padding: 1.5rem; color: var(--muted); font-size: 0.875rem;">
      CacheMind v2.1 • <a href="/docs" style="color: var(--accent); text-decoration: none;">API Documentation</a>
    </div>
  </footer>

  <script>
    // Utility for screen reader only elements
    function createSrOnly(element) {
      element.style.position = 'absolute';
      element.style.width = '1px';
      element.style.height = '1px';
      element.style.padding = '0';
      element.style.margin = '-1px';
      element.style.overflow = 'hidden';
      element.style.clip = 'rect(0, 0, 0, 0)';
      element.style.border = '0';
      return element;
    }

    // State tracking
    let overlay = document.getElementById('loading-overlay');
    let statsEl = document.getElementById('stats-container');
    let noDataMsg = document.getElementById('no-data-message');
    let chartsContent = document.getElementById('charts-content');
    let statusDot = document.getElementById('status-dot');
    let statusText = document.getElementById('status-text');
    let lastUpdatedEl = document.getElementById('last-updated');
    let dismissedError = false;
    let refreshBtn = document.getElementById('refresh-btn');

    // Helper functions
    function renderStatCard(label, value, colorClass = 'blue') {
      return `
        <div class="card" tabindex="0" aria-label="${label}: ${value}">
          <h3>${label}</h3>
          <div class="value ${colorClass}" aria-label="${label}">${value}</div>
        </div>
      `;
    }

    function renderChart(containerId, dataPoints, label, color) {
      if (!dataPoints || dataPoints.length === 0) {
        document.getElementById(containerId).innerHTML =
          '<div class="chart-placeholder">No data for ' + label + '</div>';
        return;
      }

      const container = document.getElementById(containerId);
      container.innerHTML = ''; // Clear previous

      // Create accessible chart container
      const chartWrapper = document.createElement('div');
      chartWrapper.setAttribute('role', 'img');
      chartWrapper.setAttribute('aria-label', `${label} chart showing ${dataPoints.length} data points`);
      chartWrapper.style.height = '120px';
      chartWrapper.style.position = 'relative';
      chartWrapper.style.marginBottom = '1rem';

      const canvas = document.createElement('canvas');
      canvas.width = container.clientWidth || 300;
      canvas.height = 100;
      chartWrapper.appendChild(canvas);
      container.appendChild(chartWrapper);

      // Add fallback description for screen readers
      const desc = document.createElement('div');
      desc.className = 'sr-only';
      desc.textContent = `${label} chart: ${dataPoints.map(p => p.v).join(', ')}`;
      chartWrapper.appendChild(desc);

      // Draw chart
      const ctx = canvas.getContext('2d');
      if (!ctx) return;

      // Clear canvas
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // Chart dimensions
      const padding = 20;
      const chartWidth = canvas.width - 2 * padding;
      const chartHeight = canvas.height - 2 * padding;

      if (dataPoints.length === 0) return;

      // Find min/max values
      const values = dataPoints.map(p => p.v);
      const maxVal = Math.max(...values);
      const minVal = Math.min(...values);
      const range = Math.max(maxVal - minVal, 1); // Avoid division by zero

      // Draw grid lines
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.1)';
      ctx.lineWidth = 1;
      for (let i = 0; i <= 4; i++) {
        const y = padding + (chartHeight * (1 - i / 4));
        ctx.beginPath();
        ctx.moveTo(padding, y);
        ctx.lineTo(padding + chartWidth, y);
        ctx.stroke();
      }

      // Draw data points
      if (dataPoints.length > 1) {
        ctx.beginStrokeStyle = var(--accent);
        ctx.lineWidth = 2;

        const points = dataPoints.map((p, i) => {
          const x = padding + (chartWidth * i / (dataPoints.length - 1));
          const y = padding + chartHeight * (1 - (p.v - minVal) / range);
          return { x, y };
        });

        // Draw line
        ctx.beginPath();
        ctx.moveTo(points[0].x, points[0].y);
        for (let i = 1; i < points.length; i++) {
          ctx.lineTo(points[i].x, points[i].y);
        }
        ctx.stroke();

        // Draw points
        points.forEach(p => {
          ctx.beginPath();
          ctx.arc(p.x, p.y, 3, 0, Math.PI * 2);
          ctx.fillStyle = var(--accent);
          ctx.fill();
        });
      } else if (dataPoints.length === 1) {
        // Single point
        const p = dataPoints[0];
        const x = padding + chartWidth / 2;
        const y = padding + chartHeight / 2;
        ctx.beginPath();
        ctx.arc(x, y, 4, 0, Math.PI * 2);
        ctx.fillStyle = var(--accent);
        ctx.fill();
      }

      // Draw axes
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.2)';
      ctx.lineWidth = 1;
      // Y axis
      ctx.beginPath();
      ctx.moveTo(padding, padding);
      ctx.lineTo(padding, padding + chartHeight);
      ctx.stroke();
      // X axis
      ctx.beginPath();
      ctx.moveTo(padding, padding + chartHeight);
      ctx.lineTo(padding + chartWidth, padding + chartHeight);
      ctx.stroke();
    }

    function showError(message) {
      if (!dismissedError) {
        const errorDiv = document.createElement('div');
        errorDiv.style.background = 'var(--error)';
        errorDiv.style.color = 'white';
        errorDiv.style.padding = '1rem';
        errorDiv.style.borderRadius = '8px';
        errorDiv.style.margin = '1rem';
        errorDiv.role = 'alert';
        errorDiv.innerHTML = `
          <strong>Error:</strong> ${message}
          <button id="dismiss-error" style="margin-left: 1rem; background: none; border: none; color: white; cursor: pointer;">×</button>
        `;
        statsEl.insertBefore(errorDiv, statsEl.firstChild);

        const dismissBtn = document.getElementById('dismiss-error');
        dismissBtn.addEventListener('click', () => {
          errorDiv.remove();
          dismissedError = true;
        });
      }
      statusDot.classList.add('error');
      if (statusText) {
        statusText.textContent = `System status: error`;
      }
    }

    function showEmptyState() {
      noDataMsg.style.display = 'block';
      chartsContent.style.display = 'none';
    }

    function hideEmptyState() {
      noDataMsg.style.display = 'none';
      chartsContent.style.display = 'block';
    }

    async function load() {
      try {
        // Show loading state
        overlay.classList.remove('hidden');

        const res = await fetch('/dashboard/stats', {
          headers: {
            'Accept': 'application/json'
          }
        });

        if (!res.ok) {
          throw new Error(`HTTP ${res.status}: ${res.statusText}`);
        }

        const d = await res.json();

        // Hide loading overlay on first successful load
        if (!overlay.classList.contains('hidden')) {
          overlay.classList.add('hidden');
        }
        dismissedError = false;
        statusDot.classList.remove('error');
        if (statusText) {
          statusText.textContent = `System status: healthy`;
        }

        // Update last updated time
        const now = new Date();
        lastUpdatedEl.textContent = now.toLocaleTimeString();

        // Update status indicator
        const hitRate = d.hit_rate || 0;
        if (hitRate >= 50) {
          statusDot.style.background = 'var(--success)';
          if (statusText) {
            statusText.textContent = `System status: healthy (${hitRate.toFixed(1)}% hit rate)`;
          }
        } else if (hitRate >= 20) {
          statusDot.style.background = 'var(--warning)';
          if (statusText) {
            statusText.textContent = `System status: degraded (${hitRate.toFixed(1)}% hit rate)`;
          }
        } else {
          statusDot.style.background = 'var(--error)';
          if (statusText) {
            statusText.textContent = `System status: unhealthy (${hitRate.toFixed(1)}% hit rate)`;
          }
        }

        // Handle empty state
        if (d.total_requests === 0) {
          showEmptyState();
          // Still render empty charts
          renderChart('hitsChartContainer', [], 'Hits', '#4ade80');
          renderChart('savingsChartContainer', [], 'Tokens', '#38bdf8');
          return;
        } else {
          hideEmptyState();
        }

        // Update stats cards
        statsEl.innerHTML = `
          ${renderStatCard('Total Requests', d.total_requests.toLocaleString(), 'blue')}
          ${renderStatCard('Cache Hits', d.cache_hits.toLocaleString(), 'success')}
          ${renderStatCard('Cache Misses', d.cache_misses.toLocaleString(), 'warning')}
          ${renderStatCard('Hit Rate', d.hit_rate.toFixed(1) + '%', d.hit_rate >= 50 ? 'success' : 'warning')}
          ${renderStatCard('Tokens Saved', d.tokens_saved.toLocaleString(), 'blue')}
          ${renderStatCard('Estimated Savings', '$' + d.estimated_saved_usd.toFixed(4), 'success')}
        `;

        // Render charts with actual data
        renderChart('hitsChartContainer', d.hits_over_time.map(h => ({v: h.hits})), 'Hits', '#4ade80');
        renderChart('savingsChartContainer', d.savings_over_time.map(s => ({v: s.tokens})), 'Tokens', '#38bdf8');

      } catch (err) {
        console.error('Dashboard error:', err);
        showError('Failed to load dashboard: ' + err.message);
        if (!overlay.classList.contains('hidden')) {
          overlay.classList.add('hidden');
        }
      }
    }

    // Refresh button handler
    refreshBtn.addEventListener('click', () => {
      refreshBtn.setAttribute('aria-label', 'Refreshing dashboard data...');
      refreshBtn.disabled = true;
      setTimeout(() => {
        refreshBtn.removeAttribute('aria-label');
        refreshBtn.disabled = false;
      }, 1000);
      load();
    });

    // Keyboard shortcuts
    document.addEventListener('keydown', (e) => {
      // Press 'r' to refresh
      if (e.key === 'r' || e.key === 'R') {
        e.preventDefault();
        refreshBtn.click();
      }
      // Press '?' for help
      if (e.key === '?' && (e.shiftKey || e.code === 'Slash')) {
        e.preventDefault();
        alert('Keyboard shortcuts:\\nR - Refresh data\\n? - Show this help');
      }
    });

    // Initial load, then poll every 10s
    load();
    setInterval(load, 10000);
  </script>
</body>
</html>
"""

@router.get("", response_class=HTMLResponse)
async def dashboard_page() -> str:
    return _DASHBOARD_HTML


@router.get("/stats")
async def dashboard_stats() -> dict:
    return {
        "total_requests": metrics.total_requests,
        "cache_hits": metrics.cache_hits,
        "cache_misses": metrics.cache_misses,
        "hit_rate": round(metrics.hit_rate, 1),
        "tokens_saved": metrics.tokens_saved,
        "estimated_saved_usd": round(metrics.estimated_saved_usd(), 4),
        "avg_similarity_score": round(metrics.avg_similarity, 4),
        "hits_over_time": metrics.get_hits_over_time(),
        "savings_over_time": metrics.get_savings_over_time(),
    }