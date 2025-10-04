import streamlit as st
import pandas as pd
import hashlib
import json
import os
import time
from blockchain_classes import Blockchain, Block

# Set up the Streamlit page configuration
st.set_page_config(
    page_title="Data Transformation Blockchain",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Helper Functions ---

def get_file_hash(file_uploader_object):
    """
    Calculates the SHA-256 hash of an uploaded file.
    """
    hasher = hashlib.sha256()
    file_uploader_object.seek(0)
    buf = file_uploader_object.read()
    hasher.update(buf)
    return hasher.hexdigest()

def get_deterministic_df_hash(df):
    """
    Generates a deterministic hash for a Pandas DataFrame.
    This ensures that the same data always results in the same hash.
    """
    # Sort the DataFrame to ensure consistent hashing
    df_dict = df.sort_values(by=list(df.columns)).to_dict(orient='records')
    df_string = json.dumps(df_dict, sort_keys=True)
    return hashlib.sha256(df_string.encode('utf-8')).hexdigest()

# --- Main Application ---

st.title("Data Transformation & Integrity with Blockchain")

st.markdown("""
<div style="text-align: center; margin-bottom: 20px;">
    <h2 style="color: #4A90E2;">Project Architecture Overview</h2>
    <p>This application uses a three-tiered architecture to ensure data integrity through blockchain technology.</p>
</div>
""", unsafe_allow_html=True)

st.header("1. Data Transformation and Blockchaining")

# Initialize the blockchain
blockchain = Blockchain()

# Sidebar for controls
st.sidebar.header("Transform Data")
transformation_type = st.sidebar.selectbox(
    "Select a transformation type:",
    ("Union", "Join", "Group By")
)

uploaded_files = st.sidebar.file_uploader(
    "Upload CSV files for transformation",
    type="csv",
    accept_multiple_files=True
)

if transformation_type == "Join":
    join_key = st.sidebar.text_input("Enter the common column name for joining:")

if transformation_type == "Group By":
    group_by_cols = st.sidebar.text_input("Enter column(s) to group by (comma-separated):")
    aggregation_cols = st.sidebar.text_input("Enter column(s) to aggregate (comma-separated):")
    aggregation_func = st.sidebar.selectbox(
        "Select aggregation function:",
        ("sum", "mean", "count")
    )

transform_button = st.sidebar.button("Transform and Add to Blockchain")

if transform_button and uploaded_files:
    data_frames = {}
    input_file_hashes = {}
    
    # Read files and calculate hashes
    for uploaded_file in uploaded_files:
        df = pd.read_csv(uploaded_file)
        data_frames[uploaded_file.name] = df
        input_file_hashes[uploaded_file.name] = get_file_hash(uploaded_file)

    st.success("Files uploaded and hashes calculated!")
    
    transformed_df = None
    transformation_metadata = {
        "type": transformation_type,
        "input_files": list(data_frames.keys()),
        "input_file_hashes": input_file_hashes
    }

    try:
        if transformation_type == "Union":
            if len(data_frames) < 2:
                st.error("Please upload at least two files for a Union operation.")
            else:
                transformed_df = pd.concat(data_frames.values(), ignore_index=True)

        elif transformation_type == "Join":
            if len(data_frames) != 2:
                st.error("Please upload exactly two files for a Join operation.")
            elif not join_key:
                st.error("Please enter a join key.")
            else:
                dfs_list = list(data_frames.values())
                transformed_df = pd.merge(dfs_list[0], dfs_list[1], on=join_key)
                transformation_metadata["join_key"] = join_key

        elif transformation_type == "Group By":
            if not group_by_cols:
                st.error("Please enter at least one column to group by.")
            else:
                group_by_list = [col.strip() for col in group_by_cols.split(',')]
                agg_list = [col.strip() for col in aggregation_cols.split(',')] if aggregation_cols else []
                agg_dict = {col: aggregation_func for col in agg_list}
                transformed_df = pd.DataFrame(data_frames[uploaded_files[0].name].groupby(group_by_list).agg(agg_dict))
                transformation_metadata["group_by_columns"] = group_by_list
                transformation_metadata["aggregation_columns"] = agg_list
                transformation_metadata["aggregation_function"] = aggregation_func
        
        if transformed_df is not None:
            output_dataset_hash = get_deterministic_df_hash(transformed_df)
            transformation_metadata["output_dataset_hash"] = output_dataset_hash
            
            # Create and add a new block to the blockchain
            new_block = Block(
                index=len(blockchain.chain),
                data=transformation_metadata,
                previous_hash=blockchain.latest_block.hash
            )
            blockchain.add_block(new_block)
            
            st.subheader("Transformed Data")
            st.dataframe(transformed_df)
            
            st.subheader("New Block Details")
            st.json(new_block.data)
            
            st.success("Transformation completed and recorded on the blockchain!")
            
    except Exception as e:
        st.error(f"An error occurred during transformation: {e}")

st.header("2. Data Validation")

validation_file = st.file_uploader("Upload a file to validate against the blockchain:", type=["csv"])
ledger_options = [f"Block #{block['index']} - {block['data']['type']} ({block['timestamp']})" for block in blockchain.get_ledger() if 'type' in block['data']]
selected_block_option = st.selectbox("Select a block from the ledger:", options=["-- Select a Block --"] + ledger_options)

if st.button("Validate Hash") and validation_file and selected_block_option != "-- Select a Block --":
    # Find the selected block's index
    selected_index = int(selected_block_option.split(" - ")[0].replace("Block #", ""))
    
    # Get the hashes to compare against from the selected block
    block_data = blockchain.chain[selected_index].data
    
    # Calculate the hash of the uploaded file
    uploaded_file_hash = get_file_hash(validation_file)
    
    st.subheader("Validation Result")
    is_match = False
    
    # Validation logic
    if uploaded_file_hash in block_data.get("input_file_hashes", {}).values():
        st.success("The uploaded file's hash matches an input file hash in this block!")
        st.write(f"Hash in block: `{uploaded_file_hash}`")
        st.write("This confirms the integrity of one of the original source files.")
        is_match = True
    elif uploaded_file_hash == block_data.get("output_dataset_hash"):
        st.success("The uploaded file's hash matches the output dataset hash in this block!")
        st.write(f"Hash in block: `{uploaded_file_hash}`")
        st.write("This confirms the integrity of the transformed dataset.")
        is_match = True
    
    if not is_match:
        st.error("The uploaded file's hash does not match any hash in the selected block.")
        st.write(f"Uploaded file hash: `{uploaded_file_hash}`")
        st.write("Please check the ledger for the correct hashes.")

st.header("3. Blockchain Ledger")
st.markdown("This is the immutable ledger of all transformations.")

if st.button("Refresh Ledger"):
    st.rerun()

st.json(blockchain.get_ledger())

if not blockchain.is_valid():
    st.error("The blockchain is currently invalid. Data integrity may be compromised.")
