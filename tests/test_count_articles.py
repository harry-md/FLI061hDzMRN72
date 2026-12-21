from unittest.mock import Mock

from google.genai import types

from count_articles import count_articles


def test_counts_unique_active_articles_only():
    def document(article_id, state):
        return types.Document(
            name=f"documents/{article_id}",
            display_name=f"{article_id}.md",
            state=state,
            custom_metadata=[
                types.CustomMetadata(key="article_id", string_value=str(article_id)),
                types.CustomMetadata(
                    key="article_url",
                    string_value=f"https://support.optisigns.com/hc/en-us/articles/{article_id}-Test",
                ),
            ],
        )

    client = Mock()
    documents = client.file_search_stores.documents
    active = types.DocumentState.STATE_ACTIVE
    documents.list.return_value = iter(
        [
            document(1, active),
            document(1, active),
            document(2, types.DocumentState.STATE_PENDING),
            document(3, active),
            types.Document(display_name="test.md", state=active),
        ]
    )
    assert count_articles(client, "store") == 2
    documents.list.assert_called_once_with(parent="store")
