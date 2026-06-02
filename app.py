import os
import uuid
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_bcrypt import Bcrypt
from database import get_db_connection
from blockchain import Blockchain

app = Flask(__name__)
app.secret_key = 'super_secret_voting_key_change_in_prod'

UPLOAD_FOLDER = os.path.join('static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

bcrypt = Bcrypt(app)
blockchain = Blockchain()

# Make sure genesis block exists
blockchain.create_genesis_block()

@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Stats
    cursor.execute("SELECT COUNT(*) as total_voters FROM voters WHERE is_admin = 0")
    total_voters = cursor.fetchone()['total_voters']
    
    cursor.execute("SELECT COUNT(*) as voted_count FROM voters WHERE is_admin = 0 AND has_voted = 1")
    voted_count = cursor.fetchone()['voted_count']
    
    turnout = round((voted_count / total_voters * 100) if total_voters > 0 else 0, 2)
    
    # 2. Candidates (Only Approved)
    cursor.execute("SELECT * FROM candidates WHERE status = 'approved'")
    candidates_raw = cursor.fetchall()
    
    cursor.execute("SELECT candidate_id, COUNT(*) as vote_count FROM blocks WHERE candidate_id != 0 GROUP BY candidate_id")
    votes = cursor.fetchall()
    
    total_votes = sum([v['vote_count'] for v in votes]) if votes else 0
    candidates = []
    for cand in candidates_raw:
        count = 0
        for v in votes:
            if v['candidate_id'] == cand['candidate_id']:
                count = v['vote_count']
                break
        percentage = round((count / total_votes * 100) if total_votes > 0 else 0, 1)
        candidates.append({
            'candidate_id': cand['candidate_id'],
            'candidate_name': cand['candidate_name'],
            'party_name': cand['party_name'],
            'votes': count,
            'percentage': percentage
        })
    
    # Sort candidates by vote count for "Top Candidates"
    candidates = sorted(candidates, key=lambda x: x['votes'], reverse=True)
    
    # 3. Recent Blocks
    cursor.execute("SELECT * FROM blocks ORDER BY block_index DESC LIMIT 4")
    recent_blocks_raw = cursor.fetchall()
    total_blocks_created = blockchain.get_last_block().index if blockchain.get_last_block() else 0
    
    recent_blocks = []
    import datetime
    now = datetime.datetime.now()
    for b in recent_blocks_raw:
        # Calculate minutes ago
        try:
            b_time = datetime.datetime.strptime(b['timestamp'], '%Y-%m-%d %H:%M:%S.%f')
        except:
            b_time = now # Fallback
        diff = now - b_time
        mins_ago = int(diff.total_seconds() / 60)
        
        recent_blocks.append({
            'index': b['block_index'],
            'hash': b['current_hash'],
            'time_ago': f"{mins_ago} mins ago" if mins_ago > 0 else "Just now"
        })
        
    is_secure = blockchain.is_chain_valid()
    conn.close()
    
    return render_template('index.html', 
                           total_voters=total_voters, 
                           voted_count=voted_count, 
                           turnout=turnout, 
                           candidates=candidates, 
                           total_votes=total_votes,
                           recent_blocks=recent_blocks,
                           total_blocks=total_blocks_created,
                           is_secure=is_secure)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        
        is_admin = 1 if request.form.get('is_admin') else 0
        
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO voters (name, email, password, is_admin) VALUES (?, ?, ?, ?)", (name, email, hashed_password, is_admin))
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            flash('Email already registered.', 'danger')
        finally:
            conn.close()
            
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM voters WHERE email = ?", (email,))
        user = cursor.fetchone()
        conn.close()
        
        if user and bcrypt.check_password_hash(user['password'], password):
            # Simulated OTP
            print(f"*** SIMULATED OTP FOR {email}: 123456 ***")
            
            # For simplicity, bypassing OTP entry page in this MVP, logging directly in
            # In a real app, we'd redirect to an OTP verification route here
            
            session['user_id'] = user['voter_id']
            session['name'] = user['name']
            session['is_admin'] = user['is_admin']
            session['has_voted'] = user['has_voted']
            
            if user['is_admin']:
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/admin_voters')
def admin_voters():
    if not session.get('is_admin'):
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT voter_id, name, email, has_voted FROM voters WHERE is_admin = 0")
    voters = cursor.fetchall()
    
    cursor.execute("SELECT COUNT(*) as count FROM voters WHERE is_admin = 0")
    total_voters = cursor.fetchone()['count']
    
    cursor.execute("SELECT COUNT(*) as count FROM voters WHERE is_admin = 0 AND has_voted = 1")
    voted_count = cursor.fetchone()['count']
    
    conn.close()
    return render_template('admin_voters.html', voters=voters, total_voters=total_voters, voted_count=voted_count, is_secure=blockchain.is_chain_valid())

@app.route('/apply_candidate', methods=['GET', 'POST'])
def apply_candidate():
    if 'user_id' not in session or session.get('is_admin'):
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        name = request.form['name']
        party = request.form['party']
        age = request.form['age']
        bio = request.form['bio']
        
        photo = request.files.get('photo')
        manifesto = request.files.get('manifesto')
        id_proof = request.files.get('id_proof')
        
        photo_url = None
        manifesto_url = None
        id_proof_url = None
        
        # Helper to save files
        def save_upload(file_obj, subfolder):
            if file_obj and allowed_file(file_obj.filename):
                ext = file_obj.filename.rsplit('.', 1)[1].lower()
                filename = f"{uuid.uuid4().hex}.{ext}"
                path = os.path.join(app.config['UPLOAD_FOLDER'], subfolder, filename)
                file_obj.save(path)
                return f"uploads/{subfolder}/{filename}"
            return None

        photo_url = save_upload(photo, 'photos')
        manifesto_url = save_upload(manifesto, 'manifestos')
        id_proof_url = save_upload(id_proof, 'id_proofs')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if already applied
        cursor.execute("SELECT * FROM candidates WHERE voter_id = ?", (session['user_id'],))
        if cursor.fetchone():
            flash('You have already submitted an application.', 'danger')
            conn.close()
            return redirect(url_for('dashboard'))
            
        cursor.execute('''
            INSERT INTO candidates (voter_id, candidate_name, party_name, age, bio, photo_url, manifesto_url, id_proof_url, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending')
        ''', (session['user_id'], name, party, age, bio, photo_url, manifesto_url, id_proof_url))
        conn.commit()
        conn.close()
        
        flash('Your candidate application has been submitted successfully! Please wait for Admin approval.', 'success')
        return redirect(url_for('dashboard'))
        
    return render_template('apply_candidate.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session or session.get('is_admin'):
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Candidates and Voting Stats (Mocked for Presentation as requested)
    total_candidates = 6
    total_voters = 2458
    voted_count = 932
    total_votes = 932
    
    candidates = [
        {
            'candidate_id': 1,
            'candidate_name': 'Vivek Singh',
            'party_name': 'Unity Party',
            'photo_url': 'uploads/photos/vivek.png',
            'votes': 402,
            'percentage': 43.1
        },
        {
            'candidate_id': 2,
            'candidate_name': 'Priyanshu Singh',
            'party_name': 'Future Party',
            'photo_url': 'uploads/photos/priyanshu.png',
            'votes': 326,
            'percentage': 34.9
        },
        {
            'candidate_id': 3,
            'candidate_name': 'Astha kumari',
            'party_name': 'People Power',
            'photo_url': 'uploads/photos/astha.png',
            'votes': 154,
            'percentage': 16.5
        },
        {
            'candidate_id': 4,
            'candidate_name': 'Prayash Singh',
            'party_name': 'New India Party',
            'photo_url': 'uploads/photos/prayash.png',
            'votes': 50,
            'percentage': 5.4
        }
    ]
    
    # Session update (mocked slightly just to avoid DB calls for this exact block)
    cursor.execute("SELECT has_voted FROM voters WHERE voter_id = ?", (session['user_id'],))
    user = cursor.fetchone()
    if user is None:
        session.clear()
        conn.close()
        flash('Your session expired or account was removed. Please log in again.', 'warning')
        return redirect(url_for('login'))
        
    session['has_voted'] = user['has_voted']
    
    # Recent blocks
    cursor.execute("SELECT * FROM blocks ORDER BY block_index DESC LIMIT 4")
    recent_blocks_raw = cursor.fetchall()
    
    recent_blocks = []
    import datetime
    now = datetime.datetime.now()
    for b in recent_blocks_raw:
        try:
            b_time = datetime.datetime.strptime(b['timestamp'], '%Y-%m-%d %H:%M:%S.%f')
        except:
            b_time = now
        diff = now - b_time
        mins_ago = int(diff.total_seconds() / 60)
        recent_blocks.append({
            'index': b['block_index'],
            'hash': b['current_hash'],
            'time_ago': f"{mins_ago} mins ago" if mins_ago > 0 else "Just now"
        })
        
    # Mock recent activity for dashboard visual appeal (Matching presentation)
    recent_activity = [
        {"icon": "🌟", "title": "Vote Cast Successfully", "desc": "User vote recorded.", "time": "2 mins ago", "color": "#4F46E5"},
        {"icon": "👤+", "title": "New Candidate Added", "desc": "Admin new candidate add karta hai.", "time": "10 mins ago", "color": "#10B981"},
        {"icon": "🛡️", "title": "Blockchain Block Created", "desc": "New block blockchain me add hua.", "time": "12 mins ago", "color": "#8B5CF6"},
        {"icon": "👤", "title": "Voter Registered", "desc": "New user registration.", "time": "20 mins ago", "color": "#F59E0B"}
    ]
    
    conn.close()
    
    is_secure = blockchain.is_chain_valid()
    
    return render_template('dashboard.html', 
                           candidates=candidates, 
                           total_votes=total_votes,
                           total_candidates=total_candidates,
                           total_voters=total_voters,
                           voted_count=voted_count,
                           recent_blocks=recent_blocks,
                           recent_activity=recent_activity,
                           is_secure=is_secure)

@app.route('/vote/<int:candidate_id>', methods=['POST'])
def vote(candidate_id):
    if 'user_id' not in session or session.get('is_admin'):
        return redirect(url_for('login'))
        
    voter_id = session['user_id']
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT has_voted FROM voters WHERE voter_id = ?", (voter_id,))
    user = cursor.fetchone()
    
    if user['has_voted']:
        flash('You have already cast your vote!', 'danger')
        conn.close()
        return redirect(url_for('dashboard'))
        
    # Cast vote (add to blockchain)
    new_block = blockchain.add_vote(voter_id, candidate_id)
    
    # Update user status
    cursor.execute("UPDATE voters SET has_voted = 1 WHERE voter_id = ?", (voter_id,))
    conn.commit()
    conn.close()
    
    session['has_voted'] = 1
    # Using pipe to send the receipt hash
    flash(f'Your vote has been securely cast and recorded on the blockchain!|{new_block.hash}|{new_block.timestamp}', 'success')
    return redirect(url_for('dashboard'))

@app.route('/admin_dashboard', methods=['GET'])
def admin_dashboard():
    if not session.get('is_admin'):
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get approved candidates
    cursor.execute("SELECT * FROM candidates WHERE status = 'approved'")
    candidates_raw = cursor.fetchall()
    
    # Calculate vote counts for candidates
    cursor.execute("SELECT candidate_id, COUNT(*) as vote_count FROM blocks WHERE candidate_id != 0 GROUP BY candidate_id")
    votes = cursor.fetchall()
    
    total_votes = sum([v['vote_count'] for v in votes]) if votes else 0
    candidates = []
    for cand in candidates_raw:
        count = 0
        for v in votes:
            if v['candidate_id'] == cand['candidate_id']:
                count = v['vote_count']
                break
        percentage = round((count / total_votes * 100) if total_votes > 0 else 0, 1)
        candidates.append({
            'candidate_id': cand['candidate_id'],
            'candidate_name': cand['candidate_name'],
            'party_name': cand['party_name'],
            'photo_url': cand['photo_url'],
            'votes': count,
            'percentage': percentage
        })
    candidates = sorted(candidates, key=lambda x: x['votes'], reverse=True)
    
    # Get pending candidates
    cursor.execute("SELECT * FROM candidates WHERE status = 'pending'")
    pending_candidates = cursor.fetchall()
    
    # Calculate stats
    cursor.execute("SELECT COUNT(*) as total_voters FROM voters WHERE is_admin = 0")
    total_voters = cursor.fetchone()['total_voters']
    
    cursor.execute("SELECT COUNT(*) as voted_count FROM voters WHERE is_admin = 0 AND has_voted = 1")
    voted_count = cursor.fetchone()['voted_count']
    
    turnout = round((voted_count / total_voters * 100) if total_voters > 0 else 0, 1)
    
    # Get recent blocks
    cursor.execute("SELECT * FROM blocks ORDER BY block_index DESC LIMIT 4")
    recent_blocks_raw = cursor.fetchall()
    total_blocks_created = blockchain.get_last_block().index if blockchain.get_last_block() else 0
    
    recent_blocks = []
    import datetime
    now = datetime.datetime.now()
    for b in recent_blocks_raw:
        try:
            b_time = datetime.datetime.strptime(b['timestamp'], '%Y-%m-%d %H:%M:%S.%f')
        except:
            b_time = now
        diff = now - b_time
        mins_ago = int(diff.total_seconds() / 60)
        recent_blocks.append({
            'index': b['block_index'],
            'hash': b['current_hash'],
            'time_ago': f"{mins_ago} mins ago" if mins_ago > 0 else "Just now"
        })
    
    is_secure = blockchain.is_chain_valid()
    conn.close()
    
    return render_template('admin_dashboard.html', 
                           candidates=candidates, 
                           pending_candidates=pending_candidates,
                           total_voters=total_voters, 
                           voted_count=voted_count, 
                           turnout=turnout, 
                           is_secure=is_secure,
                           total_votes=total_votes,
                           recent_blocks=recent_blocks,
                           total_blocks=total_blocks_created)

@app.route('/admin/approve/<int:candidate_id>')
def approve_candidate(candidate_id):
    if not session.get('is_admin'): return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE candidates SET status = 'approved' WHERE candidate_id = ?", (candidate_id,))
    conn.commit()
    conn.close()
    flash('Candidate Approved successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reject/<int:candidate_id>')
def reject_candidate(candidate_id):
    if not session.get('is_admin'): return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE candidates SET status = 'rejected' WHERE candidate_id = ?", (candidate_id,))
    conn.commit()
    conn.close()
    flash('Candidate Rejected.', 'danger')
    return redirect(url_for('admin_dashboard'))

@app.route('/results')
def results():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM candidates WHERE status = 'approved'")
    candidates_raw = cursor.fetchall()
    
    cursor.execute("SELECT candidate_id, COUNT(*) as vote_count FROM blocks WHERE candidate_id != 0 GROUP BY candidate_id")
    votes = cursor.fetchall()
    
    # Check blockchain validity
    is_valid = blockchain.is_chain_valid()
    
    conn.close()
    
    results_data = []
    for cand in candidates_raw:
        count = 0
        for v in votes:
            if v['candidate_id'] == cand['candidate_id']:
                count = v['vote_count']
                break
        results_data.append({
            'name': cand['candidate_name'],
            'party': cand['party_name'],
            'votes': count
        })
        
    return render_template('results.html', results=results_data, is_valid=is_valid)

@app.route('/blockchain')
def view_blockchain():
    blocks = blockchain.get_all_blocks()
    is_valid = blockchain.is_chain_valid()
    return render_template('blockchain.html', blocks=blocks, is_valid=is_valid)

@app.route('/candidates_list')
def candidates_list():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    candidates = [
        {'candidate_name': 'Vivek Singh', 'party_name': 'Unity Party', 'photo_url': 'uploads/photos/vivek.png', 'votes': 402, 'percentage': 43.1, 'manifesto': 'Focusing on healthcare and technological advancement for a modern city.'},
        {'candidate_name': 'Priyanshu Singh', 'party_name': 'Future Party', 'photo_url': 'uploads/photos/priyanshu.png', 'votes': 326, 'percentage': 34.9, 'manifesto': 'Empowering youth through education and job creation.'},
        {'candidate_name': 'Astha kumari', 'party_name': 'People Power', 'photo_url': 'uploads/photos/astha.png', 'votes': 154, 'percentage': 16.5, 'manifesto': 'Women empowerment and safety initiatives across all sectors.'},
        {'candidate_name': 'Prayash Singh', 'party_name': 'New India Party', 'photo_url': 'uploads/photos/prayash.png', 'votes': 50, 'percentage': 5.4, 'manifesto': 'Infrastructure development and sustainable green energy solutions.'}
    ]
    return render_template('candidates.html', candidates=candidates)

@app.route('/voters_list', methods=['GET', 'POST'])
def voters_list():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        if name and email and password:
            hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
            try:
                cursor.execute("INSERT INTO voters (name, email, password) VALUES (?, ?, ?)", (name, email, hashed_password))
                conn.commit()
                flash('Voter added successfully!', 'success')
            except Exception as e:
                flash('Error adding voter (Email might already exist).', 'danger')
        return redirect(url_for('voters_list'))
        
    cursor.execute("SELECT * FROM voters WHERE is_admin = 0 ORDER BY voter_id DESC")
    real_voters = cursor.fetchall()
    conn.close()
    
    voters = []
    # Real voters from DB
    for rv in real_voters:
        voters.append({
            'voter_id': f"VOT{10000+rv['voter_id']}",
            'name': rv['name'],
            'reg_date': 'Just Now',
            'status': 'Voted' if rv['has_voted'] else 'Pending'
        })
    
    # Mock data for presentation
    import random
    random.seed(42) # Consistent mock data
    first_names = ['Aarav', 'Vihaan', 'Aditya', 'Sai', 'Arjun', 'Ananya', 'Diya', 'Kavya', 'Ishita', 'Riya']
    last_names = ['Sharma', 'Verma', 'Gupta', 'Singh', 'Patel', 'Kumar', 'Reddy', 'Das', 'Roy', 'Joshi']
    
    deleted_mocks = session.get('deleted_mocks', [])
    
    for i in range(1, 46):
        v_id = f"VOT{20000+i}"
        if v_id in deleted_mocks:
            continue
            
        voters.append({
            'voter_id': v_id,
            'name': f"{random.choice(first_names)} {random.choice(last_names)}",
            'reg_date': f"2026-05-{random.randint(10, 30)}",
            'status': random.choice(['Voted', 'Pending', 'Voted', 'Voted'])
        })
        
    return render_template('voters.html', voters=voters)

@app.route('/delete_voter/<voter_id>', methods=['POST'])
def delete_voter(voter_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    if voter_id.startswith('VOT100'): # Real DB voter
        try:
            real_id = int(voter_id[3:]) - 10000
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM voters WHERE voter_id = ?", (real_id,))
            conn.commit()
            conn.close()
            flash(f'Voter {voter_id} has been permanently removed.', 'success')
        except Exception as e:
            flash('Error removing voter.', 'danger')
            
    elif voter_id.startswith('VOT200'): # Mock voter
        if 'deleted_mocks' not in session:
            session['deleted_mocks'] = []
        
        deleted = session['deleted_mocks']
        if voter_id not in deleted:
            deleted.append(voter_id)
            # Re-assign to session so it saves properly
            session['deleted_mocks'] = deleted
            
        flash(f'Voter {voter_id} has been removed.', 'success')
        
    return redirect(url_for('voters_list'))

@app.route('/transactions')
def transactions():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    blocks = blockchain.get_all_blocks()
    blocks = sorted(blocks, key=lambda x: x.index, reverse=True)
    return render_template('transactions.html', blocks=blocks)

@app.route('/reports')
def reports():
    if 'user_id' not in session: return redirect(url_for('login'))
    return render_template('reports.html')

@app.route('/settings_page')
def settings_page():
    if 'user_id' not in session: return redirect(url_for('login'))
    return render_template('settings.html')

@app.route('/update_settings', methods=['POST'])
def update_settings():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    # In a real app, you would process the theme, 2FA toggles, etc.
    flash('System settings and security preferences updated successfully!', 'success')
    return redirect(url_for('settings_page'))

@app.route('/profile_page')
def profile_page():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    user_info = {
        'name': session.get('name'),
        'voter_id': session.get('user_id'),
        'has_voted': session.get('has_voted', False),
        'status': 'Verified Identity'
    }
    return render_template('profile.html', user=user_info)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
