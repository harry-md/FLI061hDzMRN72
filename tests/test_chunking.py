import logging
from unittest.mock import Mock

import pytest
from google.genai import types

from src.rag import estimate_chunks, upload_document


@pytest.mark.parametrize(
    ("words", "chunks"), [(0, 0), (1, 1), (400, 1), (401, 2), (750, 2), (751, 3), (1312, 4)]
)
def test_chunk_boundaries(words, chunks):
    assert estimate_chunks("word \n\t" * words) == chunks


def test_upload_counts_only_active_documents(tmp_path, caplog):
    path = tmp_path / "article.md"
    path.write_text("word " * 401)
    client = Mock()
    stores = client.file_search_stores
    stores.documents.get.return_value.custom_metadata = []
    upload = stores.upload_to_file_search_store
    upload.return_value = types.UploadToFileSearchStoreOperation(
        done=True, response=types.UploadToFileSearchStoreResponse(document_name="doc")
    )
    caplog.set_level(logging.INFO, logger="src.rag")
    stores.documents.get.return_value.state = types.DocumentState.STATE_FAILED
    with pytest.raises(RuntimeError, match="not active"):
        upload_document(client, "store", str(path), {})
    assert "files_embedded" not in caplog.text

    stores.documents.get.return_value.state = types.DocumentState.STATE_ACTIVE
    assert upload_document(client, "store", str(path), {}) == "doc"
    config = upload.call_args.kwargs["config"].chunking_config.white_space_config
    assert (config.max_tokens_per_chunk, config.max_overlap_tokens) == (400, 50)
    assert "files_embedded=1 estimated_chunks=2" in caplog.text
