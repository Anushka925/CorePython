import argparse
import os

import requests
from dotenv import load_dotenv


load_dotenv()
API_URL = os.getenv("API_URL", "http://127.0.0.1:9000").rstrip("/")


def format_value(value):
	"""Normalize None/empty values for readable CLI output."""
	if value is None or value == "":
		return "-"
	return str(value)


def print_task_table(tasks):
	"""Print tasks in a compact table format."""
	columns = [
		("id", "ID", 4),
		("title", "Title", 28),
		("status", "Status", 12),
		("priority", "Pr", 4),
		("due_date", "Due Date", 12),
		("description", "Description", 32),
	]

	def clip(text, width):
		if len(text) <= width:
			return text
		if width <= 3:
			return text[:width]
		return text[: width - 3] + "..."

	header = " | ".join(name.ljust(width) for _, name, width in columns)
	separator = "-+-".join("-" * width for _, _, width in columns)
	print(header)
	print(separator)

	for task in tasks:
		row = []
		for key, _, width in columns:
			cell = clip(format_value(task.get(key)), width)
			row.append(cell.ljust(width))
		print(" | ".join(row))


def print_task_details(task):
	"""Print one task in key-value format."""
	ordered_keys = [
		"id",
		"title",
		"description",
		"status",
		"priority",
		"due_date",
		"created_at",
		"updated_at",
		"finished_at",
		"is_deleted",
		"deleted_at",
	]
	for key in ordered_keys:
		print(f"{key}: {format_value(task.get(key))}")


def print_response(response):
	try:
		data = response.json()
	except ValueError:
		print(response.text)
		return

	if isinstance(data, list):
		if not data:
			print("No tasks found")
			return

		print_task_table(data)
		return

	if isinstance(data, dict):
		print_task_details(data)
		return

	print(data)


def create_command(args):
	payload = {
		"title": args.title,
		"status": args.status,
		"priority": args.priority,
	}
	if args.description:
		payload["description"] = args.description
	if args.due_date:
		payload["due_date"] = args.due_date
	response = requests.post(f"{API_URL}/tasks", json=payload, timeout=10)
	print_response(response)


def list_command(args):
	params = {}
	if args.status:
		params["status"] = args.status
	if args.priority is not None:
		params["priority"] = args.priority
	if args.q:
		params["q"] = args.q

	response = requests.get(f"{API_URL}/tasks", params=params, timeout=10)
	print_response(response)


def get_command(args):
	response = requests.get(f"{API_URL}/tasks/{args.task_id}", timeout=10)
	print_response(response)


def update_command(args):
	payload = {}
	if args.title is not None:
		payload["title"] = args.title
	if args.status is not None:
		payload["status"] = args.status
	if args.priority is not None:
		payload["priority"] = args.priority
	if args.description is not None:
		payload["description"] = args.description
	if args.due_date is not None:
		payload["due_date"] = args.due_date

	response = requests.patch(f"{API_URL}/tasks/{args.task_id}", json=payload, timeout=10)
	print_response(response)


def delete_command(args):
	response = requests.delete(f"{API_URL}/tasks/{args.task_id}", timeout=10)
	print_response(response)


def build_parser():
	parser = argparse.ArgumentParser(description="Task Manager CLI")
	subparsers = parser.add_subparsers(dest="command", required=True)

	create_parser = subparsers.add_parser("create", help="Create a task")
	create_parser.add_argument("title", help="Task title")
	create_parser.add_argument(
		"--status",
		default="pending",
		choices=["pending", "in_progress", "completed"],
		help="Task status",
	)
	create_parser.add_argument(
		"--priority",
		type=int,
		default=2,
		choices=[1, 2, 3],
		help="Task priority: 1 high, 2 medium, 3 low",
	)
	create_parser.add_argument(
		"--description",
		help="Task description",
	)
	create_parser.add_argument(
		"--due-date",
		help="Task due date (YYYY-MM-DD format)",
	)
	create_parser.set_defaults(func=create_command)

	list_parser = subparsers.add_parser("list", help="List tasks")
	list_parser.add_argument(
		"--status",
		choices=["pending", "in_progress", "completed"],
		help="Optional status filter",
	)
	list_parser.add_argument(
		"--priority",
		type=int,
		choices=[1, 2, 3],
		help="Optional priority filter",
	)
	list_parser.add_argument(
		"--q",
		help="Optional text search in title and description",
	)
	list_parser.set_defaults(func=list_command)

	get_parser = subparsers.add_parser("get", help="Get task by id")
	get_parser.add_argument("task_id", type=int, help="Task id")
	get_parser.set_defaults(func=get_command)

	update_parser = subparsers.add_parser("update", help="Update task")
	update_parser.add_argument("task_id", type=int, help="Task id")
	update_parser.add_argument("--title", help="New title")
	update_parser.add_argument(
		"--status",
		choices=["pending", "in_progress", "completed"],
		help="New status",
	)
	update_parser.add_argument(
		"--priority",
		type=int,
		choices=[1, 2, 3],
		help="New priority",
	)
	update_parser.add_argument(
		"--description",
		help="New description",
	)
	update_parser.add_argument(
		"--due-date",
		help="New due date (YYYY-MM-DD format)",
	)
	update_parser.set_defaults(func=update_command)

	delete_parser = subparsers.add_parser("delete", help="Soft delete task")
	delete_parser.add_argument("task_id", type=int, help="Task id")
	delete_parser.set_defaults(func=delete_command)

	return parser


def main(argv=None):
	parser = build_parser()
	args = parser.parse_args(argv)
	args.func(args)


if __name__ == "__main__":
	main()
