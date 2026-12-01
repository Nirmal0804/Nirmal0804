import json
import os
import urllib.request
from datetime import date, timedelta
from html import escape

USER = "Nirmal0804"
TOKEN = os.environ["STATS_TOKEN"]
FEATURED_PROJECTS = 5  # Change manually when your featured-project count changes.

API_URL = "https://api.github.com/graphql"


def graphql(query, variables=None):
    payload = {"query": query, "variables": variables or {}}
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
        },
    )

    with urllib.request.urlopen(request) as response:
        result = json.loads(response.read())

    if result.get("errors"):
        raise RuntimeError(result["errors"])

    return result["data"]


# ---------------------------------------
# GITHUB ACTIVITY STATISTICS
# ---------------------------------------

today = date.today()
start = today - timedelta(days=364)

activity_query = """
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

activity_data = graphql(activity_query, {
    "login": USER,
    "from": start.isoformat() + "T00:00:00Z",
    "to": (today + timedelta(days=1)).isoformat() + "T00:00:00Z",
})

user_data = activity_data.get("user")

if not user_data:
    raise RuntimeError(f"GitHub user not found: {USER}")

activity = user_data["contributionsCollection"]
calendar = activity["contributionCalendar"]

days = {
    date.fromisoformat(day["date"]): day["contributionCount"]
    for week in calendar["weeks"]
    for day in week["contributionDays"]
}

total = calendar["totalContributions"]
commits = activity["totalCommitContributions"]

streak = 0
check = today

if days.get(check, 0) == 0:
    check -= timedelta(days=1)

while days.get(check, 0) > 0:
    streak += 1
    check -= timedelta(days=1)

longest = run = 0

for day in sorted(days):
    if days[day] > 0:
        run += 1
        longest = max(longest, run)
    else:
        run = 0

stats = [
    ("TOTAL", total, "CONTRIBUTIONS", 1000),
    ("COMMITS", commits, "COMMITS", 500),
    ("CURRENT", streak, "DAY STREAK", 30),
    ("LONGEST", longest, "DAY STREAK", 100),
]

stats_svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="310" viewBox="0 0 1000 310">',
    '<rect width="100%" height="100%" fill="#FFFFFF"/>',
]

for i, (label, value, unit, target) in enumerate(stats):
    x = 140 + i * 240
    y = 125
    radius = 62

    circumference = 2 * 3.14159265 * radius
    offset = circumference * (1 - min(value / target, 1))

    stats_svg.append(f"""
    <circle cx="{x}" cy="{y}" r="{radius}"
      fill="none" stroke="#F3F1EB" stroke-width="12"/>

    <circle cx="{x}" cy="{y}" r="{radius}"
      fill="none" stroke="#D4AF37" stroke-width="12"
      stroke-dasharray="{circumference}"
      stroke-dashoffset="{offset}"
      transform="rotate(-90 {x} {y})"/>

    <text x="{x}" y="{y-2}" text-anchor="middle"
      font-family="Arial" font-size="27"
      font-weight="bold" fill="#111111">{value}</text>

    <text x="{x}" y="{y+20}" text-anchor="middle"
      font-family="Arial" font-size="10"
      fill="#666666">{unit}</text>

    <text x="{x}" y="235" text-anchor="middle"
      font-family="Arial" font-size="16"
      font-weight="bold" fill="#111111">{label}</text>
    """)

stats_svg.append("""
<text x="500" y="285" text-anchor="middle"
  font-family="Arial" font-size="11" fill="#666666">
  LAST 365 DAYS · UPDATED AUTOMATICALLY
</text>
</svg>
""")

with open("stats.svg", "w", encoding="utf-8") as file:
    file.write("\n".join(stats_svg))


# ---------------------------------------
# OPEN-SOURCE CONTRIBUTION STATISTICS
# ---------------------------------------

search_query = """
query($search: String!, $cursor: String) {
  search(query: $search, type: ISSUE, first: 100, after: $cursor) {
    issueCount
    pageInfo {
      hasNextPage
      endCursor
    }
    nodes {
      ... on PullRequest {
        repository {
          nameWithOwner
        }
      }
    }
  }
}
"""


def search_prs(search_text):
    result = graphql(
        search_query,
        {"search": search_text}
    )["search"]

    total_count = result["issueCount"]
    repositories = set()

    while True:
        for node in result["nodes"]:
            repository = node.get("repository")

            if repository and repository.get("nameWithOwner"):
                repositories.add(repository["nameWithOwner"])

        if not result["pageInfo"]["hasNextPage"]:
            break

        if len(repositories) >= 1000:
            break

        result = graphql(search_query, {
            "search": search_text,
            "cursor": result["pageInfo"]["endCursor"],
        })["search"]

    return total_count, repositories


# All merged PRs authored by you
merged_query = f"author:{USER} is:pr is:merged"

# Merged PRs in repositories owned by other users
external_query = f"author:{USER} is:pr is:merged -user:{USER}"

merged_prs, _ = search_prs(merged_query)

_, external_repositories = search_prs(external_query)

external_repo_count = len(external_repositories)


# ---------------------------------------
# GENERATE CONTRIBUTIONS SVG
# ---------------------------------------

contribution_metrics = [
    ("MERGED PRs", merged_prs, 100),
    ("EXTERNAL REPOS", external_repo_count, 20),
    ("FEATURED PROJECTS", FEATURED_PROJECTS, 10),
]

contributions_svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="340" viewBox="0 0 1000 340" role="img" aria-labelledby="title desc">',
    '<title id="title">Open-source contributions</title>',
    '<desc id="desc">Automatically updated merged pull requests, external repositories, and featured projects.</desc>',
    '<rect width="1000" height="340" fill="#FFFFFF"/>',
    '<g font-family="Arial, Helvetica, sans-serif" text-anchor="middle">',
]

for index, (label, value, target) in enumerate(contribution_metrics):
    x = 190 + index * 310
    y = 145
    radius = 76

    circumference = 2 * 3.14159265 * radius
    offset = circumference * (1 - min(value / target, 1))

    contributions_svg.append(f"""
    <circle cx="{x}" cy="{y}" r="{radius}"
      fill="none" stroke="#E8E8E8" stroke-width="13"/>

    <circle cx="{x}" cy="{y}" r="{radius}"
      fill="none" stroke="#D4AF37" stroke-width="13"
      stroke-dasharray="{circumference}"
      stroke-dashoffset="{offset}"
      transform="rotate(-90 {x} {y})"/>

    <text x="{x}" y="{y+10}" font-size="34"
      font-weight="700" fill="#111111">
      {escape(str(value))}
    </text>

    <text x="{x}" y="260" font-size="17"
      font-weight="700" letter-spacing="1.2"
      fill="#111111">{escape(label)}</text>
    """))

contributions_svg.append(f"""
<text x="500" y="315" font-size="12"
  letter-spacing="1.5" fill="#666666">
  OPEN-SOURCE CONTRIBUTIONS · UPDATED {today.isoformat()}
</text>
</g>
</svg>
""")

with open("contributions.svg", "w", encoding="utf-8") as file:
    file.write("\n".join(contributions_svg))


print("Generated stats.svg and contributions.svg successfully.")
print(f"Merged PRs: {merged_prs}")
print(f"External repositories: {external_repo_count}")
print(f"Featured projects: {FEATURED_PROJECTS}")
