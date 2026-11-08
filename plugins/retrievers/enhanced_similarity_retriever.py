from framework.base_classes import Retriever
from framework.helpers import cosine_similarity, calculate_enhanced_similarity

class EnhancedSimilarityRetriever(Retriever, retriever_name="enhanced_similarity_retriever"):
    def __init__(self, retriever_name):
        self.name = retriever_name
        return

        '''
            calculate cosine similarity between given 2 chunks.
            normally one is stored chunk of docs, other is query chunk.
            return N ranked chunks using vocabulary-frequency vectors and cosine similarity.
        '''
    #def retrieve(self, qchunk: str, chunks: list, top_n: int):
    def retrieve(self, qchunk: str, chunks: list):
        d = {}
        # get cosine pair
        for (chunk_id, doc_id, chunk) in chunks:
            cos_sim =  calculate_enhanced_similarity(qchunk, chunk)
            d[chunk_id] = {
                    "doc_id": doc_id,
                    "chunk": chunk,
                    "score": cos_sim
                    }
        sorted_retrievals = sorted(
                d.items(), key=lambda item: item[1]['score'], reverse=True
        )

        for t in sorted_retrievals:
            if (
                    "urgency" in t[1]['chunk']
                    #"First AI may enable achieving" in t[1]['chunk'] or
                    #"Second urgency and importance" in t[1]['chunk'] or
                    #"Third urgency arises because" in t[1]['chunk']
                ):
                print(f"found {t[1]['chunk']} in {t[0]} with {t[1]['score']}")
        #[(chunk_id, {'doc_id': , 'chunk': , 'score': }), ...]
        return sorted_retrievals
