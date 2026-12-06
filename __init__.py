
import json
import urllib.parse
import urllib.request

SERVICE_URL = "http://sd_card_service:8000"


def _make_url(endpoint, filename=None):
    url = f"{SERVICE_URL}/{endpoint}"

    if filename is not None:
        params = urllib.parse.urlencode({"name": filename})
        url = f"{url}?{params}"

    return url


def _request_json(endpoint, filename=None, method="GET", data=None):
    try:
        request = urllib.request.Request(
            _make_url(endpoint, filename),
            data=data,
            method=method,
            headers={"Content-Type": "application/octet-stream"}
            if data is not None else {},
        )

        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))

    except Exception as error:
        print(f"SD service error ({endpoint}): {error}")
        return None


def get_status():
    return _request_json("status") or {
        "exists": False,
        "writable": False,
    }


def create_folder(folder):
    result = _request_json("mkdir", folder, method="POST")
    return bool(result and result.get("success"))


def list_files(folder=None):
    result = _request_json("list", folder)
    return result if isinstance(result, list) else []


def write_file(filename, data):
    result = _request_json(
        "write",
        filename,
        method="POST",
        data=data,
    )
    return bool(result and result.get("success"))


def read_file(filename):
    try:
        request = urllib.request.Request(
            _make_url("read", filename),
            method="GET",
        )

        with urllib.request.urlopen(request, timeout=15) as response:
            return response.read()

    except Exception as error:
        print(f"SD read error: {error}")
        return b""


def delete_file(filename):
    result = _request_json(
        "delete",
        filename,
        method="DELETE",
    )
    return bool(result and result.get("success"))

def delete_folder(folder):
    result = _request_json(
        "rmdir",
        folder,
        method="DELETE",
    )
    return bool(result and result.get("success"))
