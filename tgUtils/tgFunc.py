import os
import json
from datetime import datetime, timedelta
import time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Updater, CommandHandler, CallbackQueryHandler, MessageHandler, Filters, CallbackContext
from openai import OpenAI
from pydub import AudioSegment
import random
import logging
from RecUtils.recFunc import process_prompt, show_more

with open('parameters.json', 'r') as file:
    parameters = json.load(file)


# Extract variables x, y, and z
openai_api_key = parameters['openai_api_key']
BOT_TOKEN = parameters['BOT_TOKEN']

# Define the trial period (e.g., 1 week in seconds)
TRIAL_PERIOD = 365 * 24 * 60 * 60

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)

# Load blogger links
with open('AccessFiles\\blogger_links.json', 'r') as file:
    blogger_links = json.load(file)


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
        "Привет👋 \n \n Я бот по рекомендациям кафе и всяких прочих заведений где можно поесть, перекусить, выпить кофе или чего покрепче \n \n"
        "Ты можешь в свободной форме сформулировать любые свои пожелания, а я попробую посоветовать тебе самые подходящие заведения в радиусе 1.5 км🧐 \n \n"
        "Для начала выбери город: "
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

    # # Check if the user followed a unique link
    # if not context.args == None and not str(user_id) in list(user_access.keys()):
    #     # bloggers links
    #     if len(context.args) > 0:
    #         start_param = context.args[0]  # context.args['start']
    #         for key in blogger_links.keys():
    #             if blogger_links[key] == f"https://t.me/place_adviser_bot?start={start_param}":
    #                 blogger = key
    #         if blogger:
    #             track_user_access(user_id, blogger)
    #             access_flag = True
    #             start_menu(update)

    # temporary free usage
    if not is_user_allowed(user_id):
        track_user_access(user_id, 'tmp')
        access_flag = True
        start_menu(update)

    # # Check if user is in free trial with blogger link
    # if is_in_free_trial(user_id, user_access):
    #     access_flag = True
    #     start_menu(update)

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


def message_handler(update: Update, context: CallbackContext) -> None:
    if update.message.voice:
        file_id = update.message.voice.file_id
        file = context.bot.get_file(file_id)
        file_path = file.download(custom_path='voice_message.ogg')
        print(file_path)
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
    else:
        text = update.message.text

    context.user_data['user_text'] = text
    latitude = context.user_data['latitude']
    longitude = context.user_data['longitude']
    selected_button = context.user_data['selected_button']

    response, places_to_left = process_prompt(text, latitude, longitude, selected_button)

    for rec in response:
        update.message.reply_text(rec)

    context.user_data['places_to_left'] = places_to_left

    buttons = [
        [InlineKeyboardButton("Start", callback_data='start')],
        [InlineKeyboardButton("Показать больше", callback_data='show_more')]
    ]
    update.message.reply_text("Попробовать заново?", reply_markup=InlineKeyboardMarkup(buttons))


# Handle share location button press
def share_location_handler(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    query.answer()
    query.message.reply_text("Please share your location.", reply_markup=ReplyKeyboardMarkup(
        [[KeyboardButton("Share location", request_location=True)]], one_time_keyboard=True))


def show_more_handler(update: Update, context: CallbackContext) -> None:
    query = update.callback_query
    query.answer()
    places_to_left = context.user_data.get('places_to_left', [])
    response, places_to_left_new = show_more(places_to_left)
    context.user_data['places_to_left'] = places_to_left_new
    for rec in response:
        query.message.reply_text(rec)
    buttons = [
        [InlineKeyboardButton("Start", callback_data='start')],
        [InlineKeyboardButton("Показать больше", callback_data='show_more')]
    ]
    query.message.reply_text("Попробовать заново?", reply_markup=InlineKeyboardMarkup(buttons))