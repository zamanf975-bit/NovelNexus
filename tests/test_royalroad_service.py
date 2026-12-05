from backend.services.royalroad_service import fetch_royalroad_metadata


class FakeResponse:
    url = "https://www.royalroad.com/fiction/12345/sample"
    text = """
    <html>
      <head>
        <meta property="og:image" content="https://www.royalroadcdn.com/covers/sample.webp">
      </head>
      <body>
        <h1>Sample Novel</h1>
        <a href="/profile/sample-author">Sample Author</a>
        <div class="description">A sample story description.</div>
      </body>
    </html>
    """

    @staticmethod
    def raise_for_status():
        return None


def test_royalroad_import_extracts_open_graph_cover_url(monkeypatch):
    monkeypatch.setattr(
        "backend.services.royalroad_service.requests.get",
        lambda *args, **kwargs: FakeResponse(),
    )

    metadata = fetch_royalroad_metadata(
        "https://www.royalroad.com/fiction/12345/sample"
    )

    assert metadata["cover_url"] == (
        "https://www.royalroadcdn.com/covers/sample.webp"
    )
