from framework.base_classes import Embedder
import ollama


class Ollama_Embedder(Embedder, embed_model="nomic-embed-text"):
    def __init__(self, embed_model: str):
        self.embed_model = embed_model
    def embed(self, chunk: str) -> ollama.EmbedResponse:
        response = ollama.embed(
                model=self.embed_model,
                input=chunk
            )

        if not response.embeddings or not response.embeddings[0]:
            raise ValueError(
                    f"Ollama returned an empty embedding for chunk: {chunk!r}"
                    )
        return response
