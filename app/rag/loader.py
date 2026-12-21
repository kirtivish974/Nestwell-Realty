# app/loader.py
import json
from pathlib import Path
from langchain_core.documents import Document


def load_markdown(path: Path) -> list[Document]:
    text = path.read_text(encoding="utf-8")
    return [Document(
        page_content=text,
        metadata={"source": str(path), "type": "markdown"}
    )]


def load_json(path: Path) -> list[Document]:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data if isinstance(data, list) else list(data.values())

    docs = []
    for i, item in enumerate(items):
        if isinstance(item, dict):
            text = item.get("content") or item.get("text") or json.dumps(item, ensure_ascii=False)
            metadata = {
                "source": str(path),
                "type": "json",
                "record_id": item.get("id", i),
            }
        else:
            text = str(item)
            metadata = {"source": str(path), "type": "json", "record_id": i}
        docs.append(Document(page_content=text, metadata=metadata))
    return docs


def load_all(data_dir: str = "dataset") -> list[Document]:
    root = Path(data_dir)
    all_docs = []
    for path in root.rglob("*"):
        if path.suffix == ".md":
            all_docs.extend(load_markdown(path))
        elif path.suffix == ".json":
            all_docs.extend(load_json(path))
    return all_docs