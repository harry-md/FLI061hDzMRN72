import argparse
import logging
import time
from sys import stderr

from google import genai
from google.genai import errors, types

from src.config import get_api_key, get_store_name


def create_file_search_store(client: genai.Client) -> types.FileSearchStore:
    file_search_store = client.file_search_stores.create(
        config={
            "display_name": "FLI061hDzMRN72-Store",
            "embedding_model": "models/gemini-embedding-2",
        }
    )
    return file_search_store


def upload_document(client: genai.Client, store_name: str, file_path: str) -> None:
    operation = client.file_search_stores.upload_to_file_search_store(
        file_search_store_name=store_name,
        file=file_path,
    )

    while not operation.done:
        time.sleep(5)
        operation = client.operations.get(operation)


def query_document(client: genai.Client, store_name: str, question: str) -> None:
    start = time.perf_counter()
    interaction = client.interactions.create(
        model="gemini-3.5-flash-lite",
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

    for step in interaction.steps:
        if step.type != "model_output":
            continue
        for content_block in step.content:
            if content_block.type != "text":
                continue
            print(content_block.text)
            if content_block.annotations:
                print("\nSources:")
                for annotation in content_block.annotations:
                    if annotation.type == "file_citation":
                        print(f" - {annotation.file_name}: {annotation.source}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--init", action="store_true")

    args = parser.parse_args()

    try:
        client = genai.Client(api_key=get_api_key())

        if args.init:
            store = create_file_search_store(client)
            logging.info("Successfully created the file search store.")
            logging.info(f"Store name: {store.name} Display name: {store.display_name}")
            return 0

        store_name = get_store_name()
        store = client.file_search_stores.get(name=store_name)
        logging.info("Connected to file search store successfully")

        query_document(
            client, store_name, "How many screens can I connect to the controller at the same time?"
        )
        query_document(client, store_name, "How much does the Blue Penguin 728 cost?")

    except ValueError as ex:
        logging.error(f"Configuration error: {ex}")
        return 1
    except errors.APIError as ex:
        logging.error(f"API error: {ex}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
