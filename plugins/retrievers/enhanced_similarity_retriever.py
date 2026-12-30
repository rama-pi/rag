from framework.base_classes import Retriever
from framework.helpers import calculate_enhanced_similarity

class EnhancedSimilarityRetriever(Retriever, retriever_name="enhanced_similarity_retriever"):
    """
     sparse retriever, which uses vocabulary-frequency vectors and cosine similarity.
    """
    def __init__(self, retriever_name):
        self.name = retriever_name
    def retrieve_sparse(self, qchunk: str, chunks: list[tuple[int, int, str]]):
        """
        Rank all document chunks against the query using
        vocabulary-frequency vectors and cosine similarity.
        Return results in descending order of similarity.
        """
        d = {}
        # get cosine for each pair
        for (chunk_id, doc_id, chunk) in chunks:
            cos_sim =  calculate_enhanced_similarity(qchunk, chunk)
            d[chunk_id] = {
                    "doc_id": doc_id,
                    "chunk": chunk,
                    "score": cos_sim
                    }
        # sort cs in descending order
        ranked_results = sorted(
                d.items(), key=lambda item: item[1]['score'], reverse=True
        )
        #[(<chunk_id>, {'doc_id': < >, 'chunk': < >, 'score': < >}), ...]
        return ranked_results
