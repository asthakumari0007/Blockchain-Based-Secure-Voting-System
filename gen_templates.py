import os

base_html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - SecureChain</title>
    <style>
        :root {{
            --bg-dark: #0B0E14;
            --bg-panel: #11151E;
            --primary: #4F46E5;
            --secondary: #A78BFA;
            --accent: #F43F5E;
            --text-main: #F3F4F6;
            --text-muted: #9CA3AF;
            --border-color: rgba(255, 255, 255, 0.05);
            --success: #10B981;
            --warning: #F59E0B;
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: 'Inter', 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }}
        body {{ background-color: var(--bg-dark); color: var(--text-main); line-height: 1.6; overflow-x: hidden; }}
        
        .layout {{ display: flex; min-height: 100vh; }}
        
        /* Sidebar */
        .sidebar {{ width: 260px; background-color: var(--bg-panel); border-right: 1px solid var(--border-color); display: flex; flex-direction: column; }}
        .brand {{ padding: 1.5rem; display: flex; align-items: center; gap: 0.8rem; text-decoration: none; color: #fff; font-weight: 700; border-bottom: 1px solid var(--border-color); flex-wrap: wrap; }}
        .nav-list {{ list-style: none; padding: 1rem 0; flex: 1; }}
        .nav-list li a {{ display: flex; align-items: center; gap: 1rem; padding: 0.8rem 1.5rem; color: var(--text-muted); text-decoration: none; transition: all 0.3s; font-size: 0.95rem; }}
        .nav-list li a:hover, .nav-list li a.active {{ background: rgba(79, 70, 229, 0.1); color: var(--secondary); border-right: 3px solid var(--secondary); }}
        
        /* Main Content */
        .main-content {{ flex: 1; padding: 2rem; overflow-y: auto; }}
        .top-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 2rem; background: var(--bg-panel); padding: 1rem 1.5rem; border-radius: 12px; border: 1px solid var(--border-color); }}
        
        .header-actions {{ display: flex; align-items: center; gap: 1.5rem; }}
        .profile-btn {{ display: flex; align-items: center; gap: 0.8rem; text-decoration: none; color: var(--text-main); }}
        
        .page-content {{ background: var(--bg-panel); border: 1px solid var(--border-color); border-radius: 12px; padding: 3rem; text-align: center; min-height: 60vh; display: flex; flex-direction: column; justify-content: center; align-items: center; }}
        .page-icon {{ font-size: 4rem; margin-bottom: 1rem; color: var(--secondary); }}
        h1 {{ margin-bottom: 0.5rem; }}
        p {{ color: var(--text-muted); max-width: 500px; margin: 0 auto; }}
    </style>
</head>
<body>
    <div class="layout">
        <!-- SIDEBAR -->
        <aside class="sidebar">
            <a href="{{{{ url_for('index') }}}}" class="brand">
                <span style="font-size: 1.5rem; color: #A78BFA;">⛓️</span> SecureChain
                <div style="font-size: 0.6rem; color: var(--text-muted); font-weight: 400; margin-top: -5px; margin-left: 5px;">Blockchain Voting System</div>
            </a>
            <ul class="nav-list">
                <li><a href="{{{{ url_for('dashboard') }}}}">🏠 Dashboard</a></li>
                <li><a href="{{{{ url_for('candidates_list') }}}}" {active_cand}>👥 Candidates</a></li>
                <li><a href="{{{{ url_for('apply_candidate') }}}}">➕ Add Candidate</a></li>
                <li><a href="{{{{ url_for('voters_list') }}}}" {active_vot}>👨‍👩‍👧‍👦 Voters</a></li>
                <li><a href="{{{{ url_for('dashboard') }}}}#vote-section">🗳️ Vote Now</a></li>
                <li><a href="{{{{ url_for('results') }}}}">📈 Live Results</a></li>
                <li><a href="{{{{ url_for('view_blockchain') }}}}">🧊 Blockchain View</a></li>
                <li><a href="{{{{ url_for('transactions') }}}}" {active_tx}>💳 Transactions</a></li>
                <li><a href="{{{{ url_for('reports') }}}}" {active_rep}>📄 Reports</a></li>
                <li><a href="{{{{ url_for('settings_page') }}}}" {active_set}>⚙️ Settings</a></li>
                <li><a href="{{{{ url_for('profile_page') }}}}" {active_pro}>👤 Profile</a></li>
                <li><a href="{{{{ url_for('logout') }}}}">🚪 Logout</a></li>
            </ul>
        </aside>

        <!-- MAIN CONTENT -->
        <main class="main-content">
            <header class="top-header">
                <div style="font-size: 1.2rem; font-weight: bold;">{title}</div>
                <div class="header-actions">
                    <a href="{{{{ url_for('dashboard') }}}}" style="color: var(--secondary); text-decoration: none;">← Back to Dashboard</a>
                </div>
            </header>

            <div class="page-content">
                <div class="page-icon">{icon}</div>
                <h1>{title}</h1>
                <p>{desc}</p>
            </div>
        </main>
    </div>
</body>
</html>
"""

pages = {
    'candidates.html': {'title': 'Candidates List', 'icon': '👥', 'desc': 'Detailed list of all participating candidates and their manifestos.', 'active': 'active_cand'},
    'voters.html': {'title': 'Registered Voters', 'icon': '👨‍👩‍👧‍👦', 'desc': 'Complete list of registered voters securely managed on the blockchain network.', 'active': 'active_vot'},
    'transactions.html': {'title': 'Blockchain Transactions', 'icon': '💳', 'desc': 'Live feed of all encrypted vote transactions happening on the decentralized ledger.', 'active': 'active_tx'},
    'reports.html': {'title': 'Election Reports', 'icon': '📄', 'desc': 'Detailed statistical reports, demographic data, and analytics of the ongoing election.', 'active': 'active_rep'},
    'settings.html': {'title': 'System Settings', 'icon': '⚙️', 'desc': 'Admin configuration, UI theme customization, and network security settings.', 'active': 'active_set'},
    'profile.html': {'title': 'User Profile', 'icon': '👤', 'desc': 'Manage your personal details, secure keys, and digital identity.', 'active': 'active_pro'}
}

import os
tpl_dir = os.path.join(os.path.dirname(__file__), 'templates')
for filename, info in pages.items():
    content = base_html.format(
        title=info['title'],
        icon=info['icon'],
        desc=info['desc'],
        active_cand='class="active"' if info['active'] == 'active_cand' else '',
        active_vot='class="active"' if info['active'] == 'active_vot' else '',
        active_tx='class="active"' if info['active'] == 'active_tx' else '',
        active_rep='class="active"' if info['active'] == 'active_rep' else '',
        active_set='class="active"' if info['active'] == 'active_set' else '',
        active_pro='class="active"' if info['active'] == 'active_pro' else ''
    )
    with open(os.path.join(tpl_dir, filename), 'w', encoding='utf-8') as f:
        f.write(content)

print("Generated all 6 templates.")
