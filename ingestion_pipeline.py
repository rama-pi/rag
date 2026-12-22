import os, sys, json, json, re, subprocess
from pathlib import Path


from framework.helpers import discover, EXISTS
from framework.base_classes import Document


config = {
        "wanted_model": "gpt-oss:20b",
        "wanted_mode": "stream",
        "sparse_embedder": {
            "engine": "BM25",
            "parameters": {
                "k1": 1.2,
                "b": 0.75
                }
            },
        "dense_embedder": {
            "model_name": "nomic-embed-text",
            "dimensions": 768
            },
        "loader_type": "pdf",
        "preprocessor_type": "preprocess",
        "chunker_type": "recursive",
        "parser_type": "pdf",
        "storage_type": "sqlite",
        "storage_name": "rag_collection.db",
        "conversation_size": 10,
        "search_type": "re",
        "cosine_similarity_retrievers": [
            {
                "name": "enhanced_similarity_retriever",
                "type": "sparse"
                },
            {
                "name": "dense_similarity_retriever",
                "type": "dense"
                }
            ],
        "top_n": 5,
        "history_file": "history.json"
}

# Maintain ingestion results and statistics for each document
docs = []
# global stats
total_documents = 0

def load_config():
    global config
    try:
        with open("config.json", 'r') as cf:
            config = json.load(cf)
    except FileNotFoundError:
        with open("config.json", 'w') as cf:
            json.dump(config, cf, indent=4)
        print("""
              No configuration file found.
              Created config.json using default settings.
              Please review the file and run the program again.
              """)
        sys.exit(1)
    except Exception as e:
        print(f"Failed to load configuration: {e}")
        sys.exit(1)

# similar to llama_index.core::SimpleDirectoryReader
def ingest():

    global total_documents

    ingest_subfolder = "./ingestion_docs"
    # 1. Convert the folder path to a proper path object relative to project root
    base_path = Path(ingest_subfolder)
    if not base_path.exists():
        print(f"[Framework Warning] Ingest directory {ingest_subfolder} not found.")
        return

    # 3. Iterate over every entry in the directory
    for entry in os.listdir(base_path):
        doc_id = None
        total_words = 0
        total_lines = 0
        total_pages = 0
        total_paras = 0
        total_chunks = 0

        # Skip hidden files (like .DS_Store), private files (__init__.py), and directories
        if entry.startswith('.') or entry.startswith('__') or not entry.endswith('.pdf'):
            continue
        full_path = os.path.join(base_path, entry)
        if os.path.isfile(full_path):
            doc = Document.open(full_path, config)
            result = {
                    'id': None,
                    'name': full_path,
                    'status': 'processing',
                    'words': total_words,
                    'lines': total_lines,
                    'pages': total_pages,
                    'paras': total_paras,
                    'chunks': total_chunks,
                    }
            docs.append(result)

            big_para = ""
            
            try:
                with doc.transaction():
                    mdata = doc.get_file_meta()
                    mdata = json.dumps(mdata)
                    fhash  = doc.get_file_hash()
                    doc_id = doc.store_document(full_path, mdata, fhash)
                    if doc_id == EXISTS:
                        result['status'] = 'already_ingested'
                        continue
                    page_numbers = doc.get_page_numbers()
                    total_pages += len(page_numbers)
                    for page_number in page_numbers:
                        words = doc.parse_words(page=page_number)
                        total_words += len(words)
                        lines = doc.parse_lines(page=page_number)
                        total_lines += len(lines)
                        paras = doc.parse_paras(page=page_number)
                        total_paras += len(paras)
                        for para in paras:
                            para = re.sub(r"\.{3,}", " ", para)
                            big_para += para + "\n\n"
                    result['id'] = doc_id
                    result['status'] = 'ingested'
                    result['words'] = total_words
                    result['lines'] = total_lines
                    result['pages'] = total_pages
                    result['paras'] =  total_paras
                    result['chunks'] = total_chunks
                    chunks = doc.chunk(big_para)
                    total_chunks = len(chunks)
                    doc.store_and_embed_chunks(doc_id, chunks)
                # Outside the transaction, but inside try
                total_documents += 1
                result['id'] = doc_id
                result['status'] = 'ingested'
                result['words'] = total_words
                result['lines'] = total_lines
                result['pages'] = total_pages
                result['paras'] = total_paras
                result['chunks'] = total_chunks
            except Exception as e:
                result['status'] = 'ingestion failed'
                result['words'] = total_words
                result['lines'] = total_lines
                result['pages'] = total_pages
                result['paras'] = total_paras
                result['chunks'] = total_chunks

                cause = e.__cause__
                result['error'] = str(cause) if cause else str(e)
                print(f"Failed to ingest {full_path}: {result['error']}")
    
    # visualize ingestion
    with open("visualize_store.bash", "r") as f:
        sql_script = f.read()
    subprocess.run(
            ["sqlite3", "rag_collection.db"],
            input=sql_script,
            text=True
    )

# Main
#user / Composition Root / Main
def main():
    #discover plugins
    discover("plugins/models")
    discover("plugins/documents/")
    discover("plugins/loaders/")
    discover("plugins/parsers/")
    discover("plugins/preprocessors")
    discover("plugins/chunkers/")
    discover("plugins/embedders/")
    discover("plugins/storers/")
    discover("plugins/retrievers")

    load_config()

    ingest()
    print(f"{'_'*30} Ingestion Stats {'_'*30}")
    print(json.dumps(docs, indent=4))
    print(f"Newly ingested documents: {total_documents}\n")

if __name__ == "__main__":
    main()
