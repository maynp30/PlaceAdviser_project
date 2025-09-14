import configparser
from telethon.sync import TelegramClient
from telethon.tl.functions.channels import GetParticipantsRequest
from telethon.tl.types import ChannelParticipantsSearch

# HOME_DIR = 'C:\\Users\\ASUS\\Desktop\\rec_sys\\PlaceAdviser\\'

# Read the configuration from the file
config = configparser.ConfigParser()
config.read('config.ini')

api_id = config['Telegram']['api_id']
api_hash = config['Telegram']['api_hash']
phone = config['Telegram']['phone']
# channel_id = int(config['Telegram']['channel_id'])  # Convert to integer
channel_ids = config['Telegram']['channels_id'].split(',')  # List of channel IDs

client = TelegramClient('session_name', api_id, api_hash)


async def fetch_users(channel_id):
    await client.start(phone)
    participants = []
    offset = 0
    limit = 100

    while True:
        participants_chunk = await client(GetParticipantsRequest(
            channel=int(channel_id),
            filter=ChannelParticipantsSearch(''),
            offset=offset,
            limit=limit,
            hash=0
        ))
        if not participants_chunk.users:
            break
        participants.extend(participants_chunk.users)
        offset += len(participants_chunk.users)

        # Optional: Print participant usernames for debugging
        for user in participants_chunk.users:
            print(f"Fetched user: {user.username}")

    user_ids = [str(user.id) for user in participants]

    with open('..\\AccessFiles\\' + f'allowed_users_{channel_id}.txt', 'w') as file:
        file.write('\n'.join(user_ids))

    print(f"Fetched {len(user_ids)} users for channel {channel_id} and saved to allowed_users_{channel_id}.txt")

with client:
    for channel_id in channel_ids:
        client.loop.run_until_complete(fetch_users(channel_id))
