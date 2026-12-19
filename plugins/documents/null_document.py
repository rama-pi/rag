from pathlib import Path

from framework.base_classes import Document


class NullDocument(Document, document_type='null'):
    def __init__(self, document_type: str, config: dict):
        super().__init__(config)

    def load(self, path: str|Path):
        raise NotImplementedError("Operation not supported by NullDocument")
    def transaction(self):
        pass
    def dump_words(self, page: int):
        pass
    def parse_words(self, page: int):
        pass
    def dump_lines(self, page: int):
        pass
    def parse_lines(self, page: int):
        pass
    def dump_paras(self, page: int):
        pass
    def parse_paras(self, page: int):
        pass
    def get_page_numbers(self):
        pass
    def dump_pages(self):
        pass
    def preprocess(self, chunk: str):
        pass
    def get_file_meta(self):
        pass
    def get_file_hash(self):
        pass
    def store_document(self, document_name: str, mdata: str, fhash: str):
        pass
    def chunk(self, segment: str):
        pass
    def store_chunks(self, doc_id: int, chunks: list):
        pass
    def store_and_embed_chunks(self, doc_id: int, chunks: list):
        pass

