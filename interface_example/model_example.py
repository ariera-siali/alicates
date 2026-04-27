import requests
import time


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

    def upload_model(self):
        with open('model.json') as f:
            payload = f.read()
        response = self.session.post(
            self.url + '/element/model/', data=payload, headers=self.headers_model)
        print("subiendo modelo a: ", self.url + '/element/model/')
        print("subida del modelo: ", response)
        with open("response1.html", "w") as f:
            f.write(response.text)



def main():
    publisher = Publisher("http://localhost:8000", "admin", "admin")
    publisher.upload_model()
    print("Subiendo modelo...")
    time.sleep(1)
    publisher.upload()


if __name__ == "__main__":
    main()
