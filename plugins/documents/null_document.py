from pathlib import Path

from framework.base_classes import Document


class NullDocument(Document, document_type='null'):
    def __init__(self, document_type: str, config: dict):
        super().__init__(document_type, config)

    def load(self, path: str|Path):
        raise NotImplementedError("Operation not supported by NullDocument")
    def transaction(self):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def dump_words(self, page: int):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def parse_words(self, page: int):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def dump_lines(self, page: int):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def parse_lines(self, page: int):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def dump_paras(self, page: int):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def parse_paras(self, page: int):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def get_page_numbers(self):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def dump_pages(self):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def preprocess(self, chunk: str):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def get_file_meta(self):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def get_file_hash(self):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def store_document(self, document_name: str, mdata: str, fhash: str):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def chunk(self, segment: str):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def store_chunks(self, doc_id: int, chunks: list):
        raise NotImplementedError("Operation not supported by NullDocument")
        
    def store_and_embed_chunks(self, doc_id: int, chunks: list):
        raise NotImplementedError("Operation not supported by NullDocument")
        

