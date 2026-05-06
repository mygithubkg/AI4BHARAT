from langchain.text_splitter import RecursiveCharacterTextSplitter
from typing import List

class ChunkResult:
    def __init__(self, chunk_text: str, page_number: int, paragraph_index: int, char_start: int, char_end: int):
        self.chunk_text = chunk_text
        self.page_number = page_number
        self.paragraph_index = paragraph_index
        self.char_start = char_start
        self.char_end = char_end

def chunk_pages(pages: List[str]) -> List[ChunkResult]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
        separators=["\n\n", "\n", ".", " "]
    )
    chunks = []
    for page_num, page_text in enumerate(pages):
        page_chunks = splitter.split_text(page_text)
        for i, text in enumerate(page_chunks):
            chunks.append(ChunkResult(text, page_num + 1, i, 0, len(text)))
    return chunks

# USAGE EXAMPLE:
# chunks = chunk_pages(result.pages)
