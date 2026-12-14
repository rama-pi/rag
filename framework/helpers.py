import os, sys, json, re, string, importlib
from pathlib import Path


import numpy as np
import spacy
import wn
from collections import Counter


class ExistsCheck:
    def __eq__(self, other):
        # SQL returned None means the document already exists!
        return other is None

    def __radd__(self, other):  # Built-in right side operator fallback helper
        return self.__eq__(other)

# Define your keyword
EXISTS = ExistsCheck()

'''
 remove these words from chunks and query.
 these don;t contribute any to similarity computation.
 benefits:
   - either frquency or nomic embedding will be quicker
   - storage space
'''
ignore_words = {
        "the",
        "a",
        "an",
        "is",
        "are",
        "of",
        "to",
        "for",
        "in",
        "on",
        "at",
        "what",
        "how",
        "why",
        "explain",
        "give"
        }

def get_same_synset_alternatives(phrase):
    lex = wn.Wordnet("oewn:2025+")
    entries = lex.words(form=phrase)

    synsets = {
        syn.id: syn
        for entry in entries
        for syn in entry.synsets()
    }

    alternatives = set()

    for syn in synsets.values():
        for lemma in syn.lemmas():
            if lemma.casefold() != phrase.casefold():
                alternatives.add(lemma)

    return {
        "phrase": phrase,
        "synset_ids": sorted(synsets),
        "alternatives": sorted(alternatives, key=str.casefold)
    }

def expand_query(query: str):
    if not getattr(expand_query, 'printed', False):
        print("func 2 - expand_query")
        expand_query.printed = True

    expanded_phrases = []

    nlp = spacy.load("en_core_web_sm")
    query_doc = nlp(query)

    query_phrases = [
        chunk.text.lower()
        for chunk in query_doc.noun_chunks
        if len([token for token in chunk if not token.is_stop]) >= 2
    ]

    for phrase in query_phrases:
        result = get_same_synset_alternatives(phrase)
        expanded_phrases.extend(result["alternatives"])

    expanded_query = query
    for phrase in query_phrases:
        result = get_same_synset_alternatives(phrase)
        alternatives = result["alternatives"]

        if alternatives:
            replacement = phrase + ", " + ", ".join(alternatives)
            expanded_query = expanded_query.replace(phrase, replacement, 1)

    print(f"expanded query = {expanded_query}")
    return expanded_query

def expand_with_synonyms(words, noun_phrases):

    expanded_words = words.copy()
    covered_words = set()

    # Phrase-first expansion
    for phrase in noun_phrases:
        synsets = wn.synsets(phrase, lexicon="oewn:2025+")

        if synsets:
            covered_words.update(phrase.lower().split())

            for syn in synsets:
                for lemma in syn.lemmas():
                    expanded_words.append(
                        lemma if isinstance(lemma, str) else lemma.name()
                    )

    # Individual-word expansion
    for word in words:
        if word not in covered_words:
            expanded_words.extend(get_synonyms(word))

    return expanded_words

def remove_unwanted(chunk: str):
    # normalize whitespaces
    chunk = " ".join(chunk.split())
    # using offline model. 2 choices 1) remove url's. 2) Web Scraper Tool
    # remove url's
    chunk = re.sub(r"https?://\S+", " ", chunk)
    # lowercase, remove punctuation
    chunk = [w.strip(string.punctuation) for w in chunk.lower().split()]
    # remove stop words
    chunk = " ".join([w for w in chunk if w not in ignore_words])
    # return preprocessed chunk
    return chunk

def cosine_similarity(vector1, vector2):
    return np.dot(vector1, vector2) / (
        np.linalg.norm(vector1) * np.linalg.norm(vector2)
    )

def get_synonyms(word):

    synonyms = set()

    synsets = wn.synsets(word, lexicon="oewn:2025+")

    for syn in synsets:
        for lemma in syn.lemmas():
            synonyms.add(lemma if isinstance(lemma, str) else lemma.name())

    return synonyms

def preprocess_text(text):
    # filter out punctuations, stop words, reduce each word to its lemma

    nlp = spacy.load("en_core_web_sm")
    doc = nlp(text.lower())

    # Extract noun phrases
    noun_phrases = [chunk.text for chunk in doc.noun_chunks]

    lemmatized_words = []
    for token in doc:
        if token.is_stop or token.is_punct or token.is_space:
            continue
        lemmatized_words.append(token.lemma_)

    return lemmatized_words, noun_phrases

def calculate_enhanced_similarity(text1, text2):
    # Preprocess both texts
    words1, phrases1 = preprocess_text(text1)
    words2, phrases2 = preprocess_text(text2)

    # Expand with synonyms
    words1_expanded = words1 # expand_with_synonyms(words1, phrases1) spacCy introducing ' ' causing issues
    words2_expanded = words2 # expand_with_synonyms(words2, phrases2) spacCy introducing ' ' causing issues


    # Count word frequencies
    freq1 = Counter(words1_expanded)
    freq2 = Counter(words2_expanded)

    # Create a set of all unique words
    unique_words = set(freq1.keys()).union(set(freq2.keys()))

    # Create frequency vectors
    vector1 = [freq1[word] for word in unique_words]
    vector2 = [freq2[word] for word in unique_words]

    # Calculate cosine similarity
    cs = cosine_similarity(vector1, vector2)

    return cs

"""
    Dynamically loads all Python modules in a given plugins subfolder.
    Example: discover("plugins/models")
"""
def discover(plugin_subfolder: str):
    # 1. Convert the folder path to a proper path object relative to project root
    base_path = Path(plugin_subfolder)
    if not base_path.exists():
        print(f"[Framework Warning] Plugin directory {plugin_subfolder} not found.")
        return
    print(f"Loading plugins from {plugin_subfolder}")

    # 2. Convert the folder path structure to a Python module path notation
    # e.g., "plugins/models" becomes "plugins.models"
    package_prefix = plugin_subfolder.replace("/", ".").strip(".")

    # 3. Iterate over every entry in the directory
    for entry in os.listdir(base_path):
        # Skip hidden files (like .DS_Store), private files (__init__.py), and directories
        if entry.startswith('.') or entry.startswith('__') or not entry.endswith('.py'):
            continue

        # Strip the '.py' extension to get the module name
        module_file_name = entry[:-3]

        # Construct the absolute import module path string (e.g., "plugins.models.llama_model")
        full_module_name = f"{package_prefix}.{module_file_name}"

        try:
            #print(f"[Framework] Dynamically loading plugin: {full_module_name}")
            importlib.import_module(full_module_name)
        except Exception as e:
            print(f"[Framework Error] Failed to load plugin {full_module_name}: {e}")



