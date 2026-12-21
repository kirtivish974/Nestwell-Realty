import re
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from app.rag.loader import load_all


def clean_markdown(md_text: str) -> str:
  cleaned = re.sub(r"^===\s*FILE:.*?===\s*", "", md_text.strip())
  return cleaned.strip()


def chunk_single_markdown(
    md_text: str,
    existing_metadata: dict,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
):
  md_text = clean_markdown(md_text)

  headers_to_split_on = [
      ("#", "Document_Title"),
      ("##", "Section"),
      ("###", "Subsection"),
  ]
  markdown_splitter = MarkdownHeaderTextSplitter(
      headers_to_split_on=headers_to_split_on, strip_headers=False
  )
  header_splits = markdown_splitter.split_text(md_text)

  md_separators = ["\n```", "\n\n", "\n|", "\n- ", "\n", " ", ""]
  recursive_splitter = RecursiveCharacterTextSplitter(
      chunk_size=chunk_size,
      chunk_overlap=chunk_overlap,
      separators=md_separators,
  )
  final_chunks = recursive_splitter.split_documents(header_splits)

  for chunk in final_chunks:
    breadcrumb = " > ".join([
        v
        for k, v in chunk.metadata.items()
        if k in ["Document_Title", "Section", "Subsection"]
    ])
    if breadcrumb:
      chunk.page_content = f"Context: {breadcrumb}\n---\n{chunk.page_content}"

    chunk.metadata.update(existing_metadata)

  return final_chunks


def run_chunking_pipeline(data_dir: str):
  documents = load_all(data_dir)
  print(f"Loaded {len(documents)} documents.")

  all_chunks = []
  for doc in documents:
    chunks = chunk_single_markdown(
        md_text=doc.page_content, existing_metadata=doc.metadata
    )
    all_chunks.extend(chunks)

  print(f"Created {len(all_chunks)} chunks.")
  return all_chunks