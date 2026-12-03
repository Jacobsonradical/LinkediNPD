<p align="center"><img src="assets/icons/icon-128.png" alt="LinkediNPD" width="112"></p>
<h1 align="center">LinkediNPD</h1>

Automatically likes the posts in your LinkedIn feed, slowly and on your terms.

LinkedIn runs on performed enthusiasm. Being liked is how a post travels, so
everybody wants your like, and clicking that button all day is a chore nobody
should actually be doing by hand. This does it for you, at roughly one like
every five to ten minutes, with filters so you decide whose posts count.

It runs entirely inside Docker and is controlled from a small dashboard in your
browser. There is no LinkedIn API for this, so it drives a real Chromium.

---

## What it does

- Scans your feed from the top, likes what passes your filters, then scrolls on.
- **One like per interval**, randomised between 5 and 10 minutes by default,
  with a hard daily cap. This is deliberately slow. It is not a growth hack.
- Skips anything already liked, including across restarts.
- Skips **Suggested** and **Promoted** posts, which come from outside your network.
- Reloads the feed and starts again from the top when it runs out.
- Remembers your LinkedIn session, so you log in once.

### Choosing what gets liked

There are four name lists and no mode to pick:

| List | Meaning |
|---|---|
| `poster_allow` | Only like posts **written by** these people. |
| `liker_allow` | Only like posts **liked by** these people. |
| `poster_block` | Never like posts written by these people. |
| `liker_block` | Never like posts these people have liked. |

Posters are who wrote the post; likers are the people named in the grey line
above it ("Peter Smith and 3 others like this").

- **Both allow lists empty:** everything in the feed is liked, minus the block
  lists.
- **A name on either allow list:** only posts by someone on `poster_allow`, or
  liked by someone on `liker_allow`, are liked. The two lists work side by
  side, so you can follow some people's own posts and other people's likes at
  the same time.
- **Block always beats allow.** If someone is on a block list the post is not
  liked, whatever else matches.

So `liker_allow: ["Peter"]` means *only like what Peter has liked*, and adding
`poster_block: ["Recruiter Bob"]` means *but never Bob's posts, even then*.

Names match as case-insensitive substrings, so `Peter` catches `Peter Smith` —
and also `Ann Peterson`, so keep them specific enough to mean what you want.

Mind the first rule: clearing both allow lists switches to liking everything.
The Settings page spells out what the lists currently add up to before you
save.

---

## Install

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/)
(Windows 10/11, macOS) or Docker Engine + Compose (Linux). Nothing else — no
Python, no browser drivers on your machine.

The examples below put the project in your home folder and use `sudo` for
Docker commands on Linux. With Docker Desktop on Windows or macOS, leave out
`sudo`. Run the commands one line at a time; if one fails, sort that out before
going on.

```bash
cd ~
git clone https://github.com/Jacobsonradical/LinkediNPD.git
cd ~/LinkediNPD

# Your settings. Both copies are gitignored, so your lists stay private.
cp .env.example .env
cp config/config.example.yml config/config.yml

sudo docker compose up -d --build
```

Every later `docker compose` command is run from that same `~/LinkediNPD`
folder.

The first build pulls Chromium and takes a few minutes.

### Log in, once

```bash
sudo docker compose logs linkedinpd
```

The log prints two links. Open the **dashboard** one
(`http://127.0.0.1:8765/#token=...`) and bookmark it — the token is part of
the link and does not change between restarts.

The dashboard will say LinkedIn is not logged in and show a **Log in to
LinkedIn** button. Click it: a new tab opens showing the container's own
browser, already connected, sitting on LinkedIn's login page. Sign in there
exactly as you normally would, 2FA included, then close that tab. The session
is kept in a Docker volume; you will not do this again unless LinkedIn signs
you out.

The engine starts **paused** so nothing is liked before you have set your
filters. Open **Settings** at the top of the page, then come back and click
**Resume**.

### The dashboard

Everything happens here:

- **Likes** — today against the daily cap, all-time, and a countdown to the
  next one.
- **Controls** — **Pause**, **Resume**, **Like now** (skip the wait). Pause is
  the everyday stop; to shut the whole thing down use `sudo docker compose stop`,
  and `sudo docker compose up -d` to bring it back.

**Settings** is its own page, reached from the top bar:

- **Who gets a like** — the four name lists, one name per line. **+ Add from
  connections** above a list opens a picker over the page: photo, name and
  headline of each connection, a search box, tick as many as you like and add
  them in one go. Anyone else can be typed straight into the list. Tick **Same
  people in both lists** when the two lists of a group should match: they are
  merged, and from then on a name added to one is added to the other.
- **Your connections** — **Fetch my connections** opens your connections page
  in a second tab of the container's browser and reads names, headlines and photo links, a batch
  every few seconds (about two minutes for 250 people). It only runs when you
  press it; press it again after you have added people. LinkedIn's own total
  can be a few higher than the list it actually shows.
- **Pace and behaviour** — skip suggested, start paused, minutes between
  likes, daily cap.

**Save** validates first and refuses anything the engine would refuse at
startup; the change applies from the next post, no restart.
- **Live events** — one entry per post seen, in a fixed shape:

  ```
  Poster: Jane Doe
  Likers: Peter Smith, Anna Jones
  Whether to like: yes
  Reason: liker 'Peter Smith' matches allow list entry 'Peter'
  ```

  plus a summary at the start of each pass and a green line for every like.
- **Live browser view ↗** (header) — watch the container's browser do it.
  Port 6080 is only that view; `http://127.0.0.1:6080/` is a landing page
  pointing back to the dashboard.

---

## Configuring

The Settings page writes `config/config.yml`. You can also edit
that file by hand — it is mounted into the container, so a restart is enough,
no rebuild:

```bash
sudo docker compose restart
```

`config/config.example.yml` documents every field.

```yaml
filters:
  liker_allow: ["Peter", "Anna Jones"]
  poster_block: ["Recruiter Bob"]
  skip_suggested: true

pacing:
  min_seconds_between_likes: 300   # 5 min
  max_seconds_between_likes: 600   # 10 min
  max_likes_per_day: 40
```

Anything under 60 seconds is rejected at startup on purpose.

---

## Updating

```bash
cd ~/LinkediNPD
git pull
sudo docker compose up -d --build
```

Your login, your like history and your config all live outside the image, so an
update never costs you them.

To check what version is running:

```bash
sudo docker compose logs --tail 20 linkedinpd
```

---

## Changing networks and VPNs

Docker gives a container the host's DNS servers once, when it starts. Move the
laptop to another network or connect a VPN and those servers can stop
answering, which used to leave the log full of `ERR_NAME_NOT_RESOLVED`.

The container now keeps two public resolvers (`1.1.1.1` and `8.8.8.8`) as a
fallback. Your own DNS is always asked first; the fallback only answers when it
cannot, at a cost of about a second per lookup. Nothing to set up.

To use different resolvers, or none, set `DNS_FALLBACK` in `.env` (see
`.env.example`) and run `sudo docker compose up -d`. On a network that blocks
outside DNS the fallback cannot help, and `sudo docker compose restart` is the
fix.

---

## Uninstalling

```bash
sudo docker compose down            # stop, keep the session and history
sudo docker compose down -v         # also delete the LinkedIn session and history
```

`-v` drops the volume, which means logging in again next time.

---

## Security

The point of this section is that the container holds a live, logged-in
LinkedIn session. That is worth protecting.

- **Both ports bind to `127.0.0.1` only.** Neither the dashboard nor the live
  browser view is reachable from your network. Do not "fix" this by changing
  it to `0.0.0.0`.
- **The dashboard needs a token** on every API call. It is generated on first
  run, stored in the volume at `0600`, and lives in the URL fragment so it never
  reaches a server log or a `Referer` header. A malicious page in your browser
  can send requests to localhost but cannot read the responses, so it cannot
  learn the token or forge a call.
- **The live browser view has its own generated password**, and the screen
  server behind it listens only inside the container. The password is carried
  in the links the dashboard hands you, so there is nothing to type — it still
  matters, because a WebSocket is not covered by the same-origin policy and
  without it any page you visited could drive that browser.
- **No LinkedIn credentials are ever stored.** There is no password field
  anywhere in this project. You log in by hand and only the resulting session
  cookie lives in the Docker volume.
- `.env`, `config/config.yml` and the whole `state/` directory are gitignored.
  Never commit the volume contents.

---

## Development

```bash
pip install -r requirements-dev.txt
playwright install chromium
pytest
```

The tests run without Docker and without touching LinkedIn. The pages in
`tests/fixtures/` are stand-in feeds built to match `config/selectors.yml`, so
the scan-and-filter path is covered end to end, and the filter rules themselves
are tested against every combination of the lists.

Layout:

```
app/
  config.py    settings loading and validation
  filters.py   the like / don't-like decision (pure, no browser)
  feed.py      everything that touches the LinkedIn DOM
  engine.py    the scan-like-wait loop
  state.py     SQLite: liked posts, counters, event log
  web/         dashboard API and page
config/
  config.yml     your settings
  selectors.yml  LinkedIn selectors, patch here when the site changes
```
