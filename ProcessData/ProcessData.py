# -*- encoding: utf-8 -*-
import json
from openai import OpenAI
import os

with open('..\\parameters.json', 'r') as file:
    parameters = json.load(file)

openai_api_key = parameters['openai_api_key']

client = OpenAI(
    api_key=openai_api_key
)


def extract_text(text):
    to_return = ''
    flag = False
    counter = len(text) - 1
    while counter >= 0:
        if text[counter] == '@' and len(text) - counter > 8:
            return text[counter + 1:]
        counter -= 1
    return 'ERROR: converting prompt to review'


def extract_points(review):
    points = []
    counter = 0
    counter_p = -1
    flag = 'closed'
    while counter < len(review):
        if review[counter] == '~':
            if counter_p > -1:
                points.append(review[counter_p + 1:counter - 1])
            counter_p = counter
        counter += 1
    return points


def convert_review(review):
    response = client.chat.completions.create(
        model="gpt-4-turbo",
        messages=[
            {"role": "system",
             "content": "ты очень полезный ассистент, разбирающийся в заведениях общепита и психологии людей"},
            {"role": "user",
             #"content": "Я дам тебе отзыв человека о заведении общепита. Преобразуй его в тезисный отзыв, где лаконично по пунктам будет описано, что человеку понравилось, и что не понравилось. Не нужно повторяться, и разными словами описывать одно и то же, но при этом не нужно пропускать никаких деталей, которые привлекли внимание человека (но если какие-то пункты сильно друг на друга похожи, то можешь не повторяться). Также, не нужно отдельно выделять пункты, которые понравились, и которые не понравились - все пункты должны идти друг за другом, каждый пункт с новой строки, каждый пункт начинается с символа ~. Также не нужно заносить в пункты всякие речевые обороты и общую оценку заведения, по типу 'хорошее заведение' и т.д. - только полезную информацию о конкретных вещах - особенностях меню, какие блюда и напитки были хорошими, какие плохими, особенностях интерьера заведения, атмосферы внутри, персонала и т.д. В своем ответе выдели непосредственно сам конечный отзыв символами @ в начале и конце. Итак, отзыв следующий: " + review}
             "content": "Я дам тебе отзыв человека о заведении общепита. Преобразуй его в тезисный лаконичный список характеристик заведения, которые можно понять из этого отзыва. Не нужно повторяться, и разными словами описывать одно и то же, но при этом не нужно пропускать никаких деталей, которые привлекли внимание человека (но если какие-то пункты сильно друг на друга похожи, то можешь не повторяться). Также, не нужно отдельно выделять пункты, которые понравились, и которые не понравились - все пункты должны идти друг за другом, каждый пункт с новой строки, каждый пункт начинается с символа ~. Также не нужно заносить в пункты всякие речевые обороты и общую оценку заведения, по типу 'хорошее заведение' и т.д. - только полезную информацию о конкретных вещах - особенностях меню, какие блюда и напитки были хорошими, какие плохими, особенностях интерьера заведения, атмосферы внутри, персонала и т.д. В своем ответе выдели непосредственно сам конечный список символами @ в начале и конце. Итак, отзыв следующий: " + review}
        ]
    )
    target_review = response.choices[0].message.content
    #print('Prompt, converted to the review:\n' + target_review)
    target_review = extract_text(target_review)
    target_review = extract_points(target_review)
    #print('Processed prompt, converted to the review:\n' + target_review)
    return target_review


def process_data(data):
    reviews_res = {'url': [], 'points': [], 'loc': []}

    for place in data:
        print('############################')
        flag_to_add = False
        try:
            print(place)
            reviews = place['reviews']
            points = []
            rate = []
            points_to_add = []
            for review in reviews:
                rate.append(review['stars'])
                if not review['text'] == None and review['stars'] >= 4 and int(review['publishedAtDate'][:4]) >= 2022:
                    print('---')
                    print(review['text'])
                    print('---')
                    points_tmp = convert_review(review['text'])
                    # print(points_tmp)
                    for point_tmp in points_tmp:
                        print(point_tmp)
                        points_to_add.append(point_tmp)
                    # print(points_to_add)
            if len(rate) > 0 and not sum(rate) == 0:
                rate = sum(rate) / len(rate)
            else:
                rate = 0
            print(rate)
            print(points_to_add)
            print('%%%%%%%%%%%%%%%%%%')
            if len(reviews) >= 5 and rate >= 4 and len(points_to_add) > 0:
                flag_to_add = True
        except:
            print('Failed to process the place: ')
            print(place)
            print('---')
            flag_to_add = False

        if flag_to_add:
            reviews_res['loc'].append(place['location'])
            reviews_res['url'].append(place['url'])
            reviews_res['points'].append(points_to_add)

        with open("reviews_res_backup.json", "w") as outfile:
            json.dump(reviews_res, outfile)

    return reviews_res


def get_embedding(client, text, model="text-embedding-3-small"):
    text = text.replace("\n", " ")
    return client.embeddings.create(input = [text], model=model).data[0].embedding


# # ---------process raw data---------
# cities = os.listdir("..\\data_raw")
# # if needed to specify the city
# cities = ['Tbilisi']
#
# for city in cities:
#     data_paths = os.listdir("..\\data_raw\\" + city)
#     for data_path in data_paths:
#         if data_path.endswith(".json"):
#             #print("..\\data_raw\\" + city + "\\" + data_path)
#             with open("..\\data_raw\\" + city + "\\" + data_path, 'r', encoding="utf8") as file:
#                 data_raw = json.load(file)
#             file.close()
#
#             processed_data = process_data(data_raw)
#
#             if not os.path.isdir("..\\data\\" + city):
#                 os.mkdir("..\\data\\" + city)
#
#             with open("..\\data\\" + city + "\\" + data_path, "w") as outfile:
#                 json.dump(processed_data, outfile)


# # ----------make embeddings---------
# cities = os.listdir("..\\data")
# # if needed to specify the city
# cities = ['Tbilisi']
#
# for city in cities:
#     data_paths = os.listdir("..\\data\\" + city)
#     for data_path in data_paths:
#         if data_path.endswith(".json"):
#             #print("..\\data_raw\\" + city + "\\" + data_path)
#             with open("..\\data\\" + city + "\\" + data_path, 'r', encoding="utf8") as file:
#                 data = json.load(file)
#             file.close()
#
#             data_embed = {'url': [], 'embeds': [], 'loc': []}
#             counter = 0
#             while counter < len(data['url']):
#                 if counter % 10 == 0:
#                     print('LOADING: ' + str(100 * counter / len(data['url'])) + '%')
#                 try:
#                     data_embed['url'].append(data['url'][counter])
#                     data_embed['loc'].append(data['loc'][counter])
#                     embeds = []
#                     for point in data['points'][counter]:
#                         if len(point) > 3:
#                             embeds.append(get_embedding(client=client, text=point))
#                     data_embed['embeds'].append(embeds)
#                 except:
#                     print('Error while calculating embeddings for:')
#                     print(data['url'][counter])
#                     print(data['points'][counter])
#                     print('---')
#                 counter += 1
#
#             if not os.path.isdir("..\\data_embeds\\" + city):
#                 os.mkdir("..\\data_embeds\\" + city)
#
#             with open("..\\data_embeds\\" + city + "\\" + data_path, "w") as outfile:
#                 json.dump(data_embed, outfile)


# add additional info to the points
cities = os.listdir("..\\data")
# if needed to specify the city
#cities = ['Almaty']

for city in cities:
    data_paths = os.listdir("..\\data_raw\\" + city)
    for data_path in data_paths:
        if data_path.endswith(".json"):
            #print("..\\data_raw\\" + city + "\\" + data_path)
            with open("..\\data_raw\\" + city + "\\" + data_path, 'r', encoding="utf8") as file:
                data_raw = json.load(file)

    data_paths = os.listdir("..\\data\\" + city)
    for data_path in data_paths:
        if data_path.endswith(".json"):
            # print("..\\data_raw\\" + city + "\\" + data_path)
            with open("..\\data\\" + city + "\\" + data_path, 'r', encoding="utf8") as file:
                data_points = json.load(file)

    data_paths = os.listdir("..\\data_embeds\\" + city)
    for data_path in data_paths:
        if data_path.endswith(".json"):
            # print("..\\data_raw\\" + city + "\\" + data_path)
            with open("..\\data_embeds\\" + city + "\\" + data_path, 'r', encoding="utf8") as file:
                data_embeds = json.load(file)

    counter = 0
    while counter < len(data_points['points']):
        if counter % 10 == 0:
            print('Loading: ' + str(counter / len(data_points['points']) * 100) + '% - ' + city)
        counter_raw = 0
        while not data_raw[counter_raw]['url'] == data_points['url'][counter]:
            counter_raw += 1

        counter_emb = 0
        while not data_embeds['url'][counter_emb] == data_points['url'][counter]:
            counter_emb += 1

        additional_ponts = []
        for key_tmp in data_raw[counter_raw]['additionalInfo'].keys():
            for tmp_item in data_raw[counter_raw]['additionalInfo'][key_tmp]:
                if not tmp_item == None and list(tmp_item.values())[0]:
                    additional_ponts.append(list(tmp_item.keys())[0])

        # print(data_raw[counter_raw]['url'])
        # print(data_points['url'][counter])
        # print(data_embeds['url'][counter_emb])
        # for p in data_points['points'][counter]:
        #     print(p)
        # print('Additional points:')
        # for p in additional_ponts:
        #     print(p)
        # print('---------------------------------')

        for p in additional_ponts:
            data_points['points'][counter].append(p)
            data_embeds['embeds'][counter_emb].append(get_embedding(client=client, text=p))

        counter += 1

    with open("..\\data_embeds\\" + city + "\\" + data_paths[0], "w") as outfile:
        json.dump(data_embeds, outfile)

    with open("..\\data\\" + city + "\\" + data_paths[0], "w") as outfile:
        json.dump(data_points, outfile)
