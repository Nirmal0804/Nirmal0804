
import json
import os
import urllib.request
from datetime import date, timedelta

USER = "Nirmal0804"
TOKEN = os.environ["STATS_TOKEN"]

today = date.today()
start = today - timedelta(days=364)

query = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

payload = {
    "query": query,
    "variables": {
        "login": USER,
        "from": start.isoformat() + "T00:00:00Z",
        "to": (today + timedelta(days=1)).isoformat() + "T00:00:00Z"
    }
}

request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps(payload).encode(),
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    }
)

with urllib.request.urlopen(request) as response:
    result = json.loads(response.read())

if "errors" in result:
    raise RuntimeError(result["errors"])

collection = result["data"]["user"]["contributionsCollection"]
calendar = collection["contributionCalendar"]

days = {
    date.fromisoformat(day["date"]): day["contributionCount"]
    for week in calendar["weeks"]
    for day in week["contributionDays"]
}

total = calendar["totalContributions"]
commits = collection["totalCommitContributions"]

streak = 0
check = today

if days.get(check, 0) == 0:
    check -= timedelta(days=1)

while days.get(check, 0) > 0:
    streak += 1
    check -= timedelta(days=1)

longest = run = 0
for count in days.values():
    if count:
        run += 1
        longest = max(longest, run)
    else:
        run = 0

stats = [
    ("TOTAL", total, "CONTRIBUTIONS", 1000),
    ("COMMITS", commits, "COMMITS", 500),
    ("CURRENT", streak, "DAY STREAK", 30),
    ("LONGEST", longest, "DAY STREAK", 100)
]

svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="310" viewBox="0 0 1000 310">',
    '<rect width="100%" height="100%" fill="#FFFFFF"/>'
]

for i, (label, value, unit, target) in enumerate(stats):
    x = 140 + i * 240
    y = 125
    radius = 62
    circumference = 2 * 3.14159265 * radius
    offset = circumference * (1 - min(value / target, 1))

    svg.append(f'''
    <circle cx="{x}" cy="{y}" r="{radius}"
      fill="none" stroke="#F3F1EB" stroke-width="12"/>
    <circle cx="{x}" cy="{y}" r="{radius}"
      fill="none" stroke="#D4AF37" stroke-width="12"
      stroke-dasharray="{circumference}"
      stroke-dashoffset="{offset}"
      transform="rotate(-90 {x} {y})"/>
    <text x="{x}" y="{y-2}" text-anchor="middle"
      font-family="Arial" font-size="27" font-weight="bold"
      fill="#111111">{value}</text>
    <text x="{x}" y="{y+20}" text-anchor="middle"
      font-family="Arial" font-size="10" fill="#666666">{unit}</text>
    <text x="{x}" y="235" text-anchor="middle"
      font-family="Arial" font-size="16" font-weight="bold"
      fill="#111111">{label}</text>
    ''')

svg.append('''
<text x="500" y="285" text-anchor="middle"
  font-family="Arial" font-size="11" fill="#666666">
  LAST 365 DAYS · UPDATED AUTOMATICALLY
</text>
</svg>
''')

with open("stats.svg", "w", encoding="utf-8") as file:
    file.write("\n".join(svg))

print("Statistics SVG generated successfully.")
