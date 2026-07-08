import csv
import json
from agent import run_agent

with open("data/sample_requests.csv", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    rows = list(reader)

print(f"{'ID':<6}{'Expected':<20}{'Predicted':<20}{'Correct':<10}{'Tools Used'}")
correct_intent = 0
correct_tool = 0
for row in rows:
    out = run_agent(row["user_input"])
    predicted = out["intent"]
    expected = row["expected_intent"]
    is_correct = "Yes" if predicted == expected else "No"
    if predicted == expected:
        correct_intent += 1
    tools = out["tools_used"]
    print(f"{row['request_id']:<6}{expected:<20}{predicted:<20}{is_correct:<10}{tools}")

print(f"\nIntent accuracy: {correct_intent}/{len(rows)} = {correct_intent/len(rows)*100:.1f}%")
