import hashlib
import datetime
from database import get_db_connection

class Block:
    def __init__(self, index, timestamp, voter_id, candidate_id, previous_hash, current_hash=None):
        self.index = index
        self.timestamp = timestamp
        self.voter_id = voter_id
        self.candidate_id = candidate_id
        self.previous_hash = previous_hash
        if current_hash:
            self.hash = current_hash
        else:
            self.hash = self.generate_hash()

    def generate_hash(self):
        text = str(self.index) + str(self.timestamp) + str(self.voter_id) + str(self.candidate_id) + str(self.previous_hash)
        return hashlib.sha256(text.encode()).hexdigest()
    
    def to_dict(self):
        return {
            'index': self.index,
            'timestamp': self.timestamp,
            'voter_id': self.voter_id,
            'candidate_id': self.candidate_id,
            'previous_hash': self.previous_hash,
            'hash': self.hash
        }

class Blockchain:
    def __init__(self):
        # We don't keep the chain in memory, we reconstruct it or append to DB
        pass

    def get_last_block(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM blocks ORDER BY block_index DESC LIMIT 1")
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return Block(row['block_index'], row['timestamp'], row['voter_id'], row['candidate_id'], row['previous_hash'], row['current_hash'])
        return None
    
    def create_genesis_block(self):
        if self.get_last_block() is None:
            # Create first block
            genesis_block = Block(0, str(datetime.datetime.now()), 0, 0, "0")
            self.save_block(genesis_block)

    def add_vote(self, voter_id, candidate_id):
        last_block = self.get_last_block()
        if not last_block:
            self.create_genesis_block()
            last_block = self.get_last_block()

        new_index = last_block.index + 1
        new_timestamp = str(datetime.datetime.now())
        new_block = Block(new_index, new_timestamp, voter_id, candidate_id, last_block.hash)
        
        # Save to DB
        self.save_block(new_block)
        return new_block

    def save_block(self, block):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO blocks (block_index, timestamp, voter_id, candidate_id, previous_hash, current_hash)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (block.index, block.timestamp, block.voter_id, block.candidate_id, block.previous_hash, block.hash))
        conn.commit()
        conn.close()

    def get_all_blocks(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM blocks ORDER BY block_index ASC")
        rows = cursor.fetchall()
        conn.close()
        
        blocks = []
        for row in rows:
            blocks.append(Block(row['block_index'], row['timestamp'], row['voter_id'], row['candidate_id'], row['previous_hash'], row['current_hash']))
        return blocks

    def is_chain_valid(self):
        blocks = self.get_all_blocks()
        for i in range(1, len(blocks)):
            current_block = blocks[i]
            previous_block = blocks[i-1]
            
            # Recalculate hash of current block
            if current_block.hash != current_block.generate_hash():
                return False
                
            # Check if previous hash matches
            if current_block.previous_hash != previous_block.hash:
                return False
                
        return True
