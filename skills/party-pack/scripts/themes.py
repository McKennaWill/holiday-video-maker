"""Color themes and one small drawing each. All drawings are simple original shapes."""
import re


def _t(light, dark, art):
    keys = ("bg", "card", "ink", "line", "accent", "onaccent", "head", "onhead", "mark")
    return {"light": dict(zip(keys, light.split())), "dark": dict(zip(keys, dark.split())), "art": art}


def _art(label, body):
    return f'<svg class="art" viewBox="0 0 120 96" role="img" aria-label="{label}">{body}</svg>'


_FLAKE = "".join(f'<path transform="rotate({a} 60 48)" d="M60 48V8M60 20l-9-8M60 20l9-8M60 32l-7-6M60 32l7-6"/>' for a in range(0, 360, 60))
_BURST = "".join(f'<path transform="rotate({a} 60 46)" d="M60 34V10"/><circle transform="rotate({a + 22} 60 46)" cx="60" cy="18" r="3"/>' for a in range(0, 360, 45))
_PETALS = "".join(f'<ellipse transform="rotate({a} 60 48)" cx="60" cy="14" rx="5" ry="13"/>' for a in range(0, 360, 45))

THEMES = {
    "winter": _t("#f2f7fc #ffffff #10233a #52708f #1d5c96 #ffffff #14395f #ffffff #14517f",
                 "#0c1626 #16253a #eef5ff #7f9cc0 #9fd0ff #08182b #14395f #ffffff #a9d5ff",
                 _art("A snowflake", f'<g stroke="#fff" stroke-width="4" stroke-linecap="round" fill="none">{_FLAKE}</g>')),
    "newyear": _t("#f7f5fb #ffffff #1c1533 #6d628f #4b2e99 #ffffff #1c1247 #ffffff #4b2e99",
                  "#0d0a1c #1c1733 #f4f0ff #8f83bd #ffd766 #1c1247 #1c1247 #ffffff #ffd766",
                  _art("A firework", f'<g stroke="#ffd766" stroke-width="5" stroke-linecap="round" fill="#ff9ed2">{_BURST}</g>')),
    "valentines": _t("#fff4f6 #ffffff #3d0d1c #a04d63 #a81e4a #ffffff #8c163c #ffffff #9c1a43",
                     "#22090f #3a121d #ffeef2 #c06b81 #ffabc0 #3d0618 #6e1230 #ffffff #ffb3c6",
                     _art("Two hearts", '<path fill="#ffc2d1" d="M46 82C6 56 12 22 30 20c8-1 13 4 16 9 3-5 8-10 16-9 18 2 24 36-16 62z"/><path fill="#fff" d="M84 62C60 46 64 27 74 26c5-1 8 2 10 5 2-3 5-6 10-5 10 1 14 20-10 36z"/>')),
    "spring": _t("#f6faf0 #ffffff #1b2e12 #5d7b47 #356b1f #ffffff #cfe8b4 #1b2e12 #2f611b",
                 "#111b0c #1e2d16 #f1fae9 #7ea366 #b7e58f #142408 #28451a #ffffff #b7e58f",
                 _art("A tulip", '<path stroke="#3d7a26" stroke-width="6" fill="none" d="M60 96V50"/><path fill="#3d7a26" d="M60 92C40 90 30 74 32 62c14 4 26 14 28 30z"/><path fill="#d6336c" d="M40 14l10 12 10-18 10 18 10-12c6 26-2 42-20 42S34 40 40 14z"/>')),
    "summer": _t("#fffaf0 #ffffff #2b2008 #8a6d24 #0b6277 #ffffff #9fdcea #08303b #0b6277",
                 "#0a1d24 #12303a #f0fbff #5f97a6 #ffd866 #2b2008 #0d4453 #ffffff #ffd866",
                 _art("A sun", f'<g fill="#ffb703">{_PETALS}<circle cx="60" cy="48" r="24"/></g>')),
    "halloween": _t("#fff6ee #ffffff #2b1408 #9a5a32 #9c3d00 #ffffff #3a1c0c #ffffff #8f3800",
                    "#1c0f08 #31190c #fff2e8 #a8714c #ffb35c #2b1408 #3a1c0c #ffffff #ffc27a",
                    _art("A smiling pumpkin", '<path fill="#5a8f29" d="M56 20q0-14 12-16l3 6q-7 3-6 12z"/><g fill="#f77f00"><ellipse cx="38" cy="56" rx="28" ry="36"/><ellipse cx="82" cy="56" rx="28" ry="36"/><ellipse cx="60" cy="56" rx="28" ry="38"/></g><path fill="#2b1408" d="M36 48l9-12 9 12zM66 48l9-12 9 12zM34 64q26 30 52 0l-10 6-6-5-10 8-10-8-6 5z"/>')),
    "harvest": _t("#fbf6ec #ffffff #2e2110 #8a6a3a #7a4b0c #ffffff #5b3a10 #ffffff #704408",
                  "#1c1509 #2f2412 #fdf4e2 #a2834f #f2c14e #2e2110 #4a300d #ffffff #f2c14e",
                  _art("An apple and a leaf", '<path fill="#e5533d" d="M46 32c-22-8-32 12-28 30 4 20 18 34 28 26 10 8 24-6 28-26 4-18-6-38-28-30z"/><path stroke="#fff2d8" stroke-width="5" fill="none" d="M46 32q0-16 10-22"/><path fill="#f2c14e" d="M72 76c2-30 18-42 40-40 0 26-14 42-40 40z"/>')),
    "birthday": _t("#f6f5ff #ffffff #1f1a40 #6b64a3 #5236c7 #ffffff #ffe1ef #3d0c2a #4a2fbd",
                   "#14112b #221e44 #f3f1ff #8a82c4 #ff9ecb #3d0c2a #2e2566 #ffffff #ffb1d6",
                   _art("A birthday cake", '<rect x="20" y="52" width="80" height="38" rx="6" fill="#c2477f"/><path fill="#fff" d="M20 58q0-10 10-10h60q10 0 10 10v6q-7 8-13 0-7 8-13 0-7 8-14 0-7 8-13 0-7 8-14 0-6 8-13 0z"/><path stroke="#5236c7" stroke-width="6" d="M40 48V28M60 48V24M80 48V28"/><g fill="#ffb703"><circle cx="40" cy="20" r="6"/><circle cx="60" cy="16" r="6"/><circle cx="80" cy="20" r="6"/></g>')),
    "plain": _t("#f7f7f5 #ffffff #1d1d1b #6f6f68 #1d4f91 #ffffff #2c3440 #ffffff #1d4f91",
                "#121314 #222426 #f3f3f1 #83878c #a9cbff #0d1b31 #2c3440 #ffffff #a9cbff",
                _art("A star", '<path fill="#ffd166" d="M60 6l12 28 31 3-23 20 7 31-27-16-27 16 7-31-23-20 31-3z"/>')),
}

WORDS = (("halloween", "halloween|spooky"), ("newyear", r"new[ _-]?year"), ("valentines", "valentine"), ("birthday", "birthday"),
         ("harvest", "harvest|thanksgiving|autumn|fall"), ("spring", "spring|easter"), ("summer", "summer"),
         ("winter", "winter|christmas|holiday|hanukkah|solstice|snow"))


def pick(occasion):
    text = str(occasion).lower()
    return next((name for name, pattern in WORDS if re.search(rf"\b(?:{pattern})", text) or name == text), "plain")


def css(name):
    t = THEMES[pick(name)]
    block = lambda c: "".join(f"--{k}:{v};" for k, v in c.items())
    return f":root{{color-scheme:light dark;{block(t['light'])}}}@media(prefers-color-scheme:dark){{:root{{{block(t['dark'])}}}}}"
