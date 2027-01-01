# /// script
# requires-python = ">=3.10"
# dependencies = ["markdownify>=1.2", "pillow"]
# ///
"""Stage one open ChatGPT thread from Chrome on macOS as Markdown and per-turn files.

Requires osascript and Chrome's JavaScript from Apple Events permission. The
offline tests exercise mixed turns and file collisions. Check DOM selectors and
download button labels against a live tab when ChatGPT changes its layout.
"""

import argparse
import base64
import io
import json
import re
import secrets
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import quote, urlsplit

from markdownify import markdownify
from PIL import Image


def apple(code):
    script = (
        """if application "Google Chrome" is not running then error "Chrome is closed"
tell application "Google Chrome"
"""
        + code
        + "\nend tell"
    )
    result = subprocess.run(
        ["osascript", "-"], input=script, text=True, capture_output=True, timeout=60
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()


def find_tab(url):
    result = apple(f'''
    repeat with w in windows
        repeat with i from 1 to count tabs of w
            set u to URL of tab i of w
            set targetURL to "{url}"
            if u is targetURL or u starts with (targetURL & "?") or u starts with (targetURL & "#") or u is (targetURL & "/") then
                set targetID to id of tab i of w
                return {{id of w, targetID}}
            end if
        end repeat
    end repeat
    error "Open the requested conversation in Chrome first"''')
    return [int(x) for x in result.split(",")]


# Limit all queries to message containers. The thread scroller also contains the draft.
DOM = r"""
const scroller = document.querySelector('main .thread-scroll-container');
const scrollToY = top => {
  scroller.scrollTo({top,behavior:'instant'});
  scroller.dispatchEvent(new Event('scroll'));
};
const turns = [...document.querySelectorAll('main [data-turn-key]')];
const uploads = '[data-accepted-prompt-id]';
const pictures = t => {
  const seen = new Set();
  // A gallery shows the currently selected image before its ordered thumbnails.
  const images = [...t.querySelectorAll('[data-accepted-prompt-id] img,[data-response-body] img')];
  const thumbnails = new Set(images.filter(i=>i.closest('[aria-label^="Show generated image"]'))
                                   .map(i=>i.currentSrc || i.src));
  return images.filter(i => {
    const src = i.currentSrc || i.src;
    if (!src) return !!i.alt;
    if (thumbnails.has(src) && !i.closest('[aria-label^="Show generated image"]')) return false;
    if (seen.has(src)) return false;
    seen.add(src);
    return true;
  });
};
const cards = t => [...t.querySelectorAll('button[aria-label="Download file"]')];
const filename = b => b.parentElement.parentElement.innerText.trim().split('\n')[0];
"""

READ = r"""
const prompt = turn.querySelector(uploads);
const response = turn.querySelector('[data-final-response]');
const body = [...turn.querySelectorAll('[data-final-response] [data-markdown-text-style]')];
if (!body.length && response) body.push(response);
const html = body.map(node => {
  const copy = node.cloneNode(true);
  const offset = copy.querySelector('h1') ? 3 : 2;
  for (const el of copy.querySelectorAll('h1,h2,h3,h4,h5,h6')) {
    const heading = document.createElement('h' + Math.min(6, Number(el.tagName[1]) + offset));
    heading.append(...el.childNodes);
    el.replaceWith(heading);
  }
  for (const el of copy.querySelectorAll('[data-markdown-copy="inline-code"]')) {
    const code = document.createElement('code');
    code.textContent = el.textContent;
    el.replaceWith(code);
  }
  copy.querySelectorAll('img,button,svg,script,style,[data-markdown-copy="exclude"]').forEach(e=>e.remove());
  for (const a of copy.querySelectorAll('a')) {
    if (!/^https?:/.test(a.href) || /[?&]sig=|\/backend-api\//.test(a.href)) a.removeAttribute('href');
  }
  return copy.innerHTML;
}).join('\n');
return {prompt:prompt?.innerText, html,
  images:pictures(turn).map(i=>[!!i.closest(uploads),i.alt || i.closest('[aria-label]')?.ariaLabel || 'Image']),
  files:cards(turn).map(filename)};
"""


def read_image(js, index):
    key = "__localCopy" + secrets.token_hex(8)
    try:
        ok = js(f"""
          const img = pictures(turn)[{index}];
          const src = img?.currentSrc || img?.src || '';
          if (!(src.startsWith('blob:https://chatgpt.com/') || src.startsWith('data:image/') ||
                src.startsWith('https://chatgpt.com/backend-api/estuary/content?'))) return false;
          const state = window.{key} = {{}};
          fetch(src).then(async r => {{
            if (!r.ok) throw Error();
            const blob = await r.blob();
            const reader = new FileReader();
            reader.onload = () => {{ state.data = reader.result.split(',')[1]; state.size = blob.size }};
            reader.onerror = () => state.size = -1;
            reader.readAsDataURL(blob);
          }}).catch(()=>state.size=-1);
          return true;
        """)
        if ok:
            for _ in range(40):
                size = js(f"return window.{key}?.size ?? 0")
                if size < 0:
                    break
                if size:
                    data = base64.b64decode(js(f"return window.{key}.data"), validate=True)
                    if len(data) == size:
                        with Image.open(io.BytesIO(data)) as image:
                            image.load()
                            return data, image.format.lower()
                    break
                time.sleep(0.25)
    finally:
        js(f"delete window.{key}; return true")
    raise ValueError("Could not read image")


def download(js, name, folder):
    path = Path.home() / "Downloads" / name
    if (
        not name
        or name.startswith(".")
        or Path(name).name != name
        or path.exists()
        or path.is_symlink()
        or path.with_name(name + ".crdownload").exists()
        or (folder / name).exists()
    ):
        return False
    if not js(f"""const buttons = cards(turn).filter(b=>filename(b)==={json.dumps(name, ensure_ascii=False)});
                  if (buttons.length!==1) return false;
                  buttons[0].click(); return true"""):
        return False
    for _ in range(60):
        time.sleep(0.35)
        if path.is_file() and not path.is_symlink() and path.stat().st_size:
            shutil.move(path, folder / name)
            return True
    return False


def save_turn(js, out, n, files):
    item = js(READ)
    folder = out / f"Turn-{n:02}"
    prompt, answer = [], []
    missing = []

    def link(name):
        return quote((folder / name).relative_to(out).as_posix())

    for index, (user, alt) in enumerate(item["images"]):
        side = prompt if user else answer
        label = alt.replace("[", "(").replace("]", ")").replace("\n", " ")
        try:
            data, ext = read_image(js, index)
        except (ValueError, OSError):
            missing.append(label)
            continue
        folder.mkdir(exist_ok=True)
        name = f"{index + 1:02}-{'upload' if user else 'response'}.{ext}"
        (folder / name).write_bytes(data)
        side.append(f"![{label}]({link(name)})")
    if item.get("prompt") is None:
        missing.append("user message")
    else:
        prompt.append(item["prompt"])
    text = markdownify(item["html"], heading_style="ATX", bullets="-").strip()
    if not text and not answer and not item["files"]:
        missing.append("response")
    answer.append(text)
    for name in item["files"]:
        folder.mkdir(exist_ok=True)
        if files and download(js, name, folder):
            answer.append(f"[{name}]({link(name)})")
        else:
            missing.append(name)
    blocks = [f"## Turn {n}", "### You", *prompt, "### ChatGPT", *answer]
    if missing:
        blocks.append("**Check source** — " + ", ".join(missing))
    with (out / "Transcript.md").open("a") as f:
        f.write("\n" + "\n\n".join(filter(None, blocks)) + "\n")
    print(
        f"Turn {n}: {len(item['images'])} images, {len(item['files'])} files, check {missing}",
        flush=True,
    )
    return bool(missing)


def capture(url, out, files):
    win, tab = find_tab(url)
    top = None

    def js(code, key=None):
        script = f"""JSON.stringify((()=>{{
          if (location.origin+location.pathname.replace(/\\/$/,'') !== '{url}') return null;
          {DOM}
          const turn = turns.find(t=>t.dataset.turnKey==={json.dumps(key)});
          if ({json.dumps(key)} && !turn) return null;
          {code}
        }})())"""
        result = apple(f'''set w to window id {win}
        return execute tab id "{tab}" of w javascript {json.dumps(script, ensure_ascii=False)}''')
        if result in ("", "null", "undefined"):
            raise RuntimeError("Conversation or visible turns changed. Check the partial capture.")
        return json.loads(result)

    seen = set()
    incomplete = False
    try:
        title, top = js("return [document.title, scroller.scrollTop]")
        (out / "Transcript.md").write_text(f"# {title}\n\n[Original conversation]({url})\n")
        js("scrollToY(0); return true")
        while True:
            time.sleep(0.5)
            keys = js("""return turns.filter(t=>t.getBoundingClientRect().top < scroller.getBoundingClientRect().bottom)
                                  .map(t=>t.dataset.turnKey)""")
            for key in keys:
                if key and key not in seen:
                    seen.add(key)
                    incomplete |= save_turn(lambda code: js(code, key), out, len(seen), files)
            if not js("""const s=scroller;
                if (s.scrollTop+s.clientHeight >= s.scrollHeight-2) return false;
                const before=s.scrollTop;
                scrollToY(before+s.clientHeight*.85);
                return s.scrollTop>before"""):
                break
        if not js(
            "return turns.some(t => t.getBoundingClientRect().bottom >= scroller.getBoundingClientRect().top)"
        ):
            raise RuntimeError("No rendered turn at the bottom. Check whether Chrome hid the tab.")
        if not seen:
            raise RuntimeError("No turns detected. Inspect the page structure before continuing.")
        if incomplete:
            raise SystemExit("Check flagged items in the draft.")
    finally:
        if top is not None:
            js(f"scrollToY({top}); return true")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("url")
    cli.add_argument("directory", type=Path, help="New staging directory")
    cli.add_argument(
        "--files",
        action="store_true",
        help="Click matching file cards and collect new downloads from ~/Downloads",
    )
    args = cli.parse_args()
    parts = urlsplit(args.url)
    url = f"{parts.scheme}://{parts.netloc}{parts.path.rstrip('/')}"
    if not re.fullmatch(r"https://chatgpt\.com/(?:g/[\w-]+/)?c/[\w-]+", url):
        cli.error("Expected a chatgpt.com conversation URL")
    if not shutil.which("osascript"):
        cli.error("Live capture requires Chrome on macOS and osascript")
    try:
        args.directory.mkdir(mode=0o700)
        capture(url, args.directory, args.files)
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        cli.exit(1, f"Capture stopped. {exc}\n")
