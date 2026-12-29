from collections import Counter
import math

from framework.base_classes import Embedder

class BM25_embedder(Embedder, embed_model="BM25"):
    """
    sparse embedder, based on vocab
    """
    def __init__(self, embed_model: str):
        self.embed_model = embed_model
        # setup hyper-parameters
        self.k1 = 1.5
        self.b = 0.75
        # BM25 smoothing constant 
        self.s = 0.5
    def embed_chunks(self, chunks: list[str]) -> list[dict[int, float]]:
        if not chunks:
            return []
        # build unique vocab walking per chunk
        vocab = {word for chunk in chunks for word in chunk.split()}
        # give each unique vocab a uniq index
        vocab_to_idx = {word: idx for idx, word in enumerate(sorted(vocab))}

        # treat chunks as corpus / doc's
        # avg len of corpus / all docs in words / vocab / tokens
        # this avg len takes all **related** docs into consideration
        N = len(chunks)
        avg_chunk_len = sum(len(chunk.split()) for chunk in chunks) / N
        # calculate DF, IDF
        df = Counter(word for chunk in chunks for word in set(chunk.split()))
        idf = {word: math.log((N -df[word] + self.s)/ (df[word] + self.s) +1) for word in vocab}

        # compute sparse embedding per chunk / doc
        sparse_list = []  
        for chunk in chunks:
            tf = Counter(chunk.split())
            chunk_len = len(chunk.split())
            embedding = {}    # key = index value = score

            for word, freq in tf.items():
                idx = vocab_to_idx[word]
                # Calculate BM25 term weight
                score = idf[word] * (freq * (self.k1 + 1)) / (freq + self.k1 * (1 - self.b + self.b * chunk_len / avg_chunk_len))
                embedding[idx] = score
            sparse_list.append(embedding)  
        # [ {vocab word index: vocab word score, vocab word index : vocab word score, ...} , {..} ]
        #    <----------          per chunk   ------------------------------------------>
        return sparse_list
