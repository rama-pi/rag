from pathlib import Path
import struct

from framework.base_classes import Document
from framework.base_classes import Loader
from framework.base_classes import Parser
from framework.base_classes import Chunker
from framework.base_classes import Embedder
from framework.base_classes import Storer


class PdfDocument(Document, document_type='pdf'):
    def __init__(self, document_type: str, config: dict):
        super().__init__(config)

    def load(self, path: str|Path):
        self.pages, self.hash, self.metadata = self.loader.load(path)
    def get_file_hash(self):
        return self.hash
    def get_file_meta(self):
        return self.metadata

    def dump_words(self, page: int):
        self.parser.dump_words(self.pages[page-1])
    def parse_words(self, page: int):
        return self.parser.parse_words(self.pages[page-1])
    def dump_lines(self, page: int):
        self.parser.dump_lines(self.pages[page-1])
    def parse_lines(self, page: int):
        return self.parser.parse_lines(self.pages[page-1])
    def dump_paras(self, page: int):
        self.parser.dump_paras(self.pages[page-1])
    def parse_paras(self, page: int):
        # cast arg page # into index into pages[]i
        # assume sequential page #'s by pdf loader
        return self.parser.parse_paras(self.pages[page-1])
    def get_page_numbers(self):
        return [page.page_number for page in self.pages]
    def dump_pages(self):
        self.parser.dump_pages(self.pages-1)


    def preprocess(self, chunk: str):
        return self.preprocessor.preprocess(chunk)

    def transaction(self):
        return self.storer.transaction()

    def store_document(self, document_name: str, mdata: str, fhash: str):
        return self.storer.store_document(document_name, mdata, fhash)
    def get_document(self, doc_id : int):
        return super().get_document(doc_id)
    def chunk(self, segment: str):
        return self.chunker.chunk(segment)
    def store_chunks(self, doc_id: int, chunks: list):
        return super().store_chunks(doc_id, chunks)
    def get_chunks(self, doc_id: int | None = None, chunk_id: int | None = None):
        return super().get_chunks(doc_id, chunk_id)
    def get_chunks_with_vectors(self, doc_id: int | None = None):
        return super().get_chunks_with_vectors(doc_id)
    def embed(self, chunk: list):
        embeddings = {} # key = embed model value = embedding/s
        for name,embedder in self.embedders.items():
            embeddings[name] = embedder.embed(chunks)
        return embeddings


    def store_and_embed_chunks(self, doc_id: int, chunks: list):
        return super().store_and_embed_chunks(doc_id, chunks)
    def retrieve(self, qchunk: str, top_n: int):
        return super().retrieve(qchunk, top_n)
