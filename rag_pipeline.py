import sys, json, re
from datetime import datetime

from framework.base_classes import Document, Model, Retriever
from framework.helpers import discover

AGENT_INT_ASK = 1
AGENT_DOC_ASK = 2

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
    "history_file": "history.json",
    "rrf_smoothing_param": 60
}

def make_prompt(question, context):
    system_instructions = """
    You are a document question-answering assistant.

    Answer using only the supplied context.
    If the context is insufficient, say so clearly.
    Do not invent facts or use outside knowledge.
    Keep the answer relevant to the question.
    Preserve the scope and qualifications of statements
    in the supplied context. Do not generalize beyond
    what the source explicitly states.
    """

    retrieved_context = "\n\n".join(
        f"Source: {item['source']}\n{item['chunk']}"
        for item in context
    )

    return [
        {
            "role": "system",
            "content": system_instructions.strip()
        },
        {
            "role": "user",
            "content": (
                f"Context:\n{retrieved_context}\n\n"
                f"Question:\n{question}"
            )
        }
    ]

def load_config():
    global config
    try:
        with open("config.json", 'r', encoding="utf-8") as cf:
            config = json.load(cf)
    except FileNotFoundError:
        with open("config.json", 'w', encoding="utf-8") as cf:
            json.dump(config, cf, indent=4)
        print("""
              No configuration file found.
              Created config.json using default settings.
              Please review the file and run the program again.
              """)
        sys.exit(1)
    except Exception as e:
        print(f"An error occurred:{e}")
        sys.exit(1)

class ConversationBuilder():
    def __init__(self, retriever):
        self.retriever = retriever
    def build(self, history, question, last):
        temp_list = []
        messages = []
        hist_sorted = dict(sorted(history.items()))
        for k,v in hist_sorted.items():
            score = self.retriever.retrieve_conversation(" ".join((v["question"], v["answer"])), question)
            if score and score["score"]:
                temp_list.append((k, v, score["score"]))
        temp_list.sort(key=lambda item: item[2])
        new_hist = {k:v for k,v,s in temp_list}
        if new_hist:
            for v in list(new_hist.values())[-last:]:
                messages.append({"role":"user", "content":v['question']})
                messages.append({"role":"assistant", "content":v['answer']})
        messages.append({"role":"user", "content":question})
        return messages


#The Agent owns memory.
#The Model owns intelligence.
#The Agent constructs context.
#The Model reasons over that context.
class Agent():
    #stateful (remember past)
    def __init__(self,model):
        self.model = model
        self.history = {}
        self.cache = {}
        self.cache_hits = 0
        self.cache_misses = 0
        self._load_history()
        self._build_cache()
        cls = Retriever.registry.get(config['search_type'])
        if cls is None:
            raise RuntimeError("wanted search type not found")
        retriever = cls(cls.retriever_name)
        self.conv_builder = ConversationBuilder(retriever)
    def ask(self, mode, question, context):
        if mode == AGENT_DOC_ASK:
            messages = make_prompt(question, context)
            model_rep = self.model.ask(messages)
            return model_rep
        elif mode == AGENT_INT_ASK:
            if question in self.cache:
                # full match
                self.cache_hits += 1
                return self.cache[question]
            else:
                self.cache_misses += 1
                # try part match
                part_question_match = self._find_similar_questions(question)
                if part_question_match:
                    print("\n Found these from earlier ask \n")
                    for q in part_question_match:
                        print(q)
                    return None
            conv = self.conv_builder.build(self.history, question, config["conversation_size"])
            answer = self.model.ask(conv)
            self.history[datetime.now().isoformat()]={'question': question, 'answer': answer}
            self._save_history()
            self.cache[question] = answer
            return answer
        else:
            return None
    def _save_history(self):
        with open(config["history_file"], "w", encoding="utf-8") as f:
            json.dump(self.history,f,indent=4)
    def _load_history(self):
        try:
            with open(config["history_file"], "r", encoding="utf-8") as f:
                self.history = json.load(f)
        except FileNotFoundError:
            pass
    def _build_cache(self):
        for v in self.history.values():
            self.cache[v['question']] = v['answer']
    def _find_similar_questions(self, question):
        similar_questions = []
        for k in self.cache:
            if re.search(re.escape(question), k, re.IGNORECASE):
                similar_questions.append(k)
        return similar_questions
    def show_history(self):
        for k,v in self.history.items():
            print(f"{k} {v['question']} {v['answer']}")
    def show_stats(self):
        print(f"Cache hits: {self.cache_hits} Cache misses: {self.cache_misses}")


# Main
#user / Composition Root / Main
def main():
    #discover plugins
    discover("plugins/models/")
    discover("plugins/documents/")
    discover("plugins/storers/")
    discover("plugins/loaders/")
    discover("plugins/parsers/")
    discover("plugins/preprocessors")
    discover("plugins/embedders")
    discover("plugins/retrievers/")
    discover("plugins/chunkers/")

    load_config()

    model =  Model.registry.get(config["wanted_model"])
    if model is None:
        raise RuntimeError(
                f"Model not registered: {config['wanted_model']}"
                )
    mode = config["wanted_mode"]
    if mode not in model.model_modes:
        raise RuntimeError(f"Unsupported model mode: {mode}")

    m = model(config["wanted_model"], config["wanted_mode"])
    a = Agent(m)

    #query = "What recommendations does the report make for integrating artificial intelligence into teaching and learning, and what risks or challenges does it identify?"
    query="What dental benefits are available under the 2027 Aetna Medicare Signature Extra plan, including preventive and comprehensive services, annual allowances, and network restrictions?"

    # open None Doc to get API access
    doc = Document.open(None, config)
    # if 1 or more retrievers, get rrf
    rrf_result = doc.retrieve(qchunk=query)

    # build prompt
    chunks = []
    for le in rrf_result:
        _, doc_id, chunk = doc.get_chunks(chunk_id=le['cid'])[0]
        _, filename, metadata, _ = doc.get_document(doc_id=doc_id)
        metadata = json.loads(metadata)
        chunks.append(
                {'cid': le['cid'],
                 'rrf': le['rrf'],
                 'chunk': chunk,
                 'source_id': [doc_id],
                 'source': [filename],
                 'creation_date': [metadata.get('CreationDate')],
                 }
                )
    #dedup chunks
    deduped_chunks = []
    for candidate in chunks:
        duplicate_found = False
        for existing in deduped_chunks:
            if existing['chunk'] == candidate['chunk']:
                existing['source_id'] = [*existing['source_id'], *candidate['source_id']]
                existing['source'] = [*existing['source'], *candidate['source']]
                existing['creation_date'] = [*existing['creation_date'], *candidate['creation_date']]
                duplicate_found = True
                break
        if not duplicate_found:
            deduped_chunks.append(candidate)
    #stage: generation
    print(f"Question asked - \033[31m{query}\033[0m")
    print("RAG reply - \033[32m ")
    a.ask(AGENT_DOC_ASK, query, deduped_chunks[:config['top_n']])
    print("\033[0m")

if __name__ == "__main__":
    main()

