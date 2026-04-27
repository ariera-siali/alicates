import requests
import time
import json


class Bot:
    def __init__(self, name, ip_server, ip_host, time_watchdog) -> None:
        self.name = name
        self.ip_host = ip_host
        self.ip_server = ip_server
        self.time_watchdog = time_watchdog
        self.last_check = time.time()

    @classmethod
    def from_json(self, path):
        with open(path, 'r') as f:
            data = json.load(f)
        return Bot(data['device_name'], data['ip_server'], data['ip_host'], data['heartbeat'])

    def test(self):
        url = "http://{}/test_bot/".format(self.ip_server)
        requests.post(url)

    def awaiking(self):
        url = "http://{}/awaking_bot/".format(self.ip_server)
        params={'name': self.name, 'ip': self.ip_host}
        requests.post(url, params=params)

    def error_msg(self, msg):
        url = "http://{}/error_msg/".format(self.ip_server)
        params={'name': self.name, 'ip': self.ip_host, 'msg': msg}
        requests.post(url, params=params)

    def heartbeat(self) -> None:
        if (time.time() - self.last_check) > self.time_watchdog:
            url = "http://{}/ping_watchdog/".format(self.ip_server)
            params={'name': self.name, 'ip': self.ip_host, 'life_limit': self.time_watchdog}
            requests.post(url, params=params)
            self.last_check = time.time()


if __name__ == "__main__":
    bot = Bot.from_json("../cfgs/bot.json")
    bot.test()  
