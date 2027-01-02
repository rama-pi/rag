import os, re, string, importlib
from pathlib import Path


import numpy as np
import spacy
import wn
from collections import Counter


class ExistsCheck:
    """
    Specialized sentinel for detecting existing documents.

    __eq__():
        Checks whether the other operand is None.

    >>> None == EXISTS
    True
    >>> 1 == EXISTS
    False
    >>> 0 == EXISTS
    False
    >>> EXISTS == None
    True
    >>> EXISTS == EXISTS
    False

    __radd__():
        Delegates reflected addition to __eq__().

    >>> None + EXISTS
    True
    >>> 1 + EXISTS
    False
    """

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
    """
    Retrieve alternative lemmas from synsets associated with a phrase.

    Look up the phrase in Open English WordNet and collect its
    associated synsets, eliminating duplicate synset IDs.

    Collect alternative lemmas from all matching synsets, excluding
    the original phrase using case-insensitive comparison.

    Returns a dictionary containing:
      phrase       : Original input phrase.
      synset_ids   : Sorted list of unique synset IDs.
      alternatives : Unique alternative lemmas sorted
                     case-insensitively.

    A phrase may have matching synsets without any alternative
    lemmas. An unrecognized phrase returns empty lists for both
    synset_ids and alternatives.

    No contextual word-sense disambiguation is performed.

    Examples:
        >>> get_same_synset_alternatives("computer")
        {'phrase': 'computer', 'synset_ids': ['oewn-03086983-n', 'oewn-09906486-n'], 'alternatives': ['calculator', 'computing device', 'computing machine', 'data processor', 'electronic computer', 'estimator', 'figurer', 'information processing system', 'reckoner']}

        >>> "automobile" in get_same_synset_alternatives("car")["alternatives"]
        True

        >>> "car" in get_same_synset_alternatives("car")["alternatives"]
        False

        >>> get_same_synset_alternatives("computer network")
        {'phrase': 'computer network', 'synset_ids': ['oewn-03089375-n'], 'alternatives': []}

        >>> get_same_synset_alternatives("xyzabc123")
        {'phrase': 'xyzabc123', 'synset_ids': [], 'alternatives': []}

        >>> get_same_synset_alternatives("")
        {'phrase': '', 'synset_ids': [], 'alternatives': []}
    """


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
    """
    Expand a query using alternative lemmas for noun phrases.

    Use spaCy to extract noun phrases containing at least two
    non-stop-word tokens.

    Convert the extracted phrases to lowercase and retrieve
    their alternative lemmas using get_same_synset_alternatives().

    When alternatives exist, replace the first matching occurrence
    of the phrase with the original lowercase phrase followed by
    its comma-separated alternatives.

    Return the original query unchanged when no replacements
    are performed.

    Current limitations:
       Single-word noun phrases are not expanded.

       Replacement is case-sensitive. Since extracted phrases
       are converted to lowercase, capitalized phrases in the
       original query may not be expanded.

       No contextual word-sense disambiguation is performed.


    Examples:
        >>> expand_query("computer")
        'computer'

        >>> expand_query("computer network")
        'computer network'

        >>> expand_query("artificial intelligence")
        'artificial intelligence, AI'

        >>> expand_query("What is artificial intelligence?")
        'What is artificial intelligence, AI?'

        >>> expand_query("What is Artificial Intelligence?")
        'What is Artificial Intelligence?'

        >>> expand_query("xyzabc123")
        'xyzabc123'

        >>> expand_query("")
        ''
    """

    nlp = spacy.load("en_core_web_sm")
    query_doc = nlp(query)

    query_phrases = [
        chunk.text.lower()
        for chunk in query_doc.noun_chunks
        if len([token for token in chunk if not token.is_stop]) >= 2
    ]

    expanded_query = query
    for phrase in query_phrases:
        result = get_same_synset_alternatives(phrase)
        alternatives = result["alternatives"]

        if alternatives:
            replacement = phrase + ", " + ", ".join(alternatives)
            expanded_query = expanded_query.replace(phrase, replacement, 1)

    return expanded_query

def expand_with_synonyms(words, noun_phrases):
    """
    Expand a list of words using noun phrase and individual word synonyms.

    Start with a copy of the original words.

    For each noun phrase recognized by WordNet, append the lemmas
    from its associated synsets and mark its constituent words
    as covered.

    Expand individual words only when they are not covered by
    a recognized noun phrase.

    Original words are preserved and duplicate entries are retained.
    The input word list is not modified.

    The ordering of individual word synonyms is not guaranteed
    because get_synonyms() returns a set.

    Examples:
        >>> sorted(expand_with_synonyms(["computer"], []))
        ['calculator', 'computer', 'computer', 'computing device', 'computing machine', 'data processor', 'electronic computer', 'estimator', 'figurer', 'information processing system', 'reckoner']

        >>> expand_with_synonyms(["computer", "network"], ["computer network"])
        ['computer', 'network', 'computer network']

        >>> sorted(expand_with_synonyms(["computer", "network"], []))
        ['calculator', 'computer', 'computer', 'computing device', 'computing machine', 'data processor', 'electronic computer', 'electronic network', 'estimator', 'figurer', 'information processing system', 'mesh', 'meshing', 'meshwork', 'net', 'network', 'network', 'reckoner', 'web']

        >>> expand_with_synonyms(["xyzabc123"], [])
        ['xyzabc123']

        >>> expand_with_synonyms([], [])
        []

        >>> words = ["computer"]
        >>> expanded = expand_with_synonyms(words, [])

        >>> words
        ['computer']
    """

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
    """
    Remove unwanted after normalize.

    >>> remove_unwanted("Computer, NETWORK! https://example.com protocol")
    'computer network protocol'
    >>> remove_unwanted("COMPUTER NETWORK")
    'computer network'
    >>> remove_unwanted("Computer, network!")
    'computer network'
    >>> remove_unwanted("")
    ''
    >>> remove_unwanted("  computer   network  ")
    'computer network'
    >>> remove_unwanted("http://example.com")
    ''
    >>> remove_unwanted("The protocol of the network")
    'protocol network'
    """
    # normalize whitespaces
    chunk = " ".join(chunk.split())
    # using offline model. 2 choices 1) remove url's. 2) Web Scraper Tool
    # remove url's
    chunk = re.sub(r"https?://\S+", " ", chunk)
    # lowercase, remove punctuation
    words = [w.strip(string.punctuation) for w in chunk.lower().split()]
    # remove stop words
    chunk = " ".join([w for w in words if w not in ignore_words])
    # return preprocessed chunk
    return chunk

def cosine_similarity(vector1, vector2):
    """
    Calculate cosine similarity between two vectors.

    The dot product is the sum of the products of corresponding vector
    components. It measures directional alignment but is also influenced
    by the magnitudes of the vectors.

    Cosine similarity normalizes the dot product by dividing it by
    the product of the magnitudes of the two vectors.

    Formaulas in Unicode:
       Dot Product = Σ(Aᵢ × Bᵢ)
       Magnitude(A) = √(Σ Aᵢ²)
       CS(A, B) = (A · B) / (‖A‖ × ‖B‖)
                = cos(θ)

    >>> float(cosine_similarity([1, 0], [1, 0]))
    1.0
    >>> float(cosine_similarity([1, 0], [0, 1]))
    0.0
    >>> float(cosine_similarity([1, 0], [-1, 0]))
    -1.0
    >>> float(cosine_similarity([0, 0], [1, 0]))
    0.0
    >>> float(cosine_similarity([], []))
    0.0
    >>> float(cosine_similarity([1, 0], [5, 0]))
    1.0
    """

    # np.linalg.norm() calculates the magnitude (length or size) of a vector
    # or matrix, for to measure distance between points.
    # calculate vectors magnitude product.
    denominator = np.linalg.norm(vector1) * np.linalg.norm(vector2)

    if denominator == 0:
        return 0.0

    # Measure distance between points.
    return np.dot(vector1, vector2) / denominator

def get_synonyms(word):
    """
    Retrieve synonyms of a word using Open English WordNet.

    Retrieve all synsets associated with the input word and collect
    their lemmas into a set, eliminating duplicate entries.

    The returned set may include the original word itself.

    Synonyms are collected across all available senses of the word.
    No contextual word-sense disambiguation is performed.

    Returns an empty set when no matching synsets are found.

    Examples:
        >>> sorted(get_synonyms("computer"))
        ['calculator', 'computer', 'computing device', 'computing machine', 'data processor', 'electronic computer', 'estimator', 'figurer', 'information processing system', 'reckoner']

        >>> "automobile" in get_synonyms("car")
        True

        >>> "railcar" in get_synonyms("car")
        True

        >>> "car" in get_synonyms("car")
        True

        >>> get_synonyms("xyzabc123")
        set()
        >>> get_synonyms("")
        set()
    """
    synonyms = set()

    synsets = wn.synsets(word, lexicon="oewn:2025+")

    for syn in synsets:
        for lemma in syn.lemmas():
            synonyms.add(lemma if isinstance(lemma, str) else lemma.name())

    return synonyms

def preprocess_text(text):
    """
    Preprocess text using the spaCy en_core_web_sm language model.

    Processing steps:
      1. Convert text to lowercase.
      2. Perform linguistic analysis using spaCy.
      3. Extract noun phrases.
      4. Filter out stop words, punctuation and whitespace tokens.
      5. Reduce the remaining tokens to their lemmas.

    Returns a tuple containing two lists:
       lemmatized_words : filtered and lemmatized words.
       noun_phrases     : extracted noun phrases.

    Noun phrases retain stop words, original word forms and
    internal whitespace from the lowercased input.

    Lemmatization reduces inflected words to their base forms,
    allowing words such as "computer" and "computers" to
    contribute to the same dimension in a word-frequency vector.

    Examples:
        >>> preprocess_text("COMPUTER")
        (['computer'], ['computer'])

        >>> preprocess_text("The computer")
        (['computer'], ['the computer'])

        >>> preprocess_text("Computer!")
        (['computer'], ['computer'])

        >>> preprocess_text("computer    network")
        (['computer', 'network'], ['computer    network'])

        >>> preprocess_text("Computers")
        (['computer'], ['computers'])

        >>> preprocess_text("The computer network")
        (['computer', 'network'], ['the computer network'])

        >>> preprocess_text("")
        ([], [])
    """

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
    """
    Calculate the cosine similarity between two texts using
    preprocessed word-frequency vectors.

    Processing steps:
      Preprocess both texts using preprocess_text().
      Count the frequency of each word using Counter.
      Construct a common vocabulary from both texts.
      Construct word-frequency vectors using the common vocabulary.
      Calculate the cosine similarity between the frequency vectors.

    The dot product measures weighted word overlap between the texts.
    Cosine similarity normalizes this overlap by the magnitudes of
    the frequency vectors, measuring similarity independently of
    their overall scale.

    >>> round(float(calculate_enhanced_similarity("computer network", "computer network")), 6)
    1.0
    >>> float(calculate_enhanced_similarity("computer", "banana"))
    0.0
    >>> float(calculate_enhanced_similarity("", "computer"))
    0.0
    >>> float(calculate_enhanced_similarity("", ""))
    0.0
    >>> round(float(calculate_enhanced_similarity("computer network", "computer")), 6)
    0.707107
    """

    # Preprocess both texts
    words1, _ = preprocess_text(text1)
    words2, _ = preprocess_text(text2)

    # Count word frequencies
    freq1 = Counter(words1)
    freq2 = Counter(words2)

    # Create a set of all unique words
    unique_words = set(freq1) | set(freq2)

    # Create frequency vectors
    vector1 = [freq1[word] for word in unique_words]
    vector2 = [freq2[word] for word in unique_words]

    # Calculate cosine similarity
    cs = cosine_similarity(vector1, vector2)

    return cs

def discover(plugin_subfolder: str):
    """
    Dynamically loads all Python modules in a given plugins subfolder.
    Example: discover("plugins/models")
    """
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
        if entry.startswith(('.','__')) or not entry.endswith('.py'):
            continue

        # Strip the '.py' extension to get the module name
        module_file_name = entry[:-3]

        # Construct the absolute import module path string (e.g., "plugins.models.llama_model")
        full_module_name = f"{package_prefix}.{module_file_name}"

        try:
            importlib.import_module(full_module_name)
        except Exception as e:
            print(f"[Framework Error] Failed to load plugin {full_module_name}: {e}")



