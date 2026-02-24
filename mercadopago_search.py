import requests

ACCESS_TOKEN = "APP_USR-8*********88776-122*********fc20dede6*********a497d7225*********64"

url = "https://api.mercadopago.com/v1/payments/search"

headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {ACCESS_TOKEN}",
}

params = {
    "sort": "date_created",
    "criteria": "desc",
    "external_reference": "ID_REF",
    "range": "date_created",
    "begin_date": "NOW-30DAYS",
    "end_date": "NOW",
    "store_id": "47792478",
    "pos_id": "58930090",
    "collector.id": "448876418",
    "payer.id": "1162600213",
}

response = requests.get(url, headers=headers, params=params)

print(f"Status: {response.status_code}")
print(response.json())
