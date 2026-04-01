import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from core import create_task, get_task_by_id, list_tasks, soft_delete_task, update_task


VALID_STATUSES = {"pending", "in_progress", "completed"}
VALID_PRIORITIES = {1, 2, 3}


class TaskHandler(BaseHTTPRequestHandler):
	# Send a JSON response back to client.
	def send_json(self, status_code, data):
		body = json.dumps(data, default=str).encode("utf-8")
		self.send_response(status_code)
		self.send_header("Content-Type", "application/json")
		self.send_header("Content-Length", str(len(body)))
		self.end_headers()
		self.wfile.write(body)

	# Read JSON request body and return it as dict.
	def read_json(self):
		content_length = int(self.headers.get("Content-Length", 0))
		raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
		return json.loads(raw_body.decode("utf-8"))

	# Parse URL once and return parsed object + normalized path.
	def get_parsed_and_normalized_path(self):
		parsed = urlparse(self.path)
		normalized_path = parsed.path.rstrip("/") or "/"
		return parsed, normalized_path

	def do_POST(self):
		# We only support POST /tasks for now.
		_, normalized_path = self.get_parsed_and_normalized_path()
		if normalized_path != "/tasks":
			self.send_json(404, {"error": "Route not found"})
			return

		try:
			data = self.read_json()
		except json.JSONDecodeError:
			self.send_json(400, {"error": "Invalid JSON payload"})
			return

		title = str(data.get("title", "")).strip()
		raw_status = str(data.get("status", "pending"))
		status = raw_status.strip().lower().replace("-", "_").replace(" ", "_")
		raw_priority = data.get("priority", 2)
		description = data.get("description")
		due_date = data.get("due_date")

		try:
			priority = int(raw_priority)
		except (TypeError, ValueError):
			self.send_json(400, {"error": "priority must be 1, 2, or 3"})
			return

		if not title:
			self.send_json(400, {"error": "title is required"})
			return

		if status not in VALID_STATUSES:
			self.send_json(
				400,
				{"error": "status must be one of pending, in_progress, completed"},
			)
			return

		if priority not in VALID_PRIORITIES:
			self.send_json(400, {"error": "priority must be 1, 2, or 3"})
			return

		if description is not None:
			description = str(description).strip() or None

		if due_date is not None:
			due_date = str(due_date).strip()
			# Validate due_date format (YYYY-MM-DD)
			if not due_date:
				due_date = None
			else:
				try:
					# Simple validation: check format is YYYY-MM-DD
					parts = due_date.split("-")
					if len(parts) != 3 or not all(p.isdigit() for p in parts):
						self.send_json(400, {"error": "due_date must be in YYYY-MM-DD format"})
						return
				except:
					self.send_json(400, {"error": "due_date must be in YYYY-MM-DD format"})
					return

		task = create_task(title=title, status=status, priority=priority, description=description, due_date=due_date)
		self.send_json(201, task)

	def do_GET(self):
		parsed, normalized_path = self.get_parsed_and_normalized_path()

		if normalized_path.startswith("/tasks/"):
			task_id_str = normalized_path.split("/")[-1]
			if not task_id_str.isdigit():
				self.send_json(400, {"error": "task id must be an integer"})
				return

			task = get_task_by_id(int(task_id_str))
			if task is None:
				self.send_json(404, {"error": "Task not found"})
				return

			self.send_json(200, task)
			return

		if normalized_path != "/tasks":
			self.send_json(404, {"error": "Route not found"})
			return

		query_params = parse_qs(parsed.query)
		raw_status = query_params.get("status", [None])[0]
		raw_priority = query_params.get("priority", [None])[0]
		raw_search_text = query_params.get("q", [None])[0]

		status = None
		if raw_status is not None:
			status = raw_status.strip().lower().replace("-", "_").replace(" ", "_")
			if status not in VALID_STATUSES:
				self.send_json(
					400,
					{"error": "status must be one of pending, in_progress, completed"},
				)
				return

		priority = None
		if raw_priority is not None:
			try:
				priority = int(raw_priority)
			except (TypeError, ValueError):
				self.send_json(400, {"error": "priority must be 1, 2, or 3"})
				return

			if priority not in VALID_PRIORITIES:
				self.send_json(400, {"error": "priority must be 1, 2, or 3"})
				return

		search_text = None
		if raw_search_text is not None:
			search_text = raw_search_text.strip()
			if not search_text:
				search_text = None

		tasks = list_tasks(status=status, priority=priority, search_text=search_text)
		self.send_json(200, tasks)

	def _handle_update(self):
		_, normalized_path = self.get_parsed_and_normalized_path()
		if not normalized_path.startswith("/tasks/"):
			self.send_json(404, {"error": "Route not found"})
			return

		task_id_str = normalized_path.split("/")[-1]
		if not task_id_str.isdigit():
			self.send_json(400, {"error": "task id must be an integer"})
			return

		try:
			data = self.read_json()
		except json.JSONDecodeError:
			self.send_json(400, {"error": "Invalid JSON payload"})
			return

		title = data.get("title")
		status = data.get("status")
		priority = data.get("priority")
		description = data.get("description")
		due_date = data.get("due_date")

		if title is not None:
			title = str(title).strip()
			if not title:
				self.send_json(400, {"error": "title cannot be empty"})
				return

		if status is not None:
			status = str(status).strip().lower().replace("-", "_").replace(" ", "_")
			if status not in VALID_STATUSES:
				self.send_json(
					400,
					{"error": "status must be one of pending, in_progress, completed"},
				)
				return

		if priority is not None:
			try:
				priority = int(priority)
			except (TypeError, ValueError):
				self.send_json(400, {"error": "priority must be 1, 2, or 3"})
				return

			if priority not in VALID_PRIORITIES:
				self.send_json(400, {"error": "priority must be 1, 2, or 3"})
				return

		if description is not None:
			description = str(description).strip() or None

		if due_date is not None:
			due_date = str(due_date).strip()
			# Validate due_date format (YYYY-MM-DD)
			if not due_date:
				due_date = None
			else:
				try:
					# Simple validation: check format is YYYY-MM-DD
					parts = due_date.split("-")
					if len(parts) != 3 or not all(p.isdigit() for p in parts):
						self.send_json(400, {"error": "due_date must be in YYYY-MM-DD format"})
						return
				except:
					self.send_json(400, {"error": "due_date must be in YYYY-MM-DD format"})
					return

		task = update_task(int(task_id_str), title=title, status=status, priority=priority, description=description, due_date=due_date)
		if task is None:
			self.send_json(404, {"error": "Task not found or no fields to update"})
			return

		self.send_json(200, task)

	def do_PUT(self):
		self._handle_update()

	def do_PATCH(self):
		self._handle_update()

	def do_DELETE(self):
		_, normalized_path = self.get_parsed_and_normalized_path()
		if not normalized_path.startswith("/tasks/"):
			self.send_json(404, {"error": "Route not found"})
			return

		task_id_str = normalized_path.split("/")[-1]
		if not task_id_str.isdigit():
			self.send_json(400, {"error": "task id must be an integer"})
			return

		task = soft_delete_task(int(task_id_str))
		if task is None:
			self.send_json(404, {"error": "Task not found"})
			return

		self.send_json(200, task)


def run_server():
	host = os.getenv("API_HOST", "127.0.0.1")
	port = int(os.getenv("API_PORT", "9000"))

	httpd = HTTPServer((host, port), TaskHandler)
	print(f"Server running at http://{host}:{port}")
	httpd.serve_forever()
