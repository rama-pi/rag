from abc import ABC, abstractmethod
from pathlib import Path

from typing import ClassVar, TYPE_CHECKING
if TYPE_CHECKING:
    from pdfplumber.display import PageImage


class Page():
    def __init__(self) -> None:
        self.page_number = 0
        self.width = 0
        self.height = 0
        self.rotation = 0

        self.chars: list[dict] = []
        self.words: list[dict] = []
        self.lines: dict[float, str] = {}
        self.paragraphs: list[str] = []
        self.text = ""
        self.chunks: list[str]  = []
        self.embeddings: list[list[float]] = []
        self.images: list["PageImage"] = []
        self.tables: list[list[list[str | None]]] = []
        self.annotations: list[dict] | None = []
        self.metadata: dict[str, object] = {}

class Model(ABC):
    registry: ClassVar[dict[str | None, type["Model"]]] = {}

    @abstractmethod
    def ask(self, messages):
        pass
    def __init_subclass__(cls, model_name=None, model_modes=None, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.model_name = model_name
        cls.model_modes = model_modes
        Model.registry[model_name] = cls

class Document(ABC):
    registry: ClassVar[dict[str | None, type["Document"]]] = {}

    def __init_subclass__(cls, document_type=None, **kwargs):
        # this runs earlier than __init__
        super().__init_subclass__(**kwargs)
        cls.document_type = document_type
        Document.registry[document_type] = cls

    def __init__(self, document_type: str, config: dict) -> None:
        self.loader = None
        self.parser = None
        self.chunker = None
        self.preprocessor = None
        self.embedders = {}
        self.retrievers = []
        self.pages: list[Page] = []
        self.config = config

        # Loader
        loader_type = config['loader_type']
        if Loader.registry.get(loader_type):
            self.loader = Loader.registry[loader_type](loader_type=loader_type)
        else:
            raise RuntimeError(
                    f"No loader plugin registered as {loader_type}"
                    )

        # Parser
        parser_type = config['parser_type']
        if Parser.registry.get(parser_type):
            self.parser = Parser.registry[parser_type](parser_type = parser_type)
        else:
            raise RuntimeError(
                    f"No parser plugin registered as {parser_type}"
                    )
        # preprocessor
        preprocessor_type = config["preprocessor_type"]
        if PreProcessor.registry.get(preprocessor_type):
            self.preprocessor = PreProcessor.registry[preprocessor_type](preprocessor_type=preprocessor_type)
        else:
            raise RuntimeError(
                    f"No preprocessor plugin registered as {preprocessor_type}"
                    )

        # Chunker
        chunker_type = config['chunker_type']
        if Chunker.registry.get(chunker_type):
            self.chunker = Chunker.registry[chunker_type](chunker_type=chunker_type)
        else:
            raise RuntimeError(
                    f"No chunker plugin registered as {chunker_type}"
                    )
        # Embedders
        engine = config["sparse_embedder"]["engine"]
        if Embedder.registry.get(engine):
            self.embedders[engine] = Embedder.registry[engine](engine)
        else:
            raise RuntimeError(
                    f"No embedder registered as {engine}"
                    )
        model_name = config["dense_embedder"]["model_name"]
        if Embedder.registry.get(model_name):
            self.embedders[model_name] = Embedder.registry[model_name](model_name)
        else:
            raise RuntimeError(
                    f"No embedder registered as {model_name}"
                    )
        # Storer
        storage_type = config['storage_type']
        if Storer.registry.get(storage_type):
            self.storer = Storer.registry[storage_type](storage_type=storage_type, db_collection=config['storage_name'])
        else:
            raise RuntimeError(
                    f"No storer plugin registered as {storage_type}"
                    )
        # Retrievers
        retrievers = config["cosine_similarity_retrievers"]
        for retriever in retrievers:
            if Retriever.registry.get(retriever['name']):
                self.retrievers.append({
                    'retriever':Retriever.registry[retriever['name']](retriever_name=retriever['name']),
                    'type':retriever['type']
                    })
            else:
                raise RuntimeError(
                        f"No retriever plugin registered as {retriever}"
                        )


    @classmethod
    def open(cls, path: str|Path|None, config: dict):

        """
            support of doc type None for access to api
        """
        if path is None:
            doc_type = "null"
        else:
            doc_type = Path(path).suffix.lower().lstrip(".")

        try:
            doc_cls = cls.registry[doc_type]
        except KeyError as e:
            raise RuntimeError(
                    f"No Document plugin registered for '{doc_type}'"
                    ) from e

        doc = doc_cls(document_type=doc_type, config=config)
        if path is not None:
            # load the document
            doc.load(path)

        return doc
    @abstractmethod
    def load(self, path: str|Path):
        pass

    @abstractmethod
    def transaction(self):
        pass

    @abstractmethod
    def dump_words(self, page: int):
        pass
    @abstractmethod
    def parse_words(self, page: int):
        pass
    @abstractmethod
    def dump_lines(self, page: int):
        pass
    @abstractmethod
    def parse_lines(self, page: int):
        pass
    @abstractmethod
    def dump_paras(self, page: int):
        pass
    @abstractmethod
    def parse_paras(self, page: int):
        pass
    @abstractmethod
    def get_page_numbers(self):
        pass
    @abstractmethod
    def dump_pages(self):
        pass

    @abstractmethod
    def preprocess(self, chunk: str):
        pass

    @abstractmethod
    def get_file_meta(self):
        pass
    @abstractmethod
    def get_file_hash(self):
        pass

    @abstractmethod
    def store_document(self, document_name: str, mdata: str, fhash: str):
        pass
    def get_document(self, doc_id : int):
        return self.storer.get_document(doc_id)
    @abstractmethod
    def chunk(self, segment: str):
        pass
    def store_chunks(self, doc_id: int, chunks: list):
        for chunk in chunks:
            self.storer.store_chunk(doc_id, chunk)
    def get_chunks(self, doc_id: int | None = None, chunk_id: int | None = None):
        return self.storer.get_chunks(doc_id, chunk_id)
    def get_chunks_with_vectors(self, doc_id: int | None = None):
        return self.storer.get_chunks_with_vectors(doc_id)
    def embed(self, chunk: str, model_name: str):
        return self.embedders[model_name].embed(chunk)
    def embed_chunks(self, chunks: list[str], model_name: str):
        return self.embedders[model_name].embed_chunks(chunks)

    def store_and_embed_chunks(self, doc_id: int, chunks: list):
        # store chunks, make embedding (dense) per chunk, store chunk's embedding
        # model name of the embedder
        model_name = self.config["dense_embedder"]["model_name"]
        for chunk in chunks:
            #skip empty chunk
            if not chunk.strip():
                continue
            #store chunk
            chunk_id = self.storer.store_chunk(doc_id, chunk)
            #create embedding
            embedding = self.embed(chunk, model_name)
            #store embedding
            self.storer.store_vector(chunk_id, embedding.embeddings[0])
    def retrieve(self, qchunk: str):
        # retrieve all chunks and their embeddings
        get_chunks_embeds = self.get_chunks_with_vectors()  # [ (chunk_id, doc_id, chunk, unpacked embedding), ... ]
        doc_chunks = [i[:3] for i in get_chunks_embeds]
        doc_embeds = [i[3] for i in get_chunks_embeds]

        # dense embed the qchunk
        model_name = self.config["dense_embedder"]["model_name"]
        qembed = self.embed(qchunk, model_name)['embeddings'][0]
        # call each type retriever, each returns a score against the query chunk
        # and get (<chunk_id>, {'doc_id': <doc_id>, 'chunk': <chunk>, 'score': <np.float64)}), ...
        for retriever in self.retrievers:
            if retriever['type'] == 'sparse':
                cs_ordered_score1 = retriever['retriever'].retrieve_sparse(qchunk, doc_chunks)
            if retriever['type'] == 'dense':
                cs_ordered_score2 = retriever['retriever'].retrieve_dense(qembed, doc_embeds, doc_chunks)


        # rrf 
        # collect chunk ids from each retriever
        k = self.config["rrf_smoothing_param"]

        chunk_ids1 = {i[0] for i in cs_ordered_score1}
        chunk_ids2 = {i[0] for i in cs_ordered_score2}
        chunks = set()
        for e in cs_ordered_score1:
            chunks.add((e[0],e[1]['doc_id']))
        for e in cs_ordered_score2:
            chunks.add((e[0],e[1]['doc_id']))

        rank_list = []
        #do rrf for chunks in both
        for cid in chunk_ids1 & chunk_ids2:
            r1 = next(e for e, i in enumerate(cs_ordered_score1, start=1) if i[0] == cid)
            r2 = next(e for e, i in enumerate(cs_ordered_score2, start=1) if i[0] == cid)
            # calculate rrf
            rrf = 1.0/(k+r1) + 1.0/(k+r2)
            rank_list.append(
                    {'cid': cid,
                     'rrf': rrf
                     }
                    )
        # do rrf for chunks in only one
        for cid in chunk_ids1-chunk_ids2:
            r1 = next(e for e, i in enumerate(cs_ordered_score1, start=1) if i[0] == cid)
            rrf = 1.0/(k+r1)
            rank_list.append(
                    {'cid': cid,
                     'rrf': rrf
                     }
                    )
        # do rrf for chunks in only one
        for cid in chunk_ids2-chunk_ids1:
            r2 = next(e for e, i in enumerate(cs_ordered_score2, start=1) if i[0] == cid)
            rrf = 1.0/(k+r2)
            rank_list.append(
                    {'cid': cid,
                     'rrf': rrf
                     }
                    )
        # add in doc id's
        chunk_map = {c[0]: c[1] for c in chunks}
        _ = [r.update({'doc_id': chunk_map[r['cid']]}) for r in rank_list if r['cid'] in chunk_map]
        # sort the rankings of the chunks
        rank_list = sorted(rank_list, key=lambda d: d['rrf'], reverse=True )
        return rank_list

class Loader(ABC):
    registry: ClassVar[dict[str | None, type["Loader"]]] = {}

    @abstractmethod
    def __init__(self, loader_type: str) -> None:
        pass

    @abstractmethod
    def load(self, file_path: str|Path):
        pass
    def __init_subclass__(cls, loader_type=None, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.loader_type = loader_type
        Loader.registry[loader_type] = cls

class Chunker(ABC):
    registry: ClassVar[dict[str | None, type["Chunker"]]] = {}

    @abstractmethod
    def __init__(self, chunker_type: str) -> None:
        pass

    @abstractmethod
    def chunk(self, segment: str):
        pass
    def __init_subclass__(cls, chunker_type=None, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.chunker_type = chunker_type
        Chunker.registry[chunker_type] = cls


class Parser(ABC):
    registry: ClassVar[dict[str | None, type["Parser"]]] = {}

    @abstractmethod
    def __init__(self, parser_type: str) -> None:
        pass

    @abstractmethod
    def parse_words(self, page: Page):
        pass
    @abstractmethod
    def dump_words(self, page: Page):
        pass
    @abstractmethod
    def parse_lines(self, page: Page):
        pass
    @abstractmethod
    def dump_lines(self, page: Page):
        pass
    @abstractmethod
    def parse_paras(self, page: Page):
        pass
    @abstractmethod
    def dump_paras(self, page: Page):
        pass
    @abstractmethod
    def dump_pages(self, pages: list[Page]):
        pass
    def __init_subclass__(cls, parser_type=None, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.parser_type = parser_type
        Parser.registry[parser_type] = cls

class PreProcessor(ABC):
    registry: ClassVar[dict[str | None, type["PreProcessor"]]] = {}

    @abstractmethod
    def __init__(self, preprocessor_type: str) -> None:
        pass


    @abstractmethod
    def preprocess(self, segment: str):
        pass
    def __init_subclass__(cls, preprocessor_type=None, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.preprocessor_type = preprocessor_type
        PreProcessor.registry[preprocessor_type] = cls

class Retriever(ABC):
    registry: ClassVar[dict[str | None, type["Retriever"]]] = {}

    @abstractmethod
    def __init__(self, retriever_name: str) -> None:
        pass


    def __init_subclass__(cls, retriever_name=None, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.retriever_name = retriever_name
        Retriever.registry[retriever_name] = cls
    def retrieve_conversation(self, past_q_a: str, curr_q: str):
        raise NotImplementedError("Conversation retrieval not supported")
    def retrieve_sparse(self, qchunk: str,
                        chunks: list[tuple[int, int, str]]):
        raise NotImplementedError("Sparse retrieval not supported")
    def retrieve_dense(self, qvector: list[float],
                       docvectors: list[tuple[float, ...]],
                       docchunks: list[tuple[int, int, str]]):
        raise NotImplementedError("Dense retrieval not supported")

class Embedder(ABC):
    registry: ClassVar[dict[str | None, type["Embedder"]]] = {}

    @abstractmethod
    def __init__(self, embed_model: str) -> None:
        pass

    def __init_subclass__(cls, embed_model=None, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.embed_model = embed_model
        Embedder.registry[embed_model] = cls

    def embed(self, chunk: str):
        raise NotImplementedError("Single-chunk embedding not supported")
    def embed_chunks(self, chunks: list[str]):
        raise NotImplementedError("Collection-level embedding not supported")


class Storer(ABC):
    registry: ClassVar[dict[str | None, type["Storer"]]] = {}

    @abstractmethod
    def __init__(self, storage_type: str, db_collection: str) -> None:
        pass


    @abstractmethod
    def store_document(self, document_name: str, metadata: str, file_content_hash: str):
        pass
    @abstractmethod
    def get_document(self, doc_id):
        pass
    @abstractmethod
    def store_chunk(self, doc_id: int, chunk: str) -> int:
        pass
    @abstractmethod
    def get_chunks(self, doc_id: int | None = None,
                   chunk_id: int | None = None):
        pass
    @abstractmethod
    def store_vector(self, chunk_id: int, vec: list) -> None:
        pass
    @abstractmethod
    def get_vector(self, chunk_id: int) -> tuple[float, ...]:
        pass
    @abstractmethod
    def get_vectors(self):
        pass
    @abstractmethod
    def get_chunks_with_vectors(self, doc_id: int | None = None):
        pass

    @abstractmethod
    def transaction(self):
        pass
    def __init_subclass__(cls, storage_type=None, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.storage_name = storage_type
        Storer.registry[storage_type] = cls

