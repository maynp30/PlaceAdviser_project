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


def get_embedding(client, text, model="text-embedding-3-small"):
    text = text.replace("\n", " ")
    return client.embeddings.create(input = [text], model=model).data[0].embedding


def aggregate_dicts(paths):
    data = {'url': [], 'loc': [], 'embed': []}
    for path in paths:
        with open(path, 'rb') as f:
            tmp = pickle.load(f)

        counter_tmp = 0
        while counter_tmp < len(tmp['url']):
            if not tmp['url'][counter_tmp] in data['url']:
                data['url'].append(tmp['url'][counter_tmp])
                data['loc'].append(tmp['loc'][counter_tmp])
                data['embed'].append(tmp['embed'][counter_tmp])
            counter_tmp = counter_tmp + 1
    return data


def extract_text(text):
    to_return = ''
    flag = False
    counter = len(text) - 1
    while counter >= 0:
        if text[counter] == '@' and len(text) - counter > 8:
            return text[counter + 1:]
        counter -= 1
    return 'ERROR: converting prompt to review'


def filter_data_location(data, lat, lng, diff_lat_max=0.02, diff_lng_max=0.023):
    res = {'url': [], 'loc': [], 'embed': []}
    counter = 0
    while counter < len(data['url']):
        if abs(lat - data['loc'][counter]['lat']) <= diff_lat_max and abs(lng - data['loc'][counter]['lng']) <= diff_lng_max: #and len(data['embed'][counter] > 30):
            res['url'].append(data['url'][counter])
            res['embed'].append(data['embed'][counter])
            res['loc'].append(data['loc'][counter])
        counter += 1
    return res


def calc_dists_for_whole_dataset(data, target_vec, mean_or_min):
    counter = 0
    dists_caffes = []
    while counter < len(data['url']):
        # print('CALCULATING DISTANCES LOADING: ' + str(counter / len(data['url']) * 100) + '%')
        dists_tmp = []
        if len(data["embed"][counter]) == 1536:
            dists_tmp.append(LA.norm(target_vec - np.array(data["embed"][counter])))
        else:
            for vec in data["embed"][counter]:
                dists_tmp.append(LA.norm(target_vec - vec))

        if len(data["embed"][counter]) == 1536:
            dists_caffes.append(dists_tmp[0])
        elif len(data["embed"][counter]) == 0:
            # dists_caffes.append(dists_tmp)
            dists_caffes.append(999)
        else:
            if mean_or_min:
                #dists_caffes.append(np.mean(dists_tmp))
                dists_caffes.append(np.median(dists_tmp))
            else:
                dists_caffes.append(np.min(dists_tmp))

        counter = counter + 1

    return dists_caffes


def find_recs(data, target_vec):
    places_to_rec = []

    dists_caffes = calc_dists_for_whole_dataset(data, target_vec, mean_or_min=True)

    mean_top_data = {'url': [], 'loc': [], 'embed': []}
    for tmp in range(len(dists_caffes)):
        min_dist = 999
        counter = 0
        while counter < len(dists_caffes):
            if dists_caffes[counter] < min_dist:
                min_dist = dists_caffes[counter]
                min_idx = counter
                dists_caffes[counter] = 999
            counter = counter + 1
        mean_top_data['url'].append(data['url'][min_idx])
        mean_top_data['loc'].append(data['loc'][min_idx])
        mean_top_data['embed'].append(data['embed'][min_idx])

    dists_caffes = calc_dists_for_whole_dataset(mean_top_data, target_vec, mean_or_min=False)
    counter_tmp = 1
    while counter_tmp <= len(dists_caffes):  # 3:
        min_dist = 999
        counter = 0
        while counter < len(dists_caffes):
            if dists_caffes[counter] < min_dist:
                min_dist = dists_caffes[counter]
                min_idx = counter
                dists_caffes[counter] = 999
            counter = counter + 1
        # print('Recommendation #' + str(counter_tmp) + ': ' + mean_top_data['url'][min_idx])
        places_to_rec.append(mean_top_data['url'][min_idx])
        # places_to_rec = mean_top_data['url'][min_idx]

        counter_tmp = counter_tmp + 1
    print('%%%%%%%%%%%%%%%%%%%%%%%%%%%%')
    print(places_to_rec)
    print('%%%%%%%%%%%%%%%%%%%%%%%%%%%%')
    if len(places_to_rec) > 3:
        return places_to_rec[:3], places_to_rec[3:]
    else:
        return places_to_rec, []


def process_prompt(text, latitude, longitude, city):
    review = text

    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system",
             "content": "ты очень полезный ассистент, разбирающийся в заведениях общепита и психологии людей"},
            {"role": "user",
             "content": "Представь, что человек делает запрос, какое заведение общепита ему хотелось бы посетить. Выведи, какой отзыв он бы оставил о заведении, если угадать на 100% с его запросом. Но важно: не нужно выдумывать никаких фактов, типа названия заведения - речь идет о потенциальных впечатлениях человека; стилистически напиши отзыв в той же манере, что и запрос, только с меньшим числом слов-паразитов, и возможно чуть более структурированно. Не включай в отзыв местоположение человека, если он его упомянает, и какие-то факты, которые не особо относятся к выбору заведения (если он их упомянает). Т.е. например если человек говорит: 'я вот иду с пакетами после покупок по Невскому' - пропускай это, в отзыв это включать не нужно. В своем ответе выдели непосредственно сам отзыв символами @ в начале и конце. Итак, запрос следующий: " + review}
        ]
    )
    target_review = response.choices[0].message.content
    print('Prompt, converted to the review:\n' + target_review)
    target_review = extract_text(target_review)
    print('Processed prompt, converted to the review:\n' + target_review)

    target_vec = get_embedding(client, target_review)

    paths = ['data\\' + city + '\\data_dict.pkl']
    data = aggregate_dicts(paths)
    data = filter_data_location(data, latitude, longitude)
    for tmp in data['url']:
        print('---')
        print(tmp)
    if len(data['url']) == 0:
        return ['Кажется неподалеку от тебя нет заведений под твой запрос :(\nМожет ты выбрал не тот город?'], []
    else:
        places_to_rec, left_places = find_recs(data, target_vec)
        return places_to_rec, left_places


def show_more(places_to_left):
    print('#####################################')
    print(len(places_to_left))
    print(places_to_left)
    if len(places_to_left) > 3:
        return places_to_left[:3], places_to_left[3:]
    elif len(places_to_left) > 0:
        return places_to_left, []
    elif len(places_to_left) == 0:
        return ['Кажется, ты посмотрел все заведения поблизости'], []