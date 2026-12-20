import argparse
import logging
import math
import re
import time
from pathlib import Path

from google import genai
from google.genai import errors, interactions, types

from src.config import get_api_key, get_store_name

logger = logging.getLogger(__name__)
CHUNK_WORDS = 400
OVERLAP_WORDS = 50

SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply."""


def create_file_search_store(client: genai.Client) -> types.FileSearchStore:
    file_search_store = client.file_search_stores.create(
        config={
            "display_name": "FLI061hDzMRN72-Store",
            "embedding_model": "models/gemini-embedding-2",
        }
    )
    return file_search_store


def estimate_chunks(markdown: str) -> int:
    """Estimate full whitespace windows"""
    words = len(markdown.split())
    if not words:
        return 0
    remaining = max(0, words - CHUNK_WORDS)
    return 1 + math.ceil(remaining / (CHUNK_WORDS - OVERLAP_WORDS))


def upload_document(
    client: genai.Client,
    store_name: str,
    file_path: str,
    metadata: dict[str, str],
) -> str:
    chunks = estimate_chunks(Path(file_path).read_text(encoding="utf-8"))
    if not chunks:
        raise ValueError(f"Empty Markdown file: {file_path}")
    custom_metadata = [
        types.CustomMetadata(key=key, string_value=value) for key, value in metadata.items()
    ]
    operation = client.file_search_stores.upload_to_file_search_store(
        file_search_store_name=store_name,
        file=file_path,
        config=types.UploadToFileSearchStoreConfig(
            custom_metadata=custom_metadata,
            chunking_config=types.ChunkingConfig(
                white_space_config=types.WhiteSpaceConfig(
                    max_tokens_per_chunk=CHUNK_WORDS,
                    max_overlap_tokens=OVERLAP_WORDS,
                )
            ),
        ),
    )

    deadline = time.monotonic() + 180
    while not operation.done:
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Upload timed out for {file_path}")
        time.sleep(3)
        operation = client.operations.get(operation)

    if operation.error is not None:
        raise RuntimeError(f"Upload failed for {file_path}: {operation.error}")
    if operation.response is None or not operation.response.document_name:
        raise RuntimeError(f"Upload returned no document name for {file_path}")

    name = operation.response.document_name
    document = client.file_search_stores.documents.get(name=name)
    while document.state == types.DocumentState.STATE_PENDING and time.monotonic() < deadline:
        time.sleep(3)
        document = client.file_search_stores.documents.get(name=name)
    if document.state != types.DocumentState.STATE_ACTIVE:
        raise RuntimeError(f"Document {name} is not active: {document.state}")
    saved = {item.key: item.string_value for item in document.custom_metadata or []}
    if any(saved.get(key) != value for key, value in metadata.items()):
        raise RuntimeError(f"Metadata mismatch for {file_path}")
    logger.info("files_embedded=1 estimated_chunks=%d file=%s", chunks, file_path)
    return name


def extract_article_urls(interaction: interactions.Interaction) -> list[str]:
    urls = []
    for step in interaction.steps or []:
        if step.type != "model_output":
            continue
        for block in step.content or []:
            if block.type != "text":
                continue
            for annotation in block.annotations or []:
                if annotation.type != "file_citation":
                    continue
                url = (annotation.custom_metadata or {}).get("article_url")
                if not isinstance(url, str):
                    continue
                url = url.strip()
                if not url.startswith("https://support.optisigns.com/") or url in urls:
                    continue
                urls.append(url)
                if len(urls) == 3:
                    return urls
    return urls


def format_answer(interaction: interactions.Interaction) -> str:
    # Replace model-written source lines with URLs from File Search annotations.
    urls = extract_article_urls(interaction)
    lines = (interaction.output_text or "").splitlines()
    answer = "\n".join(
        line for line in lines if not re.match(r"^[\s>*_-]*Article URL\s*:", line, re.IGNORECASE)
    ).strip()
    for url in urls:
        # Zendesk accepts the same article URL with or without its title slug.
        short_url = re.sub(r"(/articles/\d+)-[^/]+$", r"\1", url)
        for link in {url, short_url}:
            answer = re.sub(rf"\[([^\]\n]+)\]\({re.escape(link)}\)", r"\1", answer)
    sources = "\n".join(f"Article URL: {url}" for url in urls)
    return "\n\n".join(part for part in (answer, sources) if part)


def query_document(client: genai.Client, store_name: str, question: str) -> None:
    start = time.perf_counter()
    interaction = client.interactions.create(
        model="gemini-3.5-flash-lite",
        system_instruction=SYSTEM_PROMPT,
        input=question,
        tools=[
            {
                "type": "file_search",
                "file_search_store_names": [store_name],
            }
        ],
    )
    elapsed = time.perf_counter() - start
    print(f"Response time: {elapsed:.2f}s")

    usage = interaction.usage

    print(f"Input tokens: {usage.total_input_tokens}")
    print(f"Output tokens: {usage.total_output_tokens}")
    print(f"Thought tokens: {usage.total_thought_tokens}")
    print(f"Tool use tokens: {usage.total_tool_use_tokens}")
    print(f"Total tokens: {usage.total_tokens}")

    print(format_answer(interaction))


def main() -> int:
    logging.basicConfig(format="%(levelname)s %(message)s")
    logger.setLevel(logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--init", action="store_true")

    args = parser.parse_args()

    try:
        client = genai.Client(api_key=get_api_key())

        if args.init:
            store = create_file_search_store(client)
            logger.info("Successfully created the file search store.")
            logger.info(f"Store name: {store.name} Display name: {store.display_name}")
            return 0

        store_name = get_store_name()
        store = client.file_search_stores.get(name=store_name)
        logger.info("Connected to file search store successfully")

        query_document(client, store_name, "How do I add a YouTube video?")

    except ValueError as ex:
        logger.error(f"Configuration error: {ex}")
        return 1
    except errors.APIError as ex:
        logger.error(f"API error: {ex}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
