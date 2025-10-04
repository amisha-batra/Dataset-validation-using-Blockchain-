import hashlib
import json
import time
from diskcache import Cache

class Block:
    """
    Represents a single block in the blockchain.

    Each block contains:
    - index: The position of the block in the chain.
    - timestamp: The time of block creation.
    - data: A dictionary containing details of the data transformation.
    - previous_hash: The hash of the previous block in the chain.
    - nonce: A number used for the proof-of-work algorithm.
    - hash: The unique hash of the current block.
    """
    def __init__(self, index, data, previous_hash):
        self.index = index
        self.timestamp = time.time()
        self.data = data
        self.previous_hash = previous_hash
        self.nonce = 0
        self.hash = self.calculate_hash()

    def calculate_hash(self):
        """
        Calculates the SHA-256 hash of the block's contents.
        This function is deterministic, ensuring the same input always
        produces the same hash.
        """
        # Ensure data is sorted to maintain a consistent hash
        block_string = json.dumps(
            {
                "index": self.index,
                "timestamp": self.timestamp,
                "data": self.data,
                "previous_hash": self.previous_hash,
                "nonce": self.nonce
            },
            sort_keys=True
        ).encode('utf-8')
        return hashlib.sha256(block_string).hexdigest()


class Blockchain:
    """
    Manages the chain of blocks, including mining and validation.
    The blockchain is persisted to disk using diskcache.
    """
    def __init__(self, cache_file='blockchain_cache'):
        # Initialize a cache to save the blockchain to disk
        self.cache = Cache(cache_file)
        self.chain = self.cache.get('chain', [])
        self.difficulty = 4 # Number of leading zeros required for a valid hash

        # Create the genesis block if the chain is empty
        if not self.chain:
            self.create_genesis_block()
            self.save_to_disk()

    def create_genesis_block(self):
        """
        Creates the very first block in the blockchain (the genesis block).
        """
        genesis_block = Block(0, {"note": "Genesis Block"}, "0")
        self.chain.append(genesis_block)
        print("Genesis block created.")

    @property
    def latest_block(self):
        """
        Returns the last block in the chain.
        """
        return self.chain[-1]

    def add_block(self, new_block):
        """
        Adds a new, valid block to the chain.
        This method mines the block before appending it.
        """
        new_block.previous_hash = self.latest_block.hash
        self.mine_block(new_block)
        self.chain.append(new_block)
        self.save_to_disk()
        print(f"Block #{new_block.index} added to the blockchain.")

    def mine_block(self, block):
        """
        Performs the proof-of-work algorithm to find a valid nonce.
        """
        target = "0" * self.difficulty
        while not block.hash.startswith(target):
            block.nonce += 1
            block.hash = block.calculate_hash()

    def is_valid(self):
        """
        Validates the integrity of the entire blockchain by checking
        the hash of each block and the previous hash links.
        """
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i-1]

            # Check if the current block's hash is correct
            if current_block.hash != current_block.calculate_hash():
                print(f"Block #{i} has an invalid hash.")
                return False

            # Check if the previous hash link is correct
            if current_block.previous_hash != previous_block.hash:
                print(f"Block #{i} has an invalid previous hash link.")
                return False
        return True

    def save_to_disk(self):
        """
        Saves the current state of the blockchain to the disk cache.
        """
        self.cache.set('chain', self.chain)
        print("Blockchain saved to disk.")

    def get_ledger(self):
        """
        Returns a list of dictionaries representing the blockchain ledger.
        This is useful for displaying the ledger in the UI.
        """
        ledger = []
        for block in self.chain:
            ledger.append({
                "index": block.index,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(block.timestamp)),
                "data": block.data,
                "previous_hash": block.previous_hash,
                "hash": block.hash,
                "nonce": block.nonce
            })
        return ledger
