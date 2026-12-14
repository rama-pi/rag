import os, sys, json, re, string
from datetime import datetime
from abc import ABC, abstractmethod

from framework.base_classes import Chunker

'''
separators used by LangChain’s RecursiveCharacterTextSplitter have a strict order of precedence.

The splitter looks at the list of separators from left to right, moving from the largest logical blocks 
(like paragraphs) to the smallest individual characters.

The Default Precedence Order :-

LangChain uses the following list of separators, ordered from highest precedence to lowest:
    1. "\n\n" (Double newlines / Paragraphs)"
    2. "\n" (Single newline / Lines)
    3. " " (Spaces / Words)
    4. "" (Empty string / Individual characters)

How the Precedence Works
    - Top-down splitting: The chunker first tries to split the text using the first separator (\n\n).
    - Fallback mechanism: If a resulting chunk is still larger than your target chunk_size, 
        it moves to the next separator (\n) to split that specific oversized chunk.
    - Granular reduction: It repeats this process down the list (" " and then "") until every single 
        chunk fits within your defined chunk_size.
    - Context preservation: By processing the separators in this specific order, the chunker keeps 
        paragraphs and sentences together as much as possible, preventing semantic meaning from being lost.
'''

"""
RecursiveChunker V1

Features:
- Recursive separators
- Word-preserving chunks
- Configurable chunk size
- Registry-based plugin

Future improvements:
- Chunk overlap
- Metadata
- Token-aware chunk size
"""



#separators = ["\n\n", "\n", ". ", " "]
#separators = ["\n\n", "\n", ". "]
#separators = ["\n\n", "\n"]
#separators = [", "]
separators = []
chunk_size = 600 #100
chunk_overlap = 100 # 0
threshold = 0 # 50

# take a str & chunk size
# return chunks
def chunk_keep_full_word(s, l):
    chunks = []
    current_chunk = ""

    for w in s.split(" "):
        # for each word
        # Look ahead: See if current chunk + new word + a space exceeds the limit
        if len(current_chunk) + len(w) + 1  <= l:
            current_chunk += w + " "
        else:
            if current_chunk:  # Avoid appending an empty string on the first pass
                chunks.append(current_chunk.strip())  # .strip() removes trailing spaces
                # if ovelap true take some part of current chunk into next chunk
                if chunk_overlap:
                    start = max(0, len(current_chunk) - 100)
                    while start > 0 and not current_chunk[start - 1].isspace():
                        start -= 1
                    overlap_chunk = current_chunk[start:]
                    if overlap_chunk and  not overlap_chunk[-1].isspace():
                        overlap_chunk += ' '
            current_chunk = overlap_chunk + w + " "

    if current_chunk:
        # if last chunk not empty
        chunks.append(current_chunk.strip())

    return chunks

class RecursiveChunker(Chunker, chunker_type='recursive'): 
    def __init__(self, chunker_type):
        pass
    def chunk(self, segment: str):
        chunks = []
        tlist = [segment.strip()]
        for s in separators:
            tlist = [piece 
                     for t in tlist 
                        for piece in (t.split(s)
                                      if len(t) > chunk_size else [t])
                                        if piece.strip()
                     ]
        chunks += [chunk for t in tlist for chunk in chunk_keep_full_word(t, chunk_size)]
        # adaptive overlap
        for i, c in enumerate(chunks):
            if len(c) < threshold:
                adaptive_size = threshold - len(c)
                if i != 0:
                    previous = chunks[i-1]
                    current = chunks[i]
                    start = len(previous) - adaptive_size
                    while start > 0 and chunks[i-1][start - 1] != ' ':
                        start -= 1
                    overlap = chunks[i-1][start:]
                    chunks[i]= overlap + " " + chunks[i]
        return chunks
