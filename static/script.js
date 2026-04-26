/**
 * Youth Pain Points Extractor — Dashboard JavaScript
 * Handles data fetching, rendering, filtering, and interactions.
 */

// ──────────────────────────────────────────
// State
// ──────────────────────────────────────────
let allResults = [];
let activeFilter = "all";
let activeCountry = "all";

// ──────────────────────────────────────────
// Init
// ──────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
    fetchResults();
});

// ──────────────────────────────────────────
// API Calls
// ──────────────────────────────────────────

async function fetchResults() {
    const loadingEl = document.getElementById("loading-state");
    const emptyEl = document.getElementById("empty-state");
    const gridEl = document.getElementById("results-grid");

    loadingEl.classList.remove("hidden");
    emptyEl.classList.add("hidden");
    gridEl.classList.add("hidden");

    try {
        const res = await fetch("/api/results");
        const data = await res.json();

        loadingEl.classList.add("hidden");

        if (data.status === "no_data" || !data.top_10 || data.top_10.length === 0) {
            emptyEl.classList.remove("hidden");
            return;
        }

        allResults = data.top_10;
        updateStats(data);
        buildCountryFilters(data.top_10);
        renderResults(data.top_10);
        gridEl.classList.remove("hidden");
    } catch (err) {
        loadingEl.classList.add("hidden");
        emptyEl.classList.remove("hidden");
        console.error("Failed to fetch results:", err);
    }
}

async function triggerScan() {
    const btn = document.getElementById("btn-scan");
    const statusBar = document.getElementById("status-bar");
    const statusMsg = document.getElementById("status-message");

    btn.disabled = true;
    btn.querySelector(".btn-text").textContent = "Scanning...";
    statusBar.classList.remove("hidden");
    statusMsg.textContent = "Deep search in progress — this may take 15-25 minutes...";

    try {
        const res = await fetch("/api/scan", { method: "POST" });
        const data = await res.json();

        if (data.status === "already_running") {
            statusMsg.textContent = "A scan is already running. Please wait...";
            return;
        }

        // Poll for completion
        pollScanStatus(btn, statusBar, statusMsg);
    } catch (err) {
        statusMsg.textContent = "Failed to start scan. Check the server.";
        btn.disabled = false;
        btn.querySelector(".btn-text").textContent = "Run Deep Search";
    }
}

function pollScanStatus(btn, statusBar, statusMsg) {
    const interval = setInterval(async () => {
        try {
            const res = await fetch("/api/scan/status");
            const status = await res.json();

            if (!status.running) {
                clearInterval(interval);
                statusMsg.textContent = "Scan complete! Refreshing results...";

                setTimeout(() => {
                    statusBar.classList.add("hidden");
                    btn.disabled = false;
                    btn.querySelector(".btn-text").textContent = "Run Deep Search";
                    fetchResults();
                }, 2000);
            } else {
                statusMsg.textContent = status.message || "Pipeline is running...";
            }
        } catch (err) {
            // Continue polling even if one request fails
        }
    }, 5000);
}

async function downloadCSV() {
    try {
        const res = await fetch("/api/download/csv");
        if (!res.ok) {
            alert("No CSV report available. Run a scan first.");
            return;
        }
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `youth_painpoints_${new Date().toISOString().slice(0, 10)}.csv`;
        a.click();
        URL.revokeObjectURL(url);
    } catch (err) {
        alert("Failed to download CSV.");
    }
}

// ──────────────────────────────────────────
// Stats
// ──────────────────────────────────────────

function updateStats(data) {
    animateNumber("stat-posts-value", data.total_posts_analyzed || 0);
    animateNumber("stat-painpoints-value", data.total_pain_points_extracted || 0);

    const categoriesEl = document.getElementById("stat-categories-value");
    categoriesEl.textContent = (data.focus_categories || []).join(" & ") || "—";

    const lastRunEl = document.getElementById("stat-lastrun-value");
    if (data.analyzed_at) {
        const d = new Date(data.analyzed_at);
        lastRunEl.textContent = d.toLocaleDateString("en-US", {
            month: "short", day: "numeric", hour: "2-digit", minute: "2-digit"
        });
    }
}

function animateNumber(elementId, target) {
    const el = document.getElementById(elementId);
    if (!el) return;

    const duration = 1200;
    const start = 0;
    const startTime = performance.now();

    function step(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3); // ease-out cubic
        const current = Math.round(start + (target - start) * eased);
        el.textContent = current.toLocaleString();

        if (progress < 1) {
            requestAnimationFrame(step);
        }
    }

    requestAnimationFrame(step);
}

// ──────────────────────────────────────────
// Filters
// ──────────────────────────────────────────

function buildCountryFilters(results) {
    const container = document.getElementById("country-filters");
    const countries = new Set();

    results.forEach(r => {
        const list = r.affected_countries || [];
        (Array.isArray(list) ? list : [list]).forEach(c => {
            if (c && c !== "South Asia (General)") countries.add(c);
        });
    });

    if (countries.size === 0) {
        container.classList.add("hidden");
        return;
    }

    container.innerHTML = `<button class="filter-btn active" onclick="filterByCountry('all', this)">🌏 All Countries</button>`;
    const flags = { India: "🇮🇳", Pakistan: "🇵🇰", Bangladesh: "🇧🇩", "Sri Lanka": "🇱🇰", Nepal: "🇳🇵" };

    countries.forEach(country => {
        const flag = flags[country] || "🌍";
        container.innerHTML += `<button class="filter-btn" onclick="filterByCountry('${country}', this)">${flag} ${country}</button>`;
    });
}

function filterResults(category, btnEl) {
    activeFilter = category;

    // Update button states
    document.querySelectorAll(".filter-section > .filter-bar:first-child .filter-btn").forEach(
        btn => btn.classList.toggle("active", btn === btnEl)
    );

    applyFilters();
}

function filterByCountry(country, btnEl) {
    activeCountry = country;

    document.querySelectorAll(".country-filter .filter-btn").forEach(
        btn => btn.classList.toggle("active", btn === btnEl)
    );

    applyFilters();
}

function applyFilters() {
    let filtered = [...allResults];

    // Category filter
    if (activeFilter !== "all") {
        filtered = filtered.filter(r => {
            const cat = (r.category || "").toLowerCase();
            const filter = activeFilter.toLowerCase();
            return cat.includes(filter) || filter.includes(cat);
        });
    }

    // Country filter
    if (activeCountry !== "all") {
        filtered = filtered.filter(r => {
            const countries = r.affected_countries || [];
            const list = Array.isArray(countries) ? countries : [countries];
            return list.some(c => c.toLowerCase().includes(activeCountry.toLowerCase()));
        });
    }

    renderResults(filtered);
}

// ──────────────────────────────────────────
// Render Results
// ──────────────────────────────────────────

function renderResults(results) {
    const grid = document.getElementById("results-grid");
    const empty = document.getElementById("empty-state");

    if (!results || results.length === 0) {
        grid.classList.add("hidden");
        empty.classList.remove("hidden");
        return;
    }

    empty.classList.add("hidden");
    grid.classList.remove("hidden");
    grid.innerHTML = "";

    results.forEach((r, i) => {
        const card = createResultCard(r, i);
        grid.appendChild(card);
    });

    // Animate score bars after render
    requestAnimationFrame(() => {
        setTimeout(() => {
            document.querySelectorAll(".score-bar-inner").forEach(bar => {
                bar.style.width = bar.dataset.width;
            });
        }, 100);
    });
}

function createResultCard(result, index) {
    const card = document.createElement("div");
    card.className = "result-card";
    card.style.animationDelay = `${index * 0.06}s`;
    card.onclick = () => openModal(result);

    const rank = result.rank || index + 1;
    const rankClass = rank <= 3 ? ` rank-${rank}` : "";

    // Category tag
    const cat = result.category || "Education";
    let tagClass = "tag-education";
    let tagIcon = "📚";
    if (cat.includes("Career") && cat.includes("Education")) {
        tagClass = "tag-both"; tagIcon = "📚💼";
    } else if (cat.includes("Career")) {
        tagClass = "tag-career"; tagIcon = "💼";
    }

    // Countries
    const countries = result.affected_countries || [];
    const countryList = Array.isArray(countries) ? countries : [countries];
    const countryTags = countryList.map(c =>
        `<span class="tag tag-country">${c}</span>`
    ).join("");

    // Opportunity
    const opp = result.market_opportunity || "Medium";
    const oppClass = `tag-opportunity-${opp.toLowerCase()}`;

    // Scores
    const freq = result.frequency_score || 0;
    const sev = result.severity_score || 0;
    const solv = result.solvability_score || 0;
    const pay = result.willingness_to_pay || 0;
    const final_score = result.final_score || 0;

    card.innerHTML = `
        <div class="card-header">
            <div class="card-rank${rankClass}">${rank}</div>
            <div class="card-title-area">
                <div class="card-title">${escapeHtml(result.problem_title || "")}</div>
                <div class="card-description">${escapeHtml(result.description || "")}</div>
            </div>
            <div class="final-score-badge">
                <div class="final-score-value">${Number(final_score).toFixed(1)}</div>
                <div class="final-score-label">Score</div>
            </div>
        </div>
        <div class="card-meta">
            <span class="tag ${tagClass}">${tagIcon} ${escapeHtml(cat)}</span>
            ${countryTags}
            <span class="tag tag-opportunity ${oppClass}">${opp} Opportunity</span>
        </div>
        <div class="card-scores">
            <div class="score-item">
                <span class="score-label">Frequency</span>
                <div class="score-bar-outer">
                    <div class="score-bar-inner score-bar-frequency" data-width="${freq * 10}%"></div>
                </div>
                <span class="score-value">${freq}/10</span>
            </div>
            <div class="score-item">
                <span class="score-label">Severity</span>
                <div class="score-bar-outer">
                    <div class="score-bar-inner score-bar-severity" data-width="${sev * 10}%"></div>
                </div>
                <span class="score-value">${sev}/10</span>
            </div>
            <div class="score-item">
                <span class="score-label">Solvability</span>
                <div class="score-bar-outer">
                    <div class="score-bar-inner score-bar-solvability" data-width="${solv * 10}%"></div>
                </div>
                <span class="score-value">${solv}/10</span>
            </div>
            <div class="score-item">
                <span class="score-label">Will Pay</span>
                <div class="score-bar-outer">
                    <div class="score-bar-inner score-bar-payment" data-width="${pay * 10}%"></div>
                </div>
                <span class="score-value">${pay}/10</span>
            </div>
        </div>
    `;

    return card;
}

// ──────────────────────────────────────────
// Modal
// ──────────────────────────────────────────

function openModal(result) {
    const modal = document.getElementById("detail-modal");
    const body = document.getElementById("modal-body");

    const quotes = result.example_quotes || [];
    const quoteHtml = quotes.map(q =>
        `<div class="modal-quote">"${escapeHtml(q)}"</div>`
    ).join("");

    const countries = result.affected_countries || [];
    const countryList = Array.isArray(countries) ? countries : [countries];

    body.innerHTML = `
        <div class="modal-rank">Rank #${result.rank || "—"}</div>
        <div class="modal-title">${escapeHtml(result.problem_title || "")}</div>
        <div class="modal-desc">${escapeHtml(result.description || "")}</div>

        <div class="card-meta" style="margin-bottom: 24px;">
            <span class="tag tag-${getCategoryClass(result.category)}">${escapeHtml(result.category || "")}</span>
            ${countryList.map(c => `<span class="tag tag-country">${escapeHtml(c)}</span>`).join("")}
            <span class="tag tag-opportunity tag-opportunity-${(result.market_opportunity || "medium").toLowerCase()}">${result.market_opportunity || "Medium"} Opportunity</span>
        </div>

        <div class="card-scores" style="margin-bottom:24px;">
            <div class="score-item">
                <span class="score-label">Frequency</span>
                <div class="score-bar-outer"><div class="score-bar-inner score-bar-frequency" style="width:${(result.frequency_score || 0) * 10}%"></div></div>
                <span class="score-value">${result.frequency_score || 0}/10</span>
            </div>
            <div class="score-item">
                <span class="score-label">Severity</span>
                <div class="score-bar-outer"><div class="score-bar-inner score-bar-severity" style="width:${(result.severity_score || 0) * 10}%"></div></div>
                <span class="score-value">${result.severity_score || 0}/10</span>
            </div>
            <div class="score-item">
                <span class="score-label">Solvability</span>
                <div class="score-bar-outer"><div class="score-bar-inner score-bar-solvability" style="width:${(result.solvability_score || 0) * 10}%"></div></div>
                <span class="score-value">${result.solvability_score || 0}/10</span>
            </div>
            <div class="score-item">
                <span class="score-label">Will Pay</span>
                <div class="score-bar-outer"><div class="score-bar-inner score-bar-payment" style="width:${(result.willingness_to_pay || 0) * 10}%"></div></div>
                <span class="score-value">${result.willingness_to_pay || 0}/10</span>
            </div>
        </div>

        ${quotes.length > 0 ? `
        <div class="modal-section">
            <div class="modal-section-title">💬 Real Quotes from Reddit</div>
            ${quoteHtml}
        </div>` : ""}

        <div class="modal-section">
            <div class="modal-section-title">💡 Potential App / Software Solution</div>
            <div class="modal-solution">${escapeHtml(result.potential_solution || "N/A")}</div>
        </div>

        <div class="modal-section">
            <div class="modal-section-title">💰 Monetization Model</div>
            <div class="modal-monetization">${escapeHtml(result.monetization_model || "Freemium / Subscription")}</div>
        </div>

        <div class="modal-section">
            <div class="modal-section-title">🎯 Target Users</div>
            <p style="color:var(--text-secondary);font-size:14px;">${escapeHtml(result.target_users || "South Asian youth (15-25)")}</p>
        </div>
    `;

    modal.classList.remove("hidden");
    document.body.style.overflow = "hidden";
}

function closeModal(event) {
    if (event && event.target !== event.currentTarget) return;
    document.getElementById("detail-modal").classList.add("hidden");
    document.body.style.overflow = "";
}

// Close modal on Escape key
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeModal();
});

// ──────────────────────────────────────────
// Helpers
// ──────────────────────────────────────────

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

function getCategoryClass(category) {
    if (!category) return "education";
    const c = category.toLowerCase();
    if (c.includes("career") && c.includes("education")) return "both";
    if (c.includes("career")) return "career";
    return "education";
}
