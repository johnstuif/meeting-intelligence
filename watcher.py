import os
import re
import time
import shutil
from pathlib import Path

from dotenv import load_dotenv
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from openai import OpenAI
from notion_client import Client as NotionClient


# ----------------------------
# Config
# ----------------------------
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
NOTION_API_KEY = os.getenv("NOTION_API_KEY", "").strip()
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID", "").strip()

INBOX_PATH = os.getenv("INBOX_PATH", "").strip()
PROCESSED_PATH = os.getenv("PROCESSED_PATH", "").strip()

# Model is configurable. Default keeps cost low.
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

if not all([OPENAI_API_KEY, NOTION_API_KEY, NOTION_DATABASE_ID, INBOX_PATH, PROCESSED_PATH]):
		raise SystemExit(
				"Missing config. Check .env for: OPENAI_API_KEY, NOTION_API_KEY, NOTION_DATABASE_ID, INBOX_PATH, PROCESSED_PATH"
		)

openai_client = OpenAI(api_key=OPENAI_API_KEY)
notion = NotionClient(auth=NOTION_API_KEY)

INBOX = Path(INBOX_PATH).expanduser()
PROCESSED = Path(PROCESSED_PATH).expanduser()
PROCESSED.mkdir(parents=True, exist_ok=True)


# ----------------------------
# Helpers
# ----------------------------
FILENAME_RE = re.compile(
		r"""
		^\s*
		(?P<date>\d{4}-\d{2}-\d{2})      # 2026-02-15
		\s*[-–]\s*
		(?P<title>.+?)                  # rest of title
		\s*\.(?P<ext>txt|md)\s*$
		""",
		re.VERBOSE | re.IGNORECASE,
)


def wait_for_file_stable(path: Path, timeout_sec: int = 30, stable_for_sec: float = 1.5) -> None:
		"""
		Wait until file size stops changing, so we do not read while it is still being written.
		"""
		start = time.time()
		last_size = -1
		last_change = time.time()

		while True:
				try:
						size = path.stat().st_size
				except FileNotFoundError:
						raise

				if size != last_size:
						last_size = size
						last_change = time.time()

				if time.time() - last_change >= stable_for_sec:
						return

				if time.time() - start > timeout_sec:
						return

				time.sleep(0.2)


def parse_title_and_date(filename: str):
		"""
		If filename begins with YYYY-MM-DD - ..., we will set the Notion Date property too.
		Otherwise, we only set Title.
		"""
		m = FILENAME_RE.match(filename)
		if not m:
				# Strip extension for a clean title
				return os.path.splitext(filename)[0], None

		date_str = m.group("date")
		title = m.group("title").strip()
		return title, date_str


def generate_minutes(transcript_text: str) -> str:
		system = (
				"You are an expert executive meeting analyst and leadership documentation assistant. "
				"Transform raw meeting transcripts into accurate, evidence-based meeting minutes.\n\n"
				"Rules:\n"
				"- Use only information present in the transcript.\n"
				"- Do not invent details. If unclear, write Unclear.\n"
				"- Be concise and structured.\n"
				"- Optimize for future annual review usefulness.\n"
		)

		user = (
				"Produce meeting minutes using this exact structure:\n\n"
				"Header\n"
				"1. Summary\n"
				"2. Key Discussion Points\n"
				"3. Decisions Made\n"
				"4. Action Items\n"
				"5. Coaching & Performance Signals\n"
				"6. Strategic or Organizational Signals\n"
				"7. Follow-ups & Open Questions\n"
				"8. Evidence for Annual Review\n\n"
				"Transcript:\n"
				f"{transcript_text}"
		)

		resp = openai_client.chat.completions.create(
				model=OPENAI_MODEL,
				messages=[
						{"role": "system", "content": system},
						{"role": "user", "content": user},
				],
		)
		return resp.choices[0].message.content.strip()


def create_meeting_page(title: str, date_str: str | None, minutes: str, transcript_text: str) -> None:
		properties = {
				"Title": {"title": [{"text": {"content": title}}]}
		}

		# Only set Date if we have a parseable YYYY-MM-DD in the filename
		if date_str:
				properties["Date"] = {"date": {"start": date_str}}

		# Put minutes and transcript into page content.
		# Transcript is tucked into a toggle to keep pages readable.
		def split_text(text, max_len=1900):
			return [text[i:i+max_len] for i in range(0, len(text), max_len)]


		minute_blocks = []
		for chunk in split_text(minutes):
				minute_blocks.append({
						"object": "block",
						"type": "paragraph",
						"paragraph": {
								"rich_text": [{"type": "text", "text": {"content": chunk}}]
						},
				})


		children = [
				{
						"object": "block",
						"type": "heading_2",
						"heading_2": {"rich_text": [{"type": "text", "text": {"content": "Meeting Minutes"}}]},
				},
				*minute_blocks,
				{
						"object": "block",
						"type": "toggle",
						"toggle": {
								"rich_text": [{"type": "text", "text": {"content": "Raw Transcript"}}],
								"children": [
										{
												"object": "block",
												"type": "code",
												"code": {
														"language": "plain text",
														"rich_text": [{"type": "text", "text": {"content": transcript_text[:1900]}}],
												},
										}
								],
						},
				},
		]

		notion.pages.create(
				parent={"database_id": NOTION_DATABASE_ID},
				properties=properties,
				children=children,
		)


def move_to_processed(src: Path) -> Path:
		dst = PROCESSED / src.name
		if dst.exists():
				stem = src.stem
				suffix = src.suffix
				dst = PROCESSED / f"{stem} ({int(time.time())}){suffix}"
		shutil.move(str(src), str(dst))
		return dst


# ----------------------------
# Watcher
# ----------------------------
class TranscriptHandler(FileSystemEventHandler):
		def on_created(self, event):
				if event.is_directory:
						return

				path = Path(event.src_path)

				# Only watch .txt or .md
				if path.suffix.lower() not in [".txt", ".md"]:
						return

				# Ignore temp files
				if path.name.startswith(".") or path.name.endswith(".tmp"):
						return

				try:
						wait_for_file_stable(path)
						transcript_text = path.read_text(errors="ignore").strip()
						if not transcript_text:
								print(f"Skipped empty file: {path.name}")
								move_to_processed(path)
								return

						title, date_str = parse_title_and_date(path.name)

						print(f"Processing: {path.name}")
						minutes = generate_minutes(transcript_text)

						create_meeting_page(
								title=title,
								date_str=date_str,
								minutes=minutes,
								transcript_text=transcript_text,
						)

						moved = move_to_processed(path)
						print(f"Done. Moved to: {moved}")

				except Exception as e:
						print(f"ERROR processing {path.name}: {e}")


if __name__ == "__main__":
		print(f"Watching: {INBOX}")
		observer = Observer()
		observer.schedule(TranscriptHandler(), str(INBOX), recursive=False)
		observer.start()

		try:
				while True:
						time.sleep(1)
		except KeyboardInterrupt:
				observer.stop()

		observer.join()
