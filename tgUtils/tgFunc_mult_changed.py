import os
import json
from datetime import datetime, timedelta
import time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import CommandHandler, CallbackQueryHandler, MessageHandler, Filters, CallbackContext
from openai import OpenAI
from pydub import AudioSegment
import random
import logging
from RecUtils.recFunc import process_prompt, show_more
import concurrent.futures
import aiohttp  # Import aiohttp for asynchronous HTTP requests
import asyncio

with open('parameters.json', 'r') as file:
    parameters = json.load(file)

# Extract variables x, y, and z
openai_api_key = parameters['openai_api_key']
BOT_TOKEN = parameters['BOT_TOKEN']

# Define the trial period (e.g., 1 week in seconds)
TRIAL_PERIOD = 60  # 7 * 24 * 60 * 60

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)

# Load blogger links
with open('AccessFiles\\blogger_links.json', 'r') as file:
    blogger_links = json.load(file)

executor = concurrent.futures.ThreadPoolExecutor()

# Load allowed users
def load_allowed_users():
    allowed_users = []
    for file_name in os.listdir('AccessFiles'):
        if file_name.startswith("allowed_users_") and file_name.endswith(".txt"):
            with open('AccessFiles\\' + file_name, 'r') as file:
                allowed_users.extend(file.read().splitlines())
    return set(allowed_users)


def is_user_allowed(user_id: int) -> bool:
    allowed_users = load_allowed_users()
    return str(user_id) in allowed_users


# Load user access data
def load_user_access():
    if os.path.exists('AccessFiles\\user_access.json'):
        with open('AccessFiles\\user_access.json', 'r') as file:
            return json.load(file)
    return {}


# Save user access data
def save_user_access(user_access):
    with open('AccessFiles\\user_access.json', 'w') as file:
        json.dump(user_access, file, indent=4)


# Check if user is within free trial period
def is_in_free_trial(user_id: int, user_access) -> bool:
    if str(user_id) in user_access:
        start_time = user_access[str(user_id)]['start_time']
        if time.time() - start_time <= TRIAL_PERIOD:
            return True
    return False


# Get blogger associated with the user
def get_blogger(user_id: int, user_access):
    if str(user_id) in user_access:
        return user_access[str(user_id)]['blogger']
    return None


# Track user access
def track_user_access(user_id: int, blogger: str):
    user_access = load_user_access()
    user_access[str(user_id)] = {
        'blogger': blogger,
        'start_time': time.time()
    }
    save_user_access(user_access)


def start_menu(update: Update) -> None:
    intro_message = (
        "Привет! Я бот по рекомендациям кофеен. Можешь написать свой запрос в максимально свободной "
        "(или любой другой форме), можешь описать любые нюансы и хотелки, которые тебе хотелось бы увидеть, "
        "и я постараюсь подобрать лучшее заведение для тебя :) \n Сначала выбери город:"
    )
    buttons = [
        [InlineKeyboardButton("Алматы", callback_data='Almaty')],
        [InlineKeyboardButton("Тбилиси", callback_data='Tbilisi')],
        [InlineKeyboardButton("Ереван", callback_data='Erevan')]
    ]
    if update.message:
        update.message.reply_text(intro_message, reply_markup=InlineKeyboardMarkup(buttons))
    elif update.callback_query:
        update.callback_query.message.reply_text(intro_message, reply_markup=InlineKeyboardMarkup(buttons))
    return


# Start command handler to check access
def start(update: Update, context: CallbackContext) -> None:
    access_flag = False
    user_id = update.effective_user.id

    # Check if user is allowed
    if is_user_allowed(user_id):
        access_flag = True
        start_menu(update)

    # Load user access data
    user_access = load_user_access()

    # Check if the user followed a unique link
    if context.args is not None and str(user_id) not in list(user_access.keys()):
        if len(context.args) > 0:
            start_param = context.args[0]  # context.args['start']
            for key in blogger_links.keys():
                if blogger_links[key] == f"https://t.me/place_adviser_bot?start={start_param}":
                    blogger = key
            if blogger:
                track_user_access(user_id, blogger)
                access_flag = True
                start_menu(update)

    # Check if user is in free trial
    if is_in_free_trial(user_id, user_access):
        access_flag = True
        start_menu(update)

    # If the user is neither allowed nor in a free trial
    if not access_flag:
        blogger = get_blogger(user_id, user_access)
        if blogger is None:
            if update.message:
                update.message.reply_text("You do not have access to use this bot.")
            elif update.callback_query:
                update.callback_query.message.reply_text("You do not have access to use this bot.")
        else:
            if update.message:
                update.message.reply_text(f"Please subscribe to {blogger}'s Patreon to continue using the bot.")
            elif update.callback_query:
                update.callback_query.message.reply_text(
                    f"Please subscribe to {blogger}'s Patreon to continue using the bot.")


def button_handler(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    query.answer()
    context.user_data['selected_button'] = query.data
    query.message.reply_text("Пришли своё местоположение, чтобы я подобрал заведение поближе", reply_markup=ReplyKeyboardMarkup(
        [[KeyboardButton("Поделиться местоположением", request_location=True)]], one_time_keyboard=True))


def location_handler(update: Update, context: CallbackContext) -> None:
    try:
        location = update.message.location
        latitude = location.latitude
        longitude = location.longitude

        context.user_data['latitude'] = latitude
        context.user_data['longitude'] = longitude

        update.message.reply_text("Какое заведение тебе хотелось бы посетить? \n Пришли текст или голосовое сообщение (гс обрабатываются чуть дольше)")
    except Exception as e:
        logger.error(f"Error handling location: {e}")
        update.message.reply_text("An error occurred while processing your location. Please try again.")


def process_voice_message(file_path: str) -> str:
    client = OpenAI(api_key=openai_api_key)
    audio = AudioSegment.from_ogg(file_path)
    name_tmp = "voice_messages\\voice_message" + str(random.randint(1, 99999)) + ".wav"
    while os.path.isfile(name_tmp):
        name_tmp = "voice_messages\\voice_message" + str(random.randint(1, 99999)) + ".wav"

    audio.export(name_tmp, format="wav")

    with open(name_tmp, "rb") as audio_file:
        transcript = client.audio.transcriptions.create(
            model="whisper-1", file=audio_file
        )
    text = transcript.text
    audio_file.close()
    os.remove(name_tmp)
    return text


def message_handler(update: Update, context: CallbackContext) -> None:
    def process_message(update, context):
        if update.message.voice:
            file_id = update.message.voice.file_id
            file = context.bot.get_file(file_id)
            file_path = file.download(custom_path='voice_message.ogg')
            text = process_voice_message(file_path)
        else:
            text = update.message.text

        context.user_data['text'] = text
        # Process the prompt asynchronously
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        response, places_to_left = loop.run_until_complete(process_prompt(text, context.user_data['latitude'], context.user_data['longitude'], context.user_data['selected_button']))
        context.user_data['places_to_left'] = places_to_left

        update.message.reply_text(f"Recommendation: {response[0]}")

    # Use the executor to handle the message processing asynchronously
    executor.submit(process_message, update, context)
