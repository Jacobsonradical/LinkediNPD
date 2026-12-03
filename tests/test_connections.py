"""The connections list: reading the page and keeping the names."""

from pathlib import Path

import pytest
from playwright.async_api import async_playwright

from app.feed import connections_total, load_more_connections, read_connections
from app.state import Store

FIXTURE = Path(__file__).parent / "fixtures" / "connections.html"


@pytest.mark.asyncio
async def test_reads_one_name_per_connection():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page()
        await page.goto(FIXTURE.resolve().as_uri())

        people = await read_connections(page)
        # Photo link and name link collapse into one entry; the headline, the
        # company link and the user's own profile in the header stay out.
        assert sorted(p["name"] for p in people.values()) == [
            "Anna Jones", "Marshall Van Alstyne", "Özgür Aksoy"]
        assert people["/in/anna-jones-1a2b"] == {
            "name": "Anna Jones", "headline": "Professor at Somewhere",
            "photo": "https://media.example.com/anna.jpg"}
        # Headline outside the link, and a photo that has not loaded yet.
        assert people["/in/marshall-van-alstyne"]["headline"] == "Writes about platforms"
        assert people["/in/marshall-van-alstyne"]["photo"] == ""
        # No headline at all: the card's own labels are not mistaken for one.
        assert people["/in/%C3%B6zg%C3%BCr"]["headline"] == ""
        assert await connections_total(page) == 3

        # Asking for more on a page with nothing more is harmless.
        await load_more_connections(page)
        assert len(await read_connections(page)) == 3
        await browser.close()


def test_complete_fetch_replaces_and_partial_fetch_only_adds(tmp_path):
    store = Store(tmp_path / "t.db")
    assert store.connection_names() == [] and store.connections_fetched_at() is None

    def p(name, headline="", photo=""):
        return {"name": name, "headline": headline, "photo": photo}

    store.save_connections({"/in/a": p("Anna Jones", "Professor", "https://x/a.jpg"), "/in/b": p("bob Stone")}, complete=True)
    assert store.connections()[0] == {"name": "Anna Jones", "headline": "Professor", "photo": "https://x/a.jpg"}
    assert store.connection_names() == ["Anna Jones", "bob Stone"]

    # Cut short: keeps what was there, picks up a changed name.
    store.save_connections({"/in/b": p("Bob Stone"), "/in/c": p("Cy Young")}, complete=False)
    assert store.connection_names() == ["Anna Jones", "Bob Stone", "Cy Young"]

    # Reached the end: anyone not on the page any more is gone.
    store.save_connections({"/in/c": p("Cy Young")}, complete=True)
    assert store.connection_names() == ["Cy Young"]
    assert store.connections_fetched_at() is not None


def test_connections_table_from_before_headlines_is_upgraded(tmp_path):
    import sqlite3

    db = sqlite3.connect(tmp_path / "old.db")
    db.execute("CREATE TABLE connections (profile TEXT PRIMARY KEY, name TEXT NOT NULL, seen_at REAL NOT NULL)")
    db.execute("INSERT INTO connections VALUES ('/in/a', 'Anna Jones', 1.0)")
    db.commit()
    db.close()

    store = Store(tmp_path / "old.db")
    assert store.connections() == [{"name": "Anna Jones", "headline": "", "photo": ""}]
