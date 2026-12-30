

from framework.base_classes import Retriever
from framework.helpers import cosine_similarity

class DenseSimilarityRetriever(Retriever, retriever_name="dense_similarity_retriever"):
    def __init__(self, retriever_name):
        self.name = retriever_name
    def retrieve_dense(self, qvector: list[float],
                       docvectors: list[tuple[float, ...]],
                       docchunks: list[tuple[int, int, str]]):
        d = {}
        for vec, (chunk_id, doc_id, chunk) in zip(docvectors, docchunks, strict=True):
            cos_sim = cosine_similarity(qvector, vec)
            d[chunk_id] = {
                    "doc_id": doc_id,
                    "chunk": chunk,
                    "score": cos_sim
                    }
        ranked_results = sorted(
                d.items(), key=lambda item: item[1]['score'], reverse=True
        )

        return ranked_results


