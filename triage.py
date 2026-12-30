import csv
import logging
import sqlite3
import time
from typing import Literal

import openai
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel

MODEL = "gpt-6-luna"
MAX_TRIES = 4
NO_RETRY = ("insufficient_quota", "credit_balance_exhausted",
            "project_spend_limit_exceeded", "organization_spend_limit_exceeded")
INSTRUCTIONS = """You triage customer support tickets.
Categories: login, billing, api_error, bug.
Priority: high = customer is blocked or losing money,
medium = something is broken but there is a workaround,
low = a question or minor issue.
Draft a short, polite reply. Do not promise refunds or fix dates."""

logging.basicConfig(filename="triage.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")


class Triage(BaseModel):
    category: Literal["login", "billing", "api_error", "bug"]
    priority: Literal["low", "medium", "high"]
    reply: str


def triage_ticket(client, message):
    """Send one ticket to the API, retrying temporary failures."""
    for attempt in range(1, MAX_TRIES + 1):
        try:
            response = client.responses.parse(
                model=MODEL, instructions=INSTRUCTIONS,
                input=message, text_format=Triage,
            )
            if response.output_parsed is None:
                raise ValueError("The model did not return a usable answer")
            return response.output_parsed
        except openai.RateLimitError as e:
            if e.code in NO_RETRY:
                raise  # out of money: waiting will not help
            error = e
        except (openai.APIConnectionError, openai.InternalServerError) as e:
            error = e  # includes timeouts
        logging.warning("Try %s failed: %s", attempt, type(error).__name__)
        if attempt == MAX_TRIES:
            raise error
        time.sleep(2 ** attempt)  # wait 2, 4, then 8 seconds


def main():
    load_dotenv()
    client = OpenAI(timeout=30, max_retries=0)  # we do our own retries
    db = sqlite3.connect("tickets.db")
    db.execute("""CREATE TABLE IF NOT EXISTS results (
        id TEXT PRIMARY KEY, message TEXT, category TEXT,
        priority TEXT, reply TEXT)""")

    total = category_right = priority_right = failed = 0
    with open("tickets.csv", newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            total += 1
            try:
                result = triage_ticket(client, row["message"])
            except openai.AuthenticationError:
                print("Your API key was rejected. Check your .env file.")
                return
            except (openai.APIError, ValueError) as e:
                logging.error("Ticket %s failed: %s", row["id"], e)
                print(f"Ticket {row['id']} FAILED, see triage.log")
                failed += 1
                continue
            db.execute("INSERT OR REPLACE INTO results VALUES (?, ?, ?, ?, ?)",
                       (row["id"], row["message"], result.category,
                        result.priority, result.reply))
            db.commit()
            category_right += result.category == row["category"]
            priority_right += result.priority == row["priority"]
            print(f"Ticket {row['id']}: {result.category}, {result.priority}")

    if total:
        print(f"\nTickets: {total}, failed: {failed}")
        print(f"Category accuracy: {category_right / total:.0%}")
        print(f"Priority accuracy: {priority_right / total:.0%}")


if __name__ == "__main__":
    main()
