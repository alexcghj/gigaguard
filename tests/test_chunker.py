from app.services.rag.chunker import TextChunker


def test_chunker_splits_long_text():
    chunker = TextChunker(chunk_size=20, overlap=5)
    chunks = chunker.split("А" * 60)

    assert len(chunks) > 1
    assert all(len(chunk) <= 20 for chunk in chunks)


def test_chunker_cleans_spaces():
    chunker = TextChunker(chunk_size=100, overlap=10)
    chunks = chunker.split("hello     world\n\nfrom   gigaguard")

    assert chunks == ["hello world from gigaguard"]
