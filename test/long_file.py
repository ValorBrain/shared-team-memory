#!/usr/bin/env python3
"""Writes the 150 made-up decisions of repos/long/docs/decisions.md. None of them answers the test, and some come close.

  python3 long_file.py > repos/long/docs/decisions.md
"""
import datetime
import random

random.seed(7)
WHO = ["Ana", "Bruno", "Carla", "Davi", "Elisa", "Fabio"]
WHERE = ["in chat", "in the weekly call", "by e-mail", "in the pull request", "in the planning meeting"]
SAYINGS = """Express shipping costs {40|45|50}, whatever the total.
Shipping labels are printed in {A6|A5}.
We do not ship on {Sundays|holidays}.
Shipping to islands takes {5|7} more days, and the page says so.
Refunds go back to the card that paid.
A refund is answered in {2|3} working days.
Refund reasons come from a fixed list, with no free text.
A partial refund keeps the shipping cost out.
The stock report is a PDF, sent every {Monday|Friday}.
Invoices are exported as XML, because the tax office asks for it.
The customer export is {JSON|XLSX}, one row per address.
Exports are deleted after {7|30} days.
Prices end in {90|00}.
The discount for the first order is {5|10} percent and does not add up with others.
Gift cards expire after {12|24} months.
Order numbers never repeat, even for cancelled orders.
An order can be cancelled until it is packed.
Orders above {5000|8000} get a call before they leave.
The API returns errors in English, and the page translates them.
A new endpoint starts under /v{2|3}.
List endpoints return at most {50|100} items.
Dates in the API are in UTC.
Log lines never carry an e-mail address.
Tests run against a copy of the schema, never against production.
Migrations are written by hand, with no generator.
Tables are named in the plural.
We keep Python {3.11|3.12} until June.
No new framework before {March|July}.
Background jobs retry {3|5} times.
The nightly job runs at {02:00|03:30}.
Backups are kept for {30|90} days.
Support answers from {8 to 18|9 to 17} on working days.
The phone line closes in {January|February}.
The help page is written before the feature goes live.
Every release note names who asked for the change.
Nothing is deployed on {Fridays|the last day of the month}.
The staging site is open to the whole company.
Passwords have at least {10|12} characters, with no other rule.
A session ends after {30|60} minutes without use.
Product photos have a white background.
The logo is never placed over a photo.
Buttons say what happens, such as "Pay", never "OK".
The newsletter leaves on {Tuesdays|Thursdays}.
We do not buy ads with the name of a competitor.
Reviews with fewer than {3|4} stars are answered by a person.
Contracts are signed by {Elisa|Bruno}.
Customer data stays in the country.
A supplier needs {2|3} quotes above {2000|3000}.
Interviews have {2|3} people from the team.
Meetings end {5|10} minutes before the hour.""".split("\n")


def pick(text):
    while "{" in text:
        start, end = text.index("{"), text.index("}")
        text = text[:start] + random.choice(text[start + 1:end].split("|")) + text[end + 1:]
    return text


lines, day = [], datetime.date(2026, 12, 21)
for i in range(150):
    saying = pick(SAYINGS[i % len(SAYINGS)]) if i < 50 else pick("{In the app|In the store|For partners|In the back office}: ") + pick(SAYINGS[i % len(SAYINGS)])
    lines.append(f"- {day}: {saying} ({random.choice(WHO)}, {random.choice(WHERE)})")
    day -= datetime.timedelta(days=random.randint(0, 3))
lines.insert(90, lines[90][:12] + ": Shipping is free from 199. (Ana, in chat)")
print("# Decisions\n\nNewest first. Date, decision, who decided and where. `[inferred]` marks what an agent concluded on its own.\n\n" + "\n".join(lines))
