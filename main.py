from telegram.ext import Updater, CommandHandler, CallbackQueryHandler, MessageHandler, Filters, CallbackContext
from tgUtils.tgFunc import start, button_handler, message_handler, location_handler, show_more_handler, share_location_handler
import json

from telegram import Update
from concurrent.futures import ThreadPoolExecutor  # #########################################
import time

with open('parameters.json', 'r') as file:
    parameters = json.load(file)

# Extract variables x, y, and z
openai_api_key = parameters['openai_api_key']
BOT_TOKEN = parameters['BOT_TOKEN']


with open('data_embeds\\Almaty\\almaty_data.json', 'r', encoding="utf8") as file:
    data_almaty = json.load(file)

with open('data\\Almaty\\almaty_data.json', 'r', encoding="utf8") as file:
    data_points_almaty = json.load(file)

with open('data_embeds\\Erevan\\erevan_data.json', 'r', encoding="utf8") as file:
    data_erevan = json.load(file)

with open('data\\Erevan\\erevan_data.json', 'r', encoding="utf8") as file:
    data_points_erevan = json.load(file)

with open('data_embeds\\Tbilisi\\tbilisi_data.json', 'r', encoding="utf8") as file:
    data_tbilisi = json.load(file)

with open('data\\Tbilisi\\tbilisi_data.json', 'r', encoding="utf8") as file:
    data_points_tbilisi = json.load(file)


if __name__ == '__main__':
    # Initialize ThreadPoolExecutor with the number of worker threads
    executor = ThreadPoolExecutor(max_workers=10)

    # Main function to start the bot
    updater = Updater(BOT_TOKEN, use_context=True)

    dispatcher = updater.dispatcher

    # Define a function to handle updates with multithreading
    def handle_update(update: Update, context: CallbackContext):
        with executor:  # #########################################
            dispatcher.process_update(update)

    # Register handlers with the dispatcher
    dispatcher.add_handler(CommandHandler("start", start))
    dispatcher.add_handler(CallbackQueryHandler(button_handler, pattern='^(Almaty|Tbilisi|Erevan)$'))
    dispatcher.add_handler(CallbackQueryHandler(share_location_handler, pattern='^share_location$'))
    dispatcher.add_handler(CallbackQueryHandler(show_more_handler, pattern='^show_more$'))
    dispatcher.add_handler(CallbackQueryHandler(start, pattern='^start$'))
    dispatcher.add_handler(MessageHandler(Filters.text | Filters.voice, message_handler))
    dispatcher.add_handler(MessageHandler(Filters.location, location_handler))

    while True:
        try:
            updater.start_polling()
        except Exception as e:
            print(f"Polling error: {e}")
            # logger.error(f"Polling error: {e}")
        time.sleep(1)

    updater.idle()


# if __name__ == '__main__':
#     # # Main function to start the bot
#     updater = Updater(BOT_TOKEN, use_context=True)
#
#     dispatcher = updater.dispatcher
#     dispatcher.add_handler(CommandHandler("start", start))
#     dispatcher.add_handler(CallbackQueryHandler(button_handler, pattern='^(Almaty|Tbilisi|Erevan)$'))
#     dispatcher.add_handler(CallbackQueryHandler(share_location_handler, pattern='^share_location$'))
#     dispatcher.add_handler(CallbackQueryHandler(show_more_handler, pattern='^show_more$'))
#     dispatcher.add_handler(CallbackQueryHandler(start, pattern='^start$'))
#     dispatcher.add_handler(MessageHandler(Filters.text | Filters.voice, message_handler))
#     dispatcher.add_handler(MessageHandler(Filters.location, location_handler))
#
#     updater.start_polling()
#     updater.idle()