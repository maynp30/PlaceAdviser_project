import json
import uuid


# Load existing blogger links from JSON file
try:
    with open('..\\AccessFiles\\' + 'blogger_links.json', 'r') as file:
        blogger_links = json.load(file)
except FileNotFoundError:
    blogger_links = {}

# List of bloggers
bloggers = ['blogger1', 'blogger2', 'tmp']

for blogger in bloggers:
    if blogger not in blogger_links:
        unique_id = str(uuid.uuid4())
        link = f"https://t.me/place_adviser_bot?start={unique_id}"
        blogger_links[blogger] = link

# Save the updated blogger links to the JSON file
with open('..\\AccessFiles\\' + 'blogger_links.json', 'w') as file:
    json.dump(blogger_links, file, indent=4)

print("Blogger links generated:")
for blogger, link in blogger_links.items():
    print(f"{blogger}: {link}")
