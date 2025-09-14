import os

from openai import OpenAI
import pickle
from numpy import linalg as LA
import numpy as np
import json

with open('parameters.json', 'r') as file:
    parameters = json.load(file)

# Extract variables x, y, and z
openai_api_key = parameters['openai_api_key']
BOT_TOKEN = parameters['BOT_TOKEN']

client = OpenAI(
    api_key=openai_api_key
)


with open('C:\\Users\\ASUS\\Desktop\\rec_sys\\PlaceAdviser_project\\data_embeds\\Almaty\\almaty_data.json', 'r', encoding="utf8") as file:
    data_almaty = json.load(file)

with open('C:\\Users\\ASUS\\Desktop\\rec_sys\\PlaceAdviser_project\\data\\Almaty\\almaty_data.json', 'r', encoding="utf8") as file:
    data_points_almaty = json.load(file)

with open('C:\\Users\\ASUS\\Desktop\\rec_sys\\PlaceAdviser_project\\data_embeds\\Erevan\\erevan_data.json', 'r', encoding="utf8") as file:
    data_erevan = json.load(file)

with open('C:\\Users\\ASUS\\Desktop\\rec_sys\\PlaceAdviser_project\\data\\Erevan\\erevan_data.json', 'r', encoding="utf8") as file:
    data_points_erevan = json.load(file)

with open('C:\\Users\\ASUS\\Desktop\\rec_sys\\PlaceAdviser_project\\data_embeds\\Tbilisi\\tbilisi_data.json', 'r', encoding="utf8") as file:
    data_tbilisi = json.load(file)

with open('C:\\Users\\ASUS\\Desktop\\rec_sys\\PlaceAdviser_project\\data\\Tbilisi\\tbilisi_data.json', 'r', encoding="utf8") as file:
    data_points_tbilisi = json.load(file)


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
             "content": "Я дам тебе отзыв человека о заведении общепита. Преобразуй его в тезисный отзыв, где лаконично по пунктам будет описано, что человеку понравилось, и что не понравилось. Не нужно повторяться, и разными словами описывать одно и то же, но при этом не нужно пропускать никаких деталей, которые привлекли внимание человека (но если какие-то пункты сильно друг на друга похожи, то можешь не повторяться). Также, не нужно отдельно выделять пункты, которые понравились, и которые не понравились - все пункты должны идти друг за другом, каждый пункт с новой строки, каждый пункт начинается с символа ~. Также не нужно заносить в пункты всякие речевые обороты и общую оценку заведения, по типу 'хорошее заведение' и т.д. - только полезную информацию о конкретных вещах - особенностях меню, какие блюда и напитки были хорошими, какие плохими, особенностях интерьера заведения, атмосферы внутри, персонала и т.д. В своем ответе выдели непосредственно сам конечный отзыв символами @ в начале и конце. Итак, отзыв следующий: " + review}
        ]
    )
    target_review = response.choices[0].message.content
    # print('Prompt, converted to the review:\n' + target_review)
    target_review = extract_text(target_review)
    target_review = extract_points(target_review)
    # print('Processed prompt, converted to the review:\n' + target_review)
    return target_review


def get_embedding(client, text, model="text-embedding-3-small"):
    text = text.replace("\n", " ")
    return client.embeddings.create(input=[text], model=model).data[0].embedding


def filter_data_location(data, lat, lng, diff_lat_max=0.02, diff_lng_max=0.023):
    # проверить, что всё корректно работает, когда у нас не цельные отзывы, а поинты
    res = {'url': [], 'loc': [], 'points': []}
    counter = 0
    while counter < len(data['url']):
        if abs(lat - data['loc'][counter]['lat']) <= diff_lat_max and abs(
                lng - data['loc'][counter]['lng']) <= diff_lng_max and len(data['points'][counter]) > 2: # bad filter of num of points
            res['url'].append(data['url'][counter])
            res['points'].append(data['points'][counter])
            res['loc'].append(data['loc'][counter])
        counter += 1
    return res


def filter_dishes(data, prompt, client):
    response = client.chat.completions.create(
        model="gpt-4-turbo",
        messages=[
            {"role": "system",
             "content": "ты очень полезный ассистент, разбирающийся в заведениях общепита и психологии людей"},
            {"role": "user",
             "content": "Я дам тебе запрос человека, какое заведение общепита ему хотелось бы посетить. Если ты найдешь какие-то конкретные блюда или конкретные напитки, которые человек пожелал, выведи их списком, перед каждой позицией выведи символ @ , при этом удали из слов окончания и суффиксы, и если слово состоит из двух слов через дефис, раздели их на 2 слова, например 'тыквенный крем-суп' -> 'тыкв крем суп', 'чай' -> 'чай'. Если конкретных пожеланий по блюдам и напиткам нет - выведи пустую строку (и без символов @). Итак, запрос следующий: " + prompt}
        ]
    )
    res = response.choices[0].message.content

    needed_dishes = []
    for line in res.strip().splitlines():
        if line.startswith('@'):
            words = line[1:].split()  # Remove '@' and split by spaces
            for word in words:
                needed_dishes.append(word)
            # if len(words) > 1:
            #     needed_dishes.append(words)
            # else:
            #     needed_dishes.append(words[0])

    if needed_dishes == []:
        return [], []

    counter = 0
    while counter < len(needed_dishes):
        if needed_dishes[counter] == 'чай':
            needed_dishes[counter] = ' чай '
        counter += 1

    print('NEEDED DISHES: ' + str(needed_dishes))
    idxs_full_matched = []
    idxs_partialy_matched = []
    idxs_not_matched = []

    counter = 0
    while counter < len(data['points']):
        matches = []
        for dish in needed_dishes:
            tmp_str = ' ' + ' '.join(data['points'][counter]) + ' '
            if dish in tmp_str:
                matches.append(1)
            else:
                matches.append(0)

        if sum(matches) / len(matches) >= 0.9:
            idxs_full_matched.append(counter)
        elif sum(matches) / len(matches) >= 0.5:
            idxs_partialy_matched.append(counter)
        else:
            idxs_not_matched.append(counter)

        counter += 1
    return idxs_full_matched, idxs_partialy_matched


def calc_dists(emb1, emb2):  # , points1, points2):
    dists_full = []
    dist1 = []
    counter1 = 0
    while counter1 < len(emb1):
        dist2 = []
        counter2 = 0
        while counter2 < len(emb2):
            dist2.append(LA.norm(np.array(emb1[counter1]) - np.array(emb2[counter2])))
            counter2 += 1
        dist1.append(min(dist2))
        dists_full.append(dist2)
        counter1 += 1
    #     dists_full = pd.DataFrame(data=dists_full, columns=points2, index=points1)
    #     print(dist1)
    #     print(dists_full)
    return dist1


def find_recs(data, target_vecs, fully_matched_idxs, partially_matched_idxs):
    dists = []

    # Calculate distances for each embedding in data
    for embed in data['embeds']:
        dists.append(np.mean(calc_dists(embed, target_vecs)))

    # Get indexes sorted by distance
    idxs = np.argsort(dists)
    num_elements = len(idxs)

    print(fully_matched_idxs)
    print(partially_matched_idxs)
    print(idxs)
    print(dists)

    # Set up lists to store results
    final_recs = []
    remaining_idxs = set(idxs)  # Track remaining elements for selection

    # Process fully matched elements first
    while fully_matched_idxs:
        top_80_percent = idxs[:max(1, int(num_elements * 0.8))]  # Top 80% of sorted elements
        fully_in_top_80 = [idx for idx in top_80_percent if idx in fully_matched_idxs]

        if fully_in_top_80:
            # Select the best fully matched element with the smallest distance
            best_fully_idx = fully_in_top_80[0]
            final_recs.append(data['url'][best_fully_idx])
            remaining_idxs.remove(best_fully_idx)
            fully_matched_idxs.remove(best_fully_idx)
        else:
            break  # No more fully matched elements in top 80%

        idxs = [idx for idx in idxs if idx in remaining_idxs]

    # Process partially matched elements next
    while partially_matched_idxs:
        top_50_percent = idxs[:max(1, int(num_elements * 0.5))]  # Top 50% of sorted elements
        partially_in_top_50 = [idx for idx in top_50_percent if idx in partially_matched_idxs]

        if partially_in_top_50:
            # Select the best partially matched element with the smallest distance
            best_partially_idx = partially_in_top_50[0]
            final_recs.append(data['url'][best_partially_idx])
            remaining_idxs.remove(best_partially_idx)
            partially_matched_idxs.remove(best_partially_idx)
        else:
            break  # No more partially matched elements in top 20%

        idxs = [idx for idx in idxs if idx in remaining_idxs]

    # Sort the remaining elements
    remaining_recs = [data['url'][idx] for idx in idxs]

    # Combine fully matched, partially matched, and remaining elements
    final_recs.extend(remaining_recs)

    # Return the sorted list of recommendations
    return final_recs


def process_prompt(text, latitude, longitude, city):
    review = text

    response = client.chat.completions.create(
        model="gpt-4-turbo",
        messages=[
            {"role": "system",
             "content": "ты очень полезный ассистент, разбирающийся в заведениях общепита и психологии людей"},
            {"role": "user",
             "content": "Представь, что человек делает запрос, какое заведение общепита ему хотелось бы посетить. Выведи, какой отзыв он бы оставил о заведении, если угадать на 100% с его запросом. Но важно: не нужно выдумывать никаких фактов, типа названия заведения - речь идет о потенциальных впечатлениях человека; стилистически напиши отзыв в той же манере, что и запрос, только с меньшим числом слов-паразитов, и возможно чуть более структурированно. Не включай в отзыв местоположение человека, если он его упомянает, и какие-то факты, которые не особо относятся к выбору заведения (если он их упомянает). Т.е. например если человек говорит: 'я вот иду с пакетами после покупок по Невскому' - пропускай это, в отзыв это включать не нужно. В своем ответе выдели непосредственно сам отзыв символами @ в начале и конце. Итак, запрос следующий: " + review}
        ]
    )
    target_review = response.choices[0].message.content
    target_review = extract_text(target_review)
    print('Processed prompt, converted to the review:\n' + target_review)

    target_points = convert_review(target_review)
    print('Extracted points: ' + str(target_points))

    target_vecs = []
    for target_point in target_points:
        target_vecs.append(get_embedding(client, target_point))

    # load data, filter location
    # path_data = 'data_embeds\\' + city
    # file_data = os.listdir(path_data)
    # file_data = file_data[0]
    # with open(path_data + '\\' + file_data, 'r', encoding="utf8") as file:
    #     data = json.load(file)
    # file.close()
    # global data
    #
    # path_data = 'data\\' + city
    # file_data = os.listdir(path_data)
    # file_data = file_data[0]
    # with open(path_data + '\\' + file_data, 'r', encoding="utf8") as file:
    #     data_points = json.load(file)
    # file.close()

    if city == 'Almaty':
        global data_points_almaty
        global data_almaty
        data = data_almaty
        data_points = data_points_almaty
    elif city == 'Erevan':
        global data_points_erevan
        global data_erevan
        data = data_erevan
        data_points = data_points_erevan
    elif city == 'Tbilisi':
        global data_points_tbilisi
        global data_tbilisi
        data = data_tbilisi
        data_points = data_points_tbilisi

    data_points = filter_data_location(data_points, latitude, longitude)
    data_emb = {'url': [], 'embeds': []}
    for url_tmp in data_points['url']:
        counter = 0
        while not data['url'][counter] == url_tmp:
            counter += 1
        data_emb['url'].append(data['url'][counter])
        data_emb['embeds'].append(data['embeds'][counter])

    if len(data_emb['url']) == 0:
        return ['Кажется неподалеку от тебя нет заведений под твой запрос :(\nМожет ты выбрал не тот город?'], []
    else:
        idxs_full_matched, idxs_partialy_matched = filter_dishes(data_points, text, client=client)
        for tmp_i in idxs_full_matched:
            print(data_points['url'][tmp_i])
        for tmp_i in idxs_partialy_matched:
            print(data_points['url'][tmp_i])
        # print('$$$$$$$$$$$$$$$$$$$ LEN OF GOOD ELS: ' + str(len(idxs_full_matched)) + ', ' + str(len(idxs_partialy_matched)))
        sorted_places = find_recs(data_emb, target_vecs, idxs_full_matched, idxs_partialy_matched)
        places_to_rec = sorted_places[:3]
        left_places = sorted_places[3:]
        return places_to_rec, left_places


def show_more(places_to_left):
    # print('#####################################')
    # print(len(places_to_left))
    # print(places_to_left)
    if len(places_to_left) > 3:
        return places_to_left[:3], places_to_left[3:]
    elif len(places_to_left) > 0:
        return places_to_left, []
    elif len(places_to_left) == 0:
        return ['Кажется, ты посмотрел все заведения поблизости'], []