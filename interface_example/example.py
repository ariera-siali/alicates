import requests
import time
import json


class Publisher:
    def __init__(self, url, username, password) -> None:
        self.url = url
        self.session = requests.Session()
        response = self.session.post(
            url + '/login/', data={'username': username, 'password': password})
        print("Login... ", response.text)

        # save model
        sessionid = self.session.cookies.get_dict()['sessionid']
        csrftoken = self.session.cookies.get_dict()['csrftoken']
        self.headers_model = {
            'X-CSRFToken': csrftoken,
            'Content-Type': 'application/json',
            'Cookie': 'csrftoken={}; sessionid={}'.format(csrftoken, sessionid)
        }
        self.headers = {
            'X-CSRFToken': csrftoken,
            'Cookie': 'csrftoken={}; sessionid={}'.format(csrftoken, sessionid)
        }

    def upload(self):
        with open('data.json') as f:
            payload = f.read()

        files = {
            'ejemplo_image': ('image.jpeg', open('image.jpeg', 'rb'), 'image/jpeg'),
            'image_dog': ('dog.jpg', open('dog.jpg', 'rb'), 'image/jpg'),
            'data': payload
        }
        response = self.session.post(
            self.url + '/element/element/', data={},files=files, headers=self.headers)
        return response
    
    def parse_model(self, model):
        print(type(model))
        for name, roi in model['rois'].items():
            model['rois'][name]['view_name'] = model['rois'][name].pop('view')
            model['rois'][name].pop('views', None)
        for name, anomaly in model['anomalies'].items():
            model['rois'][name]['view_name'] = model['rois'][name].pop('view')
            model['rois'][name].pop('views', None)
        return model

    def upload_model(self, path):
        with open(path) as f:
            payload = json.load(f)
        print(payload)
        payload = self.parse_model(payload)
        response = self.session.post(
            self.url + '/element/model/', data=payload, headers=self.headers_model)
        print(response)
        with open("response.html", "w") as f:
            f.write(response.text)


def main():
    publisher = Publisher("http://localhost:8000", "admin", "admin")
    publisher.upload_model('model.json')
    print("Subiendo modelo...")
    time.sleep(1)
    publisher.upload()



if __name__ == "__main__":
    main()







