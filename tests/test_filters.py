"""Filter rules. This is the logic that decides what gets liked, so it gets the
most attention: every combination of the lists, and every way a block can
override an allow.
"""

import pytest

from app.config import Filters
from app.filters import Post, decide


def f(**kw):
    """Filters with the defaults the tests care about, overridden per case."""
    base = dict(
        poster_allow=[],
        poster_block=[],
        liker_allow=[],
        liker_block=[],
        skip_suggested=True,
    )
    base.update(kw)
    return Filters(**base)


def post(**kw):
    base = dict(urn="urn:li:activity:1", author="Peter Smith", likers=[])
    base.update(kw)
    return Post(**base)


# --- structural rules, whatever the lists say ------------------------------

@pytest.mark.parametrize("lists", [{}, {"poster_allow": ["Peter"]}, {"liker_allow": ["Peter"]}])
def test_already_liked_is_never_liked_again(lists):
    d = decide(post(already_liked=True), f(**lists))
    assert d.like is False
    assert "already liked" in d.reason


@pytest.mark.parametrize("lists", [{}, {"poster_allow": ["Peter"]}, {"liker_allow": ["Peter"]}])
def test_card_without_like_button_is_skipped(lists):
    d = decide(post(likeable=False), f(**lists))
    assert d.like is False


def test_suggested_is_skipped_when_configured():
    assert decide(post(is_suggested=True), f()).like is False


def test_suggested_is_liked_when_the_user_allows_it():
    assert decide(post(is_suggested=True), f(skip_suggested=False)).like


# --- empty allow lists: everyone not blocked --------------------------------

def test_empty_allow_lists_like_an_ordinary_post():
    d = decide(post(), f())
    assert d.like
    assert "allow lists are empty" in d.reason


def test_empty_allow_lists_like_anyone_not_blocked():
    assert decide(post(author="Anna Jones"), f(poster_block=["Peter"])).like


def test_block_list_stops_the_named_poster():
    d = decide(post(author="Peter Smith"), f(poster_block=["Peter"]))
    assert d.like is False
    assert "block list" in d.reason


def test_block_list_stops_a_post_on_its_liker():
    d = decide(
        post(author="Anna Jones", likers=["Peter Smith"]), f(liker_block=["Peter"])
    )
    assert d.like is False
    assert "liker" in d.reason


# --- allow lists in use: only those people ----------------------------------

def test_allowed_poster_is_liked():
    d = decide(post(author="Peter Smith"), f(poster_allow=["Peter"]))
    assert d.like
    assert "allow list" in d.reason


def test_everyone_else_is_ignored_once_an_allow_list_is_used():
    d = decide(post(author="Anna Jones"), f(poster_allow=["Peter"]))
    assert d.like is False
    assert "nobody on the allow lists" in d.reason


def test_post_liked_by_a_watched_person_is_liked():
    """The headline case from the brief: only like what Peter has liked."""
    d = decide(
        post(author="Someone Random", likers=["Peter Smith"]),
        f(liker_allow=["Peter"]),
    )
    assert d.like
    assert "Peter Smith" in d.reason


def test_one_allow_list_alone_already_narrows_things_down():
    """A name on liker_allow is enough: an unrelated poster no longer counts,
    even though poster_allow itself is empty."""
    d = decide(post(author="Anna Jones", likers=["Bob Brown"]), f(liker_allow=["Peter"]))
    assert d.like is False


def test_both_allow_lists_work_side_by_side():
    """Follow some people's own posts and other people's likes at once."""
    lists = f(poster_allow=["Anna"], liker_allow=["Peter"], poster_block=["Bob"])
    # Anna wrote it.
    assert decide(post(author="Anna Jones"), lists).like
    # Peter liked it.
    assert decide(post(author="Someone Random", likers=["Peter Smith"]), lists).like
    # Neither.
    assert decide(post(author="Someone Random", likers=["Carol White"]), lists).like is False
    # Peter liked it, but Bob wrote it.
    assert decide(post(author="Bob Brown", likers=["Peter Smith"]), lists).like is False


def test_block_beats_allow():
    """Blocked poster wins even though a watched liker matched."""
    d = decide(
        post(author="Blocked Guy", likers=["Peter Smith"]),
        f(liker_allow=["Peter"], poster_block=["Blocked Guy"]),
    )
    assert d.like is False
    assert "block list" in d.reason


def test_blocked_liker_beats_allowed_poster():
    d = decide(
        post(author="Peter Smith", likers=["Blocked Guy"]),
        f(poster_allow=["Peter"], liker_block=["Blocked Guy"]),
    )
    assert d.like is False


# --- name matching ----------------------------------------------------------

def test_matching_is_case_insensitive_and_ignores_extra_whitespace():
    d = decide(post(author="  peter   SMITH \n"), f(poster_allow=["Peter Smith"]))
    assert d.like


def test_matching_is_substring_so_a_first_name_is_enough():
    assert decide(post(author="Peter Smith"), f(poster_allow=["Peter"])).like


def test_substring_matching_can_over_match():
    """Documents a known sharp edge: 'Peter' also catches 'Peterson'.

    Kept deliberately, because requiring full names would make the feature
    useless in practice - LinkedIn names carry emoji and credentials.
    """
    assert decide(post(author="Ann Peterson"), f(poster_allow=["Peter"])).like


def test_empty_author_does_not_match_an_allow_list():
    d = decide(post(author=""), f(poster_allow=["Peter"]))
    assert d.like is False
