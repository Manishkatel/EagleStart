"""Small helper I wrote to talk to our Django REST API with requests."""
import os

import requests

BASE_URL = os.environ.get("EAGLESTART_API", "http://127.0.0.1:8000/api").rstrip("/")


class ApiError(Exception):
    """Raised when a request fails. `message` is already friendly enough to show the user."""

    def __init__(self, message, status=None, fields=None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.fields = fields or {}


class Api:
    def __init__(self, base_url=BASE_URL):
        self.base_url = base_url
        self.token = None
        self.session = requests.Session()

    def _request(self, method, path, params=None, json=None):
        headers = {"Authorization": f"Token {self.token}"} if self.token else {}
        try:
            r = self.session.request(method, f"{self.base_url}/{path.lstrip('/')}", params=params,
                                     json=json, headers=headers, timeout=10)
        except requests.ConnectionError:
            raise ApiError("Can't reach the EagleStart server. Is the backend running?")
        except requests.Timeout:
            raise ApiError("The server took too long to answer. Try again.")
        if r.status_code == 204:
            return None
        try:
            data = r.json()
        except ValueError:
            data = {}
        if r.status_code >= 400:
            raise ApiError(self._message(data, r.status_code), r.status_code, data if isinstance(data, dict) else {})
        return data

    @staticmethod
    def _message(data, status):
        if isinstance(data, dict):
            if "detail" in data:
                return str(data["detail"])
            for value in data.values():
                if isinstance(value, list) and value:
                    return str(value[0])
                if isinstance(value, str):
                    return value
        if status == 401:
            return "Please sign in again."
        return f"Something went wrong ({status})."

    def get(self, path, **params):
        return self._request("GET", path, params={k: v for k, v in params.items() if v not in (None, "")})

    def post(self, path, data=None):
        return self._request("POST", path, json=data or {})

    def patch(self, path, data):
        return self._request("PATCH", path, json=data)

    def delete(self, path):
        return self._request("DELETE", path)
