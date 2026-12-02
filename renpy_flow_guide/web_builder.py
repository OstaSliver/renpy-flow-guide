# -*- coding: utf-8 -*-
"""
web_builder.py - Generates a standalone offline HTML web app with:
  1. Interactive Story Choices & Renders browser
  2. Pan/Zoom Scene Flow Graph + Variable/Dialogue Inspector (Ren'Py Save Graph style)
"""
import json
import os


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>__TITLE__ - Interactive Choices & Scene Flow Graph</title>
    <style>
        :root {
            --bg-base: #0b0e17;
            --bg-panel: #131726;
            --bg-card: #171c2e;
            --border: rgba(255, 255, 255, 0.09);
            --text: #f1f5f9;
            --text-muted: #94a3b8;
            --accent: #6366f1;
            --blue: #3b82f6;
            --green: #10b981;
            --red: #ef4444;
            --amber: #f59e0b;
            --pink: #ec4899;
            --cyan: #38bdf8;
        }
        * { box-sizing: border-box; }
        body {
            margin: 0;
            background: var(--bg-base);
            color: var(--text);
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans", sans-serif;
            line-height: 1.5;
        }
        header {
            background: #111524;
            border-bottom: 1px solid var(--border);
            padding: 14px 22px;
        }
        .header-wrap {
            max-width: 1520px;
            margin: 0 auto;
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
        }
        .brand {
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .brand-pill {
            background: linear-gradient(135deg, #4f46e5, #7c3aed);
            color: #fff;
            font-weight: 800;
            font-size: 0.78rem;
            padding: 5px 10px;
            border-radius: 8px;
            letter-spacing: 0.6px;
        }
        .brand h1 {
            margin: 0;
            font-size: 1.2rem;
            color: #f8fafc;
        }
        .brand-sub {
            font-size: 0.78rem;
            color: var(--text-muted);
        }
        .stats-bar {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            font-size: 0.8rem;
        }
        .stat-chip {
            background: #181d30;
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 5px 10px;
            color: var(--text-muted);
        }
        .stat-chip strong { color: #e2e8f0; }

        .page-wrap {
            max-width: 1520px;
            margin: 0 auto;
            padding: 14px 18px 40px;
        }
        .nav-tabs {
            display: flex;
            gap: 10px;
            margin-bottom: 16px;
            border-bottom: 1px solid var(--border);
            padding-bottom: 12px;
            flex-wrap: wrap;
        }
        .nav-btn {
            background: #151a2b;
            color: #94a3b8;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 9px 18px;
            font-size: 0.92rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.15s;
        }
        .nav-btn:hover { color: #fff; background: #1d233a; }
        .nav-btn.active {
            background: linear-gradient(135deg, #2563eb, #1d4ed8);
            color: #fff;
            border-color: #60a5fa;
        }

        /* Story View */
        .controls-panel {
            background: var(--bg-panel);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 14px 16px;
            margin-bottom: 16px;
            display: flex;
            flex-direction: column;
            gap: 10px;
        }
        .controls-row {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            align-items: center;
        }
        .input, .select {
            background: #0c0f19;
            color: #e2e8f0;
            border: 1px solid rgba(255, 255, 255, 0.13);
            border-radius: 8px;
            padding: 7px 11px;
            font-size: 0.85rem;
            outline: none;
        }
        .input:focus, .select:focus { border-color: #60a5fa; }
        .btn {
            background: #1d2338;
            color: #cbd5e1;
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 8px;
            padding: 6px 11px;
            font-size: 0.8rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.15s;
        }
        .btn:hover { background: #29314d; color: #fff; }
        .btn.active { background: #4f46e5; color: #fff; border-color: #818cf8; }

        .summary-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 12px;
            color: var(--text-muted);
            font-size: 0.84rem;
        }
        .cards-list {
            display: flex;
            flex-direction: column;
            gap: 14px;
        }
        .choice-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 14px;
            overflow: hidden;
        }
        .card-head {
            padding: 11px 16px;
            background: #1c2238;
            border-bottom: 1px solid var(--border);
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
        }
        .id-tag {
            background: rgba(99, 102, 241, 0.22);
            color: #a5b4fc;
            border: 1px solid rgba(99, 102, 241, 0.45);
            border-radius: 6px;
            padding: 2px 8px;
            font-size: 0.76rem;
            font-weight: 700;
        }
        .char-pill {
            background: rgba(56, 189, 248, 0.15);
            color: #7dd3fc;
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-radius: 99px;
            padding: 1px 8px;
            font-size: 0.73rem;
        }
        .ctx-box {
            padding: 10px 16px;
            background: rgba(11, 14, 23, 0.55);
            border-bottom: 1px solid var(--border);
            font-size: 0.88rem;
        }
        .ctx-who { color: #f472b6; font-weight: 700; margin-right: 6px; }
        .shared-box {
            margin: 10px 16px 0;
            padding: 10px 12px;
            background: rgba(11, 14, 23, 0.55);
            border: 1px solid var(--border);
            border-radius: 10px;
        }
        .card-body {
            padding: 12px 16px;
            display: flex;
            flex-direction: column;
            gap: 8px;
        }
        .opt-item {
            background: #121626;
            border: 1px solid var(--border);
            border-radius: 10px;
            overflow: hidden;
        }
        .opt-item.chosen { border-color: rgba(16, 185, 129, 0.65); }
        .opt-item.locked { border-color: rgba(245, 158, 11, 0.55); }
        .opt-head {
            padding: 10px 14px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            cursor: pointer;
        }
        .opt-head:hover { background: rgba(255, 255, 255, 0.03); }
        .opt-title { font-weight: 600; font-size: 0.92rem; color: #f8fafc; }
        .opt-sub { font-size: 0.8rem; color: var(--text-muted); margin-left: 6px; }
        .badges { display: flex; flex-wrap: wrap; gap: 5px; align-items: center; }
        .badge {
            font-size: 0.72rem;
            font-weight: 600;
            padding: 2px 7px;
            border-radius: 6px;
            border: 1px solid transparent;
        }
        .badge.pos { background: rgba(16, 185, 129, 0.16); color: #6ee7b7; border-color: rgba(16, 185, 129, 0.4); }
        .badge.neg { background: rgba(239, 68, 68, 0.16); color: #fca5a5; border-color: rgba(239, 68, 68, 0.4); }
        .badge.cond { background: rgba(56, 189, 248, 0.16); color: #7dd3fc; border-color: rgba(56, 189, 248, 0.4); }
        .badge.flag { background: rgba(168, 85, 247, 0.16); color: #d8b4fe; border-color: rgba(168, 85, 247, 0.4); }
        .badge.img { background: rgba(192, 132, 252, 0.16); color: #e9d5ff; border-color: rgba(192, 132, 252, 0.4); }
        .badge.chosen { background: rgba(16, 185, 129, 0.24); color: #34d399; border-color: #10b981; }
        .badge.locked { background: rgba(245, 158, 11, 0.2); color: #fcd34d; border-color: #f59e0b; }

        .opt-detail {
            display: none;
            padding: 12px 14px;
            border-top: 1px solid var(--border);
            background: rgba(8, 11, 19, 0.55);
        }
        .opt-item.open .opt-detail { display: block; }
        .diag-list { display: flex; flex-direction: column; gap: 5px; margin-top: 6px; }
        .diag-row {
            background: rgba(28, 34, 56, 0.55);
            border-radius: 7px;
            padding: 6px 9px;
            font-size: 0.84rem;
        }
        .diag-who { font-weight: 700; color: #38bdf8; margin-right: 6px; }
        .gallery { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
        .thumb {
            width: 210px;
            height: 118px;
            border-radius: 8px;
            overflow: hidden;
            border: 1px solid var(--border);
            cursor: pointer;
            position: relative;
            background: #000;
        }
        .thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
        .thumb:hover { border-color: #818cf8; transform: translateY(-2px); transition: 0.15s; }

        /* Graph View */
        .graph-app {
            display: flex;
            flex-direction: column;
            height: 840px;
            background: #0d101b;
            border: 1px solid var(--border);
            border-radius: 16px;
            overflow: hidden;
        }
        .graph-topbar, .graph-bottombar {
            padding: 10px 14px;
            background: #151a2b;
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
        }
        .graph-topbar { border-bottom: 1px solid var(--border); }
        .graph-bottombar { border-top: 1px solid var(--border); }
        .graph-main {
            flex: 1;
            display: grid;
            grid-template-columns: 1fr 380px;
            min-height: 0;
            overflow: hidden;
        }
        .graph-stage {
            position: relative;
            overflow: hidden;
            cursor: grab;
            user-select: none;
            background:
                radial-gradient(circle at 1px 1px, rgba(148, 163, 184, 0.14) 1px, transparent 0) 0 0 / 24px 24px,
                #0a0d16;
        }
        .graph-stage.panning { cursor: grabbing; }
        .graph-transform { position: absolute; top: 0; left: 0; transform-origin: 0 0; }
        .graph-svg { position: absolute; top: 0; left: 0; pointer-events: none; overflow: visible; }
        .graph-nodes { position: absolute; top: 0; left: 0; }
        .g-node {
            position: absolute;
            background: #141827;
            border: 1.5px solid #2b3350;
            border-radius: 11px;
            padding: 8px;
            box-shadow: 0 8px 20px rgba(0, 0, 0, 0.45);
            cursor: pointer;
        }
        .g-node:hover { border-color: #818cf8; }
        .g-node.selected { border-color: #60a5fa; box-shadow: 0 0 0 2px rgba(96, 165, 250, 0.45); }
        .g-node.anchor { border-color: #a855f7; }
        .g-node.chosen { border-color: #10b981; background: linear-gradient(180deg, rgba(16, 185, 129, 0.12), #141827 60%); }
        .g-node.locked { border-color: rgba(245, 158, 11, 0.65); }
        .g-node.dimmed { opacity: 0.25; }
        .g-head {
            display: flex; justify-content: space-between; align-items: center;
            font-size: 0.69rem; color: #94a3b8; margin-bottom: 5px;
        }
        .g-thumb {
            width: 100%; height: 108px; border-radius: 7px; overflow: hidden;
            background: #090b12; border: 1px solid var(--border); margin-bottom: 6px;
        }
        .g-thumb.sm { height: 72px; }
        .g-thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
        .g-thumb-txt {
            width: 100%; height: 100%; display: flex; align-items: center; justify-content: center;
            color: #64748b; font-size: 0.72rem; text-align: center; padding: 0 8px;
        }
        .g-title {
            font-size: 0.82rem; font-weight: 700; color: #f8fafc;
            display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
        }
        .g-quote {
            margin-top: 5px; padding: 4px 6px; border-radius: 6px;
            background: rgba(15, 23, 42, 0.75); border-left: 2px solid var(--cyan);
            font-size: 0.71rem; color: #cbd5e1;
            display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
        }
        .g-cond {
            margin-top: 4px; font-size: 0.68rem; color: #fbbf24;
            background: rgba(245, 158, 11, 0.12); border: 1px solid rgba(245, 158, 11, 0.35);
            border-radius: 5px; padding: 2px 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
        }
        .g-pills { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 6px; }
        .g-foot {
            margin-top: 5px; padding-top: 4px; border-top: 1px solid rgba(255, 255, 255, 0.06);
            display: flex; justify-content: space-between; font-size: 0.68rem; color: #7dd3fc;
        }
        .graph-hud {
            position: absolute; left: 12px; bottom: 12px;
            background: rgba(15, 17, 26, 0.88); border: 1px solid var(--border);
            padding: 5px 10px; border-radius: 8px; font-size: 0.74rem; color: #94a3b8;
        }
        .inspector {
            background: #131726; border-left: 1px solid var(--border);
            display: flex; flex-direction: column; min-height: 0; overflow: hidden;
        }
        .insp-head { padding: 12px 14px; background: #191f33; border-bottom: 1px solid var(--border); }
        .insp-body { flex: 1; overflow-y: auto; padding: 12px 14px; display: flex; flex-direction: column; gap: 12px; }
        .insp-table {
            width: 100%; border-collapse: collapse; font-size: 0.79rem;
            background: #0d101c; border-radius: 8px; overflow: hidden; border: 1px solid var(--border);
        }
        .insp-table th { text-align: left; padding: 6px 8px; background: rgba(255, 255, 255, 0.04); color: #94a3b8; }
        .insp-table td { padding: 6px 8px; border-top: 1px solid rgba(255, 255, 255, 0.05); vertical-align: top; word-break: break-word; }

        /* Lightbox */
        .modal {
            display: none; position: fixed; inset: 0; z-index: 9999;
            background: rgba(0, 0, 0, 0.92); justify-content: center; align-items: center; flex-direction: column;
        }
        .modal.open { display: flex; }
        .modal img { max-width: 92%; max-height: 85vh; border-radius: 8px; border: 1px solid var(--border); }
        .modal-cap { margin-top: 10px; color: #e2e8f0; font-size: 0.95rem; }
        .modal-x { position: absolute; top: 18px; right: 26px; font-size: 2rem; color: #fff; cursor: pointer; }

        @media (max-width: 1020px) {
            .graph-app { height: auto; }
            .graph-main { grid-template-columns: 1fr; grid-template-rows: 520px auto; }
            .inspector { border-left: none; border-top: 1px solid var(--border); max-height: 460px; }
        }
    </style>
</head>
<body>
    <header>
        <div class="header-wrap">
            <div class="brand">
                <span class="brand-pill">REN'PY FLOW GUIDE</span>
                <div>
                    <h1>__TITLE__</h1>
                    <div class="brand-sub">Auto-extracted choices, conditions, variable deltas, renders & scene flow graph</div>
                </div>
            </div>
            <div class="stats-bar">
                <div class="stat-chip">Menus: <strong id="st-menus">0</strong></div>
                <div class="stat-chip">Options: <strong id="st-opts">0</strong></div>
                <div class="stat-chip">Graph Edges: <strong id="st-edges">0</strong></div>
                <div class="stat-chip">Extracted Images: <strong id="st-imgs">0</strong></div>
                <div class="stat-chip" id="st-save-chip" style="display:none;">Save Matched: <strong id="st-matched">0</strong></div>
            </div>
        </div>
    </header>

    <div class="page-wrap">
        <div class="nav-tabs">
            <button class="nav-btn active" id="tab-btn-story" onclick="switchTab('story')">📋 Story Choices & Renders</button>
            <button class="nav-btn" id="tab-btn-graph" onclick="switchTab('graph')">🗺️ Scene Flow Graph</button>
        </div>

        <div id="story-view">
            <div class="controls-panel">
                <div class="controls-row">
                    <input id="search-box" class="input" style="flex:1;min-width:240px;" placeholder="Search captions, dialogues, variables, or labels...">
                    <select id="ep-select" class="select" onchange="setFilter('chapter', this.value)"></select>
                    <select id="char-select" class="select" onchange="setFilter('char', this.value)"></select>
                </div>
                <div class="controls-row">
                    <button class="btn active" data-vf="all" onclick="setViewFilter('all')">All</button>
                    <button class="btn" data-vf="stats" onclick="setViewFilter('stats')">📊 Has Stat/Flag Changes</button>
                    <button class="btn" data-vf="cond" onclick="setViewFilter('cond')">⚖️ Conditional / Locked</button>
                    <button class="btn" data-vf="img" onclick="setViewFilter('img')">🖼️ With Renders</button>
                    <button class="btn" id="vf-chosen" data-vf="chosen" style="display:none;" onclick="setViewFilter('chosen')">🎯 Chosen in Save</button>
                    <button class="btn" style="margin-left:auto;" onclick="toggleExpandAll()">Expand / Collapse All</button>
                </div>
            </div>
            <div class="summary-bar">
                <span id="story-count">Loading...</span>
                <span id="story-page-info"></span>
            </div>
            <div id="cards-list" class="cards-list"></div>
        </div>

        <div id="graph-view" class="graph-app" style="display:none;">
            <div class="graph-topbar">
                <div class="controls-row">
                    <select id="g-chap" class="select" onchange="onGraphChapChange(this.value)"></select>
                    <select id="g-file" class="select" style="max-width:240px;" onchange="onGraphFileChange(this.value)"></select>
                    <button id="g-sc-local" class="btn active" onclick="setGraphScope('local')">🎯 Local Flow</button>
                    <button id="g-sc-full" class="btn" onclick="setGraphScope('full')">🗺️ Full Chapter</button>
                    <button id="g-cmp-btn" class="btn" onclick="toggleCompact()">📐 Compact</button>
                </div>
                <div class="controls-row">
                    <input id="g-jump-inp" class="input" style="width:170px;" placeholder="#ID, label, text..." onkeydown="if(event.key==='Enter') jumpGraph()">
                    <button class="btn" onclick="jumpGraph()">Jump to...</button>
                    <button class="btn" onclick="zoomGraph(0.85)">➖</button>
                    <button class="btn" onclick="fitGraph()">Fit</button>
                    <button class="btn" onclick="zoomGraph(1.18)">➕</button>
                </div>
            </div>
            <div class="graph-main">
                <div id="g-stage" class="graph-stage">
                    <div id="g-xform" class="graph-transform">
                        <svg id="g-svg" class="graph-svg"></svg>
                        <div id="g-nodes" class="graph-nodes"></div>
                    </div>
                    <div class="graph-hud" id="g-hud">Nodes: 0 • Edges: 0</div>
                </div>
                <aside class="inspector">
                    <div class="insp-head">
                        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
                            <strong id="insp-title" style="font-size:0.9rem;">Select a node</strong>
                            <span id="insp-badge" class="id-tag">Inspector</span>
                        </div>
                        <div id="insp-sub" style="font-size:0.74rem;color:var(--text-muted);margin-top:3px;"></div>
                        <div id="insp-acts" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;"></div>
                    </div>
                    <div id="insp-body" class="insp-body">
                        <div style="color:var(--text-muted);font-size:0.84rem;">Click any Decision or Option node on the left to inspect renders, variables, conditions, and sample dialogues.</div>
                    </div>
                </aside>
            </div>
            <div class="graph-bottombar">
                <div class="controls-row">
                    <button class="btn active" data-gf="all" onclick="setGraphFilter('all')">All</button>
                    <button class="btn" data-gf="stats" onclick="setGraphFilter('stats')">📊 Stats/Flags</button>
                    <button class="btn" data-gf="cond" onclick="setGraphFilter('cond')">⚖️ Conditional</button>
                    <button class="btn" data-gf="img" onclick="setGraphFilter('img')">🖼️ With Renders</button>
                </div>
                <div class="controls-row">
                    <input id="g-hi-inp" class="input" style="width:220px;" placeholder="Highlight keyword / var..." oninput="onHighlight(this.value)">
                    <span id="g-zoom-lbl" style="font-size:0.78rem;color:var(--cyan);min-width:44px;text-align:right;">100%</span>
                </div>
            </div>
        </div>
    </div>

    <div id="lightbox" class="modal" onclick="closeModal()">
        <span class="modal-x">&times;</span>
        <img id="modal-img" src="" onclick="event.stopPropagation()">
        <div id="modal-cap" class="modal-cap"></div>
    </div>

    <script id="guide-data" type="application/json">__JSON_DATA__</script>
    <script>
        const GUIDE = JSON.parse(document.getElementById('guide-data').textContent);
        const MENUS = GUIDE.menus || [];
        const MENU_BY_ID = {};
        const INCOMING = {};
        MENUS.forEach(m => { MENU_BY_ID[m.id] = m; INCOMING[m.id] = []; });
        MENUS.forEach(m => m.options.forEach(o => {
            if (o.next_menu_id && INCOMING[o.next_menu_id]) {
                INCOMING[o.next_menu_id].push({ fromId: m.id, optIdx: o.index, trans: o.transition });
            }
        }));

        function escHtml(s) {
            if (s === null || s === undefined) return '';
            return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
        }
        function escAttr(s) {
            return escHtml(s).replace(/"/g, '&quot;').replace(/'/g, '&#39;').replace(/\r?\n/g, ' ');
        }
        function openModal(src, cap, ev) {
            if (ev && ev.stopPropagation) ev.stopPropagation();
            document.getElementById('modal-img').src = src;
            document.getElementById('modal-cap').innerText = cap || '';
            document.getElementById('lightbox').classList.add('open');
        }
        function openModalEl(el, ev) {
            openModal(el.getAttribute('data-src'), el.getAttribute('data-cap'), ev);
        }
        function closeModal() {
            document.getElementById('lightbox').classList.remove('open');
        }
        document.addEventListener('keydown', e => { if (e.key === 'Escape') closeModal(); });

        function switchTab(tab) {
            document.getElementById('tab-btn-story').classList.toggle('active', tab === 'story');
            document.getElementById('tab-btn-graph').classList.toggle('active', tab === 'graph');
            document.getElementById('story-view').style.display = (tab === 'story') ? 'block' : 'none';
            document.getElementById('graph-view').style.display = (tab === 'graph') ? 'flex' : 'none';
            if (tab === 'graph') initGraph();
        }

        // Init header stats & filters
        document.getElementById('st-menus').innerText = GUIDE.stats.menus;
        document.getElementById('st-opts').innerText = GUIDE.stats.options;
        document.getElementById('st-edges').innerText = GUIDE.stats.edges;
        document.getElementById('st-imgs').innerText = GUIDE.stats.images;
        if (GUIDE.has_save) {
            document.getElementById('st-save-chip').style.display = 'block';
            document.getElementById('vf-chosen').style.display = 'inline-block';
            document.getElementById('st-matched').innerText = MENUS.filter(m => m.chosen_idx !== -1).length;
        }

        const epSel = document.getElementById('ep-select');
        epSel.innerHTML = `<option value="all">All Chapters (${MENUS.length})</option>` +
            GUIDE.chapters.map(c => `<option value="${escAttr(c)}">${escHtml(c)}</option>`).join('');
        const chSel = document.getElementById('char-select');
        chSel.innerHTML = `<option value="all">All Characters</option>` +
            GUIDE.characters.map(c => `<option value="${escAttr(c)}">${escHtml(c)}</option>`).join('');

        let storyFilter = { chapter: 'all', char: 'all', view: 'all', q: '' };
        let expandedAll = false;

        function setFilter(k, v) { storyFilter[k] = v; renderStory(); }
        function setViewFilter(v) {
            storyFilter.view = v;
            document.querySelectorAll('[data-vf]').forEach(b => b.classList.toggle('active', b.dataset.vf === v));
            renderStory();
        }
        function toggleExpandAll() {
            expandedAll = !expandedAll;
            document.querySelectorAll('.opt-item').forEach(x => x.classList.toggle('open', expandedAll));
        }
        let sDeb;
        document.getElementById('search-box').addEventListener('input', e => {
            clearTimeout(sDeb);
            sDeb = setTimeout(() => { storyFilter.q = e.target.value.trim().toLowerCase(); renderStory(); }, 180);
        });

        function renderStory() {
            const list = document.getElementById('cards-list');
            const filtered = MENUS.filter(m => {
                if (storyFilter.chapter !== 'all' && m.chapter !== storyFilter.chapter) return false;
                if (storyFilter.char !== 'all' && !m.chars.includes(storyFilter.char)) return false;
                if (storyFilter.view === 'stats' && !m.options.some(o => o.effects.length || o.flags.length)) return false;
                if (storyFilter.view === 'cond' && !m.options.some(o => o.condition || o.is_locked)) return false;
                if (storyFilter.view === 'img' && !(m.shared_images.length || m.options.some(o => o.images.length || o.branches.some(b => b.images.length)))) return false;
                if (storyFilter.view === 'chosen' && m.chosen_idx === -1) return false;
                if (storyFilter.q) {
                    const q = storyFilter.q;
                    const blob = [
                        m.file, m.label, m.chapter,
                        m.context ? (m.context.who + ' ' + m.context.en + ' ' + (m.context.tl || '')) : '',
                        m.options.map(o => [
                            o.caption, o.caption_tl || '', o.condition || '',
                            o.effects.map(e => e.text).join(' '),
                            o.flags.join(' '),
                            o.dialogues.map(d => d.who + ' ' + d.en + ' ' + (d.tl || '')).join(' ')
                        ].join(' ')).join(' ')
                    ].join(' ').toLowerCase();
                    if (!blob.includes(q)) return false;
                }
                return true;
            });

            const shown = filtered.slice(0, 150);
            document.getElementById('story-count').innerText = `Showing ${shown.length} of ${filtered.length} matched menus (${MENUS.length} total)`;
            document.getElementById('story-page-info').innerText = filtered.length > 150 ? 'Tip: filter by Chapter or Character to see more' : '';

            list.innerHTML = shown.map(m => {
                const ctx = m.context
                    ? `<div class="ctx-box"><span class="ctx-who">${escHtml(m.context.who)}:</span>"${escHtml(m.context.en)}"${m.context.tl ? `<div style="color:#94a3b8;font-size:0.8rem;">${escHtml(m.context.tl)}</div>` : ''}</div>`
                    : '';
                const shared = m.shared_images.length
                    ? `<div class="shared-box"><div style="font-size:0.78rem;color:#94a3b8;margin-bottom:4px;">🖼️ Scene Preview (shared across options):</div><div class="gallery">${m.shared_images.map(im => `<div class="thumb" data-src="${escAttr(im)}" data-cap="${escAttr('Menu #' + m.id)}" onclick="openModalEl(this, event)"><img src="${escAttr(im)}" loading="lazy"></div>`).join('')}</div></div>`
                    : '';

                const opts = m.options.map(o => {
                    const pills = [];
                    if (o.is_chosen) pills.push(`<span class="badge chosen">🎯 Chosen</span>`);
                    if (o.is_locked) pills.push(`<span class="badge locked">🔒 Locked</span>`);
                    if (o.condition) pills.push(`<span class="badge cond">If: ${escHtml(o.condition)}</span>`);
                    o.effects.forEach(e => pills.push(`<span class="badge ${escAttr(e.kind)}">${escHtml(e.text)}</span>`));
                    o.flags.slice(0, 3).forEach(f => pills.push(`<span class="badge flag">${escHtml(f)}</span>`));
                    const imgCnt = o.images.length + o.branches.reduce((a, b) => a + b.images.length, 0);
                    if (imgCnt > 0) pills.push(`<span class="badge img">🖼️ ${imgCnt}</span>`);

                    const diagHtml = o.dialogues.length
                        ? `<div class="diag-list">${o.dialogues.map(d => `<div class="diag-row"><span class="diag-who">${escHtml(d.who)}:</span>${escHtml(d.en)}${d.tl ? `<div style="color:#94a3b8;font-size:0.76rem;">${escHtml(d.tl)}</div>` : ''}</div>`).join('')}</div>`
                        : '';
                    const brHtml = o.branches.length
                        ? o.branches.map(b => `<div style="margin-top:8px;padding:8px;border:1px solid rgba(56,189,248,0.28);border-radius:8px;">
                            <div style="font-size:0.76rem;color:#7dd3fc;font-weight:700;">Branch: ${escHtml(b.cond)}</div>
                            ${b.dialogues.map(d => `<div class="diag-row" style="margin-top:4px;"><span class="diag-who">${escHtml(d.who)}:</span>${escHtml(d.en)}</div>`).join('')}
                            ${b.images.length ? `<div class="gallery">${b.images.map(im => `<div class="thumb" data-src="${escAttr(im)}" data-cap="${escAttr(o.caption)}" onclick="openModalEl(this, event)"><img src="${escAttr(im)}" loading="lazy"></div>`).join('')}</div>` : ''}
                           </div>`).join('')
                        : '';
                    const galHtml = o.images.length
                        ? `<div class="gallery">${o.images.map(im => `<div class="thumb" data-src="${escAttr(im)}" data-cap="${escAttr(o.caption)}" onclick="openModalEl(this, event)"><img src="${escAttr(im)}" loading="lazy"></div>`).join('')}</div>`
                        : '';
                    const mvHtml = o.movies.length ? `<div style="font-size:0.76rem;color:#fda4af;margin-top:6px;">🎬 Video clips: ${escHtml(o.movies.join(', '))}</div>` : '';

                    return `<div class="opt-item ${o.is_chosen ? 'chosen' : ''} ${o.is_locked ? 'locked' : ''}">
                        <div class="opt-head" onclick="this.closest('.opt-item').classList.toggle('open')">
                            <div><span class="opt-title">${escHtml(o.caption_tl || o.caption)}</span>${o.caption_tl ? `<span class="opt-sub">(${escHtml(o.caption)})</span>` : ''}</div>
                            <div class="badges">${pills.join('')}</div>
                        </div>
                        <div class="opt-detail">${diagHtml}${brHtml}${galHtml}${mvHtml}</div>
                    </div>`;
                }).join('');

                return `<div class="choice-card" id="card-${m.id}">
                    <div class="card-head">
                        <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                            <span class="id-tag">${escHtml(m.chapter)} • #${m.id}</span>
                            ${m.chars.map(c => `<span class="char-pill">${escHtml(c)}</span>`).join('')}
                        </div>
                        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                            <button class="btn" onclick="openInGraph(${m.id})">🗺️ View in Graph</button>
                            <span style="font-size:0.76rem;color:var(--text-muted);">${escHtml(m.file)} :: ${escHtml(m.label || '-')}</span>
                        </div>
                    </div>
                    ${ctx}${shared}<div class="card-body">${opts}</div>
                </div>`;
            }).join('');
        }

        // Graph Engine
        let gState = {
            chap: GUIDE.chapters[0] || 'Main',
            file: 'ALL',
            scope: 'local',
            compact: false,
            filter: 'all',
            hi: '',
            anchorId: MENUS.length ? MENUS[0].id : 1,
            selKey: MENUS.length ? `M_${MENUS[0].id}` : null,
            panX: 24, panY: 24, scale: 1,
            cw: 1000, ch: 700, init: false
        };

        function filesForChap(ch) {
            const mp = {}; const ord = [];
            MENUS.filter(m => m.chapter === ch).forEach(m => {
                if (!mp[m.file]) { mp[m.file] = 0; ord.push(m.file); }
                mp[m.file] += 1;
            });
            return ord.map(f => ({ file: f, count: mp[f] }));
        }

        function fillGraphFiles() {
            const sel = document.getElementById('g-file');
            const files = filesForChap(gState.chap);
            const tot = MENUS.filter(m => m.chapter === gState.chap).length;
            sel.innerHTML = `<option value="ALL">All in ${escHtml(gState.chap)} (${tot})</option>` +
                files.map(x => `<option value="${escAttr(x.file)}">${escHtml(x.file)} (${x.count})</option>`).join('');
            if (gState.file !== 'ALL' && !files.some(x => x.file === gState.file)) {
                gState.file = files.length ? files[0].file : 'ALL';
            }
            sel.value = gState.file;
        }

        function initGraph() {
            if (!gState.init) {
                gState.init = true;
                const gc = document.getElementById('g-chap');
                gc.innerHTML = GUIDE.chapters.map(c => `<option value="${escAttr(c)}">${escHtml(c)}</option>`).join('');
                gc.value = gState.chap;
                if (MENUS.length) gState.file = MENUS[0].file;
                fillGraphFiles();
                setupPanZoom();
            }
            renderGraph();
        }

        function openInGraph(mid) {
            const m = MENU_BY_ID[mid];
            if (!m) return;
            gState.chap = m.chapter;
            gState.file = m.file;
            gState.anchorId = m.id;
            gState.selKey = `M_${m.id}`;
            gState.scope = 'local';
            switchTab('graph');
            document.getElementById('g-chap').value = gState.chap;
            document.getElementById('g-sc-local').classList.add('active');
            document.getElementById('g-sc-full').classList.remove('active');
            fillGraphFiles();
            renderGraph();
            fitGraph();
        }

        function jumpToStory(mid) {
            switchTab('story');
            const m = MENU_BY_ID[mid];
            if (!m) return;
            storyFilter.chapter = m.chapter;
            storyFilter.char = 'all';
            storyFilter.view = 'all';
            storyFilter.q = '';
            document.getElementById('ep-select').value = m.chapter;
            document.getElementById('char-select').value = 'all';
            document.getElementById('search-box').value = '';
            renderStory();
            setTimeout(() => {
                const el = document.getElementById(`card-${mid}`);
                if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }, 40);
        }

        function onGraphChapChange(v) {
            gState.chap = v;
            const fs = filesForChap(v);
            gState.file = fs.length ? fs[0].file : 'ALL';
            fillGraphFiles();
            const first = MENUS.find(m => m.chapter === v && (gState.file === 'ALL' || m.file === gState.file));
            if (first) { gState.anchorId = first.id; gState.selKey = `M_${first.id}`; }
            renderGraph(); fitGraph();
        }
        function onGraphFileChange(v) {
            gState.file = v;
            const first = MENUS.find(m => m.chapter === gState.chap && (v === 'ALL' || m.file === v));
            if (first) { gState.anchorId = first.id; gState.selKey = `M_${first.id}`; }
            renderGraph(); fitGraph();
        }
        function setGraphScope(sc) {
            gState.scope = sc;
            document.getElementById('g-sc-local').classList.toggle('active', sc === 'local');
            document.getElementById('g-sc-full').classList.toggle('active', sc === 'full');
            renderGraph(); fitGraph();
        }
        function toggleCompact() {
            gState.compact = !gState.compact;
            document.getElementById('g-cmp-btn').classList.toggle('active', gState.compact);
            renderGraph();
        }
        function setGraphFilter(mode) {
            gState.filter = mode;
            document.querySelectorAll('[data-gf]').forEach(b => b.classList.toggle('active', b.dataset.gf === mode));
            renderGraph();
        }
        function onHighlight(v) { gState.hi = v.trim().toLowerCase(); renderGraph(); }
        function jumpGraph() {
            const raw = (document.getElementById('g-jump-inp').value || '').trim();
            if (!raw) return;
            const nm = raw.match(/^#?(\d+)$/);
            let hit = nm ? MENU_BY_ID[parseInt(nm[1], 10)] : null;
            if (!hit) {
                const q = raw.toLowerCase();
                hit = MENUS.find(m => (m.label || '').toLowerCase().includes(q) ||
                    (m.context && (m.context.en || '').toLowerCase().includes(q)) ||
                    m.options.some(o => o.caption.toLowerCase().includes(q) || o.flags.some(f => f.toLowerCase().includes(q))));
            }
            if (hit) openInGraph(hit.id);
        }

        function collectGraphNodes() {
            if (gState.scope === 'local') {
                const anchor = MENU_BY_ID[gState.anchorId] || MENUS[0];
                if (!anchor) return [];
                const incMap = new Map(); const lyr = new Map();
                incMap.set(anchor.id, anchor); lyr.set(anchor.id, 1);
                (INCOMING[anchor.id] || []).slice(0, 4).forEach(e => {
                    const fm = MENU_BY_ID[e.fromId];
                    if (fm && fm.chapter === anchor.chapter && !incMap.has(fm.id)) {
                        incMap.set(fm.id, fm); lyr.set(fm.id, 0);
                    }
                });
                const q = [{ id: anchor.id, d: 1 }];
                while (q.length && incMap.size < 20) {
                    const cur = q.shift();
                    if (cur.d >= 3) continue;
                    const cm = MENU_BY_ID[cur.id];
                    cm.options.forEach(o => {
                        if (o.next_menu_id && MENU_BY_ID[o.next_menu_id]) {
                            const nm = MENU_BY_ID[o.next_menu_id];
                            if (nm.chapter === anchor.chapter && !incMap.has(nm.id)) {
                                incMap.set(nm.id, nm); lyr.set(nm.id, cur.d + 1);
                                q.push({ id: nm.id, d: cur.d + 1 });
                            }
                        }
                    });
                }
                const minL = Math.min(...Array.from(lyr.values()));
                return Array.from(incMap.values()).map(m => ({ m, layer: lyr.get(m.id) - minL }))
                    .sort((a, b) => a.layer - b.layer || a.m.id - b.m.id);
            }
            let list = MENUS.filter(m => m.chapter === gState.chap && (gState.file === 'ALL' || m.file === gState.file));
            if (gState.filter !== 'all') {
                const flt = list.filter(m => {
                    if (gState.filter === 'stats') return m.options.some(o => o.effects.length || o.flags.length);
                    if (gState.filter === 'cond') return m.options.some(o => o.condition || o.is_locked);
                    if (gState.filter === 'img') return m.shared_images.length || m.options.some(o => o.images.length);
                    return true;
                });
                if (flt.length) list = flt;
            }
            if (list.length > 85) list = list.slice(0, 85);
            const idSet = new Set(list.map(m => m.id));
            const lm = {}; list.forEach(m => { lm[m.id] = 0; });
            for (let p = 0; p < 4; p++) {
                list.forEach(m => m.options.forEach(o => {
                    if (o.next_menu_id && idSet.has(o.next_menu_id) && o.next_menu_id > m.id && lm[o.next_menu_id] <= lm[m.id]) {
                        lm[o.next_menu_id] = lm[m.id] + 1;
                    }
                }));
            }
            return list.map(m => ({ m, layer: lm[m.id] })).sort((a, b) => a.layer - b.layer || a.m.id - b.m.id);
        }

        function menuThumb(m) {
            if (m.shared_images.length) return m.shared_images[0];
            for (const o of m.options) {
                if (o.images.length) return o.images[0];
                for (const b of o.branches) { if (b.images.length) return b.images[0]; }
            }
            return null;
        }
        function optThumb(o) {
            if (o.images.length) return o.images[0];
            for (const b of o.branches) { if (b.images.length) return b.images[0]; }
            return null;
        }

        function renderGraph() {
            const nodesEl = document.getElementById('g-nodes');
            const svgEl = document.getElementById('g-svg');
            const scoped = collectGraphNodes();
            if (!scoped.length) { nodesEl.innerHTML = ''; svgEl.innerHTML = ''; return; }

            const scopedIds = new Set(scoped.map(x => x.m.id));
            const cmp = gState.compact;
            const MW = 260, OW = 274, GAP = 70, SW = MW + GAP + OW + GAP;
            const colBot = {}; const mPos = {}; const oPos = {};
            const nHtml = []; const edges = [];
            const q = gState.hi;

            scoped.forEach(({ m, layer }) => {
                const mk = `M_${m.id}`;
                const mx = 36 + layer * SW, ox = mx + MW + GAP;
                let cy = Math.max(colBot[layer] || 36, 36);
                const startY = cy; const ys = [];

                m.options.forEach(o => {
                    const ok = `O_${m.id}_${o.index}`;
                    const th = optThumb(o);
                    const d0 = o.dialogues[0] || (o.branches[0] && o.branches[0].dialogues[0]);
                    const quote = d0 ? `${d0.who}: "${d0.en}"` : '';
                    let h = cmp ? 155 : 196;
                    if (th) h += cmp ? 20 : 38;
                    if (o.condition) h += 24;
                    if (quote && !cmp) h += 34;
                    if (o.effects.length || o.flags.length) h += 24;

                    oPos[ok] = { x: ox, y: cy, w: OW, h };
                    ys.push(cy + h / 2);

                    const cls = ['g-node'];
                    if (o.is_chosen) cls.push('chosen');
                    if (o.is_locked) cls.push('locked');
                    if (gState.selKey === ok) cls.push('selected');
                    if (q) {
                        const hay = (o.caption + ' ' + (o.condition || '') + ' ' + o.flags.join(' ') + ' ' + quote).toLowerCase();
                        if (!hay.includes(q)) cls.push('dimmed');
                    }
                    const pills = o.effects.slice(0, 3).map(e => `<span class="badge ${escAttr(e.kind)}">${escHtml(e.text)}</span>`)
                        .concat(o.flags.slice(0, 2).map(f => `<span class="badge flag">${escHtml(f)}</span>`));

                    nHtml.push(`<div class="${cls.join(' ')}" style="left:${ox}px;top:${cy}px;width:${OW}px;min-height:${h}px;" onclick="selNode('${ok}', event)" ondblclick="focusOpt('${ok}', event)">
                        <div class="g-head"><span>${o.is_chosen ? '🎯 Chosen' : (o.is_locked ? '🔒 Locked' : `Option #${o.index + 1}`)}</span><span>${o.images.length ? `🖼️ ${o.images.length}` : ''}</span></div>
                        ${th ? `<div class="g-thumb ${cmp ? 'sm' : ''}"><img src="${escAttr(th)}" loading="lazy"></div>` : (o.movies.length ? `<div class="g-thumb sm"><div class="g-thumb-txt">🎬 ${escHtml(o.movies[0])}</div></div>` : '')}
                        <div class="g-title">${escHtml(o.caption_tl || o.caption)}</div>
                        ${o.condition ? `<div class="g-cond">🔒 ${escHtml(o.condition)}</div>` : ''}
                        ${(!cmp && quote) ? `<div class="g-quote">${escHtml(quote)}</div>` : ''}
                        ${pills.length ? `<div class="g-pills">${pills.join('')}</div>` : ''}
                        <div class="g-foot"><span>${o.next_menu_id ? `➜ #${o.next_menu_id}` : (o.jump_target ? `⤴️ ${escHtml(o.jump_target)}` : 'End / Continue')}</span><span>Inspect ▸</span></div>
                    </div>`);
                    cy += h + 14;
                });

                const midY = ys.length ? (ys[0] + ys[ys.length - 1]) / 2 : startY + 80;
                const mt = menuThumb(m);
                const mh = mt ? (cmp ? 182 : 220) : (cmp ? 112 : 142);
                const my = Math.max(startY, Math.round(midY - mh / 2));
                mPos[mk] = { x: mx, y: my, w: MW, h: mh };
                colBot[layer] = Math.max(cy + 24, my + mh + 24);

                const mCls = ['g-node'];
                if (m.id === gState.anchorId) mCls.push('anchor');
                if (gState.selKey === mk) mCls.push('selected');
                const mq = m.context ? `${m.context.who}: "${m.context.en}"` : (m.label || `Menu #${m.id}`);
                nHtml.push(`<div class="${mCls.join(' ')}" style="left:${mx}px;top:${my}px;width:${MW}px;min-height:${mh}px;" onclick="selNode('${mk}', event)" ondblclick="openInGraph(${m.id})">
                    <div class="g-head"><span class="id-tag">${escHtml(m.chapter)} • #${m.id}</span><span>${escHtml(m.chars[0] || '')}</span></div>
                    ${mt ? `<div class="g-thumb ${cmp ? 'sm' : ''}"><img src="${escAttr(mt)}" loading="lazy"></div>` : ''}
                    <div class="g-title">${escHtml(mq)}</div>
                    <div class="g-foot"><span>${m.options.length} choices</span><span>${escHtml(m.label || '-')}</span></div>
                </div>`);

                m.options.forEach(o => {
                    const ok = `O_${m.id}_${o.index}`;
                    edges.push({ f: mk, t: ok, c: o.is_chosen ? '#10b981' : (o.is_locked ? '#f59e0b' : '#6366f1'), d: !!o.condition, w: o.is_chosen ? 2.8 : 1.8 });
                });
            });

            scoped.forEach(({ m }) => m.options.forEach(o => {
                if (o.next_menu_id && scopedIds.has(o.next_menu_id)) {
                    edges.push({ f: `O_${m.id}_${o.index}`, t: `M_${o.next_menu_id}`, c: o.is_chosen ? '#34d399' : '#38bdf8', d: o.transition === 'jump', w: o.is_chosen ? 2.5 : 1.6 });
                }
            }));

            let mxX = 800, mxY = 600;
            const allP = Object.assign({}, mPos, oPos);
            Object.values(allP).forEach(p => { if (p.x + p.w + 60 > mxX) mxX = p.x + p.w + 60; if (p.y + p.h + 60 > mxY) mxY = p.y + p.h + 60; });
            gState.cw = mxX; gState.ch = mxY;
            svgEl.setAttribute('width', mxX); svgEl.setAttribute('height', mxY);

            const paths = [`<defs><marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b"/></marker></defs>`];
            edges.forEach(e => {
                const p1 = allP[e.f], p2 = allP[e.t];
                if (!p1 || !p2) return;
                const x1 = p1.x + p1.w, y1 = p1.y + p1.h / 2, x2 = p2.x, y2 = p2.y + p2.h / 2;
                const dx = Math.max(Math.abs(x2 - x1) * 0.45, 40);
                const d = (x2 >= x1)
                    ? `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`
                    : `M ${x1} ${y1} C ${x1 + 80} ${y1 - 70}, ${x2 - 80} ${y2 - 70}, ${x2} ${y2}`;
                paths.push(`<path d="${d}" fill="none" stroke="${e.c}" stroke-width="${e.w}" ${e.d ? 'stroke-dasharray="5,4"' : ''} opacity="0.85" marker-end="url(#arr)"/>`);
            });
            svgEl.innerHTML = paths.join('');
            nodesEl.innerHTML = nHtml.join('');
            document.getElementById('g-hud').innerText = `Nodes: ${Object.keys(allP).length} • Edges: ${edges.length}`;
            applyXform();
            if (gState.selKey) renderInsp(gState.selKey);
        }

        function selNode(key, ev) {
            if (ev && ev.stopPropagation) ev.stopPropagation();
            gState.selKey = key;
            document.querySelectorAll('.g-node.selected').forEach(x => x.classList.remove('selected'));
            if (ev && ev.currentTarget) ev.currentTarget.classList.add('selected');
            renderInsp(key);
        }
        function focusOpt(key, ev) {
            if (ev && ev.stopPropagation) ev.stopPropagation();
            const [, mid, oidx] = key.split('_');
            const m = MENU_BY_ID[parseInt(mid, 10)];
            const o = m && m.options[parseInt(oidx, 10)];
            openInGraph((o && o.next_menu_id && MENU_BY_ID[o.next_menu_id]) ? o.next_menu_id : parseInt(mid, 10));
        }

        function renderInsp(key) {
            const parts = key.split('_');
            const m = MENU_BY_ID[parseInt(parts[1], 10)];
            if (!m) return;
            const title = document.getElementById('insp-title');
            const badge = document.getElementById('insp-badge');
            const sub = document.getElementById('insp-sub');
            const acts = document.getElementById('insp-acts');
            const body = document.getElementById('insp-body');

            if (parts[0] === 'M') {
                badge.innerText = `Menu #${m.id}`;
                title.innerText = m.context ? `${m.context.who}: "${m.context.en}"` : `Menu #${m.id}`;
                sub.innerText = `${m.chapter} • ${m.file} :: ${m.label || '-'}`;
                acts.innerHTML = `<button class="btn" onclick="openInGraph(${m.id})">🎯 Focus</button><button class="btn" onclick="jumpToStory(${m.id})">📋 Story Card</button>`;
                const imgs = m.shared_images.length ? m.shared_images : (menuThumb(m) ? [menuThumb(m)] : []);
                body.innerHTML = `
                    ${imgs.length ? `<div class="gallery">${imgs.map(im => `<div class="thumb" style="width:165px;height:94px;" data-src="${escAttr(im)}" data-cap="${escAttr(title.innerText)}" onclick="openModalEl(this, event)"><img src="${escAttr(im)}"></div>`).join('')}</div>` : ''}
                    <table class="insp-table"><thead><tr><th>Option</th><th>Effects / Next</th></tr></thead><tbody>
                    ${m.options.map(o => `<tr style="cursor:pointer;" onclick="selNode('O_${m.id}_${o.index}', event)">
                        <td><strong>${escHtml(o.caption_tl || o.caption)}</strong></td>
                        <td>${escHtml(o.effects.map(e => e.text).join(' | ') || '-')} ${o.next_menu_id ? `<div style="color:#7dd3fc;">➜ #${o.next_menu_id}</div>` : ''}</td>
                    </tr>`).join('')}
                    </tbody></table>`;
                return;
            }

            const o = m.options[parseInt(parts[2], 10)];
            if (!o) return;
            badge.innerText = `#${m.id}-${o.index + 1}`;
            title.innerText = o.caption_tl ? `${o.caption_tl} (${o.caption})` : o.caption;
            sub.innerText = `From Menu #${m.id} (${m.label || m.file})`;
            acts.innerHTML = `<button class="btn" onclick="openInGraph(${m.id})">🎯 Parent #${m.id}</button>${o.next_menu_id ? `<button class="btn" onclick="openInGraph(${o.next_menu_id})">➡️ Next #${o.next_menu_id}</button>` : ''}<button class="btn" onclick="jumpToStory(${m.id})">📋 Story Card</button>`;

            const imgs = [].concat(o.images);
            o.branches.forEach(b => b.images.forEach(im => { if (!imgs.includes(im)) imgs.push(im); }));
            const rows = [
                `<tr><td>Condition</td><td>${o.condition ? `<code>${escHtml(o.condition)}</code>` : 'None (Available)'}</td></tr>`,
                `<tr><td>Stat Deltas</td><td>${o.effects.length ? o.effects.map(e => escHtml(e.text)).join('<br>') : '-'}</td></tr>`,
                `<tr><td>Flags Set</td><td>${o.flags.length ? o.flags.map(f => `<code>${escHtml(f)}</code>`).join('<br>') : '-'}</td></tr>`,
                `<tr><td>Next Scene</td><td>${o.next_menu_id ? `<button class="btn" onclick="openInGraph(${o.next_menu_id})">➜ #${o.next_menu_id}</button>` : escHtml(o.jump_target || 'Continue')}</td></tr>`
            ];
            const diags = o.dialogues.map(d => `<div class="diag-row"><span class="diag-who">${escHtml(d.who)}:</span>${escHtml(d.en)}</div>`).join('') +
                o.branches.map(b => `<div style="margin-top:6px;padding:6px;border:1px solid rgba(56,189,248,0.3);border-radius:7px;"><div style="font-size:0.74rem;color:#7dd3fc;">Branch: ${escHtml(b.cond)}</div>${b.dialogues.map(d => `<div class="diag-row" style="margin-top:4px;"><span class="diag-who">${escHtml(d.who)}:</span>${escHtml(d.en)}</div>`).join('')}</div>`).join('');

            body.innerHTML = `
                ${imgs.length ? `<div class="gallery">${imgs.map(im => `<div class="thumb" style="width:165px;height:94px;" data-src="${escAttr(im)}" data-cap="${escAttr(o.caption)}" onclick="openModalEl(this, event)"><img src="${escAttr(im)}"></div>`).join('')}</div>` : ''}
                ${o.movies.length ? `<div style="font-size:0.76rem;color:#fda4af;">🎬 Videos: ${escHtml(o.movies.join(', '))}</div>` : ''}
                <table class="insp-table"><thead><tr><th>Variable / Field</th><th>Value</th></tr></thead><tbody>${rows.join('')}</tbody></table>
                ${diags ? `<div><div style="font-size:0.76rem;color:var(--text-muted);font-weight:700;margin-bottom:4px;">SAMPLE DIALOGUES</div><div class="diag-list">${diags}</div></div>` : ''}
            `;
        }

        function applyXform() {
            const x = document.getElementById('g-xform');
            if (x) x.style.transform = `translate(${gState.panX}px, ${gState.panY}px) scale(${gState.scale})`;
            const l = document.getElementById('g-zoom-lbl');
            if (l) l.innerText = `${Math.round(gState.scale * 100)}%`;
        }
        function zoomGraph(f) {
            const w = document.getElementById('g-stage');
            const r = w.getBoundingClientRect();
            const cx = r.width / 2, cy = r.height / 2, os = gState.scale;
            const ns = Math.max(0.25, Math.min(1.8, os * f));
            gState.panX = cx - (cx - gState.panX) * (ns / os);
            gState.panY = cy - (cy - gState.panY) * (ns / os);
            gState.scale = ns; applyXform();
        }
        function fitGraph() {
            const w = document.getElementById('g-stage');
            const sx = ((w.clientWidth || 800) - 40) / Math.max(gState.cw, 400);
            const sy = ((w.clientHeight || 550) - 40) / Math.max(gState.ch, 300);
            gState.scale = Math.max(0.32, Math.min(1.0, Math.min(sx, sy)));
            gState.panX = 20; gState.panY = 20; applyXform();
        }
        function setupPanZoom() {
            const w = document.getElementById('g-stage');
            let drag = false, sx = 0, sy = 0, px = 0, py = 0;
            w.addEventListener('mousedown', e => {
                if (e.target.closest('.g-node')) return;
                drag = true; sx = e.clientX; sy = e.clientY; px = gState.panX; py = gState.panY;
                w.classList.add('panning');
            });
            window.addEventListener('mousemove', e => {
                if (!drag) return;
                gState.panX = px + (e.clientX - sx); gState.panY = py + (e.clientY - sy); applyXform();
            });
            window.addEventListener('mouseup', () => { drag = false; w.classList.remove('panning'); });
            w.addEventListener('wheel', e => {
                e.preventDefault();
                const r = w.getBoundingClientRect();
                const mx = e.clientX - r.left, my = e.clientY - r.top, os = gState.scale;
                const ns = Math.max(0.22, Math.min(1.8, os * (e.deltaY < 0 ? 1.1 : 0.9)));
                gState.panX = mx - (mx - gState.panX) * (ns / os);
                gState.panY = my - (my - gState.panY) * (ns / os);
                gState.scale = ns; applyXform();
            }, { passive: false });
        }

        renderStory();
    </script>
</body>
</html>
"""


def build_html_app(data, out_html_path, title=None):
    """Write standalone interactive HTML guide from extracted dataset."""
    os.makedirs(os.path.dirname(os.path.abspath(out_html_path)), exist_ok=True)
    safe_title = (title or data.get("game_title") or "Ren'Py Game").replace("<", "&lt;").replace(">", "&gt;")
    # Prevent </script> inside embedded JSON
    json_payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = _HTML_TEMPLATE.replace("__TITLE__", safe_title).replace("__JSON_DATA__", json_payload)
    with open(out_html_path, "w", encoding="utf-8") as f:
        f.write(html)
    return out_html_path
